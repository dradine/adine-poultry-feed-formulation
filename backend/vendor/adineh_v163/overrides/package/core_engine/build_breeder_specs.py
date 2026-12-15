from pathlib import Path
import csv
R=Path(__file__).parent
rows=[]
TOTAL_AA_IDS={"TOTAL_LYS","TOTAL_MET","TOTAL_MET_CYS","TOTAL_VAL","TOTAL_ILE","TOTAL_ARG","TOTAL_TRP","TOTAL_THR","TOTAL_LEU"}
def semantic_metadata(row):
    nutrient=row.get("nutrient_id",""); raw=row.get("nutrient_system",""); basis=row.get("basis",""); product=row.get("strain_product_id","")
    if nutrient.startswith("SID_"): digestibility="SID"
    elif nutrient.startswith("DIG_"): digestibility="digestible_unspecified"
    elif nutrient in TOTAL_AA_IDS: digestibility="total"
    elif nutrient=="AVAILABLE_P": digestibility="available_classical" if raw=="CLASSICAL_AVAILABLE_P" else "available_hubbard_unspecified" if product=="HUBBARD_EFFICIENCY_PLUS" else "available_cobb_unspecified" if product in {"COBB_500","COBB_700"} else "available_unspecified"
    else: digestibility="not_applicable"
    energy="not_applicable"
    if nutrient in {"ME","AMEN"}: energy={"ME":"ME","ME_WPSA":"ME_WPSA","ME_UNSPECIFIED":"ME_UNSPECIFIED","AME":"AME","AME_NIRS_REPORTED":"AME_NIRS_REPORTED","AMEn":"AMEn","AMEn_BROILER":"AMEn_BROILER"}.get(raw,"not_applicable")
    normalization="ME" if basis=="per 1000 kcal ME" else "none"
    ratio="DIGESTIBLE_LYSINE" if basis=="ratio_to_digestible_lysine" else "CRUDE_PROTEIN" if basis=="kcal/kg per % CP" else "none"
    return {"digestibility_system":digestibility,"energy_system":energy,"energy_normalization_system":normalization,"ratio_reference_system":ratio}
def add(product,source,version,market,phase,age,nutrient,value,unit,basis,system,kind='MINIMUM',notes=''):
    if source in ('AVIAGEN_ROSS_2022','AVIAGEN_ARBOR_ACRES_2022'):
        page={'<2.0kg':'PDF p.3, Table 1','2.0-3.5kg':'PDF p.4, Table 2','>3.5kg':'PDF p.5, Table 3'}[market]
    elif source=='COBB_500_2022':
        page='PDF p.10, Table 10 Supplementary Vitamins and Trace Elements' if market=='ALL_MARKETS' else ('PDF pp.7-8, Recommended Nutrient Levels for Medium and Large Broilers' if market=='MEDIUM_LARGE' else 'PDF pp.9-10, Recommended Nutrient Levels for Small Broilers')
    elif source=='COBB_700_2024':
        page='PDF p.8, Supplementary Levels of Vitamins and Trace Minerals' if age=='Supplement Table 8' else ('PDF p.9, Balanced Digestible Amino Acid Ratios' if nutrient.endswith('_RATIO') else 'PDF p.7, Cobb700 Broiler Nutrient Recommendations')
    else: page='PDF p.8, Section 5.2 Nutrient Recommendations'
    row=dict(strain_product_id=product,source_id=source,source_version=version,source_locator=page,market_weight_class=market,phase=phase,age_days=age,nutrient_id=nutrient,value=value,unit=unit,basis=basis,nutrient_system=system)
    row.update(semantic_metadata(row))
    row.update(constraint_type=kind,notes=notes)
    rows.append(row)
