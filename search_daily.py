"""Trigger and verify one daily public edition. Search data stays on the Seller Tally server."""
import hashlib, hmac, json, os, re, time
from urllib.request import Request, build_opener
from publish import NoRedirect, SITE

def signed(client, path, purpose):
    body=json.dumps({'ts':int(time.time()),'purpose':purpose},separators=(',',':'))
    key=hashlib.sha256(os.environ['TALLY_METRICS_KEY'].encode()).digest()
    signature=hmac.new(key,body.encode(),'sha256').hexdigest()
    req=Request(SITE+'/signals/'+path,json.dumps(dict(payload=body,signature=signature)).encode(),
                headers={'Content-Type':'application/json','User-Agent':'SellerTally/1.0'})
    with client.open(req,timeout=65) as res:
        return json.load(res)

def inspect_sitemap(client):
    # Only readiness flags leave the site. URL results remain in the private report.
    failed = False
    for _ in range(18):
        batch = signed(client, 'inspect', 'index-check')
        failed |= batch['failed']
        if not batch['more']:
            if failed:
                raise RuntimeError('Inspection incomplete')
            print('Daily sitemap inspection finished')
            return
    raise RuntimeError('Inspection backlog')

def run():
    client=build_opener(NoRedirect)
    data=signed(client, 'search', 'search-edition')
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
        try:
            run()
        finally:
            inspect_sitemap(build_opener(NoRedirect))
    except Exception as exc:
        raise SystemExit('Check the scheduled publication: '+type(exc).__name__) from None
