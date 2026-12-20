"""Match only our ledger entries. Never put metrics, response bodies or credentials in CI logs."""
from datetime import datetime, timedelta, timezone
import json, os
from urllib.error import HTTPError
from publish import ACCOUNTS, discover, gql, call, SITE, ROOT, WIB, VIDEO, LIVE, STREAM, FLOW

FORMATS={VIDEO:'demo',LIVE:'rundown',STREAM:'live',FLOW:'valid'}
QUERY="""query Stats($input:PostsInput!){
 posts(first:50,input:$input){edges{node{text status dueAt sentAt metricsUpdatedAt metrics{type value}}}}}"""

def match(service,editions,posts):
    rows=[]
    for edition in editions:
        v=service=='tiktok'
        item=edition['lesson']['video' if v else 'pin']
        copy=item['caption' if v else 'description']
        found=[p for p in posts if p.get('status')=='sent' and (p.get('sentAt') or p.get('dueAt')) and (p['text'] or '').split()==copy.split()]
        if len(found)!=1:
            continue
        post=found[0]
        stats={x['type']:x['value'] for x in post.get('metrics') or []
               if x['type'] in ['views','impressions','clicks','saves','reactions','shares']
               and type(x['value']) in (int,float) and x['value']>=0}
        tag=item.get('code','launch') if v else 'id_'+item['campaign']+'_'+edition['day'].replace('-','')
        rows.append(dict(campaign=service+'_'+tag,kind=FORMATS[item['path']],day=edition['day'],
                         sent=post.get('sentAt') or post['dueAt'],updated=post.get('metricsUpdatedAt'),**stats))
    return rows

def collect():
    since=datetime.now(timezone.utc)-timedelta(days=29)
    editions=[json.loads(p.read_text()) for p in sorted((ROOT/'editions').glob('*.json'))[-31:]]
    rows=[]
    channels=discover()
    for service in ACCOUNTS:
        try:
            org,c=channels[service]
            data=gql(QUERY,input={'organizationId':org,'filter':{'channelIds':[c['id']]}})
            matched=match(service,editions,[e['node'] for e in data['posts']['edges']])
            if not matched:
                print(service,'diagnostic', 'empty' if not data['posts']['edges'] else
                      'sent available' if any(e['node']['status']=='sent' for e in data['posts']['edges']) else 'no sent status')
            rows.extend(matched)
            has_stats=any('views' in row or 'impressions' in row for row in matched)
            print(service, 'exposure fields available' if has_stats else
                  'matched, waiting for network metrics' if matched else 'no matching delivery yet')
        except Exception as e:
            print('::warning::'+service+' reporting unavailable '+reason(e))
    return rows

def reason(e):
    if isinstance(e,HTTPError): return 'HTTP '+str(e.code)
    if str(e) in ('GraphQL FORBIDDEN','GraphQL UNAUTHENTICATED','GraphQL GRAPHQL_VALIDATION_FAILED'): return str(e)
    return type(e).__name__

def main():
    try:
        rows=collect()
    except Exception as e:
        print('::warning::Reporting unavailable '+reason(e))
        rows=[]
    if os.getenv('MODE')=='probe': return
    try:
        response=call(SITE+'/signals/sync',os.getenv('TALLY_METRICS_KEY'),
                      json.dumps({'posts':rows}).encode())
        if response.get('accepted')!=len(rows): raise ValueError()
        picks=response['picks']
        if not isinstance(picks,dict): raise ValueError()
        choices={k:v for k,v in picks.items() if k in ACCOUNTS and v in FORMATS.values()}
        (ROOT/'daily').mkdir(exist_ok=True)
        (ROOT/'daily'/'plan.json').write_text(json.dumps(choices))
        print('Private reporting sync verified')
    except Exception as e:
        print('::warning::Feedback unavailable, using editorial rotation. '+reason(e))
        if os.getenv('MODE')=='check': raise SystemExit(1)

if __name__=='__main__':
    main()
