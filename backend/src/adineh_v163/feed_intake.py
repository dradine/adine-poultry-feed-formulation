"""Feed intake accounting and energy-density-derived FI estimate; observed FI remains primary."""
from __future__ import annotations
import math

def estimate_feed_intake_from_energy(energy_requirement_kcal_bird_day:float,diet_energy_kcal_kg:float,
                                     energy_system:str='AMEn',observed_feed_intake_g_day:float|None=None)->dict:
    if energy_system not in {'AME','AMEn'}:raise ValueError('ME-based FI estimate requires AME or AMEn density; NE is separate')
    if not math.isfinite(energy_requirement_kcal_bird_day) or energy_requirement_kcal_bird_day<0:raise ValueError('energy requirement must be >=0')
    if not math.isfinite(diet_energy_kcal_kg) or diet_energy_kcal_kg<=0:raise ValueError('diet energy density must be >0')
    predicted_kg=energy_requirement_kcal_bird_day/diet_energy_kcal_kg
    result={'predicted_feed_intake_g_day':predicted_kg*1000,'energy_system':energy_system,
            'source_id':'ENERGY_BALANCE_DERIVED_FI','status':'PREDICTED_NOT_OBSERVED'}
    if observed_feed_intake_g_day is not None:
        if not math.isfinite(observed_feed_intake_g_day) or observed_feed_intake_g_day<0:raise ValueError('observed FI must be >=0')
        result.update(observed_feed_intake_g_day=observed_feed_intake_g_day,
                      difference_g_day=observed_feed_intake_g_day-result['predicted_feed_intake_g_day'],
                      observed_to_predicted_ratio=None if predicted_kg==0 else observed_feed_intake_g_day/(predicted_kg*1000),
                      status='OBSERVED_AND_PREDICTED')
    return result

def daily_requirement_to_diet_percent(requirement_mg_bird_day:float,feed_intake_g_bird_day:float)->float:
    if not math.isfinite(requirement_mg_bird_day) or requirement_mg_bird_day<0:raise ValueError('requirement must be >=0')
    if not math.isfinite(feed_intake_g_bird_day) or feed_intake_g_bird_day<=0:raise ValueError('FI must be >0')
    return requirement_mg_bird_day/(feed_intake_g_bird_day*10.0)
