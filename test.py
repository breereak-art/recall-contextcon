import unittest,tempfile,os,subprocess,json,sys,uuid
from concurrent.futures import ThreadPoolExecutor
from engine import run,connect,affected
tmp=tempfile.TemporaryDirectory()
os.environ.pop('RECALL_MCP',None)
os.environ.pop("RECALL_REST",None)
os.environ['RECALL_DB']=tmp.name+'/test.db'
def worker(r,op,key=None):
    return json.loads(subprocess.check_output([sys.executable,'app.py','worker'],input=json.dumps(dict(r=r,op=op,key=key or op)).encode()))
class Test(unittest.TestCase):
    def test_restart(self):
        for mode in ('correction','future'):
            for op in ['support','queue',mode,'dispatch','approve','agent']:
                s=worker(mode,op)
            self.assertIn('escalate without',s['events'][-1]['msg'])
            self.assertEqual(len({x['pid'] for x in s['events']}),6)
            self.assertEqual(connect().execute('select count(*) from refunds where run=?',(mode,)).fetchone()[0],1 if mode=='correction' else 2)
            self.assertEqual(worker(mode,'dispatch')['stage'],4)
            with self.assertRaises(ValueError): run(mode,'agent','dispatch')
            print(mode,s['latency'],'ms to dispatch,',s['tokens'],'whitespace tokens')
    def test_race(self):
        def attempt(op):
            try: return run(r,op,uuid.uuid4().hex)
            except ValueError: return None
        for j in range(50):
            r='race'+str(j)
            for op in ['support','queue']:run(r,op,op)
            with ThreadPoolExecutor(6) as pool:
                list(pool.map(attempt,['dispatch','correction']+['dispatch']*4))
            if run(r,'state','read')['stage']==3: attempt('dispatch')
            self.assertEqual(connect().execute('select ticket from refunds where run=?',(r,)).fetchall(),[('B42',)])
        print('50 races, 0 stale commits, 50 unaffected refunds')
    def test_labels(self):
        rows=[
        ('refund',24,1,1,'correction',1),('refund',15,1,1,'correction',1),
        ('refund',14,1,1,'correction',0),('refund',8,1,1,'correction',0),
        ('refund',24,1,1,'future',0),('refund',24,2,1,'future',1),
        ('warranty',75,1,1,'correction',0),('refund',30,1,0,'correction',0)]
        tp=fp=fn=0
        for kind,days,issued,active,mode,label in rows:
            pred=affected(locals(),mode,14)
            tp+=int(pred and label)
            fp+=int(pred and not label)
            fn+=int(not pred and label)
        print('8 fixtures · precision',tp/(tp+fp),'recall',tp/(tp+fn))
        self.assertEqual((tp,fp,fn),(3,0,0))
if __name__=='__main__':unittest.main()
