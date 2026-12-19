"""Broiler factorial energy requirement adapters from Sakomura et al. (2026) review.

Research equations only. ME and NE remain separate systems; temperature, age and CT are explicit.
"""
from __future__ import annotations
import math

class EnergyRequirementError(ValueError):pass

def critical_temperature_from_feathering(feathering_fraction:float)->float:
    """Eq.10 interpretation: FD is a fraction 0..1 (0 defeathered, 1 fully feathered)."""
    if isinstance(feathering_fraction, bool) or not isinstance(feathering_fraction, (int,float)) or not math.isfinite(feathering_fraction) or not 0<=feathering_fraction<=1:raise EnergyRequirementError('feathering_fraction must be 0..1')
    return 24.54-5.65*feathering_fraction

def broiler_me_requirement_kcal_day(body_weight_kg:float,body_weight_gain_g_day:float,
                                     environmental_temperature_c:float,critical_temperature_c:float)->dict:
    """Table 5 broiler ME requirement, with cold-side sign corrected from Eq.9 convention.

    Source Table 5 prints +6.73*(T-CT) below CT, which would reduce MEm in colder air.
    Eq.9 and biological direction require +6.73*(CT-T). The correction is explicit here.
    """
    vals=[body_weight_kg,body_weight_gain_g_day,environmental_temperature_c,critical_temperature_c]
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in vals):raise EnergyRequirementError('all inputs must be finite numbers')
    if body_weight_kg<=0 or body_weight_gain_g_day<0:raise EnergyRequirementError('BW >0 and BWG >=0 required')
    if environmental_temperature_c>=critical_temperature_c:
        m_em=113.0+0.88*(environmental_temperature_c-critical_temperature_c)
    else:
        m_em=113.0+6.73*(critical_temperature_c-environmental_temperature_c)
    maintenance=(body_weight_kg**0.75)*m_em
    growth=7.62*body_weight_gain_g_day
    return {'system':'AME_REQUIREMENT','requirement_kcal_bird_day':maintenance+growth,
            'maintenance_kcal_day':maintenance,'growth_kcal_day':growth,'m_em_kcal_kg_bw075_day':m_em,
            'source_id':'SAKOMURA_2026_TABLE5_BROILER','source_locator':'Table 5 p.241',
            'source_anomaly':'Cold-side sign in Table 5 appears inconsistent; used CT-T consistent with Eq.9 cold-side convention.',
            'evidence_class':'FACTORIAL_RESEARCH_MODEL','production_eligible':False}

def broiler_ne_maintenance_kcal_kg_bw075_day(age_day:float,environmental_temperature_c:float,
                                              body_temperature_c:float=41.2,fhp_kcal_kg_bw075_day:float=85.0,
                                              upper_heat_limit_kcal_kg_bw075_day:float=130.0)->dict:
    """Eq.11-12 growing-broiler NEm temperature response; kcal/kg BW^0.75/day."""
    vals=[age_day,environmental_temperature_c,body_temperature_c,fhp_kcal_kg_bw075_day,upper_heat_limit_kcal_kg_bw075_day]
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in vals):raise EnergyRequirementError('all inputs must be finite numbers')
    if age_day<0 or body_temperature_c<=0 or fhp_kcal_kg_bw075_day<=0 or upper_heat_limit_kcal_kg_bw075_day<fhp_kcal_kg_bw075_day:
        raise EnergyRequirementError('invalid age/body temperature/FHP bounds')
    ct=21.0+(21.0-5.0)*math.exp(-0.041*age_day)
    if environmental_temperature_c<ct:
        nem=(body_temperature_c-environmental_temperature_c)*(fhp_kcal_kg_bw075_day/(body_temperature_c-ct))
    else:
        nem=fhp_kcal_kg_bw075_day+(environmental_temperature_c-ct)*((upper_heat_limit_kcal_kg_bw075_day-fhp_kcal_kg_bw075_day)/(body_temperature_c-ct))
    return {'nem_kcal_kg_bw075_day':nem,'critical_temperature_c':ct,'age_day':age_day,
            'source_id':'SAKOMURA_2026_EQ11_EQ12','source_locator':'Eq.11–12 p.238',
            'evidence_class':'FACTORIAL_RESEARCH_MODEL','production_eligible':False}

def broiler_ne_requirement_kcal_day(body_weight_kg:float,age_day:float,environmental_temperature_c:float,
                                    protein_deposition_g_day:float,lipid_deposition_g_day:float)->dict:
    """NEi = NEm + ERp + ERl; protein deposition input is total body + feather protein.
    ERp=5.66 kcal/g protein, ERl=9.37 kcal/g lipid.
    """
    vals=[body_weight_kg,age_day,environmental_temperature_c,protein_deposition_g_day,lipid_deposition_g_day]
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in vals):raise EnergyRequirementError('all inputs must be finite numbers')
    if body_weight_kg<=0 or age_day<0 or protein_deposition_g_day<0:
        raise EnergyRequirementError('BW >0, age >=0 and total protein deposition >=0 required')
    n=broiler_ne_maintenance_kcal_kg_bw075_day(age_day,environmental_temperature_c)
    nem_total=n['nem_kcal_kg_bw075_day']*(body_weight_kg**0.75)
    erp=5.66*protein_deposition_g_day
    erl=9.37*lipid_deposition_g_day
    total=nem_total+erp+erl
    if total<0:raise EnergyRequirementError('computed NE intake requirement is negative; check tissue deposition inputs')
    return {'system':'NE','requirement_kcal_bird_day':total,'requirement_mj_bird_day':total*4.184/1000,
            'maintenance_kcal_day':nem_total,'protein_retention_kcal_day':erp,'lipid_retention_kcal_day':erl,'protein_deposition_g_day':protein_deposition_g_day,
            'critical_temperature_c':n['critical_temperature_c'],'source_id':'SAKOMURA_2026_EQ7_EQ11_EQ12',
            'source_locator':'Eq.7, Eq.11–12 and Table 4 note p.240',
            'evidence_class':'FACTORIAL_RESEARCH_MODEL','production_eligible':False}
