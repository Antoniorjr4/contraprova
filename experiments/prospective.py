"""Prospective run: unseen batches, live local Qwen, both engines paired, audit gate timed."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from contraprova import ROOT, digest, execute, export, journal, load, prepare, save
from reference import decide, gate, step


def run(out,port,cases_file):
    out.mkdir(parents=True,exist_ok=False)
    cases=load(cases_file)
    results=[]
    with tempfile.TemporaryDirectory() as temp:
        for n,case in enumerate(cases):
            data={k:case[k] for k in ("manuals","samples","anchors","allow_wrap")}
            for engine in (("ath","python") if n%2==0 else ("python","ath")):
                state=Path(temp)/case["id"]/engine
                wall=time.monotonic()
                job=prepare(state,data,engine,port)
                outcome=execute(state,job)
                elapsed=time.monotonic()-wall
                work=state/job
                where=out/case["id"]/engine
                where.mkdir(parents=True)
                tokens=0
                for i in range(2):
                    if engine=="ath":
                        name=f"reader-{i}.cassette.json"
                        tokens+=journal(work/f"reader-{i}.jsonl")[-1]["detail"]["spent"]["tok"]
                    else:
                        name=f"reader-{i}.http.json"
                        tokens+=sum(r["usage"]["total_tokens"] for r in load(work/name)["responses"])
                    shutil.copyfile(work/name,where/name)
                for name in ("curator.jsonl","python-events.jsonl","result.json","audit.json"):
                    if (work/name).is_file(): shutil.copyfile(work/name,where/name)
                verdict=next(iter(outcome["verdict"]))
                series=export(state/"catalog.sqlite")["series"] if verdict=="Published" else None
                audit=load(work/"audit.json")
                traces=[[step(r,a[0],b[0],a[1],b[1]) for a,b in zip(data["samples"],data["samples"][1:])] for r in outcome["rules"]]
                ungated=decide(outcome["rules"],traces,data["anchors"],data["samples"])
                queries=sum(len(list((work/f"audit-{b}").glob("*.smt2"))) for b in (0,1) if (work/f"audit-{b}").is_dir())
                results.append({"case":case["id"],"engine":engine,"verdict":outcome["verdict"],"rules":outcome["rules"],
                    "ungated":ungated,"ungated_correct":None if "Published" not in ungated else traces[ungated["Published"]["branch"]]==case["truth"],
                    "series":series,"truth":case["truth"],"published_correct":None if series is None else series==case["truth"],
                    "paired_equal":gate(ungated,audit)==outcome["verdict"],"question":outcome.get("question"),
                    "tokens":tokens,"usd":0.0,"real_seconds":elapsed,**load(work/"timing.json"),
                    "audit_s":outcome["audit_s"],"curate_s":outcome["curate_s"],"smt_queries":queries,
                    "input_sha256":digest(data)})
                print(case["id"],engine,outcome["rules"],outcome["verdict"],results[-1]["published_correct"],f"audit {outcome['audit_s']:.2f}s",flush=True)
                save(out/"results.json",results)
    pairs={}
    for r in results: pairs.setdefault(r["case"],{})[r["engine"]]=r
    summary={"cases_sha256":digest(cases),"batches":len(cases)}
    for engine in ("ath","python"):
        rows=[p[engine] for p in pairs.values()]
        summary[engine]={
            "without_audit":{"published":sum("Published" in r["ungated"] for r in rows),"wrong":sum(r["ungated_correct"] is False for r in rows)},
            "with_audit":{"published":sum(r["series"] is not None for r in rows),"wrong":sum(r["published_correct"] is False for r in rows),
                          "held_by_audit":sum(k in r["verdict"] for r in rows for k in ("Unidentified","Unaudited"))},
            "audit_s_total":sum(r["audit_s"] for r in rows),"audit_s_max":max(r["audit_s"] for r in rows),
            "inference_s_total":sum(r["inference_s"] for r in rows),"tokens":sum(r["tokens"] for r in rows),
            "smt_queries":sum(r["smt_queries"] for r in rows),"paired_oracle_equal":all(r["paired_equal"] for r in rows)}
    summary["engines_same_verdict"]=sum(p["ath"]["verdict"]==p["python"]["verdict"] for p in pairs.values())
    summary["engines_same_rules"]=sum(p["ath"]["rules"]==p["python"]["rules"] for p in pairs.values())
    save(out/"summary.json",summary)
    print(json.dumps(summary,indent=1))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True)
    p.add_argument("--port",type=int,default=18381)
    p.add_argument("--cases",type=Path,default=ROOT/"experiments/prospective.json")
    a=p.parse_args();run(a.out,a.port,a.cases)
