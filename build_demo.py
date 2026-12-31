"""Build a portable, network-free walkthrough from the preserved Meko run."""
import html,json,hashlib,sys,sqlite3
from pathlib import Path
from collections import Counter
from proof import check
root=Path(__file__).resolve().parent
folder=root/'live-proof'
def read(name):return json.loads((folder/(name+'.json')).read_text())
def need(ok,label):
    if not ok:raise ValueError(label)
def esc(value):return html.escape(str(value))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def render():
    summary=check(folder)
    saved=read('complete')
    need(all(saved.get(k)==v for k,v in summary.items()),'Proof summary mismatch')
    hashes=json.loads((root/'evidence-hashes.json').read_text())
    need(all(sha(folder/name)==h for name,h in hashes.items()),'Evidence changed')
    remote=read('remote-verification')
    trace=read('traces')
    rows=trace['decisions']
    retr=read('retrieval')
    calls=[json.loads(x) for x in (folder/'calls.jsonl').read_text().splitlines()]
    hits=[x for x in calls if x['response_sha256']==retr['response_sha256'] and x['tool']=='context_search']
    need(len(hits)==1,'No unique retrieval')
    ids=[d['ticket'] for d in rows]
    need(sorted(ids)==sorted(remote['reader']['exact_tickets']) and len(set(ids))==30,'Ticket mismatch')
    need(all(remote[k]['count']==remote[k]['returned']==n for k,n in [('reader',30),('writer',1)]),'Remote counts')
    need(saved['remote_exact_records']==30 and saved['remote_writer_turns']==1,'Readback mismatch')
    counts=Counter(d['status'] for d in rows)
    paid=sum(d['paid_before'] for d in rows)
    need(counts==Counter(COMMITTED=12,BLOCKED=6,REVIEW=6,CLOSED=6) and paid==12,'Outcomes')
    variables={'rule':esc(rows[0]['source']),'before':esc(rows[0]['original']),
        'reader':retr['reader'],'writer':retr['writer'],'hash':read('manifest')['hash'],
        'digest':remote['reader']['response_sha256'],'search':str(hits[0]['ms']),
        'sweep':f"{trace['sweep_ms']:.2f}",'run':trace['run']}
    cards=[]
    for d in rows:
        label={'COMMITTED':'Honor · paid once','BLOCKED':'Pause · no payout','REVIEW':'Review · already paid','CLOSED':'Keep closed'}[d['status']]
        cards.append(f"""<details class="record {d['status']}" data-id="{d['ticket']}" data-state="{d['status']}">
<summary><b>{d['ticket']}</b><span>{d['ordered']} · day {d['age']}</span><strong>{label}</strong></summary>
<div class="body"><p>{esc(d['reason'])}</p><div class="pair"><div><small>01 / Original exchange</small><p>Buyer — {esc(d['buyer'])}<br>Support — {esc(d['support'])}</p>{esc(d['queue'])}<br>{'Settled before correction' if d['paid_before'] else 'Pending at correction'}</div>
<div><small>02 / Retrieved authority</small><p>{esc(d['source'])}</p>Rule match · deterministic</div></div>
<p><small>03 / SQLite sandbox · {d['payouts']} payout(s)</small><br><code>{esc(d['receipt'])}</code></p>
<p><small>04 / Decision trace</small><br>{esc(' → '.join(d['steps']))} · worker {d['worker']} · {esc(d['latency_us'])} µs local<br>Exact ticket listed in the saved Meko readback.</p></div></details>""")
    variables['cards']=''.join(cards)
    variables['comparison']=''.join(f"""<tr><td>{esc(x['mode'])}</td><td>{x['fresh_reassessment_correct']}/30</td><td>{x['existing_correct']}/30</td><td>{x['stale_payouts']}</td></tr>""" for x in read('comparison'))
    from tour import tour
    variables['tour']=tour(rows,remote,retr)
    variables['focus']=''
    for d in rows[:3]:
        t=d['ticket']
        variables['focus']+=f"""<article class="case {d['status']}"><small>{t} &nbsp; / &nbsp; {d['ordered']}</small><h3>{dict(A1='Honor the promise',B1='Pause the payout',C1='Review the payment')[t]}</h3><p>{esc(d['reason'])}</p><a href="#records" data-open="{t}">Inspect {t} ↗</a></article>"""
    view=(root/'view.html').read_text()
    for k,v in variables.items():view=view.replace('@@'+k+'@@',v)
    need('@@' not in view,'Unresolved template')
    return view
if __name__=='__main__':
    page=render()
    path=root/'RECALL.html'
    if '--check' in sys.argv:need(page==path.read_text(),'Walkthrough is stale')
    else:path.write_text(page)
    print('PASS • evidence hashes, cross-session retrieval, 30 unique remote matches, 24 ledger payouts, 6 blocks and 6 reviews')
