from pathlib import Path
import csv, json, math
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]

def read(rel):
    p=ROOT/rel
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def validate():
    master=read("data/catalogs/ingredient_master.csv")
    variants=read("data/catalogs/ingredient_variants.csv")
    sources=read("data/catalogs/source_registry.csv")
    obs=read("data/iran_studies/nutrient_observations.csv")
    nutrient_definitions=read("data/catalogs/nutrient_definition.csv")
    nasem=read("data/catalogs/nasem2026_table20_2_ingredients.csv")
    qc=read("data/catalogs/quality_control_analytes.csv")
    bounds=read("data/templates/formulation_constraint_template.csv")
    formulas=read("data/iran_studies/study_diet_formulations.csv")
    nutrients=read("data/iran_studies/study_diet_nutrients.csv")
    validation_rows=read("data/iran_studies/study_diet_validation.csv")
    premix=read("data/iran_studies/study_premix_specs.csv")
    qc_evidence=read("data/iran_studies/qc_evidence.csv")
    samples=read("data/iran_studies/study_sample_registry.csv")
    issues=read("data/iran_studies/source_issues.csv")
    quarantine=read("data/iran_studies/study_energy_values_unresolved.csv")
    usage=read("data/iran_studies/ingredient_use_evidence.csv")

    iids=[r["ingredient_id"] for r in master]
    vids=[r["variant_id"] for r in variants]
    sids=[r["source_id"] for r in sources]
    assert len(master)==41, f"ingredient count {len(master)}"
    assert len(variants)==41, f"variant count {len(variants)}"
    assert len(sources)==35, f"source count {len(sources)}"
    assert len(obs)==445, f"observation count {len(obs)}"
    assert len(nasem)==94, f"NASEM Table20-2 count {len(nasem)}"
    assert len(qc)==55, f"QC analyte count {len(qc)}"
    assert len(formulas)==180, f"study diet formula count {len(formulas)}"
    assert len(nutrients)==240, f"study diet nutrient count {len(nutrients)}"
    assert len(premix)==19, f"premix count {len(premix)}"
    assert len(qc_evidence)==12, f"QC evidence count {len(qc_evidence)}"
    assert len(samples)==15, f"study sample registry count {len(samples)}"
    assert len(issues)==13, f"source issue count {len(issues)}"
    assert len(quarantine)==84, f"quarantine count {len(quarantine)}"
    assert len(iids)==len(set(iids)), "duplicate ingredient_id"
    assert len(vids)==len(set(vids)), "duplicate variant_id"
    assert len(sids)==len(set(sids)), "duplicate source_id"
    observation_ids=[r["observation_id"] for r in obs]
    assert len(observation_ids)==len(set(observation_ids)), "duplicate observation_id"
    definition_by_analyte={r["analyte"]:r for r in nutrient_definitions}
    assert len(definition_by_analyte)==len(nutrient_definitions), "duplicate analyte definition"
    semantic_keys=set()
    for r in obs:
        definition=definition_by_analyte.get(r["analyte"])
        assert definition is not None, f"undefined analyte {r['analyte']}"
        if definition["system_required"].lower()=="true":
            group=definition["analyte_group"]
            if group=="ENERGY":
                assert r["energy_system"], f"{r['observation_id']}: energy system missing"
                assert not r["digestibility_system"], f"{r['observation_id']}: unexpected digestibility system on energy analyte"
            elif group in {"AMINO_ACID","DIGESTIBILITY"}:
                assert r["digestibility_system"], f"{r['observation_id']}: digestibility system missing"
                assert not r["energy_system"], f"{r['observation_id']}: unexpected energy system on amino-acid/digestibility analyte"
            else:
                assert r["energy_system"] or r["digestibility_system"], f"{r['observation_id']}: required system missing"
        semantic_key=tuple(r[k] for k in (
            "source_id","ingredient_id","variant_id","analyte","value","unit","basis",
            "energy_system","digestibility_system","geography","sample_n","replicate_n",
            "sd","min","max","method","source_locator"
        ))
        assert semantic_key not in semantic_keys, f"duplicate semantic observation {r['observation_id']}"
        semantic_keys.add(semantic_key)
    adult_2015_bioassay = {
        "APPARENT_INTACT_COCKEREL": (
            "Adult intact Rhode Island Red cockerel",
            "Adult_intact_cockerel",
            "Adult intact cockerel excreta collection; 12-AA average",
        ),
        "TRUE_INTACT_COCKEREL": (
            "Adult intact Rhode Island Red cockerel",
            "Adult_intact_cockerel",
            "Adult intact cockerel excreta collection; 12-AA average",
        ),
        "APPARENT_CAECECTOMIZED_COCKEREL": (
            "Adult caecectomized Rhode Island Red cockerel",
            "Adult_caecectomized_cockerel",
            "Adult caecectomized cockerel excreta collection; 12-AA average",
        ),
        "TRUE_CAECECTOMIZED_COCKEREL": (
            "Adult caecectomized Rhode Island Red cockerel",
            "Adult_caecectomized_cockerel",
            "Adult caecectomized cockerel excreta collection; 12-AA average",
        ),
    }
    for r in obs:
        if r["source_id"] == "IRAN_OILSEED_BIOASSAY_2015" and r["source_locator"] == "Table 2 bioassay rows" and r["digestibility_system"] in adult_2015_bioassay:
            population, age_sex, method = adult_2015_bioassay[r["digestibility_system"]]
            assert r["sample_n"] == "16", f"{r['observation_id']}: adult cockerel sample_n"
            assert r["replicate_n"] == "4", f"{r['observation_id']}: adult cockerel replicate_n"
            assert r["population"] == population, f"{r['observation_id']}: adult cockerel population"
            assert r["age_sex"] == age_sex, f"{r['observation_id']}: adult cockerel age/sex"
            assert r["method"] == method, f"{r['observation_id']}: adult cockerel assay method"
    prior_files = (
        "evonik_2025_global_ingredient_priors.csv",
        "evonik_2025_poultry_digestibility_coefficients.csv",
        "evonik_2025_quality_indicators.csv",
        "feedipedia_global_priors.csv",
        "nasem_appendix_c3_energy_estimates.csv",
        "nasem_table3_1_digestibility_priors.csv",
        "nasem_table6_1_mineral_sources.csv",
    )
    for filename in prior_files:
        prior_rows=read(f"data/source_priors/{filename}")
        assert prior_rows, f"empty source prior file {filename}"
        assert "solver_eligible" in prior_rows[0], f"missing solver_eligible flag in {filename}"
        assert all(r["solver_eligible"].lower()=="false" for r in prior_rows), f"operational source prior in {filename}"
    assert all(r["solver_eligible"].lower()=="false" for r in sources)
    known_i=set(iids); known_v=set(vids); known_s=set(sids)

    for r in master:
        assert r["default_solver_eligible"].lower()=="false"
        assert not r["default_min_inclusion_pct"] and not r["default_max_inclusion_pct"]
    for r in variants:
        assert r["ingredient_id"] in known_i
        assert r["solver_eligible_default"].lower()=="false"
    for r in obs:
        assert r["source_id"] in known_s, r["source_id"]
        assert r["ingredient_id"] in known_i, r["ingredient_id"]
        assert r["variant_id"] in known_v, r["variant_id"]
        assert r["solver_eligible"].lower()=="false"
        assert math.isfinite(float(r["value"]))
        if r["min"] and r["max"]:
            assert float(r["min"]) <= float(r["max"])
    for r in formulas:
        assert r["source_id"] in known_s
        assert r["ingredient_id"] in known_i
        assert r["solver_eligible"].lower()=="false"
    for r in nutrients:
        assert r["source_id"] in known_s
        assert r["solver_eligible"].lower()=="false"
    for table in (premix,qc_evidence,samples,issues,validation_rows,usage):
        for r in table:
            assert r["source_id"] in known_s
    for r in usage:
        assert r["ingredient_id"] in known_i
    for r in quarantine:
        assert r["source_id"] in known_s and r["ingredient_id"] in known_i
        assert r["unit_status"].startswith("AMBIGUOUS")
        assert r["solver_eligible"].lower()=="false"
    assert all(not r["numeric_limit"] for r in qc), "unverified QC numeric limit found"
    assert all(not r["min_inclusion_pct"] and not r["max_inclusion_pct"] for r in bounds)

    totals=defaultdict(float)
    for r in formulas:
        totals[(r["phase"],r["diet_arm"])]+=float(r["inclusion_pct"])
    assert len(totals)==12, f"expected 12 diet arms, got {len(totals)}"
    assert all(abs(v-100)<=0.02 for v in totals.values()), dict(totals)
    assert all(r["status"]=="PASS_ROUNDING_TOLERANCE" for r in validation_rows)
    assert len(validation_rows)==12

    # Distinct study samples must not be pooled under one variant.
    for src,expected in [
        ("IRAN_OILSEED_ENERGY_2008",{"SBM_IRAN_2008","CM_IRAN_2008","SFM_IRAN_2008"}),
        ("IRAN_OILSEED_AA_2010",{"SBM_IRAN_2010","CM_IRAN_2010","SFM_IRAN_2010"})
    ]:
        found={r["variant_id"] for r in obs if r["source_id"]==src}
        assert found==expected, (src,found)
    assert all(r["source_id"]!="IRAN_OILSEED_BIOASSAY_2015" for r in obs if r["analyte"] in {"AME","AMEn","TME","TMEn"})
    return {
        "ingredient_count":len(master),"variant_count":len(variants),"source_count":len(sources),
        "iran_and_global_observations":len(obs),"nasem_table20_2_items":len(nasem),
        "qc_analytes":len(qc),"study_diet_formula_rows":len(formulas),
        "study_diet_nutrient_rows":len(nutrients),"study_diet_arms_checked":len(totals),
        "study_premix_components":len(premix),"qc_evidence_rows":len(qc_evidence),
        "study_sample_registry_rows":len(samples),"source_issues":len(issues),
        "quarantined_energy_rows":len(quarantine),
        "all_research_and_study_data_solver_ineligible":True,
        "all_12_study_diets_sum_to_100_percent":True,
        "inclusion_bounds_unset":True
    }

if __name__=="__main__":
    print(json.dumps(validate(),ensure_ascii=False,indent=2))
