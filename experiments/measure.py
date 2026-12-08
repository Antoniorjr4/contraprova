"""Run frozen, human-labelled cases once in each order-balanced live frontend."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from contraprova import ROOT, digest, execute, export, journal, load, prepare, save
from reference import decide, step


def measure(out,port):
    out.mkdir(parents=True,exist_ok=False)
    cases=load(ROOT/"experiments/holdout.json")
    linux=load(ROOT/"evidence/linux/input.json")
    cases=cases+[{**linux,"id":"linux","truth":load(ROOT/"evidence/linux/source.json")["truth"]}]
    results=[]
    with tempfile.TemporaryDirectory() as temp:
        for case_no,case in enumerate(cases):
            data={k:case[k] for k in ("manuals","samples","anchors","allow_wrap")}
            for engine in (("ath","python") if case_no%2==0 else ("python","ath")):
                state=Path(temp)/case["id"]/engine
                wall=time.monotonic()
                job=prepare(state,data,engine,port)
                outcome=execute(state,job)
                elapsed=time.monotonic()-wall
                run=state/job
                location=out/case["id"]/engine
                location.mkdir(parents=True)
                verdict=next(iter(outcome["verdict"]))
                tokens=0
                for i in range(2):
                    if engine=="ath":
                        name=f"reader-{i}.cassette.json"
                        tokens+=journal(run/f"reader-{i}.jsonl")[-1]["detail"]["spent"]["tok"]
                    else:
                        name=f"reader-{i}.http.json"
                        tokens+=sum(r["usage"]["total_tokens"] for r in load(run/name)["responses"])
                    shutil.copyfile(run/name,location/name)
                for name in ("curator.jsonl","python-events.jsonl","result.json"):
                    if (run/name).is_file(): shutil.copyfile(run/name,location/name)
                series=export(state/"catalog.sqlite")["series"] if verdict=="Published" else None
                correct=(series==case["truth"]) if verdict=="Published" else None
                # Paired comparator: both semantic cores receive exactly the same inferred programs.
                traces=[[step(rule,a[0],b[0],a[1],b[1]) for a,b in zip(data["samples"],data["samples"][1:])] for rule in outcome["rules"]]
                oracle=decide(outcome["rules"],traces,data["anchors"],data["samples"])
                results.append({"case":case["id"],"engine":engine,"verdict":outcome["verdict"],"rules":outcome["rules"],
                    "tokens":tokens,"real_seconds":elapsed,**load(run/"timing.json"),"curate_s":outcome["curate_s"],
                    "series":series,"truth":case["truth"],"published_correct":correct,"paired_equal":oracle==outcome["verdict"],
                    "input_sha256":digest(data)})
                print(case["id"],engine,verdict,correct,tokens,flush=True)
                save(out/"results.json",results)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True)
    p.add_argument("--port",type=int,default=18381);a=p.parse_args();measure(a.out,a.port)
