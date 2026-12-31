"""Counterfactual rules only. No LLM or Meko calls."""
import sqlite3
for variant in ('plain proxy','shared memory only proxy','shared memory + gate'):
    db=sqlite3.connect(':memory:')
    db.execute('create table payouts(ticket text primary key)')
    for ticket,age in [('A17',24),('B42',8)]:
        if variant.endswith('+ gate') and age>14: continue
        db.execute('insert into payouts values(?)',(ticket,))
    print(variant,'paid',db.execute('select * from payouts').fetchall(),'new C88', 'promise' if variant=='plain proxy' else 'review')
