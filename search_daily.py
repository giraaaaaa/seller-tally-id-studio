"""Trigger and verify one daily public edition. Search data stays on the Seller Tally server."""
import hashlib, hmac, json, os, re, time
from urllib.request import Request, build_opener
from publish import NoRedirect, SITE

def run():
    body=json.dumps({'ts':int(time.time()),'purpose':'search-edition'},separators=(',',':'))
    key=hashlib.sha256(os.environ['TALLY_METRICS_KEY'].encode()).digest()
    signature=hmac.new(key,body.encode(),'sha256').hexdigest()
    client=build_opener(NoRedirect)
    req=Request(SITE+'/signals/search',json.dumps(dict(payload=body,signature=signature)).encode(),
                headers={'Content-Type':'application/json','User-Agent':'SellerTally/1.0'})
    with client.open(req,timeout=65) as res:
        data=json.load(res)
    slug=data.get('published','')
    if not re.fullmatch('[a-z0-9-]{3,90}',slug): raise ValueError()
    root=SITE+'/id/alat-kreator/'
    url=root+slug+'/'
    def verify(link,marker):
        public=Request(link+'?v='+data['day'],headers={'User-Agent':'SellerTally/1.0'})
        with client.open(public,timeout=25) as r:
            if marker not in r.read().decode(): raise ValueError()
    verify(url,'id="work"')
    verify(root,'/id/alat-kreator/'+slug+'/')
    verify(SITE+'/sitemap.xml','<loc>'+url+'</loc>')
    print('Published tool, directory and sitemap verified',url)
    if data.get('state') not in ('pending','ok'):
        print('::warning::Search refresh needs attention. The editorial calendar remains active.')
    else:
        print('Search Console connection verified')

if __name__=='__main__':
    try:
        run()
    except Exception as exc:
        raise SystemExit('Check the scheduled publication: '+type(exc).__name__) from None
