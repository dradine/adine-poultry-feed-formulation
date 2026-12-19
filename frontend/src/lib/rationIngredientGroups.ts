export const EXISTING_RATION_GROUP_ORDER = [
  "مواد پایه و انرژی‌زا",
  "مواد معدنی",
  "اسیدهای آمینه",
  "کنسانتره‌ها",
  "مکمل‌ها و پرمیکس‌ها",
  "افزودنی‌ها و آنزیم‌ها",
  "سایر مواد اولیه",
] as const;

export type ExistingRationGroup = typeof EXISTING_RATION_GROUP_ORDER[number];

export function existingRationGroupLabel(category: string | undefined): ExistingRationGroup {
  const normalized = (category ?? "").trim().toLowerCase();
  if (["grains", "byproducts", "protein_meals", "oils", "energy_sources", "base_ingredients"].includes(normalized)) {
    return "مواد پایه و انرژی‌زا";
  }
  if (["minerals", "mineral_sources"].includes(normalized)) return "مواد معدنی";
  if (["amino_acids", "amino_acid"].includes(normalized)) return "اسیدهای آمینه";
  if (["concentrates", "concentrate", "feed_concentrates", "concentrate_products"].includes(normalized)) return "کنسانتره‌ها";
  if (["premixes", "premix", "supplements", "vitamin_mineral_supplements"].includes(normalized)) return "مکمل‌ها و پرمیکس‌ها";
  if (["additives", "enzymes", "feed_additives"].includes(normalized)) return "افزودنی‌ها و آنزیم‌ها";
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
    .map((group): [ExistingRationGroup, T[]] => [group, groups.get(group) ?? []]);
}
