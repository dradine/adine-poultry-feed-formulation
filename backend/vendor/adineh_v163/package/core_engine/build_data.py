from pathlib import Path
import csv, json, openpyxl
ROOT=Path(__file__).parent
XLSX=ROOT/'data/source_reference/Adineh_NASEM2026_Reference_v0_5_5_ArchitectureReady.xlsx'
wb=openpyxl.load_workbook(XLSX,data_only=True,read_only=True)

def rows(sheet, start=1):
    ws=wb[sheet]
    return list(ws.iter_rows(min_row=start, values_only=True))

def write_csv(path, headers, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=headers);w.writeheader();w.writerows(data)

# Table 14-1: retain daily male/female columns and source scope
r=rows('NASEM_14-1_Lys',5)
h=['age_day','male_bw_g','male_me_kcal_bird_day','male_fi_g_day','male_sid_lys_pct_diet','male_sid_lys_mg_day','female_bw_g','female_me_kcal_bird_day','female_fi_g_day','female_sid_lys_pct_diet','female_sid_lys_mg_day','model_scope','pdf_page']
data=[]
for x in r:
    if x[0] is None: continue
    data.append(dict(zip(h,x[:13])))
write_csv(ROOT/'data/nasem2026/table14_1_cobb500_daily_lysine.csv',h,data)

# Table 14-2 amino acid ratios to SID lysine
r=rows('NASEM_14-2_Ratios',5); h=['amino_acid','ratio_to_sid_lys','ratio_source_or_note','source_locator']
data=[dict(zip(h,x[:4])) for x in r if x[0] and isinstance(x[1],(int,float))]
write_csv(ROOT/'data/nasem2026/table14_2_sid_aa_ratios.csv',h,data)

# Table 14-3 BW band AA levels
r=rows('NASEM_14-3_SID',5); h=['amino_acid','bw_min_g','bw_max_g','sid_pct_diet','sid_mg_bird_day','digestibility_basis','mean_me_kcal_kg_research_diet','me_unit_as_reported','evidence_note','pdf_page']
data=[dict(zip(h,x[:10])) for x in r if x[0] and isinstance(x[1],(int,float))]
write_csv(ROOT/'data/nasem2026/table14_3_sid_aa_bw_bands.csv',h,data)

# Table 14-5: normalize cell-level classes; no interpretation class collapsed
r=rows('NASEM_Table14-5_Audited',5); bands=['0-600','601-1600','1601-2800','2801-3600','gt3600']; data=[]
for x in r:
    if not x[0] or x[0] in ('Group',): continue
    classes=str(x[12] or '').split(' | '); shaded=str(x[13] or '').split(' | '); interp=str(x[14] or '').split(' | ')
    for i,b in enumerate(bands):
        val=x[3+i]
        if val is None or not isinstance(val,(int,float)): continue
        data.append({'group':x[0],'nutrient':x[1],'printed_unit':x[2],'bw_band':b,'value_per_kg_feed':val,'source_font_class':classes[i] if i<len(classes) else 'UNKNOWN','shaded_nrc1994':shaded[i] if i<len(shaded) else 'UNKNOWN','interpretation_class':interp[i] if i<len(interp) else 'UNKNOWN','pdf_page':x[9],'source_table':x[10]})
h=list(data[0].keys()) if data else []
write_csv(ROOT/'data/nasem2026/table14_5_vitamins_minerals_cell_level.csv',h,data)

# Appendix C energy estimates, keep method-specific
r=rows('NASEM_AppendixC_TableC3',5); h=['method_table','ingredient','number_studies','average_dm_pct','energy_mean_kcal_kg','sd_kcal_kg','range_kcal_kg','unit','pdf_pages','source_table','interpretation']
data=[dict(zip(h,x[:11])) for x in r if x[1] and x[0]]
write_csv(ROOT/'data/ingredient_priors/nasem_appendix_c3_energy_estimates.csv',h,data)

# NASEM Table 3-1 SID/AID digestibility means
r=rows('NASEM_Table3-1_VisualVerified',5); h=['pdf_page','ingredient','aafco_no','analyte','aid_mean_pct','aid_n','aid_sd','sid_mean_pct','sid_n','sid_sd','transcription_provenance','use_restriction']
data=[dict(zip(h,x[:12])) for x in r if x[1] and x[3]]
write_csv(ROOT/'data/ingredient_priors/nasem_table3_1_digestibility_priors.csv',h,data)

