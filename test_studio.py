import unittest
from unittest.mock import patch, Mock
from datetime import timedelta, datetime
import publish as p
from lessons import build, START, WIB, ROOT, SHOP, TIK

class Studio(unittest.TestCase):
    def setUp(self):
        self.day=START
        self.lesson=build(START)
        self.now=datetime(2026,12,21,17,30,tzinfo=WIB)
        self.t=dict(id='t',name='@sellertallyid',service='tiktok',isDisconnected=False,isLocked=False,isQueuePaused=False)
        self.pin=dict(self.t,id='p',name='DailyLab',service='pinterest',externalLink='https://kr.pinterest.com/dailylabapps/',
                      metadata={'boards':[{'url':p.BOARD+'/', 'serviceId':'board'}]})

    def test_adaptive_content(self):
        from lessons import editorial
        import tempfile, json
        from pathlib import Path
        history=[self.lesson]
        for i in range(1,85):
            brief=build(START+timedelta(days=i),{'tiktok':'demo','pinterest':'valid'},history[-60:])
            self.assertIn('D'+str(100+i),brief['video']['caption'])
            self.assertEqual(brief['pin']['campaign'],'valid')
            self.assertNotIn(brief['pin']['description'],[p['pin']['description'] for p in history[-60:]])
            history.append(brief)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'editions').mkdir()
            (root/'daily').mkdir()
            day=START+timedelta(days=1)
            (root/'daily'/'plan.json').write_text(json.dumps({'tiktok':'live','pinterest':'demo'}))
            first=editorial(day,root)
            self.assertEqual(first['video']['code'],'L101')
            (root/'editions'/(str(day)+'.json')).write_text(json.dumps({'lesson':first}))
            (root/'daily'/'plan.json').write_text('{}')
            self.assertEqual(editorial(day,root),json.loads(json.dumps(first)))

    def test_report_matches_only_unique_sent_posts(self):
        from feedback import match
        edition={'day':str(START),'lesson':self.lesson}
        sent={'status':'sent','sentAt':'2026-12-21T01:00:00Z','text':self.lesson['pin']['description'],
              'metrics':[{'type':'impressions','value':34},{'type':'views','value':None}]}
        self.assertEqual(match('pinterest',[edition],[sent,sent]),[])
        self.assertEqual(match('pinterest',[edition],[dict(sent,status='scheduled')]),[])
        row=match('pinterest',[edition],[sent])[0]
        self.assertEqual(row['campaign'],'pinterest_id_live45_20261221')
        self.assertEqual(row['impressions'],34)
        self.assertNotIn('views',row)
        self.assertNotIn('text',row)

    def test_calendar(self):
        seen=set()
        for i in range(365):
            day=START+timedelta(days=i)
            b=build(day)
            v, pin=b['video'],b['pin']
            self.assertEqual([v['topic'],pin['topic']],[SHOP,TIK][::(-1 if i%2 else 1)])
            self.assertEqual(len(v['steps']),3)
            self.assertEqual(len(pin['steps']),4)
            self.assertTrue(len(pin['title'])<=100 and len(pin['description'])<=500 and len(pin['alt'])<=500)
            self.assertIn(day.strftime('%Y%m%d'),p.destination(pin,day))
            for value in [v['caption'],pin['description']]:
                self.assertNotIn(value,seen)
                seen.add(value)

    @patch('publish.gql')
    def test_routing(self,gql):
        by_name=dict(self.pin,metadata={'boards':[dict(name=p.BOARD_NAME,serviceId='board',url='/board/123/')]})
        ambiguous=dict(self.pin,metadata={'boards':by_name['metadata']['boards']*2})
        gql.side_effect=[{'account':{'organizations':[{'id':'o'}]}},{'channels':[by_name]}]
        self.assertEqual(p.discover()['pinterest'][1]['board'],'board')
        gql.side_effect=[{'account':{'organizations':[{'id':'o'}]}},{'channels':[ambiguous]}]
        self.assertEqual(p.discover(),{})
        for channels,expected in [([self.t,self.pin],['pinterest','tiktok']),([self.t,self.t],[]),
                ([dict(self.pin,metadata={'boards':[]})],[]),([dict(self.t,isDisconnected=True)],[]),
                ([dict(self.t,externalLink='https://www.tiktok.com/@someone')],[])]:
            gql.side_effect=[{'account':{'organizations':[{'id':'o'}]}},{'channels':channels}]
            self.assertEqual(sorted(p.discover()),expected)

    def test_publishing(self):
        launch=datetime(2026,12,21,0,10,tzinfo=WIB)
        self.assertEqual(p.schedule(START,launch)['dueAt'],'2026-12-21T12:00:00Z')
        self.assertEqual(p.schedule(START+timedelta(days=1),launch+timedelta(days=1))['dueAt'],'2026-12-22T12:00:00Z')
        prior=START-timedelta(days=1)
        self.assertEqual(p.target_day('publish',prior),START)
        self.assertEqual(p.target_day('scheduled',prior),prior)
        self.assertEqual(p.target_day('publish',START),START)
        self.assertEqual(p.schedule(START,self.now-timedelta(hours=18))['dueAt'],'2026-12-21T12:00:00Z')
        t=p.payload(self.t,self.lesson['video'],'a',self.day,self.now)
        self.assertEqual(t['dueAt'],'2026-12-21T12:00:00Z')
        self.assertEqual(t['schedulingType'],'automatic')
        self.assertEqual(t['metadata']['tiktok'],dict(isBrandOrganic=True,isBrandedContent=False,isAiGenerated=True))
        pin=p.payload(dict(self.pin,board='board'),self.lesson['pin'],'b',self.day,self.now)
        self.assertEqual(pin['metadata']['pinterest']['boardServiceId'],'board')
        self.assertIn('utm_source=pinterest',pin['metadata']['pinterest']['url'])
        self.assertEqual(p.schedule(self.day,self.now+timedelta(hours=2))['mode'],'shareNow')

    @patch('publish.call')
    def test_asset(self,call):
        call.return_value={'type':'image','id':'a','status':'ready'}
        self.assertEqual(p.upload(ROOT/'launch.json','org','image'),'a')
        self.assertEqual(call.call_args.args[3]['Tus-Resumable'],'1.0.0')
        call.return_value['status']='processing'
        with self.assertRaises(ValueError):
            p.upload(ROOT/'launch.json','org','image')

    @patch('publish.gql')
    @patch('publish.upload')
    @patch('publish.verify')
    @patch('publish.recent')
    def test_unconfirmed_never_reposted(self,recent,verify,upload,gql):
        recent.return_value=[]
        ledger=Mock(state={'delivery':{'tiktok':'submitting'}})
        args=('tiktok','org',self.t,self.day,self.lesson,ROOT,'scheduled',ledger)
        with self.assertRaises(ValueError):
            p.deliver(*args)
        upload.assert_not_called()
        gql.assert_not_called()
        recent.return_value=[dict(text=self.lesson['video']['caption'],dueAt='2026-12-21T12:00:00Z',status='scheduled',schedulingType='automatic')]
        with patch('publish.datetime',wraps=datetime) as dt:
            dt.now.return_value=self.now
            p.deliver(*args)
        ledger.mark.assert_called_once_with('tiktok','scheduled')
        gql.assert_not_called()

    @patch('publish.call')
    def test_claim_before_network_mutation(self,call):
        call.return_value={'content':{'sha':'one'}}
        l=p.Edition(START+timedelta(days=8500),self.lesson)
        l.mark('pinterest','submitting')
        l.mark('pinterest','scheduled')
        import json
        data=json.loads(call.call_args.args[2])
        self.assertEqual(data['sha'],'one')
        self.assertNotIn('secret',str(data))

if __name__=='__main__':
    unittest.main()
