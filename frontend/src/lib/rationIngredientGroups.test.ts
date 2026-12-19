import { describe, expect, it } from "vitest";
import { EXISTING_RATION_GROUP_ORDER, existingRationGroupLabel, groupExistingRationItems } from "./rationIngredientGroups";

describe("existing ration ingredient accordion groups", () => {
  it("always returns all seven groups in a stable order, including empty groups", () => {
    const grouped = groupExistingRationItems([], () => undefined);
    expect(grouped.map(([label, rows]) => [label, rows.length])).toEqual(
      EXISTING_RATION_GROUP_ORDER.map((label) => [label, 0])
    );
    expect(grouped).toHaveLength(7);
  });

  it("classifies basal ingredients, minerals and amino acids separately", () => {
    const rows = [
      { name: "ذرت", category: "grains" },
      { name: "کنجاله سویا", category: "protein_meals" },
      { name: "سبوس", category: "byproducts" },
      { name: "روغن", category: "oils" },
      { name: "نمک", category: "minerals" },
      { name: "متیونین", category: "amino_acids" },
    ];
    const grouped = groupExistingRationItems(rows, (row) => row.category);
    expect(grouped[0][1].map((row) => row.name)).toEqual(["ذرت", "کنجاله سویا", "سبوس", "روغن"]);
    expect(grouped[1][1].map((row) => row.name)).toEqual(["نمک"]);
    expect(grouped[2][1].map((row) => row.name)).toEqual(["متیونین"]);
  });

  it("keeps concentrates distinct from premixes, additives and enzymes", () => {
    const rows = [
      { name: "کنسانتره گوشتی", category: "concentrates" },
      { name: "پرمیکس", category: "premixes" },
      { name: "آنزیم", category: "enzymes" },
      { name: "ماده ناشناخته", category: undefined },
    ];
    const grouped = groupExistingRationItems(rows, (row) => row.category);
    expect(grouped[3][1].map((row) => row.name)).toEqual(["کنسانتره گوشتی"]);
    expect(grouped[4][1].map((row) => row.name)).toEqual(["پرمیکس"]);
    expect(grouped[5][1].map((row) => row.name)).toEqual(["آنزیم"]);
    expect(grouped[6][1].map((row) => row.name)).toEqual(["ماده ناشناخته"]);
  });

  it("recognizes supported concentrate category aliases without relying on names", () => {
    for (const category of ["concentrates", "concentrate", "feed_concentrates", "concentrate_products"]) {
      expect(existingRationGroupLabel(category)).toBe("کنسانتره‌ها");
    }
  });
});