# Aviagen Ross / Arbor Acres 2022 nutrition tables. Same 2022 numbers, separate product/source IDs.
phases={
 'STARTER':('0-10',2975,[1.32,1.00,.55,.88,1.00,.88,1.40,.21,1.45],.95,.50),
 'GROWER':('11-24',3050,[1.18,.92,.51,.79,.91,.80,1.27,.19,1.30],.75,.42),
 'FINISHER1':('25-39',3100,[1.08,.86,.48,.72,.84,.75,1.17,.17,1.19],.65,.36),
 'FINISHER2':('40-51',3125,[1.02,.82,.45,.68,.80,.70,1.12,.16,1.12],.60,.34),
 'FINISHER3':('52-market',3150,[.96,.77,.42,.64,.77,.67,1.08,.15,1.06],.55,.32),
}
aminos=['SID_LYS','SID_MET_CYS','SID_MET','SID_THR','SID_VAL','SID_ILE','SID_ARG','SID_TRP','SID_LEU']
for product,source in [('ROSS_BROILER_2022','AVIAGEN_ROSS_2022'),('ARBOR_ACRES_BROILER_2022','AVIAGEN_ARBOR_ACRES_2022')]:
 for market,phase_names in [('<2.0kg',['STARTER','GROWER','FINISHER1']),('2.0-3.5kg',['STARTER','GROWER','FINISHER1','FINISHER2']),('>3.5kg',['STARTER','GROWER','FINISHER1','FINISHER2','FINISHER3'])]:
  for pn in phase_names:
   age,me,aa,ca,avp=phases[pn]
   if market=='<2.0kg' and pn=='FINISHER1': age='25-market'  # Table 1 finisher is 25-market, not 25-39
   if market=='2.0-3.5kg' and pn=='FINISHER2': age='40-market'
   add(product,source,'2022',market,pn,age,'ME',me,'kcal/kg','as-fed','ME_WPSA','TARGET')
   for n,v in zip(aminos,aa):add(product,source,'2022',market,pn,age,n,v,'%','as-fed','SID','MINIMUM','Aviagen text describes SID assays; do not convert to total AA')
   cp={'STARTER':23.0,'GROWER':21.5,'FINISHER1':19.5,'FINISHER2':18.0,'FINISHER3':17.0}[pn]
   add(product,source,'2022',market,pn,age,'CRUDE_PROTEIN',cp,'%','as-fed','NA','MONITOR','Not a requirement per se; source says levels achievable in corn/wheat/SBM diets')
   add(product,source,'2022',market,pn,age,'TOTAL_CA',ca,'%','as-fed','NA')
   add(product,source,'2022',market,pn,age,'AVAILABLE_P',avp,'%','as-fed','CLASSICAL_AVAILABLE_P','MINIMUM','Classical P availability system; not digestible P')
   for n,v in [('MG',(0.05,0.30)),('NA',(0.18,0.23)),('CL',(0.18,0.23)),('K',(0.60,0.90))]:
    add(product,source,'2022',market,pn,age,n,f'{v[0]}-{v[1]}','%','as-fed','NA','RANGE')
   for n,v in [('CU',16),('I',1.25),('FE',20),('MN',120),('SE',.30),('ZN',120)]:add(product,source,'2022',market,pn,age,'ADDED_'+n,v,'mg/kg feed','as-fed','NA','ADDED_MICRONUTRIENT')
   vit={'VIT_A':{'STARTER':13000,'GROWER':11000,'FINISHER1':10000,'FINISHER2':10000,'FINISHER3':10000},'VIT_D3':{'STARTER':5000,'GROWER':4500,'FINISHER1':4000,'FINISHER2':4000,'FINISHER3':4000},'VIT_E':{'STARTER':80,'GROWER':65,'FINISHER1':55,'FINISHER2':55,'FINISHER3':55},'VIT_K':{'STARTER':4,'GROWER':3.6,'FINISHER1':3.2,'FINISHER2':3.2,'FINISHER3':3.2},'B1':{'STARTER':5,'GROWER':4,'FINISHER1':3,'FINISHER2':3,'FINISHER3':3},'B2':{'STARTER':9,'GROWER':8,'FINISHER1':7,'FINISHER2':7,'FINISHER3':7},'NIACIN':{'STARTER':70,'GROWER':65,'FINISHER1':50,'FINISHER2':50,'FINISHER3':50},'PANTOTHENIC':{'STARTER':25,'GROWER':20,'FINISHER1':15,'FINISHER2':15,'FINISHER3':15},'B6':{'STARTER':5,'GROWER':4,'FINISHER1':3,'FINISHER2':3,'FINISHER3':3},'BIOTIN':{'STARTER':.35,'GROWER':.28,'FINISHER1':.22,'FINISHER2':.22,'FINISHER3':.22},'FOLIC_ACID':{'STARTER':2.5,'GROWER':2,'FINISHER1':1.8,'FINISHER2':1.8,'FINISHER3':1.8},'B12':{'STARTER':.02,'GROWER':.018,'FINISHER1':.016,'FINISHER2':.016,'FINISHER3':.016}}
   units={'VIT_A':'IU/kg','VIT_D3':'IU/kg','VIT_E':'IU/kg'}
   for n,vals in vit.items():add(product,source,'2022',market,pn,age,'ADDED_'+n,vals[pn],units.get(n,'mg/kg'),'as-fed','NA','ADDED_VITAMIN')
   chol={'STARTER':1700,'GROWER':1600,'FINISHER1':1500,'FINISHER2':1450,'FINISHER3':1450}[pn]
   add(product,source,'2022',market,pn,age,'CHOLINE',chol,'mg/kg feed','as-fed','NA','MINIMUM')
   lin={'STARTER':1.25,'GROWER':1.20,'FINISHER1':1.00,'FINISHER2':1.00,'FINISHER3':1.00}[pn]
   add(product,source,'2022',market,pn,age,'LINOLEIC_ACID',lin,'%','as-fed','NA','MINIMUM')
