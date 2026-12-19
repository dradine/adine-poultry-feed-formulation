import { describe, expect, it } from "vitest";
import { isPositiveInclusion, percentToWeight, weightToPercent } from "./rationInput";

describe("existing ration kg-percent conversion", () => {
  it("converts kilograms to percent for a 1000 kg batch", () => {
    expect(weightToPercent(600, 1000)).toBe(60);
    expect(weightToPercent(588, 1000)).toBeCloseTo(58.8, 12);
  });

  it("converts percent to kilograms for a 1000 kg batch", () => {
    expect(percentToWeight(60, 1000)).toBe(600);
    expect(percentToWeight(58.8, 1000)).toBeCloseTo(588, 12);
  });

  it("uses the actual batch size rather than assuming one tonne", () => {
    expect(weightToPercent(588, 5000)).toBeCloseTo(11.76, 12);
    expect(percentToWeight(11.76, 5000)).toBeCloseTo(588, 12);
  });

  it("rejects invalid weights, percentages, and batch sizes", () => {
    expect(() => weightToPercent(-1, 1000)).toThrow(RangeError);
    expect(() => weightToPercent(1, 0)).toThrow(RangeError);
    expect(() => weightToPercent(1001, 1000)).toThrow(RangeError);
    expect(() => percentToWeight(101, 1000)).toThrow(RangeError);
    expect(() => percentToWeight(1, Number.NaN)).toThrow(RangeError);
  });
});

describe("analysis inclusion filtering", () => {
  it("only sends finite positive inclusion values to the analysis engine", () => {
    expect(isPositiveInclusion(58.8)).toBe(true);
    expect(isPositiveInclusion(0.001)).toBe(true);
    expect(isPositiveInclusion(0)).toBe(false);
    expect(isPositiveInclusion(-0.1)).toBe(false);
    expect(isPositiveInclusion(Number.NaN)).toBe(false);
    expect(isPositiveInclusion(Number.POSITIVE_INFINITY)).toBe(false);
  });
});
