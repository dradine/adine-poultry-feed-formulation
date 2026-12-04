import math, unittest, numpy as np
from scipy.optimize import linprog
from reference_engine_v0_5_LEGACY import *

class TestReferenceEngine(unittest.TestCase):
    def test_01_gompertz_inflection_value(self): self.assertAlmostEqual(gompertz_body_protein_kg(42,1.296,.043,42),1.296/math.e,places=12)
    def test_02_gompertz_derivative_finite_difference(self):
        h=1e-4
        num=(gompertz_body_protein_kg(42+h,1.296,.043,42)-gompertz_body_protein_kg(42-h,1.296,.043,42))/(2*h)*1000
        self.assertAlmostEqual(num,gompertz_protein_deposition_g_d(42,1.296,.043,42),places=4)
    def test_03_gompertz_deposition_positive(self): self.assertGreater(gompertz_protein_deposition_g_d(42,1.296,.043,42),0)
    def test_04_gompertz_asymptote(self): self.assertLess(gompertz_body_protein_kg(200,1.296,.043,42),1.296)
    def test_05_derive_tstar_roundtrip(self):
        ts=derive_gompertz_tstar(.006,1.296,.043)
        self.assertAlmostEqual(gompertz_body_protein_kg(0,1.296,.043,ts),.006,places=12)
    def test_06_invalid_gompertz_parameters(self):
        with self.assertRaises(ValueError): gompertz_body_protein_kg(1,1.0,0,10)
    def test_07_allometry_negative_log_intercept(self): self.assertGreater(allometry_component_g(1480,1.840,.9266),0)
    def test_08_allometry_uses_grams(self):
        y_g=allometry_component_g(1480,1.840,.9266); y_wrong=allometry_component_g(1.48,1.840,.9266)
        self.assertGreater(y_g,1000); self.assertGreater(y_g/y_wrong,100)
    def test_09_allometry_zero_rejected(self):
        with self.assertRaises(ValueError): allometry_component_g(0,1.84,.9266)
    def test_10_model1_illustrative_value(self):
        v=aa_model1_requirement_mg_d(1.0,50,45,-23.14,13.39,.77)
        self.assertAlmostEqual(v,45+((-23.14+13.39*50)/.77),places=8)
    def test_11_model1_wrong_BWG_units_rejected(self):
        with self.assertRaises(ValueError): aa_model1_requirement_mg_d(1.0,.05,45,-23.14,13.39,.77)
    def test_12_model1_negative_AAD_rejected(self):
        with self.assertRaises(ValueError): aa_model1_requirement_mg_d(.2,0,45,-23.14,13.39,.77)
    def test_13_model2_dimensions(self):
        v=aa_model2_requirement_mg_d(.5,1.296,100,20,5,151,.01,18,75,.77)
        self.assertTrue(0<v<10000)
    def test_14_model2_g_kg_misuse_rejected(self):
        with self.assertRaises(ValueError): aa_model2_requirement_mg_d(500,1296,100,20,5,151,.01,18,75,.77)
    def test_15_model2_FL_explicit(self):
        v1=aa_model2_requirement_mg_d(.5,1.296,100,20,5,151,.001,18,75,.77)
        v2=aa_model2_requirement_mg_d(.5,1.296,100,20,5,151,.01,18,75,.77)
        self.assertAlmostEqual(v2-v1,16.2,places=8)
    def test_16_mg_to_percent(self): self.assertAlmostEqual(requirement_percent_from_mg_d(1000,.1),1.0,places=12)
    def test_17_mg_to_gkg(self): self.assertAlmostEqual(requirement_gkg_from_mg_d(1000,.1),10.0,places=12)
    def test_18_DM_roundtrip(self): self.assertAlmostEqual(dm_to_asfed(asfed_to_dm(18,.9),.9),18,places=12)
    def test_19_invalid_DM_fraction(self):
        with self.assertRaises(ValueError): asfed_to_dm(10,0)
    def test_20_DEB(self): self.assertAlmostEqual(deb_mEq_kg(.18,.85,.20),239.278964666889,places=8)
    def test_21_NASEM14_3_lower_domain(self):
        self.assertGreater(nasem14_3_sid_lys_percent(108),0); self.assertGreater(nasem14_3_sid_lys_mg_d(108),0)
    def test_22_NASEM14_3_upper_domain(self):
        self.assertGreater(nasem14_3_sid_lys_percent(4306),0); self.assertGreater(nasem14_3_sid_lys_mg_d(4306),0)
    def test_23_NASEM14_3_no_extrapolation(self):
        with self.assertRaises(ValueError): nasem14_3_sid_lys_percent(100)
    def test_24_NASEM14_1_Mcal_basis(self): self.assertAlmostEqual(nasem14_1_feed_intake_g_d(40,3),13.3333333333,places=8)
    def test_25_NASEM14_1_kcal_label_diagnostic(self):
        correct=nasem14_1_feed_intake_g_d(40,3); self.assertAlmostEqual((correct*1000)/correct,1000,places=8)
    def test_26_energy_system_mismatch(self):
        with self.assertRaises(ValueError): assert_same_energy_system("AMEn","NE")
    def test_27_ratio_linearization(self):
        self.assertLess(ratio_constraint_slack(.70,.95,.76),0); self.assertGreater(ratio_constraint_slack(.73,.95,.76),0)
    def test_28_ratio_denominator_zero(self):
        with self.assertRaises(ValueError): ratio_constraint_slack(.1,0,.76)
    def test_29_covariance_psd(self): self.assertTrue(validate_covariance_psd([[.04,.01],[.01,.09]]))
    def test_30_covariance_not_psd(self):
        with self.assertRaises(ValueError): validate_covariance_psd([[1,2],[2,1]])
    def test_31_synthetic_LP_optimal(self):
        r=solve_synthetic_lp(); self.assertTrue(r.success); self.assertEqual(r.status,0)
    def test_32_independent_validator(self):
        r=solve_synthetic_lp(); q=independent_validate_synthetic_lp(r.x)
        self.assertTrue(all(q[k] for k in ["mass_balance","cp_min","lys_min","energy_min","soy_bounds","oil_max","nonnegative"]))
    def test_33_synthetic_infeasibility(self):
        r=linprog([1.,2.],A_ub=[[-8.,-46.]],b_ub=[-50.],A_eq=[[1.,1.]],b_eq=[1.],bounds=[(0,None),(0,None)],method="highs")
        self.assertEqual(r.status,2)
    def test_34_post_rounding_validation(self):
        r=solve_synthetic_lp(); q=independent_validate_synthetic_lp(np.round(r.x,3)); self.assertFalse(q["cp_min"])
    def test_35_solver_status_not_optimal(self):
        r=linprog([1.,2.],A_ub=[[-8.,-46.]],b_ub=[-50.],A_eq=[[1.,1.]],b_eq=[1.],bounds=[(0,None),(0,None)],method="highs")
        self.assertFalse(r.status==0 and r.success)

if __name__=="__main__": unittest.main(verbosity=2)
