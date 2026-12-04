import { useEffect, useState } from "react";

type Props = { label: string; value: string; onChange: (isoDate: string) => void };

function toEnglishDigits(value: string) {
  return value.replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
    .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)));
}

function isGregorianLeapYear(year: number) {
  return year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
}

function gregorianToJalali(gy: number, gm: number, gd: number): [number, number, number] {
  const gdm = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
  let jy = gy > 1600 ? 979 : 0;
  gy -= gy > 1600 ? 1600 : 621;
  const gy2 = gm > 2 ? gy + 1 : gy;
  let days = 365 * gy + Math.floor((gy2 + 3) / 4) - Math.floor((gy2 + 99) / 100)
    + Math.floor((gy2 + 399) / 400) - 80 + gd + gdm[gm - 1];
  jy += 33 * Math.floor(days / 12053);
  days %= 12053;
  jy += 4 * Math.floor(days / 1461);
  days %= 1461;
  if (days > 365) {
    jy += Math.floor((days - 1) / 365);
    days = (days - 1) % 365;
  }
  const jm = days < 186 ? 1 + Math.floor(days / 31) : 7 + Math.floor((days - 186) / 30);
  const jd = days < 186 ? 1 + (days % 31) : 1 + ((days - 186) % 30);
  return [jy, jm, jd];
}

function jalaliToGregorian(jy: number, jm: number, jd: number): [number, number, number] {
  jy += 1595;
  let days = -355668 + 365 * jy + Math.floor(jy / 33) * 8
    + Math.floor(((jy % 33) + 3) / 4) + jd
    + (jm < 7 ? (jm - 1) * 31 : (jm - 7) * 30 + 186);
  let gy = 400 * Math.floor(days / 146097);
  days %= 146097;
  if (days > 36524) {
    gy += 100 * Math.floor(--days / 36524);
    days %= 36524;
    if (days >= 365) days += 1;
  }
  gy += 4 * Math.floor(days / 1461);
  days %= 1461;
  if (days > 365) {
    gy += Math.floor((days - 1) / 365);
    days = (days - 1) % 365;
  }
  let gd = days + 1;
  const monthDays = [0, 31, isGregorianLeapYear(gy) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  let gm = 1;
  while (gm <= 12 && gd > monthDays[gm]) {
    gd -= monthDays[gm];
    gm += 1;
  }
  return [gy, gm, gd];
}

export function isoToJalali(value: string) {
  const [gy, gm, gd] = value.split("-").map(Number);
  if (!gy || !gm || !gd) return "";
  const [jy, jm, jd] = gregorianToJalali(gy, gm, gd);
  return `${jy}/${String(jm).padStart(2, "0")}/${String(jd).padStart(2, "0")}`;
}

export function jalaliToIso(value: string) {
  const normalized = toEnglishDigits(value.trim()).replace(/[.-]/g, "/");
  const parts = normalized.split("/");
  if (parts.length !== 3 || parts.some((part) => !part.length || ![...part].every((ch) => ch >= "0" && ch <= "9"))) return null;
  const jy = Number(parts[0]), jm = Number(parts[1]), jd = Number(parts[2]);
  if (parts[0].length !== 4) return null;
  if (jm < 1 || jm > 12 || jd < 1 || jd > (jm <= 6 ? 31 : jm <= 11 ? 30 : 30)) return null;
  const [gy, gm, gd] = jalaliToGregorian(jy, jm, jd);
  const iso = `${gy}-${String(gm).padStart(2, "0")}-${String(gd).padStart(2, "0")}`;
  return isoToJalali(iso) === `${jy}/${String(jm).padStart(2, "0")}/${String(jd).padStart(2, "0")}` ? iso : null;
}

export function PersianDateInput({ label, value, onChange }: Props) {
  const [text, setText] = useState(isoToJalali(value));
  const [error, setError] = useState("");
  useEffect(() => setText(isoToJalali(value)), [value]);
  function commit() {
    const iso = jalaliToIso(text);
    if (!iso) {
      setError("تاریخ شمسی معتبر وارد کنید؛ قالب: ۱۴۰۵/۰۹/۱۳");
      return;
    }
    setError("");
    onChange(iso);
    setText(isoToJalali(iso));
  }
  return (
    <label className="persian-date-input">
      {label}
      <input dir="ltr" inputMode="numeric" value={text} placeholder="۱۴۰۵/۰۹/۱۳"
        onChange={(event) => setText(event.target.value)} onBlur={commit}
        onKeyDown={(event) => { if (event.key === "Enter") { event.preventDefault(); commit(); } }} />
      {error && <small className="field-error">{error}</small>}
    </label>
  );
}
