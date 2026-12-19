"""Two published broiler factorial AA models from Sakomura et al. (2026) review.

Model 1 unit resolution: BW kg; BWG g/d; AAD mg/d (despite a source line saying g/d).
Model 2: BP and BPm kg; FP g; PD/FPD g/d; FL 0.01 per day; AAb/AAf mg/g.
These explicit interpretations are numerically/physiologically coherent, but Model 1's
underlying 2015 primary equation should still be independently confirmed before production.
"""
from __future__ import annotations
from dataclasses import dataclass
import math

PARAMS={
 'lysine':{'am_mg_kg_bw075':45,'am_mg_kg_bp073':151,'a_mg_day':-23.14,'b_mg_per_g_bwg':13.39,'aab_mg_g':75,'aaf_mg_g':18,'k':0.77},
 'methionine+cystine':{'am_mg_kg_bw075':26,'am_mg_kg_bp073':87,'a_mg_day':-8.45,'b_mg_per_g_bwg':4.58,'aab_mg_g':36,'aaf_mg_g':76,'k':0.78},
 'threonine':{'am_mg_kg_bw075':22,'am_mg_kg_bp073':76,'a_mg_day':-11.15,'b_mg_per_g_bwg':9.13,'aab_mg_g':42,'aaf_mg_g':44,'k':0.73},
 'valine':{'am_mg_kg_bw075':59,'am_mg_kg_bp073':247,'a_mg_day':-22.03,'b_mg_per_g_bwg':9.54,'aab_mg_g':44,'aaf_mg_g':60,'k':0.73},
 'isoleucine':{'am_mg_kg_bw075':32,'am_mg_kg_bp073':134,'a_mg_day':-17.62,'b_mg_per_g_bwg':7.51,'aab_mg_g':37,'aaf_mg_g':44,'k':0.69},
 'tryptophan':{'am_mg_kg_bw075':9,'am_mg_kg_bp073':37,'a_mg_day':-3.52,'b_mg_per_g_bwg':2.38,'aab_mg_g':11,'aaf_mg_g':5.4,'k':0.71},
}
class FactorialAAError(ValueError):pass

def _check(**kwargs):
    for k,v in kwargs.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
            raise FactorialAAError(f'{k} must be a finite number and >=0')

def model1_requirement_mg_day(amino_acid:str,body_weight_kg:float,body_weight_gain_g_day:float)->dict:
    _check(body_weight_kg=body_weight_kg,body_weight_gain_g_day=body_weight_gain_g_day)
    if body_weight_kg<=0:raise FactorialAAError('body weight must be >0')
    if not isinstance(amino_acid, str) or amino_acid.casefold() not in PARAMS: raise FactorialAAError(f'unsupported amino acid: {amino_acid!r}')
    p=PARAMS[amino_acid.casefold()]
    aad=p['a_mg_day']+p['b_mg_per_g_bwg']*body_weight_gain_g_day
    if aad<0:raise FactorialAAError('Model 1 predicts negative AA deposition; outside supported low-BWG domain; no clipping allowed')
    maintenance=p['am_mg_kg_bw075']*(body_weight_kg**0.75)
    growth=aad/p['k']
    return {'amino_acid':amino_acid,'model':'SAKOMURA2026_FACTORIAL_M1','maintenance_mg_day':maintenance,
            'aad_mg_day':aad,'growth_mg_day':growth,'requirement_mg_bird_day':maintenance+growth,
            'source_id':'SAKOMURA_2026_TABLE7','source_locator':'Table 7 p.242',
            'unit_interpretation':'BW kg; BWG g/day; AAD mg/day; k dimensionless',
            'evidence_class':'FACTORIAL_RESEARCH_MODEL','production_eligible':False}

def model2_requirement_mg_day(amino_acid:str,body_protein_kg:float,mature_body_protein_kg:float,
                              feather_protein_g:float,protein_deposition_g_day:float,
                              feather_protein_deposition_g_day:float,feather_loss_rate_per_day:float|None=None)->dict:
    if feather_loss_rate_per_day is None:
        raise FactorialAAError('Model 2 blocked: feather-loss rate is unresolved (0.001 vs 0.01/day); explicit research scenario required')
    _check(body_protein_kg=body_protein_kg,mature_body_protein_kg=mature_body_protein_kg,
           feather_protein_g=feather_protein_g,protein_deposition_g_day=protein_deposition_g_day,
           feather_protein_deposition_g_day=feather_protein_deposition_g_day,
           feather_loss_rate_per_day=feather_loss_rate_per_day)
    if body_protein_kg<=0 or mature_body_protein_kg<=0:raise FactorialAAError('BP and BPm must be >0 kg')
    if body_protein_kg>mature_body_protein_kg:raise FactorialAAError('BP cannot exceed BPm in this maturity formulation')
    if not isinstance(amino_acid, str) or amino_acid.casefold() not in PARAMS: raise FactorialAAError(f'unsupported amino acid: {amino_acid!r}')
    p=PARAMS[amino_acid.casefold()];u=body_protein_kg/mature_body_protein_kg
    maintenance=p['am_mg_kg_bp073']*(body_protein_kg**0.73)*u
    feather_maintenance=feather_loss_rate_per_day*feather_protein_g*p['aaf_mg_g']
    growth=(p['aab_mg_g']*protein_deposition_g_day+p['aaf_mg_g']*feather_protein_deposition_g_day)/p['k']
    return {'amino_acid':amino_acid,'model':'SAKOMURA2026_FACTORIAL_M2','maturity_fraction':u,
            'maintenance_mg_day':maintenance,'feather_maintenance_mg_day':feather_maintenance,
            'growth_mg_day':growth,'requirement_mg_bird_day':maintenance+feather_maintenance+growth,
            'source_id':'SAKOMURA_2026_TABLE6_TABLE7','source_locator':'Tables 6–7 pp.241–242',
            'unit_interpretation':'BP/BPm kg; FP g; PD/FPD g/day; FL day^-1; AAb/AAf mg/g',
            'evidence_class':'FACTORIAL_RESEARCH_MODEL','production_eligible':False}

def compare_models(m1:dict,m2:dict)->dict:
    if 'amino_acid' not in m1 or 'amino_acid' not in m2 or m1['amino_acid'].casefold()!=m2['amino_acid'].casefold():
        raise FactorialAAError('amino acid mismatch')
    a=m1['requirement_mg_bird_day'];b=m2['requirement_mg_bird_day']
    return {'amino_acid':m1['amino_acid'],'model1_mg_day':a,'model2_mg_day':b,'absolute_difference_mg_day':abs(a-b),
            'relative_difference_pct':abs(a-b)/max((a+b)/2,1e-12)*100,
            'policy':'Do not average. Compare assumptions, growth trajectory and domains; both are research estimates.'}
