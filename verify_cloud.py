"""Explicit live check. Writes one synthetic decision artifact to the selected datapack."""
import os,subprocess,sys,json,uuid,sqlite3,getpass
if __name__=='__main__':
    if not os.getenv('MEKO_PACK'):
        os.environ['MEKO_PACK']=input('Meko test datapack UUID: ').strip()
    uuid.UUID(os.environ['MEKO_PACK'])
    if not os.getenv('MEKO_TOKEN'):
        os.environ['MEKO_TOKEN']=getpass.getpass('Meko read/write API key (hidden): ').strip()
    if not os.environ['MEKO_TOKEN']: sys.exit('Missing key')
    os.environ.pop('RECALL_MCP',None)
    os.environ['RECALL_REST']='1'
    run=uuid.uuid4().hex
    print('Run',run,flush=True)
    for op in ('support','queue','correction','dispatch','approve','agent'):
        s=json.loads(subprocess.check_output([sys.executable,'app.py','worker'],
                     input=json.dumps(dict(r=run,op=op,key=op)).encode(),timeout=35))
        if op in ('approve','agent'): print(s['receipts'][-1],flush=True)
    db=sqlite3.connect(os.getenv('RECALL_DB','recall.db'))
    payouts=db.execute('select ticket,receipt from refunds where run=?',(run,)).fetchall()
    if not (s['backend']=='Meko HTTPS' and len({x['pid'] for x in s['receipts']})==2
            and [x[0] for x in payouts]==['B42'] and any(e['actor']=='BLOCKED' for e in s['events'])
            and '24 vs 14 days · escalate without promising' in s['events'][-1]['msg']):
        sys.exit('Cloud proof incomplete')
    print('Verified',payouts,s['events'][-1]['msg'])
