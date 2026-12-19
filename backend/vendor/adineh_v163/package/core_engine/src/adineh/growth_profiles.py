"""Sakomura et al. (2026) genotype/sex-specific potential-growth profile adapter.

Profiles are research potential under optimal conditions, not realized flock predictions.
"""
from __future__ import annotations
from pathlib import Path
import csv, math
from .growth import gompertz_body_protein_kg, protein_deposition_g_day, allometry_y_from_log_intercept

class GrowthProfileError(ValueError): pass

class Sakomura2026GrowthProfiles:
    def __init__(self,data_dir:str|Path):
        root=Path(data_dir)
        self.parameters=self._read(root/'sakomura_2026_broiler_growth_parameters.csv')
        self.allometry=self._read(root/'sakomura_2026_allometry_log_intercepts.csv')
    @staticmethod
    def _read(path):
        with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
    def _parameter(self,strain_product_id,sex,component):
        rows=[r for r in self.parameters if r['strain_product_id']==strain_product_id and r['sex']==sex.upper() and r['component']==component]
        if len(rows)!=1: raise GrowthProfileError(f'No unique profile for {strain_product_id}/{sex}/{component}')
        r=rows[0]
        if r['production_eligible'].lower()!='true':
            # This is deliberately not a blocking error for research simulation; eligibility is returned.
            pass
        return r
    def _allometry(self,strain_product_id,sex,component):
        rows=[r for r in self.allometry if r['strain_product_id']==strain_product_id and r['sex']==sex.upper() and r['component']==component]
        if len(rows)!=1: raise GrowthProfileError(f'No unique allometry for {strain_product_id}/{sex}/{component}')
        return rows[0]
    def simulate_day(self,strain_product_id:str,sex:str,age_day:float)->dict:
        if not math.isfinite(age_day) or age_day<0 or age_day>112: raise GrowthProfileError('published growth study domain is 0–112 d')
        bp=self._parameter(strain_product_id,sex,'body_protein')
        wh=self._parameter(strain_product_id,sex,'whole_body')
        fw=self._parameter(strain_product_id,sex,'feather_weight')
        fp=self._parameter(strain_product_id,sex,'feather_protein')
        bp_kg=gompertz_body_protein_kg(age_day,float(bp['mature_weight_kg']),float(bp['rate_per_day']),float(bp['inflection_age_day']))
        pd=protein_deposition_g_day(age_day,float(bp['mature_weight_kg']),float(bp['rate_per_day']),float(bp['inflection_age_day']))
        feather_kg=gompertz_body_protein_kg(age_day,float(fw['mature_weight_kg']),float(fw['rate_per_day']),float(fw['inflection_age_day']))
        feather_protein_kg=gompertz_body_protein_kg(age_day,float(fp['mature_weight_kg']),float(fp['rate_per_day']),float(fp['inflection_age_day']))
        fpd=protein_deposition_g_day(age_day,float(fp['mature_weight_kg']),float(fp['rate_per_day']),float(fp['inflection_age_day']))
        components={}
        for c in ('water','lipid','ash'):
            a=self._allometry(strain_product_id,sex,c)
            components[c+'_g']=allometry_y_from_log_intercept(bp_kg*1000,float(a['log_intercept_a']),float(a['exponent_b']))
        whole_kg=gompertz_body_protein_kg(age_day,float(wh['mature_weight_kg']),float(wh['rate_per_day']),float(wh['inflection_age_day']))
        bwg=protein_deposition_g_day(age_day,float(wh['mature_weight_kg']),float(wh['rate_per_day']),float(wh['inflection_age_day']))
        lipid_allom=self._allometry(strain_product_id,sex,'lipid')
        lipid_deposition=components['lipid_g']*float(lipid_allom['exponent_b'])*pd/(bp_kg*1000.0)
        component_sum=(bp_kg+feather_kg+components['water_g']/1000+components['lipid_g']/1000+components['ash_g']/1000)
        bp0=gompertz_body_protein_kg(0,float(bp['mature_weight_kg']),float(bp['rate_per_day']),float(bp['inflection_age_day']))*1000
        return {'model_id':'SAKOMURA_2026_POTENTIAL','strain_product_id':strain_product_id,'sex':sex.upper(),'age_day':age_day,
            'whole_body_weight_kg':whole_kg,'whole_body_gain_g_day':bwg,'body_protein_kg':bp_kg,'body_protein_deposition_g_day':pd,'lipid_deposition_g_day':lipid_deposition,
            'feather_weight_g':feather_kg*1000,'feather_protein_g':feather_protein_kg*1000,'feather_protein_deposition_g_day':fpd,
            **components,'component_sum_kg':component_sum,'whole_body_minus_component_sum_kg':whole_kg-component_sum,
            'reported_initial_bp_g':float(bp['initial_weight_g']),'curve_derived_bp0_g':bp0,'initial_bp_residual_g':float(bp['initial_weight_g'])-bp0,
            'source_id':'SAKOMURA_2026','source_locator':'Table 1 p.236; Table 2 p.237',
            'evidence_class':'RESEARCH_POTENTIAL_ONLY','production_eligible':False,
            'notes':'Optimal-condition research profile; whole-body and component sums are separate model curves; initial BP residual is reported, not forced.'}
