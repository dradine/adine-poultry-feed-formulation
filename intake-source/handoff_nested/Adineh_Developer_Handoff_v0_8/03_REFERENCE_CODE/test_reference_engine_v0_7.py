import math
import unittest
import numpy as np
from scipy.optimize import linprog

from reference_engine_v0_7 import *


class TestGompertz(unittest.TestCase):
    def test_inflection_mass(self):
        self.assertAlmostEqual(gompertz_body_protein_kg(42,1.296,.043,42),1.296/math.e,places=12)
    def test_inflection_deposition(self):
        self.assertAlmostEqual(gompertz_protein_deposition_g_d(42,1.296,.043,42),1000*.043*1.296/math.e,places=10)
    def test_derivative_finite_difference(self):
        h=1e-4
        num=(gompertz_body_protein_kg(42+h,1.296,.043,42)-gompertz_body_protein_kg(42-h,1.296,.043,42))/(2*h)*1000
        self.assertAlmostEqual(num,gompertz_protein_deposition_g_d(42,1.296,.043,42),places=4)
    def test_derivative_peaks_at_tstar(self):
        vals=[gompertz_protein_deposition_g_d(t,1.296,.043,42) for t in (40,41,42,43,44)]
        self.assertEqual(max(vals),vals[2])
    def test_early_extreme_stable(self):
        self.assertEqual(gompertz_body_protein_kg(-1e6,1.296,.043,42),0.0)
        self.assertEqual(gompertz_protein_deposition_g_d(-1e6,1.296,.043,42),0.0)
    def test_late_extreme_stable(self):
        self.assertAlmostEqual(gompertz_body_protein_kg(1e6,1.296,.043,42),1.296,places=12)
        self.assertEqual(gompertz_protein_deposition_g_d(1e6,1.296,.043,42),0.0)
    def test_invalid_parameters(self):
        for args in [(1,0,.04,40),(1,1,0,40),(1,1,-.04,40)]:
            with self.assertRaises(ValueError): gompertz_body_protein_kg(*args)
    def test_nan_rejected(self):
        with self.assertRaises(ValueError): gompertz_body_protein_kg(float('nan'),1,.04,40)
    def test_tstar_roundtrip_at_day_zero(self):
        ts=derive_tstar_from_observation(.006,1.296,.043,0)
        self.assertAlmostEqual(gompertz_body_protein_kg(0,1.296,.043,ts),.006,places=12)
    def test_tstar_roundtrip_at_nonzero_age(self):
        ts=derive_tstar_from_observation(.1,1.296,.043,14)
        self.assertAlmostEqual(gompertz_body_protein_kg(14,1.296,.043,ts),.1,places=12)
    def test_tstar_rejects_bad_observation(self):
        with self.assertRaises(ValueError): derive_tstar_from_observation(1.5,1.296,.04,0)


class TestAllometry(unittest.TestCase):
    def test_log_intercept_form_with_negative_a(self):
        got=allometry_log_intercept_kernel(.5,-1.225,1.157)
        self.assertAlmostEqual(got,math.exp(-1.225)*.5**1.157,places=14)
    def test_water_allometry_positive(self):
        got=allometry_log_intercept_kernel(.5,1.975,.913)
        self.assertGreater(got,0)
    def test_zero_body_protein_rejected(self):
        with self.assertRaises(ValueError): allometry_log_intercept_kernel(0,-1,.9)
    def test_negative_exponent_rejected(self):
        with self.assertRaises(ValueError): allometry_log_intercept_kernel(.5,-1,-.9)
    def test_nan_rejected(self):
        with self.assertRaises(ValueError): allometry_log_intercept_kernel(float('nan'),-1,.9)


