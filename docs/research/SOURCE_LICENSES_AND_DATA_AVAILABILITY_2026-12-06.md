# Source licensing and feed-composition data availability audit

**Audit date:** 2026-12-06  
**Project:** Adineh Poultry Feed Formulation

## NASEM 2026

The three NASEM 2026 source records in Supabase remain marked `unknown` for license status, and all associated source versions remain draft. The Table 20-2 source CSV in this repository is an ingredient list; it is not a full numerical nutrient-composition matrix. Numeric ingredient composition must not be inferred from ingredient names or from the book's list.

## NANP Feed Composition Database

Official terms page: https://animalnutrition.org/about-feed-comp-database/

The current NANP website states that its Feed Composition Database is available for non-commercial use; commercial use requires separate permission/licensing. The project has registered this source in Supabase:

- source_id: NANP_FEED_COMPOSITION_DATABASE
- source_document_id: 276f5300-1668-42e1-9c68-59af2988acc7
- license_status: non_commercial
- source versions created: none
- data values imported: none

Do not embed NANP values in a commercial release without explicit rights. This is a data-rights restriction, separate from ingredient-use policy semantics.

## Separate 2026 curated dataset candidate

A 2026 article describes a curated feed-ingredient composition and nutritional-values dataset for pigs and chickens (2010–2023), associated with dataset DOI https://doi.org/10.57760/sciencedb.46393 and article DOI https://doi.org/10.3724/dea-20260006. The article describes the data package as CC BY 4.0 and reports 65 ingredients, 110 studies, 12,999 composition records and 7,248 nutritional-value records across 690 samples.

This is a promising candidate, not an ingested source. The actual downloadable package, version, license file, file manifest and SHA-256 have not yet been obtained and independently inspected. Do not import its values or mark it approved until those checks are complete and poultry-specific records/methods are mapped.

## NLM catalog record

The older NLM dataset-catalog record describes a website pointer to NANP, rather than a local copy of the underlying live database. Its catalog metadata is not treated as a grant to reuse the current live database commercially.

## Current source registry state

- source_documents: 47
- non_commercial sources: 1 (NANP)
- source_versions: 52
- approved source_versions: 0

No scientific nutrient values were imported during this audit. All numeric ingredient data must remain source-attributed, unit/basis/method-specific, and draft until scientific and legal review is complete.
