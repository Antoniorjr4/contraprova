"""Generated finite test of three independent decision implementations."""
import argparse
import json
import random
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import contraprova as app
import reference

def run(out):
    randomizer=random.Random(20261208)
    trials=[]
    # Published / wrong (series differs from the generating truth) / held, without and with the gate.
    counts={"without_audit":[0,0,0],"with_audit":[0,0,0]}
    with tempfile.TemporaryDirectory() as temp:
        for i in range(128):
            n=randomizer.randint(3,9)
            samples=[[randomizer.randrange(12),randomizer.randrange(12)] for _ in range(n)]
            def recipe():
                mode=randomizer.choice(["Restart","UnknownDrop","Interval","Rollover","Abstain"])
                if mode=="Abstain":return {mode:{}}
                fields={"lane":randomizer.randrange(2),"gain":randomizer.randrange(1,6)}
                if mode=="Rollover":fields["modulus"]=randomizer.randrange(4,17)
                return {mode:fields}
            rules=[recipe(),recipe()]
            if i%3==0:rules[1]=rules[0]
            traces=[[reference.step(r,a[0],b[0],a[1],b[1]) for a,b in zip(samples,samples[1:])] for r in rules]
            truth=traces[i%2]
            anchors={str(k):v for k,v in enumerate(truth,1) if i%4==0 or randomizer.random()<0.5}
            if i%11==0:anchors["1"]=10000
            item={"manuals":["test A","test B"],"allow_wrap":True,"samples":samples,"anchors":anchors}
            root=Path(temp)/str(i)
            job=app.prepare(root,item,scripts=rules)
            actual=app.execute(root,job)["verdict"]
            with app.connect(root/"catalog.sqlite") as db:
                bun=json.loads(db.execute("SELECT bundle FROM jobs").fetchone()[0])
            assert traces==bun["traces"],i
            gate=app.load(root/job/"audit.json")
            assert actual==reference.gate(reference.decide(rules,traces,anchors,samples),gate),i
            code="hold"
            if "Published" in actual:code=["left","right"][actual["Published"]["branch"]]
            if "Ask" in actual or "Boundary" in actual:code="ask"
            if "Unidentified" in actual or "Unaudited" in actual:code="retain"
            lanes=[next(iter(r.values())).get("lane",0) for r in rules]
            # Lean's Prod JSON codec uses two-element nested arrays.
            rows=[[x,[y,[anchors.get(str(k)),[samples[k][lanes[0]]<samples[k-1][lanes[0]],
                  samples[k][lanes[1]]<samples[k-1][lanes[1]]]]]] for k,(x,y) in enumerate(zip(*traces),1)]
            ungated=reference.decide(rules,traces,anchors,samples)
            for label,verdict in (("without_audit",ungated),("with_audit",actual)):
                if "Published" in verdict:
                    counts[label][0]+=1
                    counts[label][1]+=traces[verdict["Published"]["branch"]]!=truth
                elif label=="with_audit" and code=="retain":
                    counts[label][2]+=1
            cleared=app.cleared(gate)
            trials.append({"rows":rows,"activeL":"Abstain" not in rules[0],"activeR":"Abstain" not in rules[1],
                           "clearedL":0 in cleared,"clearedR":1 in cleared,"actual":code})
    out.write_text(json.dumps(trials,separators=(",",":"))+"\n")
    print(f"ARX × Python: {len(trials)} lotes e {sum(len(t['rows'])*2 for t in trials)} valores de transdutor concordantes.")
    tally={c:sum(t["actual"]==c for t in trials) for c in ("left","right","ask","retain","hold")}
    print("Decisões com auditoria obrigatória:",tally)
    for label,(pub,wrong,held) in counts.items():
        print(f"{label}: {pub} publicadas, {wrong} erradas, {held} retidas pela auditoria")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);run(p.parse_args().out)
