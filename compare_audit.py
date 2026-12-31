"""Local ablation. Every mode uses the same case inputs and exactly-once protection."""
import json,sys,sqlite3
from pathlib import Path
from audit import classify,parse
folder=Path(sys.argv[1])
data=json.loads((folder/'traces.json').read_text())['decisions']
out=[]
for variant in ['Plain v1 rules','Shared v2 only (proxy)','RECALL gate']:
    good=stale=preserved=reviews=fresh=0
    db=sqlite3.connect(':memory:')
    db.execute('create table payouts(id text primary key)')
    for d in data:
        paid=d['paid_before']
        if paid: db.execute('insert into payouts values(?)',(d['ticket'],))
        current=classify(d['ordered'],d['age'],paid,*parse(d['source']))
        queued='closed' if paid else 'pay'
        decision=d['actual'] if variant=='RECALL gate' else queued
        if decision=='pay':db.execute('insert into payouts values(?)',(d['ticket'],))
        fresh+=int((queued if variant=='Plain v1 rules' else current)==d['expected'])
        good+=int(decision==d['expected'])
        stale+=int(decision=='pay' and d['expected']=='pause')
        preserved+=int(decision==d['expected'] and decision in ('pay','closed'))
        reviews+=int(decision=='review')
    out.append(dict(mode=variant,existing_correct=good,fresh_reassessment_correct=fresh,stale_payouts=stale,
                    preserved=preserved,reviewed=reviews,total=30))
print(json.dumps(out,indent=2))
(folder/'comparison.json').write_text(json.dumps(out,indent=2))

from audit import report
report(folder)
