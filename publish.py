"""Deliver a dated edition to the two approved channels. Fail closed on ambiguous writes."""
from base64 import b64encode
from datetime import date, datetime, timedelta, timezone
import json
import os
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.parse import urlparse
from lessons import ROOT, START, SITE, WIB, VIDEO, LIVE, STREAM, FLOW

REPO = 'giraaaaaa/seller-tally-id-studio'
ACCOUNTS = {'tiktok':'sellertallyid','pinterest':'dailylabapps'}
BOARD = '/dailylabapps/seller-tally-shopee-live-tiktok-affiliate-id'
BOARD_NAME = 'Seller Tally | Shopee Live & TikTok Affiliate ID'
ORG = 'query { account { organizations { id } } }'
CHANNELS = """query Studio($id:OrganizationId!) {
 channels(input:{organizationId:$id}) { id service name externalLink isDisconnected isLocked isQueuePaused
 metadata { ... on PinterestMetadata { boards { name serviceId url } } } } }"""
RECENT = """query Recent($input:PostsInput!) {
 posts(first:50,input:$input) {edges {node {text dueAt sentAt status schedulingType externalLink}} pageInfo {hasNextPage}}}"""
CREATE = """mutation Send($input:CreatePostInput!) {
 createPost(input:$input) {__typename ... on PostActionSuccess {post {status schedulingType dueAt externalLink}}
 ... on MutationError {message}}}"""

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kw):
        return None

def encode(data):
    return b64encode(data).decode()

def call(url,key,body,extras=None,method='POST'):
    if not key:
        raise ValueError('Missing credential')
    headers={'Authorization':'Bearer '+key,'Content-Type':'application/json',**(extras or {})}
    req=Request(url,body,headers,method=method)
    with build_opener(NoRedirect).open(req,timeout=45) as r:
        return json.load(r)

def gql(query,**variables):
    result=call('https://api.buffer.com',os.getenv('BUFFER_API_KEY'),
                json.dumps(dict(query=query,variables=variables)).encode())
    if result.get('errors'):
        # Do not print API bodies, account details, credentials or private media URLs.
        code=result['errors'][0].get('extensions',{}).get('code','query')
        raise ValueError('GraphQL '+(code if code in ['FORBIDDEN','UNAUTHENTICATED','GRAPHQL_VALIDATION_FAILED'] else 'error'))
    return result['data']

def discover():
    channels=[]
    for org in gql(ORG)['account']['organizations']:
        for c in gql(CHANNELS,id=org['id'])['channels']:
            service=c['service']
            if service not in ACCOUNTS:
                continue
            handle=ACCOUNTS[service]
            parsed=urlparse(c.get('externalLink') or '')
            slug=parsed.path.strip('/').lower().lstrip('@')
            host=parsed.hostname or ''
            official = host.endswith('.'+service+'.com') or host==service+'.com'
            matches=(slug==handle and official) if slug else c['name'].lower().strip().lstrip('@')==handle
            if not matches or any(c[k] for k in ('isDisconnected','isLocked','isQueuePaused')):
                continue
            if service=='pinterest':
                boards=(c.get('metadata') or {}).get('boards') or []
                matches=[b for b in boards if urlparse(b['url']).path.rstrip('/').lower()==BOARD
                         or b.get('name')==BOARD_NAME]
                if len(matches)!=1 or not matches[0]['serviceId']:
                    print('Pinterest account found. Verify the dedicated board URL in Buffer.')
                    continue
                c['board']=matches[0]['serviceId']
            channels.append((service,org['id'],c))
    return {s:(org,c) for s,org,c in channels if sum(x[0]==s for x in channels)==1}

def upload(path,org,kind):
    body=path.read_bytes()
    if not 0<len(body)<100_000_000:
        raise ValueError('Invalid media size')
    meta='filename '+encode(path.name.encode())+',organizationId '+encode(org.encode())
    a=call('https://uploads.buffer.com/uploads',os.getenv('BUFFER_API_KEY'),body,
           {'Tus-Resumable':'1.0.0','Upload-Metadata':meta,'Upload-Length':str(len(body)),
            'Content-Type':'application/offset+octet-stream'})
    if a.get('status')!='ready' or a.get('type')!=kind or not a.get('id'):
        raise ValueError('Media unavailable')
    return a['id']