# Cobb500 medium/large broilers, source table 8; AMEn basis.
cobb_phases=[('STARTER','0-12',2900,[1.26,.48,.94,.21,.86,1.36,.96,.81,1.39],(21,22),.96,.58),('GROWER1','13-28',2950,[1.16,.47,.88,.18,.78,1.25,.88,.75,1.28],(19,20),.80,.40),('GROWER2','29-39',3050,[1.06,.44,.82,.19,.70,1.16,.81,.69,1.17],(18,19),.74,.37),('FINISHER1','40-49',3100,[.96,.40,.74,.17,.62,1.05,.74,.63,1.06],(17,18),.72,.36),('FINISHER2','>50',3150,[.86,.35,.66,.15,.56,.95,.67,.57,.95],(17,18),.68,.34)]
for pn,age,me,aa,cp,ca,avp in cobb_phases:
 add('COBB_500','COBB_500_2022','2022','MEDIUM_LARGE',pn,age,'AMEN',me,'kcal/kg','as-fed','AMEn','TARGET')
 for n,v in zip(['DIG_LYS','DIG_MET','DIG_MET_CYS','DIG_TRP','DIG_THR','DIG_ARG','DIG_VAL','DIG_ILE','DIG_LEU'],aa):add('COBB_500','COBB_500_2022','2022','MEDIUM_LARGE',pn,age,n,v,'%','as-fed','DIGESTIBLE_UNSPECIFIED','MINIMUM')
 add('COBB_500','COBB_500_2022','2022','MEDIUM_LARGE',pn,age,'CRUDE_PROTEIN',f'{cp[0]}-{cp[1]}','%','as-fed','NA','RANGE')
 add('COBB_500','COBB_500_2022','2022','MEDIUM_LARGE',pn,age,'TOTAL_CA',ca,'%','as-fed','NA')
 add('COBB_500','COBB_500_2022','2022','MEDIUM_LARGE',pn,age,'AVAILABLE_P',avp,'%','as-fed','AVAILABLE_P_UNSPECIFIED','MINIMUM','Cobb supplement does not identify a classical availability system; do not infer one')
 for n,v in [('NA','0.16-0.23'),('CL','0.16-0.30'),('K','0.60-0.95')]:add('COBB_500','COBB_500_2022','2022','MEDIUM_LARGE',pn,age,n,v,'%','as-fed','NA','RANGE')
 lin=[1.20,1.20,1.00,1.00,1.00][['STARTER','GROWER1','GROWER2','FINISHER1','FINISHER2'].index(pn)]
 add('COBB_500','COBB_500_2022','2022','MEDIUM_LARGE',pn,age,'LINOLEIC_ACID',lin,'%','as-fed','NA','MINIMUM')
