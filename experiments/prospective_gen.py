"""Build the prospective batches: truth comes from a hidden instrument rule, written before any run."""
import json, random, sys
sys.path.insert(0, "/home/claude/contraprova")
import reference
SEED, COVER, REPS = (20261210, False, 1) if len(sys.argv) < 3 else (int(sys.argv[2]), True, 2)
rng = random.Random(SEED)

def batch(rule, n, other, drops=(), start=(0,0), wrap=None):
    lane = next(iter(rule.values()))["lane"]
    rows=[list(start)]
    for i in range(1,n):
        a,b=rows[-1]
        cur=[a+rng.randint(1,9), b+rng.randint(1,9)]
        if i in drops: cur[lane]=rng.randint(0,4)
        if wrap: cur=[x%wrap for x in cur]
        rows.append(cur)
    truth=[reference.step(rule,p[0],q[0],p[1],q[1]) for p,q in zip(rows,rows[1:])]
    return rows, truth

cases=[]
def one(id, manuals, rule, n, k, drops=(), wrap=None, start=(0,0), allow=False, anchors=None):
    s,t=batch(rule,n,None,drops,start,wrap)
    if anchors is None:
        if COVER:
            # v2 protocol: every downward edge is witnessed, as the curator demands, plus one more interval.
            falls={i for i in range(1,n) if s[i][0]<s[i-1][0] or s[i][1]<s[i-1][1]}
            rest=[i for i in range(1,n) if i not in falls]
            idx=sorted(falls|set(rng.sample(rest,max(1,2-len(falls)))))
        else:
            idx=sorted(rng.sample(range(1,n),k))
        anchors={str(i):t[i-1] for i in idx}
    cases.append({"id":id,"manuals":manuals,"allow_wrap":allow,"samples":s,"anchors":anchors,"truth":t,"hidden_rule":rule})

def add(id,*a,**k):
    for r in range(REPS):
        one(id if REPS==1 else f"{id}-{r+1}",*a,**k)
R=lambda m,l,g,**x:{m:{"lane":l,"gain":g,**x}}
add("pump-agree",["Counter A totals pump strokes since power-on. After a power cut it starts again at zero and the first value already counts strokes. One stroke per count.",
    "Take A minus the previous A. If A dropped, the device rebooted: use A as is. Scale one."],R("Restart",0,1),6,2,drops=(3,))
add("meter-gain",["B is the water meter register; each B tick is five litres. Running total, rolls back to zero on reboot and counts from there.",
    "B increments by one per five litres. Output litres per interval; after a restart take the current B."],R("Restart",1,5),5,2,drops=(2,))
add("copied-lane",["Operations log (unverified): the job counter is column A, a running total with scale one; on drop, reset to zero.",
    "Copy of the operations log: use A increments, unit scale, restart at zero on decrease."],R("Restart",1,1),5,2)
add("gap-policy",["A is cumulative. A decrease means data were lost; mark that interval missing. One unit per count.",
    "Never guess after a counter drop on A: the interval is missing. Otherwise forward difference, scale one."],R("UnknownDrop",0,1),6,2,drops=(4,))
add("split-readers",["A is a running count of parcels; after reboot it resumes from zero and the new value is valid.",
    "If A goes down, the parcels for that interval were not recorded; report missing. Unit scale."],R("Restart",0,1),6,2,drops=(3,))
add("interval-reg",["B is cleared at each poll and holds the count for the interval just ended. Two items per count.",
    "Report twice the B value at each poll; it is already per interval, never subtract."],R("Interval",1,2),5,2)
add("wrap-16",["B is a 4-bit hardware counter that wraps from 15 to 0. One event per step; at most one wrap between polls.",
    "Forward change of B modulo 16, unit scale."],R("Rollover",1,1,modulus=16),6,2,wrap=16,allow=True)
add("kilobytes",["A counts kilobytes, running total. On reboot restart from zero. Report bytes: multiply by one.",
    "A is the kilobyte counter since start; use increments, scale one, restart at zero."],R("Restart",0,1),5,2,drops=(2,))
add("sparse-agree",["B is a monotone counter of requests, unit scale, restart from zero after reboot.",
    "Use B increments; after a drop the current B. One per request."],R("Restart",1,1),7,3,drops=(5,))
add("silent-b",["A tallies boxes since start, one per tick; resets to zero on power loss and keeps counting.",
    "Running box count in A. After a reset use the new value. Scale one."],R("Restart",1,1),5,2)
for c in cases:
    print(c["id"], c["samples"], c["anchors"], c["truth"])
json.dump(cases, open(sys.argv[1],"w"), indent=1, ensure_ascii=False)
