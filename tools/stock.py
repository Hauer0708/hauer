"""每天從 BMW BPS 官網更新台北依鎔德 內湖的車源，寫成 stock.json"""
import hashlib,json,os,re,sys,time,uuid,datetime,urllib.request
B='https://bps.bmw.com.tw';ALIAS='yilong-dernh'
def post(path,form=None):
    b=uuid.uuid4().hex
    body=''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k,v in (form or {}).items())+f'--{b}--\r\n'
    for n in range(3):
        try:
            q=urllib.request.Request(B+path,data=body.encode(),headers={'Content-Type':'multipart/form-data; boundary='+b,'User-Agent':'hauer0708.github.io stock sync'})
            with urllib.request.urlopen(q,timeout=40) as r:return json.load(r)
        except Exception as e:
            err=e;time.sleep(5*(n+1))
    raise err
def main(out='stock.json'):
    dealer=[d['value'] for d in post('/api/searchInit')['dealer'] if d['alias']==ALIAS][0]
    rows,page=[],1
    while True:
        r=post('/api/search',dict(page=page,pagesize=15,dealer=dealer));rows+=r['data']
        if not r['hasnext']:break
        page+=1;time.sleep(1)
    rows=list({x['id']:x for x in rows}.values())
    assert len(rows)==r['totalcount'] and len(rows)>5,(len(rows),r['totalcount'])
    cars=[]
    for x in rows:
        d=post('/api/car/%d'%x['id']);time.sleep(.5)
        cars.append((x,d))
    return cars
def clean(x,d):
    s,m=x['series_name'],re.sub(r'(xDrive|sDrive|eDrive) (?=[M0-9])',r'\1',(x['model_name'] or '').strip())
    ym=lambda a,b:'%s.%02d'%(x[a],x[b]) if x.get(a) and x.get(b) else ''
    return dict(id=x['id'],no=x['no'],s=s,m=m if s.isdigit() else s+' '+m,y=x['fac_year'],f=ym('fac_year','fac_month'),l=ym('lic_year','lic_month'),
        km=int(x['mileage']),p=x['price'],cc=x['displacement'],tr=x['transmission'] or '',ty=re.sub(r'(?<=[A-Za-zé])(?=[\u4e00-\u9fff])',' ',x['model_type'] or ''),en=x['model_engine'] or '',
        kit=x['kit_name'] or '',c=(x['color_name'] or '').strip(),cg=x['color_category_name'] or '',a=x['authtype'],r=int(x['status_name']=='已預訂'),memo=(x['memo'] or '').strip(),
        eq=x['equipment'] or '',ph=[p['filename'] for p in d['photos']] or [x['photo']])
if __name__=='__main__':
    out=sys.argv[1] if len(sys.argv)>1 else 'stock.json'
    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    cars=[clean(x,d) for x,d in (json.load(open('raw.json')) if '--raw' in sys.argv else main())]
    cars.sort(key=lambda c:-c['id'])
    if os.path.exists(out):
        old=len(json.load(open(out))['cars'])
        assert len(cars)>=old*.4,f'車數從 {old} 掉到 {len(cars)}，先不更新'
    with open(out+'.tmp','w',encoding='utf-8') as f: json.dump(dict(updated=now.strftime('%Y/%m/%d %H:%M'),dealer='台北依鎔德 內湖',base=B,cars=cars),f,ensure_ascii=False,separators=(',',':'))
    os.replace(out+'.tmp',out);print(len(cars),'台')
    if os.path.exists('soon.json'):   # 官網已上架的車，自動從「即將上架」移除
        d=json.load(open('soon.json'));on={hashlib.sha256(c['no'].encode()).hexdigest()[:12] for c in cars};n=len(d['cars'])
        d['cars']=[c for c in d['cars'] if c['h'] not in on]
        if len(d['cars'])!=n:json.dump(d,open('soon.json','w'),ensure_ascii=False,indent=0)
