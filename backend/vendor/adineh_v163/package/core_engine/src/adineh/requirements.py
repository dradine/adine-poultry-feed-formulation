"""Scope-restricted requirement adapters built from the project's audited NASEM 2026 extracts.

These adapters return source-specific evidence, not universal commercial targets.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import csv, math

BANDS = ((0.0,600.0,'0-600'),(600.0,1600.0,'601-1600'),(1600.0,2800.0,'1601-2800'),(2800.0,3600.0,'2801-3600'),(3600.0,float('inf'),'gt3600'))

class RequirementError(ValueError): pass
class OutOfDomain(RequirementError): pass
class ScopeMismatch(RequirementError): pass
class MissingEvidence(RequirementError): pass

@dataclass(frozen=True)
class RequirementRecord:
    nutrient: str
    value: float
    unit: str
    basis: str
    source_id: str
    source_locator: str
    population_scope: str
    confidence_class: str = 'SOURCE_REPORTED'
    notes: str = ''

class NASEM2026Requirements:
    def __init__(self, data_dir: str | Path):
        self.root=Path(data_dir)
        self.t141=self._read('table14_1_cobb500_daily_lysine.csv')
        self.t142=self._read('table14_2_sid_aa_ratios.csv')
        self.t143=self._read('table14_3_sid_aa_bw_bands.csv')
        self.t145=self._read('table14_5_vitamins_minerals_cell_level.csv')
        self.t143p=self._read('table14_3_model_parameters.csv')
        if len(self.t141) != 56 or {int(r['age_day']) for r in self.t141} != set(range(1,57)):
            raise MissingEvidence('NASEM Table 14-1 must contain one daily row for each age 1-56')
        if not self.t142 or not self.t143 or not self.t145:
            raise MissingEvidence('one or more required NASEM 2026 extraction tables are empty')

    def _read(self,name):
        with (self.root/name).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

    def cobb500_daily(self, age_day:int, sex:str) -> dict:
        """NASEM Table 14-1. Exact daily record, Cobb 500 early-developing only, days 1–56."""
        if isinstance(age_day,bool) or not isinstance(age_day,int) or age_day<1 or age_day>56: raise OutOfDomain('Table 14-1 domain is age 1–56 d')
        if not isinstance(sex, str): raise ScopeMismatch('sex must be male or female')
        sex=sex.lower()
        if sex not in {'male','female'}: raise ScopeMismatch('sex must be male or female; as-hatched is not represented')
        r=next((x for x in self.t141 if int(x['age_day'])==age_day),None)
        if not r: raise MissingEvidence('daily row missing')
        p=sex+'_'
        return {'source_id':'NASEM2026_TABLE14_1','source_locator':r['pdf_page'], 'strain_product_id':'COBB_500_EARLY_DEVELOPING',
                'sex':sex,'age_day':age_day,'body_weight_g':float(r[p+'bw_g']),
                'metabolizable_energy_kcal_bird_day':float(r[p+'me_kcal_bird_day']),
                'feed_intake_g_bird_day':float(r[p+'fi_g_day']),
                'sid_lysine_pct_diet':float(r[p+'sid_lys_pct_diet']),
                'sid_lysine_mg_bird_day':float(r[p+'sid_lys_mg_day']),
                'scope_note':'Factorial model; Cobb 500 only; early-developing broilers; source reports table 1–56 d.'}

    def sid_aa_by_bw(self, amino_acid:str, body_weight_g:float, sex:str='male') -> RequirementRecord:
        """NASEM Table 14-3: male Ross/Cobb evidence; discrete BW bands, no interpolation."""
        if not isinstance(sex, str) or sex.lower()!='male': raise ScopeMismatch('Table 14-3 evidence is male Ross/Cobb datasets; female/as-hatched inference blocked')
        if isinstance(body_weight_g,bool) or not isinstance(body_weight_g,(int,float)) or not math.isfinite(body_weight_g) or body_weight_g<=0 or body_weight_g>4300: raise OutOfDomain('Table 14-3 banded evidence domain is 0–4300 g')
        if not isinstance(amino_acid, str) or not amino_acid.strip(): raise RequirementError('amino_acid must be a non-empty string')
        row=next((r for r in self.t143 if r['amino_acid'].strip().casefold()==amino_acid.strip().casefold()
                  and float(r['bw_min_g'])<=body_weight_g<=float(r['bw_max_g'])),None)
        if not row: raise MissingEvidence(f'No NASEM 14-3 record for {amino_acid!r} in this BW band')
        return RequirementRecord(nutrient=row['amino_acid'],value=float(row['sid_mg_bird_day']),unit='mg/bird/day',basis='SID',
            source_id='NASEM2026_TABLE14_3',source_locator=row['pdf_page'],
            population_scope='Male Ross/Cobb study datasets; source table BW bands; not strain-specific commercial target',
            notes=f"SID concentration {row['sid_pct_diet']}% in the source research diet; mean research-diet ME {row['mean_me_kcal_kg_research_diet']} {row['me_unit_as_reported']}; no interpolation.")

    def sid_lys_regression(self, midpoint_bw_g:float) -> dict:
        """Published NASEM Table 14-3 footnote regressions, restricted to midpoint BW 108–4306 g."""
        if isinstance(midpoint_bw_g,bool) or not isinstance(midpoint_bw_g,(int,float)) or not math.isfinite(midpoint_bw_g) or not 108<=midpoint_bw_g<=4306: raise OutOfDomain('SID Lys regression only valid for midpoint BW 108–4306 g')
        bw=midpoint_bw_g
        pct=1.265-0.000167*bw+0.0000000178*bw*bw
        mg=328.1+0.979*bw-0.000133*bw*bw
        return {'sid_lys_pct_diet':pct,'sid_lys_mg_bird_day':mg,'body_weight_midpoint_g':bw,
                'source_id':'NASEM2026_TABLE14_3_FOOTNOTES_D_E','source_locator':'PDF p.386',
                'population_scope':'Male Ross/Cobb datasets; midpoint BW 108–4306 g; do not extrapolate'}

    def sid_aa_ratio(self, amino_acid:str) -> RequirementRecord:
        if not isinstance(amino_acid, str) or not amino_acid.strip(): raise RequirementError('amino_acid must be a non-empty string')
        r=next((x for x in self.t142 if x['amino_acid'].strip().casefold()==amino_acid.strip().casefold()),None)
        if not r: raise MissingEvidence(f'No ratio for {amino_acid}')
        return RequirementRecord(r['amino_acid'],float(r['ratio_to_sid_lys']),'ratio','SID AA / SID Lys',
            'NASEM2026_TABLE14_2',r['source_locator'],'Source-specific minimum digestible AA ratio evidence',notes=r['ratio_source_or_note'])

    def vitamin_mineral_per_kg_feed(self, nutrient:str, body_weight_g:float, allow_guidance:bool=False) -> RequirementRecord:
        """Only empirical-minimum cells by default. NRC-1994 shaded and bold-italic guidance excluded."""
        if isinstance(body_weight_g,bool) or not isinstance(body_weight_g,(int,float)) or not math.isfinite(body_weight_g) or body_weight_g<=0 or not float(body_weight_g).is_integer():
            raise OutOfDomain('Table 14-5 requires positive integer gram BW; fractional BW must be explicitly rounded by the caller')
        band=next((b for lo,hi,b in BANDS if (body_weight_g<=hi if lo==0 else body_weight_g>lo and body_weight_g<=hi)),None)
        if band is None: raise OutOfDomain('BW must be non-negative and finite')
        r=next((x for x in self.t145 if x['nutrient'].strip().casefold()==nutrient.strip().casefold() and x['bw_band']==band),None)
        if not r: raise MissingEvidence(f'No Table 14-5 value for {nutrient}')
        cls=r['interpretation_class']
        if cls!='Empirical_Minimum' and not (allow_guidance and cls=='Guidance_BoldItalic'):
            raise MissingEvidence(f'Cell excluded by evidence policy: {cls}; shaded NRC 1994 cells are never auto-selected')
        return RequirementRecord(r['nutrient'],float(r['value_per_kg_feed']),f"{r['printed_unit']}/kg feed",'per_kg_feed_as_reported',
            'NASEM2026_TABLE14_5',r['pdf_page'],'Broiler BW band; cell-level evidence class retained',cls,
            f"{r['group']}; interpretation={cls}; guidance inclusion explicitly requested={allow_guidance}")

    @staticmethod
    def daily_to_feed_concentration(value_mg_bird_day:float, feed_intake_g_bird_day:float) -> dict:
        if isinstance(value_mg_bird_day,bool) or not isinstance(value_mg_bird_day,(int,float)) or not math.isfinite(value_mg_bird_day) or value_mg_bird_day<0: raise RequirementError('daily nutrient amount must be finite and >=0')
        if isinstance(feed_intake_g_bird_day,bool) or not isinstance(feed_intake_g_bird_day,(int,float)) or not math.isfinite(feed_intake_g_bird_day) or feed_intake_g_bird_day<=0: raise RequirementError('feed intake must be finite and >0')
        mg_kg=value_mg_bird_day*1000.0/feed_intake_g_bird_day
        return {'mg_per_kg_feed':mg_kg,'g_per_kg_feed':mg_kg/1000.0,'percent_feed':mg_kg/10000.0}
