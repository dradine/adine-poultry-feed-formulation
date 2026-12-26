import type { LocalFormulaDraft } from "./db";

export type FormulaDraftMode = "build" | "analyze";

/**
 * Older drafts predate the mode field and were created by the exact-ration
 * analysis workflow. Keep that legacy interpretation explicit and isolated.
 */
export function getFormulaDraftMode(draft: Pick<LocalFormulaDraft, "mode">): FormulaDraftMode {
  return draft.mode === "build" ? "build" : "analyze";
}

export function filterFormulaDraftsByMode<T extends Pick<LocalFormulaDraft, "mode">>(
  drafts: T[],
  mode: FormulaDraftMode
): T[] {
  return drafts.filter((draft) => getFormulaDraftMode(draft) === mode);
}