# Cobb500 small-bird market values, keep as distinct target class.
small=[('STARTER','0-8',2900,[1.26,.48,.94,.21,.86,1.36,.96,.81,1.39],(21,22),.96,.54),('GROWER1','9-18',2950,[1.16,.47,.88,.18,.78,1.25,.88,.75,1.28],(19,20),.80,.40),('GROWER2','19-28',3020,[1.08,.44,.83,.19,.71,1.18,.82,.70,1.19],(18,19),.74,.37),('FINISHER','>29',3100,[1.04,.43,.80,.18,.67,1.13,.80,.69,1.14],(17,18),.72,.36)]
for pn,age,me,aa,cp,ca,avp in small:
 add('COBB_500','COBB_500_2022','2022','SMALL',pn,age,'AMEN',me,'kcal/kg','as-fed','AMEn','TARGET')
 for n,v in zip(['DIG_LYS','DIG_MET','DIG_MET_CYS','DIG_TRP','DIG_THR','DIG_ARG','DIG_VAL','DIG_ILE','DIG_LEU'],aa):add('COBB_500','COBB_500_2022','2022','SMALL',pn,age,n,v,'%','as-fed','DIGESTIBLE_UNSPECIFIED','MINIMUM')
 add('COBB_500','COBB_500_2022','2022','SMALL',pn,age,'CRUDE_PROTEIN',f'{cp[0]}-{cp[1]}','%','as-fed','NA','RANGE')
 add('COBB_500','COBB_500_2022','2022','SMALL',pn,age,'TOTAL_CA',ca,'%','as-fed','NA')
 add('COBB_500','COBB_500_2022','2022','SMALL',pn,age,'AVAILABLE_P',avp,'%','as-fed','AVAILABLE_P_UNSPECIFIED','MINIMUM','Cobb supplement does not identify a classical availability system; do not infer one')
 for n,v in [('NA','0.16-0.23'),('CL','0.16-0.30'),('K','0.60-0.95')]:add('COBB_500','COBB_500_2022','2022','SMALL',pn,age,n,v,'%','as-fed','NA','RANGE')
 lin=[1.20,1.20,1.00,1.00][['STARTER','GROWER1','GROWER2','FINISHER'].index(pn)]
 add('COBB_500','COBB_500_2022','2022','SMALL',pn,age,'LINOLEIC_ACID',lin,'%','as-fed','NA','MINIMUM')
# Cobb500 supplementary vitamin/trace premix values from Table 10, converted from per-tonne to per-kg feed.
cobb_supp={
 'ADDED_VIT_A':('IU/kg feed',{'STARTER':'10000-13000','GROWER_ANY':'10000','FINISHER_ANY':'10000'}),
 'ADDED_VIT_D3':('IU/kg feed',{'STARTER':5000,'GROWER_ANY':5000,'FINISHER_ANY':5000}),
 'ADDED_VIT_E':('IU/kg feed',{'STARTER':80,'GROWER_ANY':50,'FINISHER_ANY':50}),
 'ADDED_VIT_K':('mg/kg feed',{'STARTER':3,'GROWER_ANY':3,'FINISHER_ANY':3}),
 'ADDED_B1':('mg/kg feed',{'STARTER':3,'GROWER_ANY':2,'FINISHER_ANY':2}),
 'ADDED_B2':('mg/kg feed',{'STARTER':9,'GROWER_ANY':8,'FINISHER_ANY':6}),
 'ADDED_B6':('mg/kg feed',{'STARTER':4,'GROWER_ANY':3,'FINISHER_ANY':3}),
 'ADDED_B12':('mg/kg feed',{'STARTER':.02,'GROWER_ANY':.015,'FINISHER_ANY':.015}),
 'ADDED_BIOTIN_MAIZE':('mg/kg feed',{'STARTER':.15,'GROWER_ANY':.12,'FINISHER_ANY':.12}),
 'ADDED_BIOTIN_WHEAT':('mg/kg feed',{'STARTER':.20,'GROWER_ANY':.18,'FINISHER_ANY':.18}),
 'ADDED_CHOLINE':('mg/kg feed',{'STARTER':500,'GROWER_ANY':400,'FINISHER_ANY':350}),
 'ADDED_FOLIC_ACID':('mg/kg feed',{'STARTER':2,'GROWER_ANY':2,'FINISHER_ANY':1.5}),
 'ADDED_NICOTINIC_ACID':('mg/kg feed',{'STARTER':60,'GROWER_ANY':50,'FINISHER_ANY':50}),
 'ADDED_PANTOTHENIC':('mg/kg feed',{'STARTER':15,'GROWER_ANY':12,'FINISHER_ANY':10}),
 'ADDED_MN':('mg/kg feed',{'STARTER':100,'GROWER_ANY':100,'FINISHER_ANY':100}),
 'ADDED_ZN':('mg/kg feed',{'STARTER':100,'GROWER_ANY':100,'FINISHER_ANY':100}),
 'ADDED_FE':('mg/kg feed',{'STARTER':40,'GROWER_ANY':40,'FINISHER_ANY':40}),
 'ADDED_CU':('mg/kg feed',{'STARTER':15,'GROWER_ANY':15,'FINISHER_ANY':15}),
 'ADDED_I':('mg/kg feed',{'STARTER':1,'GROWER_ANY':1,'FINISHER_ANY':1}),
 'ADDED_SE':('mg/kg feed',{'STARTER':.35,'GROWER_ANY':.35,'FINISHER_ANY':.35})}
