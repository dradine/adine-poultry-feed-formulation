# Catalog-Based Ration Composition — Acceptance Contract

Status: implementation contract; not a claim that the UI or analysis API is already complete.
Target branch: `integration/v1.6.3-engine`
Date: 2026-12-19

## Product decision

The formulation workspace must build a ration from the ingredient catalog, not from inventory lots. An ingredient is a catalog identity (for example maize grain or soybean meal 46% CP); a lot is a physical purchased batch with supplier, COA, laboratory results, and traceability. A ration must be enterable and inspectable before any physical lot exists.

The existing inventory workflow remains available for purchasing, lot registration, COA review, lab analyses, and verified lot prices. It must not be a prerequisite for adding an ingredient row to a ration.

## Required seven groups and catalog coverage

Keep these groups visible even when empty. Group membership is driven by `ingredient_group`, not by the presence of inventory lots.

1. Materials / cereals / energy: maize grain and processed maize products; wheat; barley; sorghum; triticale; oats; rye; rice and broken rice; cassava/tapioca; potato products; bakery/by-product energy ingredients; wheat bran, middlings, pollard and other cereal by-products; vegetable oils and fats; animal fats only where legally and scientifically appropriate.
2. Protein ingredients: soybean meal variants (including 44%, 46%, 48% CP as distinct variants when supported by catalog evidence); full-fat soy; heat-treated soy products; sunflower, canola/rapeseed, cottonseed, peanut/groundnut, sesame, palm-kernel and other documented oilseed meals; fish meal, poultry by-product meal and other animal proteins only where permitted and supported; legumes and specialty protein sources.
3. Minerals: limestone/calcium carbonate grades; mono-/di-/tricalcium phosphate; defluorinated phosphate; salt; sodium bicarbonate; magnesium and trace-mineral carriers/sources (only as distinct catalog products with known composition).
4. Amino acids: DL-methionine, L-methionine, MHA products, L-lysine HCl/sulfate, L-threonine, L-tryptophan, L-valine, L-isoleucine, L-arginine, glycine and other catalogued amino acids. Commercial product forms and active potency must be separate variants.
5. Concentrates: named commercial products only, each with manufacturer, SKU, guaranteed analysis/COA and inclusion instructions. Never create a generic assumed concentrate with fabricated nutrient values.
6. Premixes and supplements: named vitamin, mineral, vitamin-mineral and specialty premixes; product potency and recommended inclusion basis must be explicit. A premix's nutrient potency is not the same as the final feed's nutrient requirement.
7. Additives, enzymes and other: phytase, xylanase, beta-glucanase, protease, amylase, NSP enzymes, probiotics, prebiotics, organic acids, emulsifiers, antioxidants, mold inhibitors, mycotoxin binders, coccidiostats and other legally permitted products; separate the remaining documented ingredients into other materials.

This is an extensible taxonomy, not permission to insert every theoretical ingredient as an active product. Only supported products/variants should be selectable. Unknown or unsupported materials may be proposed for catalog review, not silently assigned guessed nutrient values.

## Table behavior

Each accordion renders a searchable/selectable catalog table with at least:
- ingredient / product variant name and form;
- inclusion percentage (%);
- batch weight (kg);
- price per kg (Toman);
- row cost (Toman);
- data/provenance status (reference data, approved lot analysis, missing data, or restricted/research-only).

Both percentage and weight are editable. Editing either immediately recalculates the other from the current batch size. Editing batch size recalculates the counterpart while preserving the entered source field. Clearing one input clears its paired value. Do not silently normalize, round away, or mutate the user's formula. Keep full precision internally and round only for display.

Rows with zero/blank inclusion are not submitted. Users can add multiple distinct variants in a group and remove rows. Search and add must work without any lot existing.

## Pricing and currency

The user-facing price is entered and displayed in Toman (تومان) per kg. Row cost = entered kg × Toman/kg. Show total batch cost and weighted cost per kg when every included row has a valid price; otherwise explicitly show incomplete cost and identify missing prices.

The current data layer uses IRR for some lot prices. Conversion must be explicit and centralized: 1 Toman = 10 Rial. Never label IRR values as Toman, never convert silently twice, and preserve the original entered unit/value and source. No sample/default market prices may be invented.

## Analysis contract

The fixed-formula analysis route must accept catalog ingredient IDs and exact entered inclusion fractions without requiring `lot_id`. If an approved physical lot is attached, use its approved same-lot COA/analysis and current valid price according to the existing precedence rules. If no lot is attached, use only a permitted, versioned reference composition profile for that exact catalog variant and expose its source, basis, energy system, digestibility system, and limitations.

A catalog item with no eligible nutrient composition remains enterable and priceable but must be flagged as scientifically incomplete and must not be represented as fully analyzed. Research-only records (`solver_eligible=false`, `production_eligible=false`) must never be promoted into operational analysis. No nutrient profile, inclusion limit, product potency, or price may be fabricated.

The endpoint must continue to return `ANALYSIS_ONLY_NO_FORMULA_CHANGE` and `result_class=analysis`; it must not invoke LP optimization, normalize inclusions, or modify the submitted formula. Persist exact input snapshot and provenance.

## Validation

- Batch size must be finite and > 0.
- Percentage must be finite and within 0..100; weight finite and >= 0.
- Sum must equal 100% within the engine's declared tolerance for analysis; display the exact difference. Do not auto-correct.
- Weight total must agree with batch size within declared numeric tolerance.
- Price may be blank; if present it must be finite and >= 0. Zero price should be visibly marked as user-entered zero, not treated as missing.
- Duplicate catalog variant IDs are rejected or merged only by an explicit user action; do not merge different variants (e.g. soybean meal 44/46/48).
- No lot is required to add or edit a catalog ingredient row.
- Missing source/analysis/price are separate statuses and separate validation messages.

## Required tests before merge

1. Seven accordions appear with zero inventory lots and still show selectable catalog options.
2. Catalog variants are listed independently (soybean meal 44%, 46%, 48% only when present in the approved catalog).
3. Percent-to-weight and weight-to-percent work both ways; changing batch size keeps the user's last-edited field authoritative.
4. Row and total costs calculate in Toman; Rial conversion has one tested conversion boundary.
5. Missing prices do not erase composition; missing nutrient data blocks a claim of complete scientific analysis but does not hide the ingredient.
6. Analysis payload contains catalog IDs and exact inclusion values; `lot_id` is optional and only attached when an actual selected lot exists.
7. Fixed-formula endpoint does not normalize or invoke optimizer; regression test compares submitted inclusions byte-for-byte/numerically at declared precision.
8. Mobile and desktop table layouts remain usable and accessible; no overflow obscures the editable fields.
9. Existing inventory/COA/analysis workflows remain unchanged and continue to pass.
10. CI, live browser verification, deployment and public URL verification pass before reporting completion.

## Current known gap

The current UI derives `analysisIngredientGroups` from `selectedCandidateLots` and displays an empty-state message when no lots are selected. Its analysis payload includes `lot_id` for each ingredient. Therefore, merely changing the empty-state copy or showing the seven group headings does not satisfy this contract. The frontend data model and backend analysis resolver must be updated together.
