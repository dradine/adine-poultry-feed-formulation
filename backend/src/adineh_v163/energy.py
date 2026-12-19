"""Energy-system adapters. AME/AMEn/NE are never conflated.

The NE coefficients below are the fixed Carré et al. (2014) coefficients adopted by MsChick
(2026). Inputs must be digestible nutrient concentrations in g/kg on one declared feed basis.
"""
from __future__ import annotations
from dataclasses import dataclass
import math

NE_KJ_PER_G={'digestible_fat':32.87,'digestible_crude_protein':14.23,'digestible_starch':13.07,
             'digestible_sugars':7.61,'digestible_residue':11.07}

@dataclass(frozen=True)
class EnergySupply:
    system:str
    value:float
    unit:str
    basis:str
    source_id:str
    source_note:str

def diet_ne_from_digestible_nutrients(values_g_kg:dict[str,float],basis:str='as-fed')->EnergySupply:
    missing=set(NE_KJ_PER_G)-set(values_g_kg)
    if missing: raise ValueError(f'missing digestible nutrient terms: {sorted(missing)}')
    total=0.0
    for nutrient,coef in NE_KJ_PER_G.items():
        value=values_g_kg[nutrient]
        if not math.isfinite(value) or value<0: raise ValueError(f'{nutrient} must be finite and >=0')
        total+=value*coef
    # g/kg × kJ/g = kJ/kg; convert to MJ/kg.
    return EnergySupply('NE',total/1000.0,'MJ/kg',basis,'MSCHICK_2026_CARRE2014_COEFFICIENTS',
        'Calculated from digestible nutrients; coefficient model only, not a measured NE assay.')

def energy_intake_from_feed(feed_intake_kg_day:float,energy_density_mj_kg:float,system:str)->EnergySupply:
    if system not in {'AME','AMEn','NE'}: raise ValueError('energy system must be AME, AMEn or NE')
    if not math.isfinite(feed_intake_kg_day) or feed_intake_kg_day<0: raise ValueError('feed intake must be >=0')
    if not math.isfinite(energy_density_mj_kg) or energy_density_mj_kg<0: raise ValueError('energy density must be >=0')
    return EnergySupply(system,feed_intake_kg_day*energy_density_mj_kg,'MJ/bird/day','as-fed feed intake',
        'ADINEH_ENERGY_ACCOUNTING','Multiplication only; density must already be on the same feed basis and energy system.')
