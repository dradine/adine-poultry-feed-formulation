import math
import unittest
import numpy as np
from scipy.optimize import linprog

from reference_engine_v0_6 import *


class TestAdinehReferenceEngineV06(unittest.TestCase):
    def test_gompertz_inflection(self):
        self.assertAlmostEqual(gompertz_body_protein_kg(42,1.296,.043,42),
                               1.296/math.e, places=12)

    def test_gompertz_derivative_finite_difference(self):
        h=1e-4
        num=(gompertz_body_protein_kg(42+h,1.296,.043,42)-
             gompertz_body_protein_kg(42-h,1.296,.043,42))/(2*h)*1000
        self.assertAlmostEqual(num,
                               gompertz_protein_deposition_g_d(42,1.296,.043,42),
                               places=4)

    def test_tstar_calibration_helper_roundtrip(self):
        ts=derive_tstar_from_initial_observation(.006,1.296,.043)
        self.assertAlmostEqual(gompertz_body_protein_kg(0,1.296,.043,ts),
                               .006, places=12)

    def test_allometry_blocked_without_confirmation(self):
        with self.assertRaises(ModelBlockedError):
            allometry_log_intercept_candidate_g(1480,1.840,.9266)

    def test_allometry_candidate_explicit(self):
        self.assertGreater(allometry_log_intercept_candidate_g(
            1480,1.840,.9266,interpretation_confirmed=True),0)

    def test_factorial_model1_blocked(self):
        with self.assertRaises(ModelBlockedError):
            aa_model1_requirement_mg_d(1.0,50,45,-23.14,13.39,.77)

    def test_factorial_model2_blocked(self):
        with self.assertRaises(ModelBlockedError):
            aa_model2_requirement_mg_d(.5,1.296,100,20,5,151,.01,18,75,.77)

    def test_energy_feed_intake_g_day(self):
        self.assertAlmostEqual(feed_intake_g_d_from_ME(40,3),13.3333333333,places=8)

    def test_energy_feed_intake_kg_day(self):
        self.assertAlmostEqual(feed_intake_kg_d_from_ME(40,3),.0133333333333,places=10)

    def test_energy_conversion_consistency(self):
        self.assertAlmostEqual(feed_intake_g_d_from_ME(40,3),
                               1000*feed_intake_kg_d_from_ME(40,3),places=12)

    def test_nan_energy_rejected(self):
        with self.assertRaises(ValueError):
            feed_intake_g_d_from_ME(float("nan"),3)

    def test_mg_to_percent(self):
        self.assertAlmostEqual(requirement_percent_from_mg_d(1000,.1),1.0,places=12)

    def test_mg_to_gkg(self):
        self.assertAlmostEqual(requirement_gkg_from_mg_d(1000,.1),10.0,places=12)

    def test_dm_roundtrip(self):
        self.assertAlmostEqual(dm_to_asfed(asfed_to_dm(18,.9),.9),18,places=12)

    def test_negative_asfed_rejected(self):
        with self.assertRaises(ValueError):
            asfed_to_dm(-1,.9)

    def test_invalid_dm_fraction_rejected(self):
        with self.assertRaises(ValueError):
            asfed_to_dm(10,0)

    def test_deb_value(self):
        self.assertAlmostEqual(deb_mEq_kg(.18,.85,.20),
                               239.278964666889,places=8)

    def test_negative_deb_component_rejected(self):
        with self.assertRaises(ValueError):
            deb_mEq_kg(-.18,.85,.20)

    def test_nasem14_3_lower_domain(self):
        self.assertGreater(nasem14_3_sid_lys_percent(108),0)
        self.assertGreater(nasem14_3_sid_lys_mg_d(108),0)

    def test_nasem14_3_upper_domain(self):
        self.assertGreater(nasem14_3_sid_lys_percent(4306),0)
        self.assertGreater(nasem14_3_sid_lys_mg_d(4306),0)

    def test_nasem14_3_no_extrapolation(self):
        with self.assertRaises(ValueError):
            nasem14_3_sid_lys_percent(100)

    def test_energy_system_mismatch(self):
        with self.assertRaises(ValueError):
            assert_same_energy_system("AMEn","NE")

    def test_ratio_slack(self):
        self.assertLess(ratio_constraint_slack(.70,.95,.76),0)
        self.assertGreater(ratio_constraint_slack(.73,.95,.76),0)

    def test_ratio_nan_rejected(self):
        with self.assertRaises(ValueError):
            ratio_constraint_slack(float("nan"),1,.76)

    def test_covariance_psd(self):
        self.assertTrue(validate_covariance_psd([[.04,.01],[.01,.09]]))

    def test_covariance_not_psd(self):
        with self.assertRaises(ValueError):
            validate_covariance_psd([[1,2],[2,1]])

    def test_covariance_nan_rejected(self):
        with self.assertRaises(ValueError):
            validate_covariance_psd([[float("nan"),0],[0,1]])

    def test_synthetic_lp_optimal(self):
        result=solve_synthetic_lp()
        self.assertTrue(result.success)
        self.assertEqual(result.status,0)

    def test_independent_validator(self):
        result=solve_synthetic_lp()
        checks=validate_solver_output(result)
        self.assertTrue(all(checks[k] for k in (
            "mass_balance","cp_min","lys_min","energy_min",
            "soy_bounds","oil_max","nonnegative")))

    def test_synthetic_lp_infeasible(self):
        result=linprog([1.,2.],A_ub=[[-8.,-46.]],b_ub=[-50.],
                       A_eq=[[1.,1.]],b_eq=[1.],
                       bounds=[(0,None),(0,None)],method="highs")
        self.assertEqual(result.status,2)

    def test_post_rounding_validation(self):
        result=solve_synthetic_lp()
        checks=independent_validate_synthetic_lp(np.round(result.x,3))
        self.assertFalse(checks["cp_min"])

    def test_wrong_shape_rejected(self):
        with self.assertRaises(ValueError):
            independent_validate_synthetic_lp([.2,.3])

    def test_solver_failure_rejected(self):
        bad=linprog([1.,2.],A_ub=[[-8.,-46.]],b_ub=[-50.],
                    A_eq=[[1.,1.]],b_eq=[1.],
                    bounds=[(0,None),(0,None)],method="highs")
        with self.assertRaises(ValueError):
            validate_solver_output(bad)


if __name__ == "__main__":
    unittest.main(verbosity=2)
