export type ManualInclusionRow = {
  ingredientId: string;
  lotId: string;
  percent: number;
};

export type ManualInclusionValidation = {
  valid: boolean;
  totalPercent: number;
  fractions: Record<string, number>;
  errors: string[];
};

/**
 * Validate an exact hand-entered formula. Never normalizes or repairs the
 * user's values; a mass-balance deviation remains an error.
 */
export function validateManualInclusions(
  rows: ManualInclusionRow[],
  tolerancePercent = 1e-6
): ManualInclusionValidation {
  const errors: string[] = [];
  if (!Array.isArray(rows) || rows.length < 1) {
    return { valid: false, totalPercent: 0, fractions: {}, errors: ["حداقل یک ردیف ماده اولیه لازم است."] };
  }
  const ids = rows.map((row) => row.ingredientId);
  if (ids.some((id) => typeof id !== "string" || !id.trim())) errors.push("شناسه ماده اولیه نامعتبر است.");
  if (new Set(ids).size !== ids.length) errors.push("هر ماده اولیه فقط یک‌بار می‌تواند در فرمول باشد.");
  let totalPercent = 0;
  const fractions: Record<string, number> = {};
  for (const row of rows) {
    if (!row.lotId?.trim()) errors.push(`محموله برای ${row.ingredientId || "ماده نامشخص"} انتخاب نشده است.`);
    if (typeof row.percent !== "number" || !Number.isFinite(row.percent) || row.percent < 0 || row.percent > 100) {
      errors.push(`درصد ورود ${row.ingredientId || "ماده نامشخص"} باید عددی متناهی بین صفر تا ۱۰۰ باشد.`);
      continue;
    }
    totalPercent += row.percent;
    fractions[row.ingredientId] = row.percent / 100;
  }
  if (Math.abs(totalPercent - 100) > tolerancePercent) {
    errors.push(`جمع درصدهای فرمول باید دقیقاً ۱۰۰٪ باشد؛ مقدار فعلی ${totalPercent.toFixed(6)}٪ است. مقادیر به‌صورت خودکار اصلاح نمی‌شوند.`);
  }
  return { valid: errors.length === 0, totalPercent, fractions, errors };
}
