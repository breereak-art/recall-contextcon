import json, sqlite3, hashlib, time, uuid, os
from contextlib import closing
from memory import transfer, backend as transport

def encode(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False).encode()

def digest(b):
    return hashlib.sha256(b).hexdigest()

def connect():
    db=sqlite3.connect(os.getenv('RECALL_DB','recall.db'),timeout=30)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,state TEXT);
    CREATE TABLE IF NOT EXISTS artifacts(hash TEXT PRIMARY KEY,body BLOB);
    CREATE TABLE IF NOT EXISTS refunds(run TEXT,ticket TEXT,cents INT,revision INT,receipt TEXT UNIQUE,PRIMARY KEY(run,ticket));
    CREATE TABLE IF NOT EXISTS requests(run TEXT,key TEXT,op TEXT,result TEXT,PRIMARY KEY(run,key));
    """)
    return db

def affected(i,mode,limit):
    return i['active'] and i['kind']=='refund' and i['days']>limit and (mode=='correction' or i['issued']>=2)

def gate(db,r,s,t,rev):
    i=s['orders'][t]
    if not (i['kind']=='refund' and i['active'] and i.get('queued')): raise ValueError()
    if rev!=i['authorized'] or i.get('hold'):
        return 'BLOCKED',f'{t} · requested v{rev}, authorized v{i["authorized"]}. No refund written.'
    receipt=uuid.uuid4().hex
    db.execute('INSERT INTO refunds VALUES(?,?,?,?,?)',(r,t,i['cents'],rev,receipt))
    i['active']=False
    return 'COMMITTED',f'{t} · mock refund USD {i["cents"]/100:.2f} · v{rev} · {receipt}'

def run(r,op,key):
    if not (isinstance(r,str) and r.isalnum() and len(r)<=48 and isinstance(key,str) and 0<len(key)<=80):
        raise ValueError()
    with closing(connect()) as db,db:
        db.execute('BEGIN IMMEDIATE')
        prior=db.execute('SELECT op,result FROM requests WHERE run=? AND key=?',(r,key)).fetchone()
        if prior:
            if prior[0]!=op: raise ValueError()
            return json.loads(prior[1])
        row=db.execute('SELECT state FROM runs WHERE id=?',(r,)).fetchone()
        backend=transport()
        s=json.loads(row[0]) if row else dict(stage=0,events=[],orders={},clause='R4 · Refunds through day 30 after delivery.',tokens=0,backend=backend)
        if op=='state': return s
        if s['backend']!=backend: raise ValueError()
        n=s['stage']
        orders=s['orders']
        def event(actor,msg):
            s['events'].append(dict(actor=actor,msg=msg,pid=os.getpid(),time=time.time()))
        if n==0 and op=='support':
            for t,k,d,c in [('A17','refund',24,8900),('B42','refund',8,4200),('W09','warranty',75,0)]:
                source=s['clause'] if k=='refund' else 'W2 · Repair defects through day 365.'
                limit=int(source.split('day ')[1].split()[0].strip('.'))
                if d<=limit:
                    trace=f'Buyer · “Day {d}. Can I get a {k}?” Support · “Yes, covered under {source[:2]}.”'
                    orders[t]=dict(kind=k,days=d,cents=c,active=True,issued=1,authorized=1,source=source,trace=trace)
                    event('Support',t+' · '+trace+' '+source)
        elif n==1 and op=='queue':
            for t,i in orders.items():
                i['queued']=1
                event('Fulfillment',f'{t} · queued {i["kind"]} v1 on support approval · dispatch pending')
        elif n==2 and op in ('correction','future'):
            s.update(mode=op,changed=time.time(),new='R4 · Refunds through day 14 after delivery. '+('Review pending exceptions. Preserve prior promises for human review.' if op=='correction' else 'Only promises issued from v2 onward.'))
            event('Policy desk',s['new'])
            for t,i in orders.items():
                if affected(i,op,14):
                    i.update(authorized=2,hold=True)
                    event('Impact',t+' · promise requires review / task paused / dispatch suspended')
        elif n==3 and op=='dispatch':
            for t in ('A17','B42'):
                event(*gate(db,r,s,t,orders[t]['queued']))
            s['latency']=round((time.time()-s['changed'])*1000)
        elif n==4 and op=='approve':
            decision='Escalate A17 for exception review. Retain the promise. No automatic denial.' if orders['A17'].get('hold') else 'Honor all existing commitments.'
            event('Reviewer',decision)
            body=encode(dict(run=r,revision=2,source=s['new'],decision=decision,trace=s['events']))
            h=digest(body)
            transfer(db,'put',h,s.setdefault('receipts',[]),body)
            s.update(hash=h,decision=decision)
        elif n==5 and op=='agent':
            body=transfer(db,'get',s['hash'],s.setdefault('receipts',[]))
            if digest(body)!=s['hash']: raise ValueError()
            a=json.loads(body)
            if a['run']!=r or a['revision']!=2: raise ValueError()
            limit=int(a['source'].split('day ')[1].split()[0])
            s['tokens']=len(body.decode().split())
            event('New support session',a['decision']+f' New ticket C88, day 24 vs {limit} days · '+('escalate without promising refund' if 24>limit else 'offer refund'))
        else: raise ValueError()
        s['stage']+=1
        raw=encode(s).decode()
        db.execute('INSERT OR REPLACE INTO runs VALUES(?,?)',(r,raw))
        db.execute('INSERT INTO requests VALUES(?,?,?,?)',(r,key,op,raw))
        return s
