import concurrent.futures
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import contraprova as app
from store import Store, connect, export, tx, version


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.data=app.load(app.ROOT/"examples/restart.json")
        self.rules=app.load(app.ROOT/"examples/challengers.json")
        self.db=self.root/"catalog.sqlite"

    def prep(self,engine="ath"):
        return app.prepare(self.root,self.data,engine,scripts=self.rules)

    def case(self,j,**kwargs):
        return app.execute(self.root,j,**kwargs)["verdict"]

    def fault(self,j,tool,kind):
        with tx(self.db) as conn:conn.execute("INSERT INTO faults VALUES(?,?,?)",(j,tool,kind))

    def private(self,j):
        with connect(self.db) as conn:return conn.execute("SELECT count(*) FROM stage WHERE job=?",(j,)).fetchone()[0]

    def test_question_then_measured_answer(self):
        self.data=app.load(app.ROOT/"examples/disagreement.json")
        j=self.prep()
        self.assertEqual(self.case(j),{"Ask":{"idx":3}})
        result=app.testify(self.root,j,3,-1)
        self.assertEqual(result["verdict"],{"Published":{"branch":1}})
        self.assertEqual(export(self.db)["series"],[10,10,-1,11])
        self.assertEqual(export(self.db)["lineage"]["parent_job"],j)

    def test_agreeing_errors_at_unwitnessed_drop(self):
        self.data=app.load(app.ROOT/"examples/disagreement.json")
        self.rules=[self.rules[1],self.rules[1]]
        j=self.prep()
        self.assertEqual(self.case(j),{"Boundary":{"idx":3}})
        self.assertEqual(app.testify(self.root,j,3,4)["verdict"],{"Contradiction":{}})
        self.assertEqual(version(self.db)[0],0)

    def test_shared_error_without_drop_is_held_by_audit(self):
        self.data["samples"]=[[0,12],[4,16],[7,19],[12,27]]
        self.data["anchors"]={"1":4,"2":3}
        self.rules=[self.rules[0],self.rules[0]]
        for engine in ("ath","python"):
            j=self.prep(engine)
            result=app.execute(self.root,j)
            self.assertEqual(result["verdict"],{"Unidentified":{"idx":3}})
            self.assertEqual(result["question"]["interval"],3)
            self.assertEqual(result["question"]["predictions"],[5,8])
        self.assertEqual(version(self.db)[0],0)

    def test_publish_contract_requires_audit_verdict(self):
        j=self.prep()
        gate=app.audit_gate(self.root,j,app.json.loads(self._bundle(j)),None)
        self.assertIn(0,app.cleared(gate))
        for entry in gate["branches"].values():entry["code"]=-1
        app.save(self.root/j/"audit.json",gate)
        self.assertEqual(self.case(j),{"Unaudited":{}})
        self.assertEqual(version(self.db)[0],0)

    def test_publish_contract_refuses_without_snapshot(self):
        # The tool answers "identified" but the trusted snapshot omits the branch:
        # the requires contract on publish is the last word, before any catalog write.
        j=self.prep()
        original=app.cleared
        app.cleared=lambda gate:[]
        try:
            with self.assertRaisesRegex(RuntimeError,"R0630"):
                self.case(j)
        finally:
            app.cleared=original
        self.assertEqual(version(self.db)[0],0)

    def _bundle(self,j):
        with connect(self.db) as conn:return conn.execute("SELECT bundle FROM jobs WHERE id=?",(j,)).fetchone()[0]

    def test_conflicting_witness(self):
        self.data["anchors"]["1"]=444
        self.assertIn("Contradiction",self.case(self.prep()))
        self.assertEqual(version(self.db)[0],0)

    def test_sparse_evidence(self):
        self.data["anchors"]={"2":15}
        self.assertIn("Insufficient",self.case(self.prep()))

    def test_invalid_proposal_declined(self):
        self.rules=[{"Rollover":{"lane":0,"gain":1,"modulus":256}}]*2
        j=self.prep(); self.assertIn("Contradiction",self.case(j))
        self.assertIn("policy_reject",(self.root/j/"reader-0.jsonl").read_text())

    def test_rollback_and_reverse_probe_both_engines(self):
        for engine in ("ath","python"):
            j=self.prep(engine)
            self.fault(j,"stage_lineage","refuse")
            self.assertIn("RolledBack",self.case(j))
            self.assertEqual(self.private(j),0)
        self.assertEqual(version(self.db)[0],0)

    def test_failed_compensation_has_no_visible_release(self):
        for engine in ("ath","python"):
            j=self.prep(engine)
            self.fault(j,"stage_lineage","refuse"); self.fault(j,"undo_series","refuse")
            self.assertIn("PendingReview",self.case(j))
            self.assertEqual(self.private(j),1)
        self.assertEqual(version(self.db)[0],0)

    def test_lost_reply_reconciled_both_engines(self):
        for engine in ("ath","python"):
            j=self.prep(engine)
            self.fault(j,"publish","drop")
            self.assertIn("Published",self.case(j))
        self.assertEqual(version(self.db)[0],2)

    def test_indeterminate_reply_transferred(self):
        for engine in ("ath","python"):
            j=self.prep(engine)
            for fault in ("drop","unknown","unknown_again"):self.fault(j,"publish",fault)
            self.assertIn("PendingReview",self.case(j))
            self.assertEqual(export(self.db)["lineage"]["job"],j)

    def test_sigkill_at_wal_boundaries(self):
        for point in ("intent:1","sent:1","confirmed:1","closed:2","confirmed:3"):
            j=self.prep()
            with self.assertRaisesRegex(RuntimeError,r"-9"):self.case(j,kill=point)
            self.assertIn("Published",self.case(j,resume=True))
            self.assertEqual(export(self.db)["lineage"]["job"],j)
        self.assertEqual(version(self.db)[0],5)

    def test_python_restart_after_durable_publication(self):
        j=self.prep("python")
        script=("import os,sys,reference,contraprova as a; from pathlib import Path; old=reference.execute; "
                "reference.execute=lambda *x: (old(*x), os._exit(71)); a.execute(Path(sys.argv[1]),sys.argv[2])")
        out=subprocess.run([sys.executable,"-c",script,str(self.root),j],cwd=app.ROOT)
        self.assertEqual(out.returncode,71)
        self.assertIn("Published",self.case(j,resume=True))
        self.assertEqual(version(self.db)[0],1)

    def test_stale_concurrent_publishers(self):
        jobs=[self.prep(),self.prep("python")]
        def finish(j):
            try:return self.case(j)
            except (ValueError,RuntimeError):return {"Refused":{}}
        with concurrent.futures.ThreadPoolExecutor() as pool: results=list(pool.map(finish,jobs))
        self.assertEqual(sum("Published" in r for r in results),1)
        self.assertEqual(version(self.db)[0],1)
        self.assertEqual(export(self.db)["series"],[15,15,7,15])

    def test_epoch_revocation(self):
        j=self.prep()
        with tx(self.db) as c:c.execute("UPDATE catalog SET epoch=epoch+1")
        self.assertIn("RolledBack",self.case(j))
        self.assertEqual(version(self.db)[0],0)

    def test_tampered_input_and_artifact(self):
        j=self.prep()
        data=app.load(self.root/j/"input.json")
        data["anchors"]["1"]=100
        app.save(self.root/j/"input.json",data)
        with self.assertRaisesRegex(ValueError,"alterada"): self.case(j)
        self.case(self.prep())
        with tx(self.db) as c:c.execute("UPDATE releases SET body='[0]'")
        with self.assertRaisesRegex(ValueError,"integridade"): export(self.db)

    def test_out_of_scope_key(self):
        j=self.prep()
        with self.assertRaisesRegex(ValueError,"fora"):Store(self.db,j).request({"op":"call","tool":"publish","key":"another:k3","args":[0]})

    def test_altered_journal_detected(self):
        j=self.prep(); self.case(j)
        p=self.root/j/"curator.jsonl"
        p.write_text(p.read_text().replace('"idx":1','"idx":2',1))
        with self.assertRaisesRegex(RuntimeError,"cadeia quebrada"):app.ath(self.root,"verify-journal",p)

    def test_atomic_inspection_readonly(self):
        j = self.prep()
        before = app.Inspection(self.db, j)
        self.case(j)
        current = app.Inspection(self.db, j)
        read = {"op": "call", "tool": "visible_version"}
        self.assertEqual(before.request(read)["value"], 0)
        self.assertEqual(current.request(read)["value"], 1)
        with self.assertRaisesRegex(ValueError, "leitura"):
            current.request({"op": "call", "tool": "publish", "args": [0]})

    def test_exhausted_live_reader_budget(self):
        import http.server
        import json
        import threading

        calls = []
        class MeteredProvider(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                calls.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                forbidden = {"value": {"kind":"Rollover", "lane":0, "gain":1, "modulus":8}}
                payload = json.dumps({
                    "model":"contraprova/local",
                    "choices":[{"message":{"content":json.dumps(forbidden)}, "finish_reason":"stop"}],
                    "usage":{"prompt_tokens":11999, "completion_tokens":1, "total_tokens":12000}
                }).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

        with http.server.HTTPServer(("127.0.0.1", 0), MeteredProvider) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                with self.assertRaisesRegex(RuntimeError, "R0801"):
                    app.prepare(self.root, self.data, port=server.server_port)
            finally:
                server.shutdown()
                worker.join()
        self.assertEqual(len(calls), 1)
        self.assertEqual(version(self.db)[0], 0)

    def test_static_mutations(self):
        cases=[("synthesize","tok <= 12000","tok <= 1","B0201"),
               ("curate","catalog: Cap[Catalog]","catalog: Cap[Stage]","E0502"),
               ("curate","commit publish(catalog","publish(catalog","T0301")]
        for program,before,after,code in cases:
            original=(app.PROGRAM/(program+".ath")).read_text()
            self.assertIn(before,original)
            path=self.root/(program+".ath");path.write_text(original.replace(before,after))
            with self.assertRaisesRegex(RuntimeError,code):app.ath(self.root,"check",path)


if __name__=="__main__":
    unittest.main()
