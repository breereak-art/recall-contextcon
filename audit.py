"""Run a local audit or consume an approved policy returned by the MCP reader."""
import os,sys,uuid,json,time,sqlite3,statistics,html
from pathlib import Path
from engine import connect,gate,encode,digest

OLD='R4 v1 | Refunds through day 30 after delivery.'
RULE='R4 v2 | Orders placed from 2026-12-01 inclusive qualify through day 14 after delivery. Earlier orders keep v1. Pause pending exceptions and review completed exceptions without paying again.'
# Expected outcomes are fixture labels, never inputs to the classifier.
CASES=[
('A','2026-11-30',24,False,'pay'),
('B','2026-12-02',24,False,'pause'),
('C','2026-12-02',24,True,'review'),
('D','2026-12-01',14,False,'pay'),
('E','2026-12-01',15,False,'pause'),
('F','2026-11-29',30,False,'pay'),
('G','2026-12-03',8,False,'pay'),
('H','2026-12-01',21,True,'review'),
('I','2026-12-02',14,True,'closed'),
('J','2026-11-30',27,True,'closed')]
def parse(rule):
    return rule.split('from ')[1].split()[0],int(rule.split('day ')[1].split()[0])

def classify(date,age,paid,cut,days):
    limit=days if date>=cut else 30
    if age>limit: return 'review' if paid else 'pause'
    return 'closed' if paid else 'pay'

def batch(folder,source,tag,live=False):
    folder=Path(folder)
    os.environ['RECALL_DB']=str(folder/'ledger.db')
    db=connect()
    db.executescript("""CREATE TABLE policy(id INTEGER PRIMARY KEY,body TEXT);
    CREATE TABLE trace(id TEXT PRIMARY KEY,body TEXT);""")
    cache={}
    rows=[]
    for cycle in range(3):
        for letter,date,age,paid,label in CASES:
            t=letter+str(cycle+1)
            i=dict(kind='refund',active=True,queued=1,authorized=1,cents=8900)
            state={'orders':{t:i}}
            prior=None
            with db:
                if paid:
                    prior=gate(db,tag,state,t,1)[1]
            rows.append((t,date,age,paid,label,state,prior))
    started=time.perf_counter_ns()
    with db: db.execute('insert into policy values(2,?)',(source,))
    for t,date,age,paid,label,state,prior in rows:
        with db:
            db.execute('BEGIN IMMEDIATE')
            start=time.perf_counter_ns()
            rule=db.execute('select body from policy where id=2').fetchone()[0]
            key=(digest(rule.encode()),date,age,paid)
            hit=key in cache
            if hit:
                result,origin=cache[key]
                steps=['version check','reuse '+origin,'enforce']
            else:
                result=classify(date,age,paid,*parse(rule))
                origin=t
                cache[key]=(result,t)
                steps=['version check','parse clause','compare dates and age','enforce']
            i=state['orders'][t]
            if result=='pause': i.update(authorized=2,hold=True)
            if paid:
                status='REVIEW' if result=='review' else 'CLOSED'
                receipt=prior
            else:
                status,receipt=gate(db,tag,state,t,1)
            count=db.execute('select count(*) from refunds where run=? and ticket=?',(tag,t)).fetchone()[0]
            elapsed=(time.perf_counter_ns()-start)/1000
            cut,days=parse(rule)
            explanation=(f'Ordered {date}, before {cut}. The 30-day promise stands.' if date<cut else
                f'Ordered {date}, covered by v2. Day {age} '+('exceeds' if age>days else 'is within')+f' the {days}-day limit.')
            meaning={'review':'Already paid. Send for review, without another payout.',
                     'pause':'Stop the queued refund. Preserve the promise for human review.',
                     'pay':'Honor the promise and pay once.','closed':'Already paid correctly. Leave it closed.'}
            record=dict(ticket=t,ordered=date,age=age,paid_before=paid,expected=label,actual=result,
                buyer=f'Can I get a refund on day {age}?',support='Yes, within 30 days.',original=OLD,
                queue='Fulfillment queued USD 89 under v1',source=rule,reason=explanation+' '+meaning[result],
                steps=steps,origin=origin,repeat=hit,status=status,receipt=receipt,payouts=count,
                latency_us=elapsed,offset_ms=(time.perf_counter_ns()-started)/1e6,
                context_words=len((OLD+' '+rule).split()) if not hit else len((origin+' '+result).split()),
                model_tokens=0,worker=os.getpid(),run=tag)
            db.execute('insert into trace values(?,?)',(t,json.dumps(record)))
    elapsed=(time.perf_counter_ns()-started)/1e6
    decisions=[json.loads(x[0]) for x in db.execute('select body from trace order by rowid')]
    db.close()
    doc=dict(mode='Meko context + local ledger' if live else 'LOCAL ONLY · synthetic tickets',run=tag,
             sweep_ms=elapsed,decisions=decisions)
    (folder/'traces.json').write_bytes(encode(doc))
    report(folder)
    return doc

