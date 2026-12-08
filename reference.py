"""Conventional implementation of the semantic core; shares the transactional store."""
from store import Denied


def step(rule, a0, a1, b0, b1):
    mode, p = next(iter(rule.items()))
    if mode == "Abstain":
        return -1
    prev, now = (a0, a1) if p["lane"] == 0 else (b0, b1)
    if mode == "Interval":
        value = now
    elif mode == "Rollover":
        m = p["modulus"]
        if max(prev, now) >= m:
            return -1
        value = (now-prev) % m
    elif now >= prev:
        value = now-prev
    elif mode == "Restart":
        value = now
    else:
        return -1
    return value*p["gain"]


def decide(rules, traces, anchors):
    if len(anchors) < 2:
        return {"Insufficient":{}}
    live = [i for i in (0,1) if "Abstain" not in rules[i] and
            all(traces[i][int(k)-1] == n for k,n in anchors.items())]
    if not live:
        return {"Contradiction":{}}
    if len(live) == 2:
        for idx,(a,b) in enumerate(zip(*traces),1):
            if a != b:
                return {"Ask":{"idx":idx}}
    return {"Published":{"branch":live[0]}}


def execute(store, rules, traces, anchors):
    decision = decide(rules,traces,anchors)
    if "Published" not in decision:
        return decision
    branch = decision["Published"]["branch"]
    def call(tool,n):
        return store.request({"op":"call","tool":tool,"args":[branch],"key":store.job+":py"+str(n)})
    # Stable keys let a process rerun this sequence after death, including after publication.
    completed = []
    try:
        for n,kind in enumerate(("series","lineage")):
            call("stage_"+kind,n)
            completed.append((n,kind))
    except Denied:
        for n,kind in reversed(completed):
            call("undo_"+kind,n+3)
        return {"RolledBack":{}}
    call("publish",2)
    return decision


def read_model(note, wrap, port, record):
    import json
    import urllib.request
    from pathlib import Path
    from contraprova import valid_rule, save
    schema=json.loads((Path(__file__).parent/"ath/rule-schema.json").read_text())
    task=("Choose the lane (A=0, B=1) and integer gain. Interval is the current reading. "
          "Restart computes a running-counter difference, using the new value after a fall. "
          "UnknownDrop marks a drop missing. Rollover uses the stated modulus. Abstain when unclear. "
          f"Physical support for wrapping: {wrap}. Interpret the note below.")
    body={"model":"contraprova/local","messages":[{"role":"system","content":task},{"role":"user","content":note}],
          "max_tokens":160,"temperature":0,"response_format":{"type":"json_schema","json_schema":{"name":"Rule","strict":True,"schema":schema}}}
    replies=[]
    for _ in range(2):
        request=urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",
                       data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(request,timeout=60) as f: response=json.load(f)
        replies.append(response)
        try:
            value=json.loads(response["choices"][0]["message"]["content"])["value"]
            value=dict(value)
            rule={value.pop("kind"):value}
            valid_rule(rule,wrap)
            break
        except (KeyError,TypeError,ValueError):
            rule={"Abstain":{}}
    save(record,{"request":body,"responses":replies})
    return rule
