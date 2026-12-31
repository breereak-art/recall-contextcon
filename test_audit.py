import unittest,tempfile,os,sqlite3,json,subprocess,sys
from pathlib import Path
from audit import RULE,report
from engine import digest
class Decisions(unittest.TestCase):
    def test_suite(self):
        with tempfile.TemporaryDirectory() as path:
            folder=Path(path)
            # New interpreter, separate run. Change the retrieved limit and confirm gate sensitivity separately.
            subprocess.run([sys.executable,'-c','from audit import batch,RULE;import sys;batch(sys.argv[1],RULE,"test")',path],check=True)
            subprocess.run([sys.executable,'compare_audit.py',path],check=True,stdout=subprocess.DEVNULL)
            rows=json.loads((folder/'traces.json').read_text())['decisions']
            self.assertEqual([r['status'] for r in rows[:3]],['COMMITTED','BLOCKED','REVIEW'])
            self.assertEqual(len({r['ticket'] for r in rows}),30)
            self.assertEqual(sum(r['repeat'] for r in rows),20)
            self.assertNotEqual(rows[0]['worker'],os.getpid())
            db=sqlite3.connect(folder/'ledger.db')
            self.assertEqual(db.execute('select count(*) from refunds').fetchone()[0],24)
            self.assertEqual(db.execute("select ticket from refunds where ticket in ('A1','B1','C1') order by ticket").fetchall(),[('A1',),('C1',)])
            self.assertEqual([x['stale_payouts'] for x in json.loads((folder/'comparison.json').read_text())],[6,6,0])
            self.assertEqual((folder/'audit.html').read_text().count('<summary>'),30)
            db.close()
    def test_changed_limit(self):
        from audit import classify,parse
        self.assertEqual(classify('2026-12-02',24,False,*parse(RULE.replace('14','25'))),'pay')
    def test_context(self):
        try: from verify_context import extract
        except ModuleNotFoundError as e:
            if e.name=='mcp': self.skipTest('MCP SDK missing')
            raise
        exact='RECALL example APPROVED '+RULE
        h=digest(exact.encode())
        self.assertEqual(extract({'conversation':[{'input':exact}]},h),exact)
        for bad in ['v1',exact.replace('14','24'),exact.replace('example','other')]:
            with self.assertRaises(ValueError): extract({'conversation':[bad]},h)
