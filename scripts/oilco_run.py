"""OilCo run: collect -> compare with previous snapshot -> save -> print short JSON summary.
Usage: python3 scripts/oilco_run.py  (run from repo root)"""
import json,gzip,glob,os,subprocess,sys,time,collections
D='oilco/snapshots';os.makedirs(D,exist_ok=True)
today=time.strftime('%Y-%m-%d',time.gmtime(time.time()+6*3600))
prev=sorted(f for f in glob.glob(D+'/*_raw.json.gz') if not f.startswith(f'{D}/{today}'))
new=f'{D}/{today}_raw.json.gz'
subprocess.run([sys.executable,'scripts/collect.py',f'/tmp/{today}.json.gz'],check=True,capture_output=True)
os.replace(f'/tmp/{today}_raw.json.gz',new)
def flat(f):
    out={}
    for p in json.load(gzip.open(f)):
        for v in p.get('product_variants') or []:
            for d in v.get('variant_details') or []:
                pr=float(d.get('local_price') or 0);dc=float(d.get('local_discount') or 0)
                out[f"{p.get('product_code')}-{v.get('variant_code')}|{d.get('size','')}"]=dict(t=(p.get('title') or '').strip(),b=(p.get('brand') or '').strip(),c=p.get('category') or 'Uncategorised',sc=p.get('sub_category') or '',s=sum(i.get('quantity',0) for i in d.get('inventory') or []),p=round(pr*(1-dc/100)))
    return out
N=flat(new)
if len(N)<500: print(json.dumps({'error':f'only {len(N)} listings collected; site may have changed'}));os.remove(new);sys.exit(1)
if not prev: print(json.dumps({'baseline':True,'count':len(N)}));sys.exit(0)
P=flat(prev[-1]);since=os.path.basename(prev[-1])[:10]
sold=[];rest=[];pc=[];bc=collections.Counter();bb=collections.Counter();val=0
for k,n in N.items():
    o=P.get(k)
    if not o: continue
    if n['s']<o['s']:
        q=o['s']-n['s'];sold.append((n['t'],q,q*n['p']));bc[n['c']]+=q;bb[n['b']]+=q;val+=q*n['p']
    elif n['s']>o['s']: rest.append((n['t'],n['s']-o['s']))
    if n['p'] and o['p'] and n['p']!=o['p']: pc.append((n['t'],o['p'],n['p']))
added=[N[k]['t'] for k in N if k not in P];removed=[P[k]['t'] for k in P if k not in N]
sold.sort(key=lambda x:-x[1]);rest.sort(key=lambda x:-x[1])
hist_f='oilco/history.json';hist=json.load(open(hist_f)) if os.path.exists(hist_f) else []
hist=[h for h in hist if h['date']!=today]+[{'date':today,'since':since,'units':sum(x[1] for x in sold),'value':val,'listings':len(sold)}]
json.dump(hist,open(hist_f,'w'),indent=0)
print(json.dumps({'since':since,'today':today,'listings':len(N),'units':sum(x[1] for x in sold),'value_tk':val,'sold_listings':len(sold),
 'by_category':bc.most_common(10),'by_brand':bb.most_common(8),'top':[[t,q] for t,q,_ in sold[:10]],
 'big_drops':[[t,q] for t,q,_ in sold if q>=50][:5],'restocks':len(rest),'top_restock':rest[:3],
 'price_changes':len(pc),'prices':pc[:5],'added':len(added),'added_eg':added[:3],'removed':len(removed),'removed_eg':removed[:3],'history':hist[-6:]},ensure_ascii=False))
