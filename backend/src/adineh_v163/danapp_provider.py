"""Optional importer for DanApp public market-reference pages.

Market references are not final supplier quotations. Product order pages explicitly state
that final price, transport and delivery are confirmed after a request, so imported values
remain PENDING_REVIEW and are not treated as inventory.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from typing import Callable
from urllib.request import Request, urlopen
import re

from .itpnews_provider import jalali_to_gregorian, normalize_digits
from .price_book import PriceQuote

DANAPP_BASE = "https://dangram.ir"

_PERSIAN_MONTHS = {
    "فروردین": 1, "اردیبهشت": 2, "خرداد": 3, "تیر": 4,
    "مرداد": 5, "شهریور": 6, "مهر": 7, "آبان": 8,
    "آذر": 9, "دی": 10, "بهمن": 11, "اسفند": 12,
}

def parse_danapp_jalali_date(value: str) -> date:
    normalized = normalize_digits(value)
    numeric = re.search(r"(\d{4})\s*[/\-]\s*(\d{1,2})\s*[/\-]\s*(\d{1,2})", normalized)
    if numeric:
        year, month, day = (int(x) for x in numeric.groups())
        return jalali_to_gregorian(year, month, day)
    named = re.search(r"(\d{1,2})\s+(فروردین|اردیبهشت|خرداد|تیر|مرداد|شهریور|مهر|آبان|آذر|دی|بهمن|اسفند)\s+(\d{4})", normalized)
    if not named:
        raise ValueError(f"DanApp Jalali date not recognized: {value!r}")
    day, month_name, year = named.groups()
    return jalali_to_gregorian(int(year), _PERSIAN_MONTHS[month_name], int(day))

def parse_danapp_toman_value(value: str) -> int:
    normalized = normalize_digits(value)
    digits = re.sub(r"[^0-9]", "", normalized)
    if not digits:
        raise ValueError(f"DanApp price is not numeric: {value!r}")
    parsed = int(digits)
    if parsed <= 0:
        raise ValueError("DanApp market price must be >0")
    return parsed

DANAPP_PRODUCT_MAP = {
    "MAIZE_GRAIN": {"slug": "corn", "name": "ذرت دامی", "match_status": "GENERIC_MARKET_REFERENCE"},
    "SOYBEAN_MEAL_46": {"slug": "soybean-meal", "name": "کنجاله سویا", "match_status": "GENERIC_VARIANT_REVIEW_REQUIRED"},
    "CANOLA_MEAL": {"slug": "rapeseed-meal", "name": "کنجاله کلزا", "match_status": "GENERIC_MARKET_REFERENCE"},
    "SUNFLOWER_MEAL": {"slug": "sunflower-meal", "name": "کنجاله آفتابگردان", "match_status": "GENERIC_VARIANT_REVIEW_REQUIRED"},
    "COTTONSEED_MEAL": {"slug": "cottonseed-meal", "name": "کنجاله تخم پنبه", "match_status": "GENERIC_MARKET_REFERENCE"},
    "WHEAT_GRAIN": {"slug": "wheat", "name": "گندم دامی", "match_status": "GENERIC_MARKET_REFERENCE"},
    "WHEAT_BRAN": {"slug": "wheat-bran", "name": "سبوس گندم", "match_status": "ROUTE_LINKED_FETCH_UNVERIFIED"},
    "BARLEY_GRAIN": {"slug": "barley", "name": "جو دامی", "match_status": "GENERIC_MARKET_REFERENCE"},
    "DL_METHIONINE": {"slug": "methionine", "name": "متیونین", "match_status": "GENERIC_GRADE_REVIEW_REQUIRED"},
    "L_LYSINE_HCL": {"slug": "lysine", "name": "لیزین", "match_status": "GENERIC_GRADE_REVIEW_REQUIRED"},
    "PHOSPHATE_UNSPECIFIED": {"slug": "phosphate", "name": "فسفات", "match_status": "NOT_DCP_MCP_SPECIFIC"},
    "SODIUM_BICARBONATE": {"slug": "sodium-bicarbonate", "name": "جوش شیرین", "match_status": "GENERIC_MARKET_REFERENCE"},
    "FISH_MEAL": {"slug": "fish-meal", "name": "پودر ماهی", "match_status": "SPECIES_GRADE_REVIEW_REQUIRED"},
}


class _TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data):
        if data and data.strip():
            self.parts.append(data.strip())


@dataclass(frozen=True)
class DanAppMarketRecord:
    ingredient_id: str
    slug: str
    product_name: str
    jalali_date: str
    quote_date: date
    price_toman_per_kg: int
    source_url: str
    observed_at: datetime


def parse_danapp_market_page_html(
    html: str,
    *,
    ingredient_id: str,
    slug: str,
    expected_product_name: str,
    observed_at: datetime | None = None,
) -> DanAppMarketRecord:
    parser = _TextParser()
    parser.feed(html)
    text = " ".join(parser.parts)
    text = text.replace("\u200c", "")
    text = re.sub(r"\s+", " ", text)
    # The public price pages label this figure explicitly as toman per kilogram.
    month_pattern = r"فروردین|اردیبهشت|خرداد|تیر|مرداد|شهریور|مهر|آبان|آذر|دی|بهمن|اسفند"
    date_pattern = rf"([0-9۰-۹٠-٩]+(?:\s+(?:{month_pattern})\s+[0-9۰-۹٠-٩]+|[/\-][0-9۰-۹٠-٩]+[/\-][0-9۰-۹٠-٩]+))"
    pattern = (
        r"آخرین قیمت گزارش\s*شده\s*([0-9۰-۹٠-٩.,٬]+)\s*تومان\s*"
        r"به\s*ازای\s*کیلوگرم\s*تاریخ\s*گزارش\s*[:：]?\s*"
        + date_pattern
    )
    match = re.search(pattern, text)
    if not match:
        raise ValueError(f"DanApp market-reference price/date not found for {expected_product_name}")
    price = parse_danapp_toman_value(match.group(1))
    jalali = match.group(2)
    qdate = parse_danapp_jalali_date(jalali)
    stamp = observed_at or datetime.now(timezone.utc)
    return DanAppMarketRecord(
        ingredient_id=ingredient_id, slug=slug, product_name=expected_product_name,
        jalali_date=jalali, quote_date=qdate, price_toman_per_kg=price,
        source_url=f"{DANAPP_BASE}/prices/{slug}", observed_at=stamp,
    )


def danapp_record_to_quote(record: DanAppMarketRecord, quote_id: str | None = None) -> PriceQuote:
    return PriceQuote(
        quote_id=quote_id or f"DANAPP-{record.ingredient_id}-{record.quote_date.isoformat()}",
        ingredient_id=record.ingredient_id,
        price_value=record.price_toman_per_kg,
        price_unit="TOMAN_PER_KG",
        quote_date=record.quote_date,
        quote_kind="MARKET_REFERENCE",
        source_name="DanApp / Mehravid Tejarat Market Reference",
        status="PENDING_REVIEW",
        source_id="DANAPP_PUBLIC_MARKET_REFERENCE",
        source_url=record.source_url,
        source_locator=f"slug={record.slug};jalali_date={record.jalali_date}",
        source_lineage="DANAPP_RECORDED_DATA_ORIGIN_POSSIBLE_ITPNEWS_OVERLAP",
        notes="Public indicative market reference in toman/kg. Product-specific supplier listings require separate confirmation of final price, stock, transport and delivery.",
    )


def fetch_danapp_market_price(
    ingredient_id: str,
    *,
    timeout_seconds: int = 15,
    opener: Callable = urlopen,
) -> DanAppMarketRecord:
    if ingredient_id not in DANAPP_PRODUCT_MAP:
        raise KeyError(f"No DanApp product mapping for {ingredient_id}")
    meta = DANAPP_PRODUCT_MAP[ingredient_id]
    url = f"{DANAPP_BASE}/prices/{meta['slug']}"
    request = Request(url, headers={"User-Agent": "AdinehFeedPriceImporter/1.3", "Accept": "text/html"})
    with opener(request, timeout=timeout_seconds) as response:
        if getattr(response, "status", 200) != 200:
            raise RuntimeError(f"DanApp returned HTTP {getattr(response, 'status', 'unknown')}")
        html = response.read(2_000_000).decode("utf-8", errors="replace")
    return parse_danapp_market_page_html(
        html, ingredient_id=ingredient_id, slug=meta["slug"],
        expected_product_name=meta["name"],
    )
