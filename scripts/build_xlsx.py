import json,gzip,re,html,sys,collections
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill
from openpyxl.utils import get_column_letter
raw=json.load(gzip.open(sys.argv[1])); date=sys.argv[2]; out=sys.argv[3]
TT=['Appropriate Use','Country Of Origin','Country Of Import','Unit Size','SAE','Oil Type','API','ACEA','JASO','ILSAC']
def clean(s):
    s=re.sub(r'<(br|/p|/li)[^>]*>','; ',s or '');s=html.unescape(re.sub(r'<[^>]+>','',s))
    s=re.sub(r'\s*;\s*(;\s*)*','; ',s).strip(' ;');s=re.sub(r'(?i)^compatible with:?\s*;?\s*','',s)
    return s[:250]
rows=[]
for p in raw:
    tg=collections.defaultdict(list)
    for t in p.get('tags') or []:
        if t.get('type') in TT: tg[t['type']].append(str(t.get('label','')).strip())
    for v in p.get('product_variants') or []:
        for d in v.get('variant_details') or []:
            pr=float(d.get('local_price') or 0);dc=float(d.get('local_discount') or 0)
            st=sum(i.get('quantity',0) for i in d.get('inventory') or [])
            rows.append([p.get('title','').strip(),(p.get('brand') or '').strip(),p.get('category') or 'Uncategorised',p.get('sub_category') or '',
              d.get('size',''),(v.get('variant_title') or '').strip(),f"{p.get('product_code')}-{v.get('variant_code')}",
              *[', '.join(tg[t]) for t in TT],clean(p.get('description')),pr,round(dc/100,4),round(pr*(1-dc/100)),st,len(v.get('images') or []),v.get('status','')])
rows.sort(key=lambda r:(r[2],r[3],r[0]))
H=['Product','Brand','Category','Subcategory','Size','Variant','Product code','Use (car/bike)','Country of origin','Country of import','Unit size tag','SAE grade','Oil type','API','ACEA','JASO','ILSAC','Compatible with (from listing)','Price (৳)','Discount %','Sale price (৳)','Stock','Images','Status','Discount (৳)','Stock value at sale price (৳)','Stock status','Price band']
wb=Workbook();ws=wb.active;ws.title='Products';ws.append(H)
for i,r in enumerate(rows,2):
    ws.append(r+[f'=S{i}-U{i}',f'=U{i}*V{i}',f'=IF(V{i}<=0,"Out of stock",IF(V{i}<=5,"Low (1-5)","In stock"))',
      f'=IF(U{i}<=0,"No price",IF(U{i}<1000,"Under 1k",IF(U{i}<3000,"1k-3k",IF(U{i}<10000,"3k-10k","10k+"))))'])
n=len(rows)+1
hf=Font(name='Arial',bold=True,color='FFFFFF');fill=PatternFill('solid',fgColor='000000');af=Font(name='Arial')
for c in ws[1]: c.font=hf;c.fill=fill
for row in ws.iter_rows(min_row=2):
    for c in row: c.font=af
for col in ['S','U','Y','Z']:
    for c in ws[col][1:]: c.number_format='#,##0;(#,##0);-'
for c in ws['T'][1:]: c.number_format='0.0%;-0.0%;-'
W=[50,14,22,22,9,12,13,13,14,14,10,9,13,9,9,8,8,45,10,9,11,7,7,8,11,14,12,10]
for i,w in enumerate(W,1): ws.column_dimensions[get_column_letter(i)].width=w
ws.freeze_panes='B2';ws.auto_filter.ref=f"A1:{get_column_letter(len(H))}{n}"
sm=wb.create_sheet('Summary',0)
def put(r,c,v,**f):
    x=sm.cell(r,c,v);x.font=Font(name='Arial',**f);return x
put(1,1,f'OilCo Bangladesh product list — snapshot {date}',bold=True,size=13)
put(2,1,'Source: oilco.com.bd public product data. Sale price = price minus listed discount. Stock value = sale price × stock. Low stock = 1–5 units. Tags (origin, SAE, API...) only where OilCo filled them in.')
r=4
def table(title,col,keys):
    global r
    put(r,1,title,bold=True,size=12);r+=1
    for j,h in enumerate([title.split(' by ')[-1].capitalize(),'Listings','In stock','Units in stock','Stock value (৳)','Avg sale price (৳)','Avg discount'],1):
        x=put(r,j,h,bold=True,color='FFFFFF');x.fill=fill
    r+=1;s0=r
    for k in keys:
        R=f'Products!${col}:${col},$A{r}'
        put(r,1,k)
        for j,f in enumerate([f'=COUNTIFS({R})',f'=COUNTIFS({R},Products!$V:$V,">0")',f'=SUMIFS(Products!$V:$V,{R})',f'=SUMIFS(Products!$Z:$Z,{R})',
            f'=IFERROR(AVERAGEIFS(Products!$U:$U,{R},Products!$U:$U,">0"),0)',f'=IFERROR(AVERAGEIFS(Products!$T:$T,{R}),0)'],2):
            x=put(r,j,f);x.number_format='0.0%;-0.0%;-' if j==7 else '#,##0;(#,##0);-'
        r+=1
    put(r,1,'Total' if len(keys)<200 else 'Total',bold=True)
    for j,c in zip(range(2,6),'BCDE'):
        x=put(r,j,f'=SUM({c}{s0}:{c}{r-1})',bold=True);x.number_format='#,##0'
    r+=3
C=collections.Counter
table('Listings by category','C',[k for k,_ in C(x[2] for x in rows).most_common()])
table('Listings by subcategory','D',[k for k,_ in C(x[3] for x in rows if x[3]).most_common(40)])
table('Top 40 brands by brand','B',[k for k,_ in C(x[1] for x in rows if x[1]).most_common(40)])
table('Listings by country of origin','I',[k for k,_ in C(x[8] for x in rows if x[8] and ',' not in x[8]).most_common(20)])
sm['A1'].font=Font(name='Arial',bold=True,size=13)
sm.column_dimensions['A'].width=34
for c in 'BCDEFG': sm.column_dimensions[c].width=16
wb.save(out)
