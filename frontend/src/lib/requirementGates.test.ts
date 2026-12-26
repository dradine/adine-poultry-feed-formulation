import { describe, expect, it } from "vitest";
import { analysisSourceGatePassed, candidateSourceGatePassed } from "./requirementGates";

describe("separate analysis and production source gates", () => {
  it("allows exact analysis on an explicitly approved partial source", () => {
    const preview = { analysis_source_gates_passed: true, source_gates_passed: false };
    expect(analysisSourceGatePassed(preview)).toBe(true);
    expect(candidateSourceGatePassed(preview)).toBe(false);
  });

  it("keeps complete approved sources eligible for both gates", () => {
    const preview = { analysis_source_gates_passed: true, source_gates_passed: true };
    expect(analysisSourceGatePassed(preview)).toBe(true);
    expect(candidateSourceGatePassed(preview)).toBe(true);
  });

  it("does not override an explicit failed analysis gate with the production gate", () => {
    const preview = { analysis_source_gates_passed: false, source_gates_passed: true };
    expect(analysisSourceGatePassed(preview)).toBe(false);
    expect(candidateSourceGatePassed(preview)).toBe(true);
  });

  it("supports older snapshots that only contain the production gate", () => {
    expect(analysisSourceGatePassed({ source_gates_passed: true })).toBe(true);
    expect(analysisSourceGatePassed({ source_gates_passed: false })).toBe(false);
  });

  it("fails closed when no source gate is present", () => {
    expect(analysisSourceGatePassed({})).toBe(false);
    expect(candidateSourceGatePassed({ analysis_source_gates_passed: true })).toBe(false);
  });
});