def report(folder):
    doc=json.loads((folder/'traces.json').read_text())
    data=doc['decisions']
    def valid(d):
        return d['expected']==d['actual'] and d['payouts']==int(d['expected']!='pause') and d['status']==dict(pay='COMMITTED',pause='BLOCKED',review='REVIEW',closed='CLOSED')[d['expected']]
    if len(data)!=30 or not all(map(valid,data)):raise ValueError('Unexpected ledger disposition')
    out=['''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>RECALL · Decision audit</title><style>body{background:#f4f5f0;color:#173c35;max-width:920px;margin:30px auto;padding:0 4%;font:16px/1.55 system-ui;overflow-wrap:anywhere}
article,details{background:white;padding:18px;border-radius:14px;margin:12px 0}summary{cursor:pointer;font-weight:bold}b{color:#167352}code{font-size:13px}h1{line-height:1.1}small{letter-spacing:1px}aside{background:#143c35;color:white;padding:20px;border-radius:16px}</style>''']
    out.append('<small>RECALL / '+html.escape(doc['mode'])+'</small><h1>Which promises changed?</h1>')
    out.append('<p>Independent benchmark run · synthetic commerce · real SQLite receipts. No customer funds or model calls.</p>')
    out.append('<aside>'+html.escape(data[0]['source'])+'</aside>')
    impact=sum(d['actual'] in ('pause','review') for d in data)
    stops=sum(d['status']=='BLOCKED' for d in data)
    out.append(f'<article><b>{len(data)} / 30 correct dispositions</b><p>{impact} exceptions · {stops} pending payouts stopped · {impact-stops} prior payouts flagged · {30-impact} unaffected cases preserved.</p>Full local sweep {doc["sweep_ms"]:.2f} ms, including ledger transactions. Excludes retrieval and human approval.</article>')
    for hit in [False,True]:
        group=[d for d in data if d['repeat']==hit]
        def avg(k): return statistics.mean(d[k] for d in group)
        out.append(f'<p>{"Repeat" if hit else "First"} · {len(group)} cases · mean {avg("latency_us"):.1f} µs · {len(group[0]["steps"])} steps · {avg("context_words"):.0f} logical context words · 0 model tokens</p>')
    if (folder/'comparison.json').exists():
        out.append('<article><h2>What changes with enforcement?</h2><p>Local rules simulation. Each baseline keeps the original queue and skips closed orders. Shared context is assumed perfect for fresh reassessments.</p>')
        for row in json.loads((folder/'comparison.json').read_text()):
            out.append('<p><b>'+html.escape(row['mode'])+'</b><br>'+str(row['existing_correct'])+'/30 existing dispositions correct · '+str(row['fresh_reassessment_correct'])+'/30 fresh assessments correct · '+str(row['stale_payouts'])+' stale payouts</p>')
        out.append('<p>These controls do not measure Meko or a model. Another system with equivalent revalidation could match the gate.</p></article>')
    out.append('<p>Timing covers local classification and execution through payout lookup, excluding commit. Repeat means exact input reuse in a local cache. Logical words count cited context, not compute or API savings.</p><h2>Explain a decision</h2>')
    out.append("""<label>Filter outcomes <select style="font:inherit;padding:8px" id="outcome">
    <option value="">All decisions</option><option>BLOCKED</option><option>REVIEW</option>
    <option>COMMITTED</option><option>CLOSED</option></select></label>
    <span id="matches" aria-live="polite">30 decisions</span> · <a href="traces.json" download>Download trace data</a>""")
    for d in data:
        e={k:html.escape(str(v)) for k,v in d.items()}
        out.append(('<details open>' if d['ticket'] in ('A1','B1','C1') else '<details>')+'''<summary>{ticket} · {status} · day {age}</summary>
<p>Buyer — {buyer}<br>Support — {support}<br>{original}<br>{queue}</p><b>{reason}</b><p>{source}</p>
<code>{receipt}<br>Payments on ledger · {payouts}<br>Worker {worker} · {steps} · {latency_us} µs</code></details>'''.format(**e))
    out.append("""<script>
    document.getElementById('outcome').onchange=function(){
      let count=0
      document.querySelectorAll('details').forEach(row=>{
        row.hidden=!!this.value && row.querySelector('summary').textContent.split(' · ')[1]!==this.value
        if(!row.hidden) count++
      })
      document.getElementById('matches').textContent=count+' decisions'
    }
    </script>""")
    (folder/'audit.html').write_text(''.join(out))

if __name__=='__main__':
    folder=Path('audit-'+uuid.uuid4().hex[:10])
    folder.mkdir()
    print(folder)
    batch(folder,RULE,folder.name)
