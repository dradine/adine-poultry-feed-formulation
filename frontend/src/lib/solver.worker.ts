import loadHighs from "highs";
import { buildLpText, extractHighsInclusions, roundInclusionsForRequest, validateOfflineResult, type OfflineLpRequest, type OfflineLpResult } from "./solver";

let highsPromise: ReturnType<typeof loadHighs> | null = null;

self.onmessage = async (event: MessageEvent<OfflineLpRequest>) => {
  try {
    highsPromise ??= loadHighs({
      locateFile: (file: string) => new URL(`/solver-assets/${file}`, self.location.origin).href
    });
    const highs = await highsPromise;
    const raw = highs.solve(buildLpText(event.data)) as Record<string, unknown>;
    const solverStatus = String(raw.Status ?? raw.status ?? "");
    if (!/optimal/i.test(solverStatus)) {
      throw new Error(`حل‌گر جواب بهینه قابل قبول برنگرداند: ${solverStatus || "وضعیت نامشخص"}`);
    }
    const inclusions = extractHighsInclusions(raw, event.data.ingredients);
    const validation = validateOfflineResult(event.data, inclusions);
    if (!validation.valid) throw new Error(`اعتبارسنجی مستقل خروجی ناموفق بود: ${validation.violations.join(", ")}`);
    const roundedInclusions = roundInclusionsForRequest(event.data, inclusions, event.data.decimals ?? 5);
    const roundedValidation = validateOfflineResult(event.data, roundedInclusions);
    const objective = event.data.ingredients.reduce((sum, item) => sum + inclusions[item.id] * item.costPerKg, 0);
    const roundedObjective = event.data.ingredients.reduce((sum, item) => sum + roundedInclusions[item.id] * item.costPerKg, 0);
    const result: OfflineLpResult = {
      status: roundedValidation.valid ? "CANDIDATE_NOT_APPROVED" : "CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION",
      objective, inclusions, roundedInclusions, roundedObjective,
      massBalance: validation.massBalance,
      validation: { valid: validation.valid, violations: validation.violations },
      roundedValidation: { valid: roundedValidation.valid, violations: roundedValidation.violations, massBalance: roundedValidation.massBalance }
    };
    self.postMessage({ ok: true, result });
  } catch (error) {
    self.postMessage({ ok: false, error: error instanceof Error ? error.message : "خطای نامشخص حل‌گر" });
  }
};