class TestPublishedGrowthParameterProfiles(unittest.TestCase):
    def test_ross308_male_body_protein_parameter(self):
        p=growth_parameter_lookup("ROSS308","male","body_protein")
        self.assertAlmostEqual(p["Wm_value"],1.266)
        self.assertAlmostEqual(p["B_per_day"],.039)
        self.assertEqual(p["tstar_day"],43)
    def test_hubbard_unspecified_parameter(self):
        p=growth_parameter_lookup("HUBBARD_UNSPECIFIED","male","whole_body")
        self.assertAlmostEqual(p["Wm_value"],9.186)
        self.assertEqual(p["tstar_day"],45)
    def test_hubbard_efficiency_plus_not_assumed(self):
        with self.assertRaises(ModelBlockedError): growth_parameter_lookup("HUBBARD_EFFICIENCY_PLUS","male","whole_body")
    def test_arian_proxy_blocked_by_default(self):
        with self.assertRaises(ModelBlockedError): growth_parameter_lookup("ARIAN_PROXY_ROSS308","male","whole_body")
    def test_arian_proxy_requires_explicit_opt_in(self):
        p=growth_parameter_lookup("ARIAN_PROXY_ROSS308","male","whole_body",allow_proxy=True)
        self.assertTrue(p["is_proxy"])
        self.assertEqual(p["source_strain_code"],"ROSS308")
        self.assertIn("not official Arian",p["proxy_warning"])
    def test_arbor_acres_not_in_source_profile(self):
        with self.assertRaises(ModelBlockedError): growth_parameter_lookup("ARBOR_ACRES_PLUS","male","whole_body")
    def test_body_protein_mass_at_inflection(self):
        p=growth_parameter_lookup("COBB500","male","body_protein")
        got=growth_component_mass(p["tstar_day"],"COBB500","male","body_protein")
        self.assertAlmostEqual(got,p["Wm_value"]/math.e,places=12)
    def test_body_protein_deposition_at_inflection(self):
        p=growth_parameter_lookup("COBB500","male","body_protein")
        got=growth_component_deposition_g_d(p["tstar_day"],"COBB500","male","body_protein")
        self.assertAlmostEqual(got,1000*p["B_per_day"]*p["Wm_value"]/math.e,places=10)
    def test_feather_protein_deposition_units(self):
        p=growth_parameter_lookup("ROSS308","male","feather_protein")
        got=growth_component_deposition_g_d(p["tstar_day"],"ROSS308","male","feather_protein")
        self.assertAlmostEqual(got,p["B_per_day"]*p["Wm_value"]/math.e,places=10)
    def test_growth_mass_nonnegative(self):
        self.assertGreaterEqual(growth_component_mass(10,"COBB500","female","whole_body"),0)

    def test_all_24_published_gompertz_components_obey_inflection_invariant(self):
        import csv
        from pathlib import Path
        with (Path(__file__).parent/"data"/"Sakomura2026_Gompertz_Parameters.csv").open(encoding="utf-8-sig") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),24)
        for row in rows:
            strain=row["strain_code"]; sex=row["sex"]; comp=row["component"]
            p=growth_parameter_lookup(strain,sex,comp)
            mass=growth_component_mass(p["tstar_day"],strain,sex,comp)
            dep=growth_component_deposition_g_d(p["tstar_day"],strain,sex,comp)
            factor=1000 if p["Wm_unit"]=="kg" else 1
            self.assertAlmostEqual(mass,p["Wm_value"]/math.e,places=10)
            self.assertAlmostEqual(dep,p["B_per_day"]*p["Wm_value"]/math.e*factor,places=9)

    def test_invalid_component(self):
        with self.assertRaises(ValueError): growth_parameter_lookup("COBB500","male","carcass")


