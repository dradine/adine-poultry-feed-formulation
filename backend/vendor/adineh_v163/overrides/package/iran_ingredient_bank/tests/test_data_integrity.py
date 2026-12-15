from src.validate_bank import validate

def test_full_bank_integrity():
    r=validate()
    assert r["ingredient_count"]==41
    assert r["variant_count"]==41
    assert r["source_count"]==35
    assert r["iran_and_global_observations"]==445
    assert r["nasem_table20_2_items"]==94
    assert r["study_diet_arms_checked"]==12
    assert r["all_12_study_diets_sum_to_100_percent"] is True

def test_no_research_or_study_rows_are_solver_eligible():
    import csv
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    rels=[
        "data/iran_studies/nutrient_observations.csv",
        "data/iran_studies/study_diet_formulations.csv",
        "data/iran_studies/study_diet_nutrients.csv",
        "data/iran_studies/study_energy_values_unresolved.csv"
    ]
    for rel in rels:
        with (root/rel).open(encoding="utf-8-sig",newline="") as f:
            assert all(x["solver_eligible"].lower()=="false" for x in csv.DictReader(f))

def test_energy_2015_remains_quarantined():
    import csv
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    p=root/"data/iran_studies/study_energy_values_unresolved.csv"
    with p.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==84
    assert all(r["unit_status"].startswith("AMBIGUOUS") for r in rows)

def test_no_inclusion_limits_are_fabricated():
    import csv
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    p=root/"data/templates/formulation_constraint_template.csv"
    with p.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    assert rows
    assert all(not r["min_inclusion_pct"] and not r["max_inclusion_pct"] for r in rows)

def test_2008_and_2010_samples_have_separate_variants():
    import csv
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    p=root/"data/iran_studies/nutrient_observations.csv"
    with p.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    expected={
      "IRAN_OILSEED_ENERGY_2008":{"SBM_IRAN_2008","CM_IRAN_2008","SFM_IRAN_2008"},
      "IRAN_OILSEED_AA_2010":{"SBM_IRAN_2010","CM_IRAN_2010","SFM_IRAN_2010"}
    }
    for source,variants in expected.items():
        assert {r["variant_id"] for r in rows if r["source_id"]==source}==variants


def test_2015_adult_cockerel_bioassay_rows_preserve_intact_and_caecectomized_groups():
    import csv
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    p=root/"data/iran_studies/nutrient_observations.csv"
    with p.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    rows=[r for r in rows if r["source_id"]=="IRAN_OILSEED_BIOASSAY_2015" and r["source_locator"]=="Table 2 bioassay rows" and "COCKEREL" in r["digestibility_system"]]
    assert len(rows)==12
    assert all(r["sample_n"]=="16" and r["replicate_n"]=="4" for r in rows)
    intact=[r for r in rows if "INTACT_COCKEREL" in r["digestibility_system"]]
    caecectomized=[r for r in rows if "CAECECTOMIZED_COCKEREL" in r["digestibility_system"]]
    assert len(intact)==6 and len(caecectomized)==6
    assert all(r["age_sex"]=="Adult_intact_cockerel" for r in intact)
    assert all(r["age_sex"]=="Adult_caecectomized_cockerel" for r in caecectomized)


def test_all_global_and_nasem_source_priors_are_machine_marked_non_operational():
    import csv
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    names=(
        "evonik_2025_global_ingredient_priors.csv",
        "evonik_2025_poultry_digestibility_coefficients.csv",
        "evonik_2025_quality_indicators.csv",
        "feedipedia_global_priors.csv",
        "nasem_appendix_c3_energy_estimates.csv",
        "nasem_table3_1_digestibility_priors.csv",
        "nasem_table6_1_mineral_sources.csv",
    )
    for name in names:
        with (root/"data/source_priors"/name).open(encoding="utf-8-sig",newline="") as stream:
            rows=list(csv.DictReader(stream))
        assert rows, name
        assert "solver_eligible" in rows[0], name
        assert all(row["solver_eligible"].lower()=="false" for row in rows), name