def recent(org,c):
    data=gql(RECENT,input={'organizationId':org,'filter':{'channelIds':[c['id']]}})['posts']
    if data['pageInfo']['hasNextPage']:
        # Buffer can keep years of sent posts. Restrict to a small recent window.
        since=datetime.now(timezone.utc)-timedelta(days=4)
        data=gql(RECENT,input={'organizationId':org,'filter':{'channelIds':[c['id']],
            'status':['sent','sending','scheduled','error'],'startDate':since.strftime('%Y-%m-%dT%H:%M:%SZ')}})['posts']
        if data['pageInfo']['hasNextPage']:
            raise ValueError('Ambiguous queue')
    return [e['node'] for e in data['edges']]

def destination(doc,day):
    path=doc['path']
    if path not in [VIDEO,LIVE,STREAM,FLOW]:
        raise ValueError('Unexpected destination')
    if not re.fullmatch('[a-z0-9_]+',doc.get('campaign','video')):
        raise ValueError('Invalid campaign')
    return SITE+path+('?utm_source=pinterest&utm_medium=organic_social&utm_campaign=id_'+
        doc['campaign']+'_'+day.strftime('%Y%m%d') if 'campaign' in doc else '')

def verify(url):
    with build_opener(NoRedirect).open(Request(url,headers={'User-Agent':'SellerTally/1.0'}),timeout=20) as response:
        if response.status!=200 or b'seller tally' not in response.read(100000).lower():
            raise ValueError('Destination unavailable')

