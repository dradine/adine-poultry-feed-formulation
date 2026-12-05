import { describe, expect, it } from "vitest";
import { isoToJalali, jalaliToIso } from "./PersianDateInput";

describe("Persian Jalali date conversion", () => {
  it.each([
    ["2024-03-20", "1403/01/01"],
    ["2025-03-21", "1404/01/01"],
    ["2026-12-04", "1405/09/13"],
  ])("converts %s to %s and back", (iso, jalali) => {
    expect(isoToJalali(iso)).toBe(jalali);
    expect(jalaliToIso(jalali)).toBe(iso);
  });

  it("rejects invalid Esfand 30 in a non-leap year", () => {
    expect(jalaliToIso("1404/12/30")).toBeNull();
  });
});
