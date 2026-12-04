import unittest
from ration_kernels_v0_7 import *

ING=[
 {"ingredient_id":"corn","cost_per_kg":0.30,"cost_currency":"USD","cost_basis":"per_kg_as_fed","min_inclusion":0.50,"max_inclusion":0.85,"nutrients":{"CP":{"value":80,"unit":"g/kg","basis":"as_fed"},"ME":{"value":13.0,"unit":"MJ/kg","basis":"as_fed","energy_system":"ME"},"SID_Lys":{"value":2.5,"unit":"g/kg","basis":"as_fed"}}},
 {"ingredient_id":"soy","cost_per_kg":0.50,"cost_currency":"USD","cost_basis":"per_kg_as_fed","min_inclusion":0.15,"max_inclusion":0.40,"nutrients":{"CP":{"value":460,"unit":"g/kg","basis":"as_fed"},"ME":{"value":10.5,"unit":"MJ/kg","basis":"as_fed","energy_system":"ME"},"SID_Lys":{"value":28,"unit":"g/kg","basis":"as_fed"}}},
 {"ingredient_id":"oil","cost_per_kg":0.80,"cost_currency":"USD","cost_basis":"per_kg_as_fed","min_inclusion":0.0,"max_inclusion":0.08,"nutrients":{"CP":{"value":0,"unit":"g/kg","basis":"as_fed"},"ME":{"value":35,"unit":"MJ/kg","basis":"as_fed","energy_system":"ME"},"SID_Lys":{"value":0,"unit":"g/kg","basis":"as_fed"}}},
]
REQ=[
 {"nutrient_id":"CP","lower":180,"upper":230,"unit":"g/kg","basis":"as_fed"},
 {"nutrient_id":"ME","lower":12.5,"upper":None,"unit":"MJ/kg","basis":"as_fed","energy_system":"ME"},
 {"nutrient_id":"SID_Lys","lower":9.0,"upper":None,"unit":"g/kg","basis":"as_fed"},
]

class TestAnalysis(unittest.TestCase):
 def test_analysis_supply(self):
  r=analyze_ration({"corn":.57,"soy":.35,"oil":.08},ING,REQ)
  self.assertEqual(r["status"],"ANALYSIS_ONLY_NO_FORMULA_CHANGE")
  self.assertAlmostEqual(r["nutrients"][0]["supply"],206.6)
 def test_analysis_does_not_change_formula(self):
  inc={"corn":.57,"soy":.35,"oil":.08}
  analyze_ration(inc,ING,REQ)
  self.assertAlmostEqual(sum(inc.values()),1.0,places=12)
 def test_mass_balance_rejected(self):
  with self.assertRaises(RationDataError): analyze_ration({"corn":.5,"soy":.3,"oil":.1},ING,REQ)
 def test_missing_nutrient_not_zero(self):
  broken=[dict(x) for x in ING]
  broken[0]={**ING[0],"nutrients":dict(ING[0]["nutrients"])}
  broken[0]["nutrients"]["SID_Lys"]=None
  with self.assertRaises(RationDataError): analyze_ration({"corn":.57,"soy":.35,"oil":.08},broken,REQ)
 def test_unit_mismatch_rejected(self):
  broken=[{**x,"nutrients":dict(x["nutrients"])} for x in ING]
  broken[1]["nutrients"]["CP"]={"value":460,"unit":"%","basis":"as_fed"}
  with self.assertRaises(RationDataError): analyze_ration({"corn":.57,"soy":.35,"oil":.08},broken,REQ)
 def test_basis_mismatch_rejected(self):
  broken=[{**x,"nutrients":dict(x["nutrients"])} for x in ING]
  broken[1]["nutrients"]["CP"]={"value":460,"unit":"g/kg","basis":"dry_matter"}
  with self.assertRaises(RationDataError): analyze_ration({"corn":.57,"soy":.35,"oil":.08},broken,REQ)
 def test_energy_system_mismatch_rejected(self):
  broken=[{**x,"nutrients":dict(x["nutrients"])} for x in ING]
  broken[1]["nutrients"]["ME"]={"value":10.5,"unit":"MJ/kg","basis":"as_fed","energy_system":"AMEn"}
  with self.assertRaises(RationDataError): analyze_ration({"corn":.57,"soy":.35,"oil":.08},broken,REQ)

 def test_empty_requirements_rejected(self):
  with self.assertRaises(RationDataError): analyze_ration({"corn":.57,"soy":.35,"oil":.08},ING,[])
 def test_duplicate_requirements_rejected(self):
  with self.assertRaises(RationDataError): analyze_ration({"corn":.57,"soy":.35,"oil":.08},ING,REQ+[REQ[0]])
 def test_negative_requirement_rejected(self):
  bad=[dict(x) for x in REQ]; bad[0]={**REQ[0],"lower":-1}
  with self.assertRaises(RationDataError): analyze_ration({"corn":.57,"soy":.35,"oil":.08},ING,bad)

 def test_duplicate_ingredient_ids_rejected(self):
  broken=ING+[dict(ING[0])]
  with self.assertRaises(RationDataError): analyze_ration({"corn":.57,"soy":.35,"oil":.08},broken,REQ)
 def test_invalid_requirement_range_rejected(self):
  broken=[dict(x) for x in REQ]
  broken[0]={**REQ[0],"lower":250,"upper":200}
  with self.assertRaises(RationDataError): analyze_ration({"corn":.57,"soy":.35,"oil":.08},ING,broken)