# Table 6-1 mineral-source elemental data; preserve text dashes as NULL and anomaly notes
r=rows('NASEM_Table6-1_Audited',5); h=['entry','feed_name','international_feed_no','ca_pct','p_pct','na_pct','k_pct','mg_pct','cl_pct','f_pct','s_pct','fe_mg_kg','cu_mg_kg','mn_mg_kg','source_discrepancy_use_restriction']
data=[dict(zip(h,x[:15])) for x in r if x[1] and x[0] != 'Entry']
write_csv(ROOT/'data/ingredient_priors/nasem_table6_1_mineral_sources.csv',h,data)

# Table 6-6 chronic maximum tolerable levels, explicitly not local legal limits
r=rows('NASEM_Table6-6_TolerableLevels',5); h=['element_compound','printed_value','unit_basis','species_specified','footnote','footnote_meaning_condition']
data=[dict(zip(h,x[:6])) for x in r if x[0] and x[0]!='Element/compound']
write_csv(ROOT/'data/nasem2026/table6_6_chronic_mtl_not_legal.csv',h,data)

# Parameter/domain notes
r=rows('NASEM_14-3_ModelParameters',5); h=['parameter','printed_value_equation','unit_basis','validity_domain_population','use_restriction','source']
data=[dict(zip(h,x[:6])) for x in r if x[0] and x[0]!='Parameter']
write_csv(ROOT/'data/nasem2026/table14_3_model_parameters.csv',h,data)

# Full workbook retained, source metadata
(ROOT/'data/nasem2026/source_workbook_filename.txt').write_text(XLSX.name+'\n',encoding='utf-8')
(ROOT/'data/nasem2026/extraction_metadata.json').write_text(json.dumps({
 'source_workbook':XLSX.name,'source_workbook_version':'v0.5.5 ArchitectureReady','source_reference':'NASEM 2026 Nutrient Requirements of Poultry, Tenth Revised Edition, DOI 10.17226/25395',
 'sheets':{'table14_1':'NASEM_14-1_Lys','table14_2':'NASEM_14-2_Ratios','table14_3':'NASEM_14-3_SID','table14_5':'NASEM_Table14-5_Audited','table3_1':'NASEM_Table3-1_VisualVerified','appendix_c3':'NASEM_AppendixC_TableC3','table6_1':'NASEM_Table6-1_Audited','table6_6':'NASEM_Table6-6_TolerableLevels'},
 'restrictions':['Source-specific scope preserved','NULL and dash are not zero','Table 14-5 source cell class retained','Table 6-6 chronic MTL is not Iranian legal limit','Table 3-1 digestibility records are literature priors, not lot assays','Appendix C AME/AMEn and method types are separate']},ensure_ascii=False,indent=2),encoding='utf-8')
print('Exported')
for p in (ROOT/'data').rglob('*.csv'):
 print(p.relative_to(ROOT),sum(1 for _ in p.open(encoding='utf-8-sig'))-1)


# Additional NASEM evidence/reference sheets. These are retained as source extracts,
# not silently promoted to numeric requirements.
for sheet in [
    'NASEM_Table14-6_Audited',
    'NASEM_Table14-7_Audited',
    'NASEM_Table14-4_RawPages',
    'NASEM_Table14-7_RawPages',
    'NASEM_Table5-1_VitaminConversions',
    'NASEM_Table20-2_Ingredients',
    'NASEM_Table14-7_EndpointMap',
    'NASEM_Table14-6_Anomalies',
]:
    values = rows(sheet)
    max_cols = max((len(x) for x in values), default=0)
    headers = ['source_sheet', 'source_row'] + [f'cell_{i}' for i in range(1, max_cols + 1)]
    path = ROOT/'data/nasem2026'/(
        ''.join(c.lower() if c.isalnum() else '_' for c in sheet).strip('_') + '.csv'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(headers)
        for i, row in enumerate(values, 1):
            w.writerow([sheet, i] + list(row) + [''] * (max_cols - len(row)))


# Record all additional reference-only sheets in the extraction metadata.
metadata_path = ROOT/'data/nasem2026/extraction_metadata.json'
metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
metadata['additional_reference_sheets'] = [
    'NASEM_Table14-6_Audited', 'NASEM_Table14-7_Audited',
    'NASEM_Table14-4_RawPages', 'NASEM_Table14-7_RawPages',
    'NASEM_Table5-1_VitaminConversions', 'NASEM_Table20-2_Ingredients',
    'NASEM_Table14-7_EndpointMap', 'NASEM_Table14-6_Anomalies',
]
metadata['additional_reference_policy'] = (
    'Reference/documentation extracts are retained for traceability and are not automatically '
    'promoted to operational requirement targets.'
)
metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
