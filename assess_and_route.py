#!/usr/bin/env python3
import argparse
from pathlib import Path
import pandas as pd

def estimate_soh(row):
    chem = str(row.get('chemistry', '')).upper()
    base_res = 8.0 if chem=='LFP' else 6.0
    ir_factor = (row['internal_res_mOhm']/base_res)-1.0
    soh = 1 - (row['cycles']*0.0005 + max(0, ir_factor*0.15) +
               max(0, (row['avg_temp']-25)*0.002))
    return max(0, min(1, soh))

def route_decision(soh, t=(0.80,0.65)):
    if soh>=t[0]: return "second_life"
    if soh<=t[1]: return "recycle"
    return "refurbish"

def recycling_yield_estimate(row, soh):
    chem=row['chemistry'].upper()
    pack=row['pack_mass_kg']
    frac=0.06 if chem=='LFP' else 0.085
    bm=pack*frac
    if chem=='LFP': li,co,ni=0.07,0,0
    else: li,co,ni=0.06,0.12,0.25
    rec=0.9 if soh>0.4 else 0.7
    Li=bm*li*rec; Co=bm*co*rec; Ni=bm*ni*rec
    revenue = Li*5000 + Co*30000 + Ni*20000
    return dict(black_mass_kg=round(bm,3), Li_kg=round(Li,3),
                Co_kg=round(Co,3), Ni_kg=round(Ni,3),
                expected_revenue_usd=round(revenue,2))

def process(inp,out):
    df=pd.read_csv(inp)
    rows=[]
    for _,r in df.iterrows():
        soh=estimate_soh(r)
        route=route_decision(soh)
        y=recycling_yield_estimate(r,soh)
        rows.append(dict(pack_id=r['pack_id'],soh=round(soh,3),
                         route=route, **y))
    pf=pd.DataFrame(rows)
    out.mkdir(exist_ok=True)
    pf.to_csv(out/'pack_routing_results.csv', index=False)
    (out/'pack_routing_results.json').write_text(pf.to_json(orient='records',indent=2))
    print(pf)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--input','-i',required=True)
    ap.add_argument('--out-dir','-o',default='outputs')
    a=ap.parse_args()
    process(Path(a.input), Path(a.out_dir))

if __name__=='__main__':
    main()
