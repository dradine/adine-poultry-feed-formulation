import { describe, expect, it } from "vitest";
import { DEFAULT_INGREDIENTS } from "./ingredientCatalog";

describe("offline ingredient catalog", () => {
  it("contains unique canonical IDs aligned with the v1.6.3 bank plus three retained DB-only materials", () => {
    const ids = DEFAULT_INGREDIENTS.map((item) => item.ingredient_id);
    expect(DEFAULT_INGREDIENTS).toHaveLength(44);
    expect(new Set(ids).size).toBe(44);
    expect(ids).toContain("SOYBEAN_MEAL_44");
    expect(ids).toContain("SOYBEAN_MEAL_46");
    expect(ids).toContain("SOYBEAN_MEAL_48");
    expect(ids).toContain("SOYBEAN_OIL");
    expect(ids).toContain("RICE_BRAN_LOW_OIL");
    expect(ids).toContain("RICE_BRAN_FULLFAT");
    expect(ids).toContain("VITAMIN_PREMIX");
    expect(ids).toContain("MINERAL_PREMIX");
  });

  it("does not expose ambiguous legacy aliases in offline selection", () => {
    const ids = new Set(DEFAULT_INGREDIENTS.map((item) => item.ingredient_id));
    for (const deprecated of ["RICE_BRAN", "SALT", "L_THR", "L_TRP", "L_VAL", "BROILER_VIT_MIN_PREMIX"]) {
      expect(ids.has(deprecated)).toBe(false);
    }
  });

  it("keeps enzymes and additives in distinct catalog groups", () => {
    const byId = Object.fromEntries(DEFAULT_INGREDIENTS.map((item) => [item.ingredient_id, item]));
    expect(byId.PHYTASE.ingredient_group).toBe("enzymes");
    expect(byId.XYLANASE.ingredient_group).toBe("enzymes");
    expect(byId.TOXIN_BINDER.ingredient_group).toBe("additives");
    expect(byId.BETAINE.ingredient_group).toBe("additives");
  });
});
