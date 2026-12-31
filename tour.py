"""Product tour. Fields come from the archived run, including the original receipt strings."""
from html import escape
def tour(rows,remote,retr):
    a,b,c=rows[:3]
    def block(category,big,text):
        return '<div class="fact"><small>'+escape(category)+'</small><h3>'+escape(big)+'</h3><p>'+escape(text)+'</p></div>'
    def result(row):
        return block('Ticket '+row['ticket']+' / '+row['ordered'],row['status'],row['reason'])+block('SQLite sandbox',str(row['payouts'])+' payment'+('' if row['payouts']==1 else 's'),row['receipt'])
    scenes=[
    ('Support / Synthetic order B1','Would you issue this refund?',
     block('Buyer · Day 24',b['buyer'],b['support']+' — Support')+block('Original rule · R4 v1','30 days',b['queue']+'. The order was placed on December 2.')),
    ('Policy desk / Correction','The answer depends on the order date.',
     block('Earlier orders','30 days','Orders placed before December 1 keep their original entitlement.')+block('From December 1','14 days','Day 24 exceeds the corrected window. Preserve the promise for review.')),
    ('Recorded Meko Cloud run','A fresh worker checks the source.',
     block('Writer · one approved turn','R4 v2',b['source'].split(' | ')[1])+block('Reader · context_search','Exact match','A separate process retrieved the approved text. Its SHA-256 matched before the local gate ran.')),
    ('Action gate / B1','The stale request stops here.',result(b)),
    ('Action gate / A1','Same day. Earlier order.',result(a)),
    ('Action gate / C1','Already paid? No second payment.',result(c)),
    ('Local comparison / Deterministic rules','What happens to the old queue?',
     block('Shared context proxy','6 stale payouts','Fresh checks use v2. Existing tasks still execute the old decision without another check.')+block('RECALL gate','0 stale payouts','Six pending payouts stopped. Six completed exceptions flagged. Eighteen unaffected cases preserved.')),
    ('Recorded Meko Cloud readback','Every decision came back.',
     block('conversation_get','30 of 30 matched','The reader conversation contained exactly 30 decision payloads. The writer conversation returned the single approval.')+block('Recovery · no duplicate turns','Upload resumed','A third process resumed trace storage after a metadata error. The payment gate did not rerun.')),
    ('Independent review / Evidence','Follow the decision back to its source.',
     block('Decision ledger','A1 · B1 · C1','Open any ticket to inspect the promise, exact policy, disposition and sandbox receipt.')+block('Offline verification','30 decisions','Run python build_demo.py --check to compare the archived evidence with this walkthrough.'))]
    return ''.join('<div class="scene"'+(' hidden' if i else '')+'><small>'+format(i+1,'02')+' / 09 &nbsp; · &nbsp; '+escape(name)+'</small><h2>'+escape(title)+'</h2><div class="pair">'+facts+'</div></div>' for i,(name,title,facts) in enumerate(scenes))