for nutrient,(unit,values) in cobb_supp.items():
    for phase,val in values.items():
        add('COBB_500','COBB_500_2022','2022','ALL_MARKETS',phase,'Supplement Table 10',nutrient,val,unit,'as-fed','NA','ADDED_MICRONUTRIENT','Converted from per-tonne premix recommendation; source says levels vary with source/supplier; do not treat as legal maximum')


# Cobb700, official Cobb700 Broiler Performance & Nutrition Supplement (2024 cited copy).
# The supplement explicitly identifies AMEn and SID AA assays; available-P system is unspecified.
cobb700_phases=[
 ('STARTER','0-14',2977,21,[1.26,.50,.94,.21,.86,1.32,.93,.83],.94,.47,'0.15-0.24','0.15-0.28',.60,1.00),
 ('GROWER','15-27',3032,20,[1.16,.46,.87,.19,.79,1.22,.87,.78],.84,.42,'0.15-0.24','0.15-0.28',.60,1.00),
 ('FINISHER1','28-38',3131,19,[1.08,.43,.83,.17,.73,1.13,.83,.72],.74,.37,'0.15-0.24','0.15-0.28',.60,1.00),
 ('FINISHER2','39-51',3164,18,[1.00,.42,.78,.17,.69,1.05,.78,.68],.72,.36,'0.15-0.24','0.15-0.28',.60,1.00),
 ('FINISHER3','>52',3197,17,[.94,.40,.74,.17,.65,.99,.73,.64],.70,.35,'0.15-0.24','0.15-0.28',.60,1.00),
]
cobb700_aa=['SID_LYS','SID_MET','SID_MET_CYS','SID_TRP','SID_THR','SID_ARG','SID_VAL','SID_ILE']
cobb700_ratios=[
 [100,40,75,16,68,105,74,66],
 [100,40,77,16,68,105,77,67],
 [100,42,78,17,69,105,78,68],
 [100,43,79,18,69,105,78,68],
 [100,40,75,16,68,105,75,67],
]
for i,(pn,age,me,cp,aa,ca,avp,na,cl,k,lin) in enumerate(cobb700_phases):
    add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',pn,age,'AMEN',me,'kcal/kg','as-fed','AMEn','TARGET')
    add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',pn,age,'CRUDE_PROTEIN',cp,'%','as-fed','NA','TARGET')
    for nutrient,value in zip(cobb700_aa,aa):
        add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',pn,age,nutrient,value,'%','as-fed','SID','MINIMUM')
    add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',pn,age,'TOTAL_CA',ca,'%','as-fed','NA','MINIMUM')
    add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',pn,age,'AVAILABLE_P',avp,'%','as-fed','AVAILABLE_P_UNSPECIFIED','MINIMUM','Cobb700 supplement does not identify a classical availability system; no method inferred')
    add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',pn,age,'NA',na,'%','as-fed','NA','RANGE')
    add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',pn,age,'CL',cl,'%','as-fed','NA','RANGE')
    add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',pn,age,'K',k,'%','as-fed','NA','MINIMUM')
    add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',pn,age,'LINOLEIC_ACID',lin,'%','as-fed','NA','MINIMUM')
    ratio_values=cobb700_ratios[i]
    for nutrient,value in zip(['SID_LYS_RATIO','SID_MET_RATIO','SID_MET_CYS_RATIO','SID_TRP_RATIO','SID_THR_RATIO','SID_ARG_RATIO','SID_VAL_RATIO','SID_ILE_RATIO'],ratio_values):
        add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',pn,age,nutrient,value,'%','ratio_to_digestible_lysine','SID','RATIO')