class TestSakomura2026Model2Candidate(unittest.TestCase):
    def test_lysine_manual_components(self):
        r=sakomura_2026_model2_candidate_mg_d('Lys',body_protein_kg=.1,body_protein_mature_kg=1.0,feather_protein_g=10,body_protein_deposition_g_d=2,feather_protein_deposition_g_d=.5)
        expected_maintenance=151*(.1**.73)*.1
        expected_feather=.01*10*18
        expected_growth=(75*2+18*.5)/.77
        self.assertAlmostEqual(r['components_mg_day']['maintenance'],expected_maintenance,places=10)
        self.assertAlmostEqual(r['components_mg_day']['feather_loss'],expected_feather,places=10)
        self.assertAlmostEqual(r['components_mg_day']['growth'],expected_growth,places=10)
        self.assertAlmostEqual(r['requirement_mg_bird_day'],expected_maintenance+expected_feather+expected_growth,places=10)
    def test_candidate_only_status(self):
        r=sakomura_2026_model2_candidate_mg_d('Trp',body_protein_kg=.1,body_protein_mature_kg=1.0,feather_protein_g=10,body_protein_deposition_g_d=2,feather_protein_deposition_g_d=.5)
        self.assertEqual(r['status'],'RESEARCH_CANDIDATE_NOT_PRODUCTION_APPROVED')
    def test_maturity_degree(self):
        r=sakomura_2026_model2_candidate_mg_d('Val',body_protein_kg=.25,body_protein_mature_kg=1.0,feather_protein_g=0,body_protein_deposition_g_d=0,feather_protein_deposition_g_d=0)
        self.assertAlmostEqual(r['maturity_degree_u'],.25)
    def test_unknown_amino_acid_rejected(self):
        with self.assertRaises(ValueError): sakomura_2026_model2_candidate_mg_d('Arg',body_protein_kg=.1,body_protein_mature_kg=1,feather_protein_g=1,body_protein_deposition_g_d=1,feather_protein_deposition_g_d=1)
    def test_zero_body_protein_rejected(self):
        with self.assertRaises(ValueError): sakomura_2026_model2_candidate_mg_d('Lys',body_protein_kg=0,body_protein_mature_kg=1,feather_protein_g=1,body_protein_deposition_g_d=1,feather_protein_deposition_g_d=1)
    def test_body_protein_above_asymptote_rejected(self):
        with self.assertRaises(ValueError): sakomura_2026_model2_candidate_mg_d('Lys',body_protein_kg=1.1,body_protein_mature_kg=1,feather_protein_g=1,body_protein_deposition_g_d=1,feather_protein_deposition_g_d=1)
    def test_negative_feather_loss_rejected(self):
        with self.assertRaises(ValueError): sakomura_2026_model2_candidate_mg_d('Lys',body_protein_kg=.1,body_protein_mature_kg=1,feather_protein_g=1,body_protein_deposition_g_d=1,feather_protein_deposition_g_d=1,feather_loss_per_day=-.01)


class TestSakomuraModel1(unittest.TestCase):
    def test_blocked_by_default(self):
        with self.assertRaises(ModelBlockedError): sakomura_2026_model1_candidate_mg_d('Lys',.5,20)
    def test_lys_candidate_units_and_value(self):
        r=sakomura_2026_model1_candidate_mg_d('Lys',.5,20,allow_research_candidate=True)
        expected=45*.5**.75+(-23.14+13.39*20)/.77
        self.assertAlmostEqual(r['requirement_mg_d'],expected,places=12)
        self.assertEqual(r['BWG_unit'],'g/day')
        self.assertEqual(r['status'],'RESEARCH_CANDIDATE_NOT_PRODUCTION_APPROVED')
    def test_all_amino_acids_defined(self):
        for aa in ('Lys','Met_Cys','Thr','Val','Ile','Trp'):
            r=sakomura_2026_model1_candidate_mg_d(aa,.5,20,allow_research_candidate=True)
            self.assertGreater(r['requirement_mg_d'],0)
    def test_negative_AAD_rejected(self):
        with self.assertRaises(OutOfDomainError): sakomura_2026_model1_candidate_mg_d('Lys',.5,0,allow_research_candidate=True)
    def test_negative_BWG_rejected(self):
        with self.assertRaises(ValueError): sakomura_2026_model1_candidate_mg_d('Lys',.5,-1,allow_research_candidate=True)
    def test_unknown_aa_rejected(self):
        with self.assertRaises(ValueError): sakomura_2026_model1_candidate_mg_d('Arg',.5,20,allow_research_candidate=True)
    def test_model2_blocked(self):
        with self.assertRaises(ModelBlockedError): sakomura_model2_requirement_mg_d(1,2,3)