def schedule(day,now,launch=False):
    due=datetime.combine(day,datetime.min.time(),tzinfo=WIB)+timedelta(hours=19)
    if launch and day==START and now.date()==START and now.hour<1:
        due=(now+timedelta(minutes=2)).replace(microsecond=0)
        return dict(mode='customScheduled',dueAt=due.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    if now < due-timedelta(minutes=3):
        return dict(mode='customScheduled', dueAt=due.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    if now >= due:
        return dict(mode='shareNow')
    raise ValueError('Too close to schedule')

def payload(c,doc,asset,day,now,launch=False):
    base=dict(channelId=c['id'],schedulingType='automatic',aiAssisted=True,
              needsApproval=False,**schedule(day,now,launch))
    if c['service']=='tiktok':
        return dict(**base,text=doc['caption'],assets=[{'video':{'id':asset}}],
                    metadata={'tiktok':dict(isBrandOrganic=True,isBrandedContent=False,isAiGenerated=True)})
    if c['service']!='pinterest':
        raise ValueError('Unknown service')
    return dict(**base,text=doc['description'],assets=[{'image':dict(id=asset,metadata={'altText':doc['alt']})}],
                metadata={'pinterest':dict(boardServiceId=c['board'],title=doc['title'],url=destination(doc,day))})

class Edition:
    # A conditional GitHub contents write is the durable lock. Never retry a createPost
    # after a timeout unless an operator has checked Buffer and cleared the claim.
    def __init__(self,day,brief):
        self.file='editions/'+day.isoformat()+'.json'
        self.url='https://api.github.com/repos/'+REPO+'/contents/'+self.file
        self.state=dict(day=str(day),lesson=brief,delivery={})
        self.sha=None
        local=ROOT/self.file
        if local.exists():
            import subprocess
            self.sha=subprocess.check_output(['git','hash-object',self.file],cwd=ROOT,text=True).strip()
            self.state=json.loads(local.read_text())
            if self.state['lesson']!=brief:
                raise ValueError('Edition changed')
    def sample(self):
        if self.sha:
            raise ValueError('Edition already exists')
        self.write('Publish Indonesian sample lesson '+self.state['day'])

    def mark(self,service,status):
        if status not in ('submitting','scheduled','sent','sending','error','unknown'):
            raise ValueError('Unexpected state')
        if self.state['delivery'].get(service)==status:
            return
        self.state['delivery'][service]=status
        self.write('Publish lesson '+self.state['day']+' · '+service+' '+status)

    def write(self,message):
        raw=(json.dumps(self.state,ensure_ascii=False,indent=2)+'\n').encode()
        body=dict(message=message,content=encode(raw),branch='main')
        if self.sha:
            body['sha']=self.sha
        result=call(self.url,os.getenv('GH_TOKEN'),json.dumps(body).encode(),method='PUT')
        self.sha=result['content']['sha']

def same_day(post,day):
    ts=post.get('dueAt') or post.get('sentAt')
    return bool(ts) and datetime.fromisoformat(ts.replace('Z','+00:00')).astimezone(WIB).date()==day

def deliver(service,org,c,day,brief,folder,mode,ledger):
    isvideo=service=='tiktok'
    doc=brief['video' if isvideo else 'pin']
    target=destination(doc,day)
    posts=recent(org,c)
    if mode=='check':
        verify(target)
        print(service,'account, queue and destination verified')
        return
    text=doc['caption' if isvideo else 'description']
    found=[p for p in posts if p['text'].split()==text.split()]
    previous=ledger.state['delivery'].get(service)
    if found:
        post=found[0]
        if not same_day(post,day) or len(found)>1:
            raise ValueError('Repeated content')
    elif previous or mode=='status':
        if previous=='sent':
            print(service,'previously sent')
            return
        raise ValueError('Inspect queue before retrying')
    else:
        if any(same_day(p,day) for p in posts) and service=='tiktok':
            raise ValueError('TikTok already has a post today')
        if any(same_day(p,day) and 'Seller Tally' in p['text'] for p in posts):
            raise ValueError('Existing edition')
        verify(target)
        if isvideo:
            verify(SITE+'/#indonesia')
        asset=upload(folder/('video.mp4' if isvideo else 'pin.png'),org,'video' if isvideo else 'image')
        data=payload(c,doc,asset,day,datetime.now(WIB),launch=mode=='publish')
        ledger.mark(service,'submitting')
        mutation=gql(CREATE,input=data)['createPost']
        if not mutation.get('post'):
            ledger.mark(service,'error')
            raise ValueError('Rejected by Buffer')
        post=mutation['post']
    status=post['status']
    if mode!='status' or (previous and status=='sent'):
        ledger.mark(service,status)
    print(service,status,post.get('dueAt') or '')
    link=post.get('externalLink') or ''
    if status=='sent' and re.fullmatch(r'https://(?:www\.)?(?:pinterest\.com/pin/\d+|tiktok\.com/@sellertallyid/video/\d+)/?',link):
        print('Published',link)
    if post.get('schedulingType')!='automatic' or status not in ('scheduled','sent','sending'):
        raise ValueError('Check posting status')
    if datetime.now(WIB)>=datetime.combine(day,datetime.min.time(),tzinfo=WIB)+timedelta(hours=20) and status!='sent':
        raise ValueError('Delivery pending')

def target_day(mode,today):
    # During launch preparation on the prior evening, never share immediately.
    if mode in ('check','publish','status') and today==START-timedelta(days=1):
        return START
    return today

def main():
    mode=os.environ['MODE']
    day=date.fromisoformat(os.environ['DAY'])
    if mode=='sample':
        from lessons import build
        Edition(START,build(START)).sample()
        print('Stored launch lesson. No social actions.')
        return
    if mode not in ('check','scheduled','publish','status') or day!=target_day(mode,datetime.now(WIB).date()):
        raise SystemExit('Invalid operation')
    if mode in ('publish','scheduled') and (day<START or os.getenv('ENABLED')!='yes'):
        raise SystemExit('Publishing disabled')
    if mode=='scheduled' and datetime.now(WIB).hour>=19:
        mode='status'
    if not os.getenv('BUFFER_API_KEY'):
        raise SystemExit('BUFFER_API_KEY is not configured')
    folder=ROOT/'daily'/str(day)
    brief=json.loads((folder/'brief.json').read_text())
    ledger=Edition(day,brief)
    accounts=discover()
    failed=[]
    for service in ACCOUNTS:
        if service not in accounts:
            print(service,'target missing, ambiguous, paused or disconnected')
            failed.append(service)
            continue
        try:
            deliver(service,*accounts[service],day,brief,folder,mode,ledger)
        except Exception as e:
            # Never emit arbitrary API error text or raw headers.
            detail=e.code if isinstance(e,HTTPError) else (str(e) if type(e)==ValueError and len(str(e))<60 else type(e).__name__)
            print(service,'incomplete:',detail)
            failed.append(service)
    if failed:
        raise SystemExit('Review '+', '.join(failed))

if __name__=='__main__':
    main()
