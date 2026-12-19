export const EXISTING_RATION_GROUP_ORDER = [
  "مواد اصلی (ذرت، سویا و سایر اقلام پایه)",
  "مکمل‌ها",
  "افزودنی‌ها",
  "سایر مواد اولیه",
] as const;

export type ExistingRationGroup = typeof EXISTING_RATION_GROUP_ORDER[number];

export function existingRationGroupLabel(category: string | undefined): ExistingRationGroup {
  if (["grains", "byproducts", "protein_meals", "oils"].includes(category ?? "")) {
    return "مواد اصلی (ذرت، سویا و سایر اقلام پایه)";
  }
  if (["minerals", "amino_acids", "premixes"].includes(category ?? "")) return "مکمل‌ها";
  if (["additives", "enzymes"].includes(category ?? "")) return "افزودنی‌ها";
  return "سایر مواد اولیه";
}

export function groupExistingRationItems<T>(
  items: T[],
  getCategory: (item: T) => string | undefined,
): Array<[ExistingRationGroup, T[]]> {
  const groups = new Map<ExistingRationGroup, T[]>();
  for (const item of items) {
    const group = existingRationGroupLabel(getCategory(item));
    groups.set(group, [...(groups.get(group) ?? []), item]);
  }
  return EXISTING_RATION_GROUP_ORDER
    .filter((group) => groups.has(group))
    .map((group): [ExistingRationGroup, T[]] => [group, groups.get(group)!]);
}
