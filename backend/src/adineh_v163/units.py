"""Small explicit poultry-feed unit conversion library; no implicit basis/system conversion."""
from __future__ import annotations
import math

def _finite(x):
    if not math.isfinite(x): raise ValueError('value must be finite')

def percent_to_g_per_kg(value_pct:float)->float:
    _finite(value_pct)
    if value_pct<0: raise ValueError('percent must be >=0')
    return value_pct*10.0

def g_per_kg_to_percent(value:float)->float:
    _finite(value)
    if value<0: raise ValueError('g/kg must be >=0')
    return value/10.0

def mg_per_kg_to_g_per_kg(value:float)->float:
    _finite(value)
    if value<0: raise ValueError('mg/kg must be >=0')
    return value/1000.0

def kcal_per_kg_to_mj_per_kg(value:float)->float:
    _finite(value)
    if value<0: raise ValueError('energy must be >=0')
    return value*4.184/1000.0

def as_fed_to_dm(value:float,moisture_pct:float)->float:
    _finite(value);_finite(moisture_pct)
    if value<0 or not 0<=moisture_pct<100: raise ValueError('invalid value/moisture')
    return value/(1-moisture_pct/100.0)

def dm_to_as_fed(value:float,moisture_pct:float)->float:
    _finite(value);_finite(moisture_pct)
    if value<0 or not 0<=moisture_pct<100: raise ValueError('invalid value/moisture')
    return value*(1-moisture_pct/100.0)