class TestEnergyAndBasis(unittest.TestCase):
    def test_energy_g_day(self):
        self.assertAlmostEqual(feed_intake_g_d_from_energy(40,3,requirement_energy_system='ME',diet_energy_system='ME'),13.3333333333,places=8)
    def test_energy_kg_day(self):
        self.assertAlmostEqual(feed_intake_kg_d_from_energy(40,3,requirement_energy_system='ME',diet_energy_system='ME'),.0133333333333,places=10)
    def test_energy_system_mismatch(self):
        with self.assertRaises(ValueError): feed_intake_g_d_from_energy(40,3,requirement_energy_system='NE',diet_energy_system='AMEn')
    def test_unknown_energy_system(self):
        with self.assertRaises(ValueError): feed_intake_g_d_from_energy(40,3,requirement_energy_system='MEn',diet_energy_system='MEn')
    def test_nan_energy_rejected(self):
        with self.assertRaises(ValueError): feed_intake_g_d_from_energy(float('nan'),3,requirement_energy_system='ME',diet_energy_system='ME')
    def test_mg_to_percent(self):
        self.assertAlmostEqual(requirement_percent_from_mg_d(1000,.1,feed_basis='as_fed'),1.0,places=12)
    def test_mg_to_gkg(self):
        self.assertAlmostEqual(requirement_gkg_from_mg_d(1000,.1,feed_basis='as_fed'),10.0,places=12)
    def test_wrong_feed_basis_rejected(self):
        with self.assertRaises(ValueError): requirement_percent_from_mg_d(1000,.1,feed_basis='dry_matter')
    def test_dm_roundtrip(self):
        self.assertAlmostEqual(dm_to_asfed(asfed_to_dm(18,.9),.9),18,places=12)
    def test_negative_asfed_rejected(self):
        with self.assertRaises(ValueError): asfed_to_dm(-1,.9)
    def test_invalid_dm_fraction_rejected(self):
        with self.assertRaises(ValueError): asfed_to_dm(10,0)
    def test_deb_value(self):
        self.assertAlmostEqual(deb_mEq_kg(.18,.85,.20,basis='as_fed'),239.278964666889,places=8)
    def test_deb_basis_required(self):
        with self.assertRaises(TypeError): deb_mEq_kg(.18,.85,.20)
    def test_deb_negative_rejected(self):
        with self.assertRaises(ValueError): deb_mEq_kg(-.18,.85,.20,basis='as_fed')


class TestNASEM14_1Lookup(unittest.TestCase):
    SCOPE="NASEM2026_COBB500_EARLY_DEVELOPING"
    def test_male_day1(self):
        r=nasem14_1_lys_lookup(1,"male",profile_scope=self.SCOPE)
        self.assertEqual((r["body_weight_g"],r["ME_kcal_bird_day"],r["feed_intake_g_day"],r["SID_Lys_mg_bird_day"]),(55,40,13,172))
    def test_female_day1(self):
        r=nasem14_1_lys_lookup(1,"female",profile_scope=self.SCOPE)
        self.assertEqual((r["body_weight_g"],r["ME_kcal_bird_day"],r["feed_intake_g_day"],r["SID_Lys_mg_bird_day"]),(56,37,12,160))
    def test_male_day56(self):
        r=nasem14_1_lys_lookup(56,"male",profile_scope=self.SCOPE)
        self.assertEqual((r["body_weight_g"],r["SID_Lys_mg_bird_day"]),(4937,1785))
    def test_day_zero_blocked(self):
        with self.assertRaises(OutOfDomainError): nasem14_1_lys_lookup(0,"male",profile_scope=self.SCOPE)
    def test_day57_blocked(self):
        with self.assertRaises(OutOfDomainError): nasem14_1_lys_lookup(57,"male",profile_scope=self.SCOPE)
    def test_non_integer_age_blocked(self):
        with self.assertRaises(OutOfDomainError): nasem14_1_lys_lookup(1.5,"male",profile_scope=self.SCOPE)
    def test_wrong_profile_blocked(self):
        with self.assertRaises(ModelBlockedError): nasem14_1_lys_lookup(1,"male",profile_scope="ROSS308")
    def test_wrong_sex_rejected(self):
        with self.assertRaises(ValueError): nasem14_1_lys_lookup(1,"mixed",profile_scope=self.SCOPE)
    def test_factorial_equation_blocked(self):
        with self.assertRaises(ModelBlockedError): nasem14_1_lys_factorial_recalculation()


class TestNASEM(unittest.TestCase):
    KW={'sex_basis':'male','population_scope':'male_pooled_ross_cobb_13_datasets'}
    def test_percent_known_value(self):
        self.assertAlmostEqual(nasem14_3_sid_lys_percent(108,**self.KW),1.2471716192,places=10)
    def test_mg_known_value(self):
        self.assertAlmostEqual(nasem14_3_sid_lys_mg_d(108,**self.KW),432.280688,places=8)
    def test_upper_domain(self):
        self.assertGreater(nasem14_3_sid_lys_percent(4306,**self.KW),0)
    def test_below_domain_rejected(self):
        with self.assertRaises(OutOfDomainError): nasem14_3_sid_lys_percent(107,**self.KW)
    def test_above_domain_rejected(self):
        with self.assertRaises(OutOfDomainError): nasem14_3_sid_lys_mg_d(4307,**self.KW)
    def test_female_scope_rejected(self):
        with self.assertRaises(ModelBlockedError): nasem14_3_sid_lys_percent(1000,sex_basis='female',population_scope=self.KW['population_scope'])
    def test_wrong_population_rejected(self):
        with self.assertRaises(ModelBlockedError): nasem14_3_sid_lys_percent(1000,sex_basis='male',population_scope='all_strains')
    def test_ratio_to_saa(self):
        self.assertAlmostEqual(nasem14_3_sid_aa_from_lys(1.0,'SAA',basis='SID_percent',**self.KW),.76)
    def test_ratio_female_scope_rejected(self):
        with self.assertRaises(ModelBlockedError): nasem14_3_sid_aa_from_lys(1.0,'SAA',basis='SID_percent',sex_basis='female',population_scope=self.KW['population_scope'])
    def test_ratio_wrong_basis_rejected(self):
        with self.assertRaises(ValueError): nasem14_3_sid_aa_from_lys(1,'Lys',basis='total_percent',**self.KW)