# Cobb700 supplementary vitamins and trace minerals, Table 8: per-tonne amounts converted to per-kg feed.
cobb700_supp={
 'ADDED_VIT_A':('IU/kg',[11500,10000,10000]),
 'ADDED_VIT_D3':('IU/kg',[5000,5000,5000]),
 'ADDED_VIT_E':('IU/kg',[70,70,80]),
 'ADDED_VIT_K':('mg/kg feed',[3,3,3]),
 'ADDED_B1':('mg/kg feed',[2,2,3]),
 'ADDED_B2':('mg/kg feed',[8,7,9]),
 'ADDED_NIACIN':('mg/kg feed',[50,50,60]),
 'ADDED_PANTOTHENIC':('mg/kg feed',[15,13,17]),
 'ADDED_B6':('mg/kg feed',[3,3,4]),
 'ADDED_BIOTIN_MAIZE':('mg/kg feed',[.20,.15,.25]),
 'ADDED_BIOTIN_WHEAT':('mg/kg feed',[.26,.21,.31]),
 'ADDED_FOLIC_ACID':('mg/kg feed',[2,1.5,2]),
 'ADDED_B12':('mg/kg feed',[.015,.015,.020]),
 'ADDED_CHOLINE':('mg/kg feed',[650,500,800]),
 'ADDED_MN':('mg/kg feed',[100,100,100]),
 'ADDED_ZN':('mg/kg feed',[100,100,100]),
 'ADDED_FE':('mg/kg feed',[40,40,40]),
 'ADDED_CU':('mg/kg feed',[15,15,15]),
 'ADDED_I':('mg/kg feed',[1,1,1]),
 'ADDED_SE':('mg/kg feed',[.3,.3,.3]),
}
for nutrient,(unit,values) in cobb700_supp.items():
    for phase,value in [('STARTER',values[0]),('GROWER_ANY',values[1]),('FINISHER_ANY',values[2])]:
        add('COBB_700','COBB_700_2024','2024','ALL_MARKETS',phase,'Supplement Table 8',nutrient,value,unit,'as-fed','NA','ADDED_MICRONUTRIENT','Converted from per-tonne recommendation; source notes variation by supplier and requires local legal review; not a legal maximum')

# Hubbard Efficiency Plus, 2022 guide; amino acids are paired Total/Digestible values in g/1000 kcal ME.
hub_phases=[
 ('STARTER','0-10',{'LYS':(4.69,4.23),'MET':(1.88,1.69),'MET_CYS':(3.56,3.17),'VAL':(3.65,3.21),'ILE':(3.12,2.75),'ARG':(5.04,4.44),'TRP':(.79,.68),'THR':(3.16,2.75)},(75,77),(3.27,3.43),(1.60,1.65),(.52,.75),(.52,.80),(2850,3000)),
 ('GROWER','10-22',{'LYS':(4.16,3.70),'MET':(1.70,1.52),'MET_CYS':(3.20,2.81),'VAL':(3.27,2.85),'ILE':(2.81,2.44),'ARG':(4.50,3.91),'TRP':(.69,.59),'THR':(2.81,2.44)},(66,68),(2.85,3.05),(1.45,1.50),(.50,.65),(.50,.70),(2850,3050)),
 ('FINISHER','22-end',{'LYS':(3.60,3.21),'MET':(1.51,1.35),'MET_CYS':(2.81,2.47),'VAL':(2.88,2.50),'ILE':(2.47,2.15),'ARG':(3.94,3.43),'TRP':(.63,.55),'THR':(2.47,2.15)},(59.5,62.5),(2.49,2.67),(1.23,1.31),(.48,.57),(.50,.70),(2850,3200)),
 ('FINISHER2','38-end',{'LYS':(3.41,3.00),'MET':(1.47,1.29),'MET_CYS':(2.66,2.34),'VAL':(2.72,2.37),'ILE':(2.34,2.04),'ARG':(3.72,3.24),'TRP':(.59,.51),'THR':(2.34,2.04)},(57.5,60),(2.28,2.46),(1.14,1.23),(.48,.57),(.50,.70),(2850,3200))]
