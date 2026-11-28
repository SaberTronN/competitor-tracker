import json,sys,time,gzip,urllib.request,concurrent.futures as cf
U="https://www.oilco.com.bd/api/get_all_products?offset=%d&brand=undefined&category=undefined&subcategory=undefined&sort=undefined&discount=undefined&tags=undefined&make=undefined"
def get(o):
    for t in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(U%o,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as r:
                d=json.load(r); return [x for y in d for x in (y if isinstance(y,list) else [y])]
        except Exception as e: err=e; time.sleep(2)
    raise err
seen={};o=0;step=21*8
with cf.ThreadPoolExecutor(4) as ex:
    while True:
        res=list(ex.map(get,range(o,o+step,21)))
        n=0
        for arr in res:
            for p in arr:
                if p and p.get('_id') and p['_id'] not in seen: seen[p['_id']]=p; n+=1
        if not any(res): break
        o+=step
        if o>20000: break
json.dump(list(seen.values()),gzip.open(sys.argv[1].replace(".json.gz","_raw.json.gz"),"wt"),separators=(",",":"))
snap={}
for p in seen.values():
    for v in p.get('product_variants') or []:
        for d in v.get('variant_details') or []:
            k=f"{p.get('product_code')}-{v.get('variant_code')}|{d.get('size','')}"
            pr=float(d.get('local_price') or 0); dc=float(d.get('local_discount') or 0)
            inv={i.get('branch_id'):i.get('quantity',0) for i in d.get('inventory') or []}
            snap[k]={'t':p.get('title','').strip(),'b':(p.get('brand') or '').strip(),'c':p.get('category'),'sc':p.get('sub_category'),'st':v.get('status'),'p':pr,'sp':round(pr*(1-dc/100)),'inv':inv}
json.dump({'date':time.strftime('%Y-%m-%d'),'items':snap},gzip.open(sys.argv[1],'wt'),separators=(',',':'))
print(len(seen),'products',len(snap),'variants')
