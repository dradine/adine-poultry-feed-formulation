"""Compare Sakomura 2026 Table 9 with the v0.7 candidate implementation.
The literal phase midpoint interpretation is compared first. Alternative anchor
ages are diagnostic only and are not adopted as model assumptions.
"""
from pathlib import Path
import csv, json
from reference_engine_v0_7 import (
    growth_component_mass, growth_component_deposition_g_d,
    sakomura_2026_model1_candidate_mg_d, sakomura_2026_model2_candidate_mg_d,
)
ROOT=Path(__file__).resolve().parents[1]
REF_DIR=next(d for d in [ROOT/'references',ROOT/'06_NASEM_AND_RESEARCH',ROOT/'03_DATA_CONTRACTS'] if d.exists() and (d/'Sakomura2026_Table9_Golden.csv').exists())
GOLDEN=REF_DIR/'Sakomura2026_Table9_Golden.csv'
PARAM='COBB500'; SEX='male'
phases=[('1-7',4.0,7.0),('8-21',14.5,17.0),('22-33',27.5,30.0),('34-42',38.0,40.0)]
with GOLDEN.open(encoding='utf-8-sig',newline='') as f: golden=list(csv.DictReader(f))
results=[]
for phase,midpoint,diagnostic_age in phases:
    for age_basis,age in [('literal_midpoint',midpoint),('diagnostic_anchor_not_approved',diagnostic_age)]:
        bw=growth_component_mass(age,PARAM,SEX,'whole_body')
        bwg=growth_component_deposition_g_d(age,PARAM,SEX,'whole_body')
        bp=growth_component_mass(age,PARAM,SEX,'body_protein')
        bpd=growth_component_deposition_g_d(age,PARAM,SEX,'body_protein')
        fp=growth_component_mass(age,PARAM,SEX,'feather_protein')
        fpd=growth_component_deposition_g_d(age,PARAM,SEX,'feather_protein')
        for model in ['Model1','Model2']:
            for aa in ['Lys','Met+Cys','Thr','Val','Ile','Trp']:
                if model=='Model1':
                    m1_aa='Met_Cys' if aa=='Met+Cys' else aa
                    out=sakomura_2026_model1_candidate_mg_d(m1_aa,bw,bwg,allow_research_candidate=True)
                    calculated=out['requirement_mg_d']
                else:
                    out=sakomura_2026_model2_candidate_mg_d(aa,body_protein_kg=bp,body_protein_mature_kg=1.296,
                        feather_protein_g=fp,body_protein_deposition_g_d=bpd,feather_protein_deposition_g_d=fpd)
                    calculated=out['requirement_mg_bird_day']
                expected=float(next(r['requirement_mg_bird_day'] for r in golden if r['phase']==phase and r['model']==model and r['amino_acid']==aa))
                results.append({'phase':phase,'model':model,'amino_acid':aa,'age_basis':age_basis,'age_day':age,
                                'expected_mg_d':expected,'calculated_mg_d':calculated,
                                'percent_error':100*(calculated-expected)/expected})

out=REF_DIR/'Sakomura2026_Table9_Reproduction_v0_7.csv'
with out.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(results[0].keys()));w.writeheader();w.writerows(results)
summary={}
for basis in ['literal_midpoint','diagnostic_anchor_not_approved']:
    rows=[r for r in results if r['age_basis']==basis]
    for model in ['Model1','Model2']:
        m=[r for r in rows if r['model']==model]
        summary[f'{basis}_{model}']={'n':len(m),'mean_abs_pct_error':sum(abs(r['percent_error']) for r in m)/len(m),
            'max_abs_pct_error':max(abs(r['percent_error']) for r in m),
            'errors_over_10pct':sum(abs(r['percent_error'])>10 for r in m)}
summary['decision']='OPEN: literal phase midpoint results do not reproduce Table 9 exactly; diagnostic anchor ages improve Model 2 fit but are not accepted as a correction to the paper.'
OUT_DIR=next(d for d in [ROOT/'reports',ROOT/'02_AUDIT_REGISTERS',ROOT/'04_QA'] if d.exists())
(OUT_DIR/'Sakomura2026_Table9_Reproduction_Summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