for pn,age,aas,cp,ca,avp,na,cl,me in hub_phases:
    markets=['1.8-2.2kg'] if pn!='FINISHER2' else ['2.2-3.0kg']
    if pn in ('STARTER','GROWER','FINISHER'): markets=['1.8-2.2kg','2.2-3.0kg']
    for market in markets:
        # The official guide has separate age domains by market class:
        # 1.8-2.2 kg Finisher is 22-end; 2.2-3.0 kg Finisher is 22-38.
        row_age = "22-38" if pn == "FINISHER" and market == "2.2-3.0kg" else age
        add('HUBBARD_EFFICIENCY_PLUS','HUBBARD_EP_2022','2022',market,pn,row_age,'ME',f'{me[0]}-{me[1]}','kcal/kg','as-fed','ME','RANGE')
        for aa,(total,dig) in aas.items():
            add('HUBBARD_EFFICIENCY_PLUS','HUBBARD_EP_2022','2022',market,pn,row_age,'TOTAL_'+aa,total,'g/1000 kcal ME','per 1000 kcal ME','ME','RECOMMENDATION')
            add('HUBBARD_EFFICIENCY_PLUS','HUBBARD_EP_2022','2022',market,pn,row_age,'DIG_'+aa,dig,'g/1000 kcal ME','per 1000 kcal ME','ME','MINIMUM')
        for n,v in [('CRUDE_PROTEIN',cp),('TOTAL_CA',ca),('AVAILABLE_P',avp),('NA',na),('CL',cl)]:
            add('HUBBARD_EFFICIENCY_PLUS','HUBBARD_EP_2022','2022',market,pn,row_age,n,f'{v[0]}-{v[1]}','g/1000 kcal ME','per 1000 kcal ME','ME','RANGE','Convert only with selected ME density')
# Build versioned legacy breeder rows separately, then merge the Arian 1399 source extract.
import re
for row in rows:
    row['source_table'] = (re.search(r'Table (\d+)', row.get('source_locator','')).group(1)
                           if re.search(r'Table (\d+)', row.get('source_locator','')) else '')
    m = re.match(r'^(\d+)-(\d+)$', str(row.get('age_days','')))
    if m:
        row['age_min_day'], row['age_max_day'] = m.group(1), m.group(2)
    else:
        m = re.match(r'^(\d+)-(?:market|end)
generated = R/'data'/'breeder_nutrition_specs_generated.csv'
with generated.open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

arian_path = R/'data'/'arian_broiler_nutrition_1399.csv'
with arian_path.open(encoding='utf-8-sig',newline='') as f:
    arian_rows = list(csv.DictReader(f))
for row in arian_rows:
    row.update(semantic_metadata(row))
all_rows = rows + arian_rows
fields = list(rows[0].keys())
master = R/'data'/'breeder_nutrition_specs.csv'
with master.open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore')
    w.writeheader()
    for row in all_rows:
        w.writerow({k:row.get(k,'') for k in fields})
print(f'Generated {len(rows)} 2022 breeder rows + {len(arian_rows)} Arian 1399 rows = {len(all_rows)} total')
, str(row.get('age_days','')), re.I)
        if m:
            row['age_min_day'], row['age_max_day'] = m.group(1), ''
        else:
            gt = re.match(r'^>(\d+)
generated = R/'data'/'breeder_nutrition_specs_generated.csv'
with generated.open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

arian_path = R/'data'/'arian_broiler_nutrition_1399.csv'
with arian_path.open(encoding='utf-8-sig',newline='') as f:
    arian_rows = list(csv.DictReader(f))
for row in arian_rows:
    row.update(semantic_metadata(row))
all_rows = rows + arian_rows
fields = list(rows[0].keys())
master = R/'data'/'breeder_nutrition_specs.csv'
with master.open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore')
    w.writeheader()
    for row in all_rows:
        w.writerow({k:row.get(k,'') for k in fields})
print(f'Generated {len(rows)} 2022 breeder rows + {len(arian_rows)} Arian 1399 rows = {len(all_rows)} total')
, str(row.get('age_days','')).strip())
            row['age_min_day'], row['age_max_day'] = (str(int(gt.group(1)) + 1), '') if gt else ('', '')
generated = R/'data'/'breeder_nutrition_specs_generated.csv'
with generated.open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

arian_path = R/'data'/'arian_broiler_nutrition_1399.csv'
with arian_path.open(encoding='utf-8-sig',newline='') as f:
    arian_rows = list(csv.DictReader(f))
for row in arian_rows:
    row.update(semantic_metadata(row))
all_rows = rows + arian_rows
fields = list(rows[0].keys())
master = R/'data'/'breeder_nutrition_specs.csv'
with master.open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore')
    w.writeheader()
    for row in all_rows:
        w.writerow({k:row.get(k,'') for k in fields})
print(f'Generated {len(rows)} 2022 breeder rows + {len(arian_rows)} Arian 1399 rows = {len(all_rows)} total')
