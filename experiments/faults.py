"""Collect actual ARX journals and independent SQLite readback for operational faults."""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import contraprova as app


def run(out):
    out.mkdir(parents=True,exist_ok=False)
    all_cases=[]
    for case,injections,kill in [
        ("lineage-refused",[("stage_lineage","refuse")],None),
        ("inverse-refused",[("stage_lineage","refuse"),("undo_series","refuse")],None),
        ("lost-confirmation",[("publish","drop")],None),
        ("inconclusive",[("publish",f) for f in ("drop","unknown","unknown_again")],None),
        ("crash-after-effect",[],"confirmed:3")]:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);db=root/"catalog.sqlite"
            j=app.prepare(root,app.load(app.ROOT/"examples/restart.json"),scripts=app.load(app.ROOT/"examples/challengers.json"))
            with app.tx(db) as c:
                c.executemany("INSERT INTO faults VALUES(?,?,?)",[(j,t,f) for t,f in injections])
            dest=out/case;dest.mkdir()
            try: result=app.execute(root,j,kill=kill)
            except RuntimeError as exc:
                if not kill or "-9" not in str(exc): raise
                result=app.execute(root,j,resume=True)
            with app.serve(app.Inspection(db,j)) as address:
                inspected=app.invoke(root/j,"inspect","inspection",[],["--host",address,"--trusted",root/j/"world.json"])
            with app.connect(db) as c:
                releases=c.execute("SELECT count(*) FROM releases").fetchone()[0]
                drafts=c.execute("SELECT count(*) FROM stage").fetchone()[0]
            for name in ("curator.jsonl","resumed.jsonl","inspection.jsonl","curator.wal","curator.wal.tape"):
                if (root/j/name).exists():shutil.copyfile(root/j/name,dest/name)
            if not kill or (root/j/"resumed.jsonl").exists():
                app.ath(root/j,"verify-journal","resumed.jsonl" if kill else "curator.jsonl")
            all_cases.append({"case":case,"kill":kill,"injections":injections,"verdict":result["verdict"],
                              "read_only_agent":inspected,"visible":releases,"private_pieces":drafts})
    app.save(out/"results.json",all_cases)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);run(p.parse_args().out)