class TestLP(unittest.TestCase):
 def test_synthetic_lp_candidate(self):
  r=formulate_least_cost_lp(ING,REQ,currency="USD")
  self.assertEqual(r["status"],"CANDIDATE_NOT_APPROVED")
  self.assertAlmostEqual(sum(r["inclusions"].values()),1.0,places=8)
 def test_independent_validation(self):
  r=formulate_least_cost_lp(ING,REQ,currency="USD")
  v=independently_validate_candidate(r,ING,REQ,currency="USD")
  self.assertEqual(v["status"],"VALIDATED_CANDIDATE_NOT_APPROVED")
  self.assertAlmostEqual(v["recomputed_cost"],r["cost_per_kg_as_fed"],places=8)
 def test_wrong_currency_rejected(self):
  with self.assertRaises(RationDataError): formulate_least_cost_lp(ING,REQ,currency="EUR")
 def test_missing_nutrient_blocks_lp(self):
  broken=[{**x,"nutrients":dict(x["nutrients"])} for x in ING]
  broken[0]["nutrients"]["CP"]=None
  with self.assertRaises(RationDataError): formulate_least_cost_lp(broken,REQ,currency="USD")
 def test_cost_metadata_required(self):
  broken=[dict(x) for x in ING]
  broken[0]={**ING[0],"cost_basis":"per_kg_dm"}
  with self.assertRaises(RationDataError): formulate_least_cost_lp(broken,REQ,currency="USD")
 def test_negative_cost_rejected(self):
  broken=[dict(x) for x in ING]
  broken[0]={**ING[0],"cost_per_kg":-1}
  with self.assertRaises(RationDataError): formulate_least_cost_lp(broken,REQ,currency="USD")
 def test_solver_snapshot_ingredient_mismatch(self):
  r=formulate_least_cost_lp(ING,REQ,currency="USD")
  changed=[dict(x) for x in ING]
  changed[0]={**ING[0],"ingredient_id":"corn2"}
  with self.assertRaises(RationDataError): independently_validate_candidate(r,changed,REQ,currency="USD")
 def test_objective_tamper_detected(self):
  r=formulate_least_cost_lp(ING,REQ,currency="USD")
  r["cost_per_kg_as_fed"] += 1
  with self.assertRaises(RationDataError): independently_validate_candidate(r,ING,REQ,currency="USD")

if __name__ == '__main__': unittest.main(verbosity=2)
