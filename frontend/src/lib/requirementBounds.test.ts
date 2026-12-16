import { describe, expect, it } from "vitest";
import { resolvedHardBounds } from "./requirementBounds";

describe("resolvedHardBounds", () => {
  it("does not promote an advisory target into an LP bound", () => {
    expect(resolvedHardBounds({ target_value: 12.5 })).toEqual({
      lower: undefined,
      upper: undefined
    });
  });

  it("preserves explicit lower-only and upper-only bounds", () => {
    expect(resolvedHardBounds({ lower_value: 8 })).toEqual({
      lower: 8,
      upper: undefined
    });
    expect(resolvedHardBounds({ upper_value: 15 })).toEqual({
      lower: undefined,
      upper: 15
    });
  });

  it("preserves zero as an explicit numeric bound", () => {
    expect(resolvedHardBounds({ lower_value: 0, upper_value: 20 })).toEqual({
      lower: 0,
      upper: 20
    });
  });

  it("rejects malformed, non-finite, negative and inverted bounds", () => {
    expect(() => resolvedHardBounds({ lower_value: "8" })).toThrow();
    expect(() => resolvedHardBounds({ upper_value: Number.POSITIVE_INFINITY })).toThrow();
    expect(() => resolvedHardBounds({ lower_value: -1 })).toThrow();
    expect(() => resolvedHardBounds({ lower_value: 9, upper_value: 8 })).toThrow();
  });
});
