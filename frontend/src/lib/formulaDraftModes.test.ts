import { describe, expect, it } from "vitest";
import { filterFormulaDraftsByMode, getFormulaDraftMode } from "./formulaDraftModes";

const draft = (id: string, mode?: "build" | "analyze") => ({ id, mode });

describe("ration draft mode isolation", () => {
  it("keeps build and analysis drafts in separate lists", () => {
    const drafts = [draft("build-1", "build"), draft("analysis-1", "analyze"), draft("build-2", "build")];
    expect(filterFormulaDraftsByMode(drafts, "build").map((item) => item.id)).toEqual(["build-1", "build-2"]);
    expect(filterFormulaDraftsByMode(drafts, "analyze").map((item) => item.id)).toEqual(["analysis-1"]);
  });

  it("treats legacy drafts without a mode as analysis drafts, never as build drafts", () => {
    const legacy = draft("legacy");
    expect(getFormulaDraftMode(legacy)).toBe("analyze");
    expect(filterFormulaDraftsByMode([legacy], "build")).toEqual([]);
    expect(filterFormulaDraftsByMode([legacy], "analyze")).toEqual([legacy]);
  });

  it("does not mutate the source draft collection", () => {
    const drafts = [draft("build-1", "build"), draft("analysis-1", "analyze")];
    const before = [...drafts];
    filterFormulaDraftsByMode(drafts, "build");
    expect(drafts).toEqual(before);
  });
});