class TestRatioAndCovariance(unittest.TestCase):
    def test_ratio_slack(self):
        self.assertLess(ratio_constraint_slack(.70,.95,.76,denominator_minimum=.01),0)
        self.assertGreater(ratio_constraint_slack(.73,.95,.76,denominator_minimum=.01),0)
    def test_zero_denominator_blocked(self):
        with self.assertRaises(OutOfDomainError): ratio_constraint_slack(.7,0,.76,denominator_minimum=.01)
    def test_denominator_minimum_required(self):
        with self.assertRaises(TypeError): ratio_constraint_slack(.7,.9,.76)
    def test_negative_numerator_rejected(self):
        with self.assertRaises(ValueError): ratio_constraint_slack(-.1,.9,.76,denominator_minimum=.01)
    def test_covariance_psd(self):
        self.assertTrue(validate_covariance_psd([[.04,.01],[.01,.09]]))
    def test_covariance_not_psd(self):
        with self.assertRaises(ValueError): validate_covariance_psd([[1,2],[2,1]])
    def test_covariance_asymmetric(self):
        with self.assertRaises(ValueError): validate_covariance_psd([[1,0],[.2,1]])
    def test_covariance_empty(self):
        with self.assertRaises(ValueError): validate_covariance_psd([[]])
    def test_covariance_nan(self):
        with self.assertRaises(ValueError): validate_covariance_psd([[float('nan'),0],[0,1]])


class TestSyntheticLP(unittest.TestCase):
    def test_lp_optimal(self):
        r=solve_synthetic_lp(); self.assertTrue(r.success); self.assertEqual(r.status,0)
    def test_independent_validator(self):
        r=solve_synthetic_lp(); c=validate_solver_output(r)
        self.assertTrue(all(c[k] for k in ('mass_balance','cp_min','lys_min','energy_min','soy_bounds','oil_max','nonnegative')))
    def test_objective_recomputed(self):
        r=solve_synthetic_lp(); c=validate_solver_output(r)
        self.assertAlmostEqual(c['objective_value'],r.fun,places=10)
    def test_infeasible_lp(self):
        r=linprog([1.,2.],A_ub=[[-8.,-46.]],b_ub=[-50.],A_eq=[[1.,1.]],b_eq=[1.],bounds=[(0,None),(0,None)],method='highs')
        self.assertEqual(r.status,2)
    def test_post_rounding_violation(self):
        r=solve_synthetic_lp()
        with self.assertRaises(ValueError): validate_rounded_synthetic_solution(r.x,decimals=3)
    def test_wrong_shape_rejected(self):
        with self.assertRaises(ValueError): independent_validate_synthetic_lp([.2,.3])
    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError): independent_validate_synthetic_lp([.2,float('nan'),.8])
    def test_solver_failure_rejected(self):
        bad=linprog([1.,2.],A_ub=[[-8.,-46.]],b_ub=[-50.],A_eq=[[1.,1.]],b_eq=[1.],bounds=[(0,None),(0,None)],method='highs')
        with self.assertRaises(ValueError): validate_solver_output(bad)
    def test_solver_objective_tamper_detected(self):
        r=solve_synthetic_lp(); r.fun += 1
        with self.assertRaises(ValueError): validate_solver_output(r)
    def test_solver_missing_x_detected(self):
        class Fake: success=True; status=0; fun=1.0; x=None
        with self.assertRaises(ValueError): validate_solver_output(Fake())


if __name__ == '__main__':
    unittest.main(verbosity=2)
