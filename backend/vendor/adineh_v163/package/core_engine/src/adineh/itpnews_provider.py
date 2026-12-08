"""Optional public-page importer for the ITPNews domestic feed-price portal.

No private API, login, CAPTCHA or access-control bypass is used. Imported prices are
PENDING_REVIEW market references and never become supplier offers or inventory facts.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from typing import Callable
from urllib.request import Request, urlopen
import re
import unicodedata

from .price_book import PriceQuote

ITPNEWS_PRICE_BASE = "https://price.itpnews.com/dashboard/market"
ITPNEWS_HOME = "https://itpnews.com/persian/"

# Product IDs were read from the public ITPNews domestic-price table on 1405/09/15.
# Generic product pages must be reviewed before matching a supplier grade/variant.
ITPNEWS_PRODUCT_MAP = {
    "MAIZE_GRAIN": {"product_id": 13, "product_name": "ذرت", "match_status": "GENERIC_MARKET_REFERENCE"},
    "SOYBEAN_MEAL_46": {"product_id": 1, "product_name": "کنجاله سویا", "match_status": "GENERIC_MARKET_REFERENCE"},
    "CANOLA_MEAL": {"product_id": 55, "product_name": "کنجاله کلزا", "match_status": "GENERIC_MARKET_REFERENCE"},
    "SUNFLOWER_MEAL": {"product_id": 82, "product_name": "کنجاله آفتابگردان", "match_status": "GENERIC_MARKET_REFERENCE"},
    "COTTONSEED_MEAL": {"product_id": 97, "product_name": "کنجاله تخم پنبه", "match_status": "GENERIC_MARKET_REFERENCE"},
    "WHEAT_GRAIN": {"product_id": 39, "product_name": "گندم", "match_status": "GENERIC_MARKET_REFERENCE"},
    "WHEAT_BRAN": {"product_id": 99, "product_name": "سبوس گندم", "match_status": "ROUTE_LINKED_FETCH_UNVERIFIED"},
    "BARLEY_GRAIN": {"product_id": 95, "product_name": "جو", "match_status": "ROUTE_LINKED_FETCH_UNVERIFIED"},
    "RICE_BRAN_LOW_OIL": {"product_id": 205, "product_name": "سبوس برنج", "match_status": "GENERIC_VARIANT_REVIEW_REQUIRED"},
    "DL_METHIONINE": {"product_id": 77, "product_name": "متیونین", "match_status": "GENERIC_GRADE_REVIEW_REQUIRED"},
    "L_LYSINE_HCL": {"product_id": 78, "product_name": "لیزین", "match_status": "GENERIC_GRADE_REVIEW_REQUIRED"},
    "L_THREONINE": {"product_id": 316, "product_name": "ترئونین", "match_status": "GENERIC_GRADE_REVIEW_REQUIRED"},
    "CHOLINE_CHLORIDE": {"product_id": 317, "product_name": "کولین", "match_status": "CONCENTRATION_REVIEW_REQUIRED"},
    "PHOSPHATE_UNSPECIFIED": {"product_id": 93, "product_name": "فسفات", "match_status": "NOT_DCP_MCP_SPECIFIC"},
    "LIMESTONE": {"product_id": 201, "product_name": "کربنات کلسیم", "match_status": "GENERIC_MARKET_REFERENCE"},
    "SODIUM_BICARBONATE": {"product_id": 98, "product_name": "جوش شیرین", "match_status": "GENERIC_MARKET_REFERENCE"},
    "FISH_MEAL": {"product_id": 34, "product_name": "پودر ماهی", "match_status": "SPECIES_GRADE_REVIEW_REQUIRED"},
    "FAT_POWDER_UNSPECIFIED": {"product_id": 200, "product_name": "پودر چربی", "match_status": "NOT_POULTRY_FAT_SPECIFIC"},
}

_DIGIT_TRANSLATION = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def normalize_digits(value: str) -> str:
    return value.translate(_DIGIT_TRANSLATION).replace("٬", ",").replace("٫", ".").strip()


def parse_local_number(value: str) -> float:
    normalized = normalize_digits(value).replace("−", "-").replace("–", "-").replace("﹣", "-")
    normalized = normalized.replace(",", "").replace("٬", "").replace(" ", "")
    normalized = re.sub(r"[^0-9.\-]", "", normalized)
    if not normalized:
        raise ValueError(f"cannot parse numeric price from {value!r}")
    result = float(normalized)
    if result < 0:
        raise ValueError("price cannot be negative")
    return result


def jalali_to_gregorian(jy: int, jm: int, jd: int) -> date:
    """Convert a Jalali calendar date to Gregorian using integer arithmetic."""
    if not (1 <= jm <= 12 and 1 <= jd <= (31 if jm <= 6 else 30)):
        raise ValueError("invalid Jalali date")
    jy += 1595
    days = -355668 + (365 * jy) + (jy // 33) * 8 + ((jy % 33 + 3) // 4) + jd
    if jm < 7:
        days += (jm - 1) * 31
    else:
        days += ((jm - 7) * 30) + 186
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        gy += 100 * ((days - 1) // 36524)
        days = (days - 1) % 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    leap = gy % 4 == 0 and (gy % 100 != 0 or gy % 400 == 0)
    month_days = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 1
    for dim in month_days:
        if gd <= dim:
            break
        gd -= dim
        gm += 1
    return date(gy, gm, gd)


def parse_jalali_date(value: str) -> date:
    normalized = normalize_digits(value)
    match = re.search(r"(\d{4})\s*[/\-]\s*(\d{1,2})\s*[/\-]\s*(\d{1,2})", normalized)
    if not match:
        raise ValueError(f"Jalali date not found in {value!r}")
    return jalali_to_gregorian(*(int(x) for x in match.groups()))


class _TableRowParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "tr":
            self._row = []
        elif tag in {"td", "th"} and self._row is not None:
            self._cell = []

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"td", "th"} and self._cell is not None and self._row is not None:
            text = " ".join("".join(self._cell).split())
            self._row.append(text)
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None
            self._cell = None


@dataclass(frozen=True)
class ITPNewsMarketRecord:
    ingredient_id: str
    product_id: int
    product_name: str
    jalali_date: str
    quote_date: date
    minimum_irr_per_kg: int
    maximum_irr_per_kg: int
    mean_irr_per_kg: int
    source_url: str
    observed_at: datetime
    unit: str = "PORTAL_UNIT_NOT_EXPLICIT"


def parse_itpnews_product_html(
    html: str,
    *,
    ingredient_id: str,
    product_id: int,
    expected_product_name: str,
    observed_at: datetime | None = None,
) -> ITPNewsMarketRecord:
    parser = _TableRowParser()
    parser.feed(html)
    expected = expected_product_name.replace("ي", "ی").replace("ك", "ک").strip()
    header_seen = False
    candidate = None
    for row in parser.rows:
        joined = " ".join(row)
        if "آخرین گزارش ثبت شده" in joined and "میانگین" in joined and "حداقل" in joined and "حداکثر" in joined:
            header_seen = True
            continue
        if len(row) >= 5:
            first = row[0].replace("ي", "ی").replace("ك", "ک").strip()
            if expected in first and re.search(r"\d{4}\s*[/\-]\s*\d{1,2}\s*[/\-]\s*\d{1,2}", normalize_digits(row[1])):
                candidate = row
                if header_seen:
                    break
    if candidate is None:
        raise ValueError(f"ITPNews summary price row not found for {expected_product_name}")
    jalali = normalize_digits(candidate[1])
    qdate = parse_jalali_date(jalali)
    minimum = int(round(parse_local_number(candidate[2])))
    maximum = int(round(parse_local_number(candidate[3])))
    mean = int(round(parse_local_number(candidate[4])))
    if not (0 < minimum <= mean <= maximum):
        raise ValueError("ITPNews price row has inconsistent min/mean/max values")
    stamp = observed_at or datetime.now(timezone.utc)
    url = f"{ITPNEWS_PRICE_BASE}/{int(product_id)}/chart"
    return ITPNewsMarketRecord(ingredient_id, int(product_id), expected_product_name, jalali,
                               qdate, minimum, maximum, mean, url, stamp)


def itpnews_record_to_quote(record: ITPNewsMarketRecord, quote_id: str | None = None) -> PriceQuote:
    return PriceQuote(
        quote_id=quote_id or f"ITPNEWS-{record.ingredient_id}-{record.quote_date.isoformat()}",
        ingredient_id=record.ingredient_id,
        price_value=record.mean_irr_per_kg,
        price_unit="IRR_PER_KG",
        quote_date=record.quote_date,
        quote_kind="MARKET_REFERENCE",
        source_name="ITPNews Domestic Price Portal",
        status="PENDING_REVIEW",
        source_id="ITPNEWS_PUBLIC_PRICE_PORTAL",
        source_url=record.source_url,
        source_locator=f"product_id={record.product_id};jalali_date={record.jalali_date}",
        source_lineage="ITPNEWS_PRIMARY_PUBLIC_PORTAL",
        market_min_irr_per_kg=record.minimum_irr_per_kg,
        market_max_irr_per_kg=record.maximum_irr_per_kg,
        unit_status="PORTAL_UNIT_NOT_EXPLICIT",
        notes="Public indicative market mean; portal does not explicitly label currency/unit. Imported as pending review; do not approve until unit is independently confirmed. Not a supplier offer and not proof of inventory.",
    )


def fetch_itpnews_product_price(
    ingredient_id: str,
    *,
    timeout_seconds: int = 15,
    opener: Callable = urlopen,
) -> ITPNewsMarketRecord:
    """Fetch one public product chart page. No login or anti-bot bypass is attempted."""
    if ingredient_id not in ITPNEWS_PRODUCT_MAP:
        raise KeyError(f"No ITPNews product mapping for {ingredient_id}")
    meta = ITPNEWS_PRODUCT_MAP[ingredient_id]
    url = f"{ITPNEWS_PRICE_BASE}/{meta['product_id']}/chart"
    request = Request(url, headers={"User-Agent": "AdinehFeedPriceImporter/1.3", "Accept": "text/html"})
    with opener(request, timeout=timeout_seconds) as response:
        if getattr(response, "status", 200) != 200:
            raise RuntimeError(f"ITPNews returned HTTP {getattr(response, 'status', 'unknown')}")
        html = response.read(2_000_000).decode("utf-8", errors="replace")
    return parse_itpnews_product_html(
        html, ingredient_id=ingredient_id, product_id=meta["product_id"],
        expected_product_name=meta["product_name"],
    )
