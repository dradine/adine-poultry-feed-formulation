import { describe, expect, it } from "vitest";
import { groupExistingRationItems } from "./rationIngredientGroups";

describe("existing ration ingredient accordion groups", () => {
  it("collects maize, soy, grains, byproducts and oils under main ingredients", () => {
    const rows = [
      { name: "ذرت", category: "grains" },
      { name: "کنجاله سویا", category: "protein_meals" },
      { name: "سبوس", category: "byproducts" },
      { name: "روغن", category: "oils" },
    ];
    const grouped = groupExistingRationItems(rows, (row) => row.category);
    expect(grouped).toHaveLength(1);
    expect(grouped[0][0]).toBe("مواد اصلی (ذرت، سویا و سایر اقلام پایه)");
    expect(grouped[0][1].map((row) => row.name)).toEqual(["ذرت", "کنجاله سویا", "سبوس", "روغن"]);
  });

  it("separates supplements and additives and keeps an explicit fallback group", () => {
    const rows = [
      { name: "آنزیم", category: "enzymes" },
      { name: "نمک", category: "minerals" },
      { name: "پرمیکس", category: "premixes" },
      { name: "متیونین", category: "amino_acids" },
      { name: "ماده ناشناخته", category: undefined },
    ];
    const grouped = groupExistingRationItems(rows, (row) => row.category);
    expect(grouped.map(([label]) => label)).toEqual(["مکمل‌ها", "افزودنی‌ها", "سایر مواد اولیه"]);
    expect(grouped[0][1].map((row) => row.name)).toEqual(["نمک", "پرمیکس", "متیونین"]);
    expect(grouped[1][1][0].name).toBe("آنزیم");
    expect(grouped[2][1][0].name).toBe("ماده ناشناخته");
  });
});
