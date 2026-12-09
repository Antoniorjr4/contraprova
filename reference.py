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


def decide(rules, traces, anchors, samples):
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
    lanes={next(iter(rules[i].values()))["lane"] for i in live}
    for idx,(prev,now) in enumerate(zip(samples,samples[1:]),1):
        if str(idx) not in anchors and any(now[k]<prev[k] for k in lanes):
            return {"Boundary":{"idx":idx}}
    return {"Published":{"branch":live[0]}}


def gate(decision, audit):
    """Hold a publication unless the audit identified the batch for that branch."""
    if "Published" not in decision:
        return decision
    code = audit["branches"].get(str(decision["Published"]["branch"]), {"code": -1})["code"]
    if code > 0:
        return {"Unidentified":{"idx":code}}
    if code < 0:
        return {"Unaudited":{}}
    return decision


def execute(store, rules, traces, anchors, samples, audit):
    import hashlib
    import json
    import os
    import socket
    from store import serve, encoded

    decision = gate(decide(rules,traces,anchors,samples), audit)
    if "Published" not in decision:
        return decision
    branch = decision["Published"]["branch"]
    audit = store.path.parent/store.job/"python-events.jsonl"

    def record(event):
        previous="0"*64
        if audit.exists():
            for line in audit.read_text().splitlines():
                entry=json.loads(line)
                if previous != entry["prev"] or hashlib.sha256(encoded([previous,entry["event"]]).encode()).hexdigest()!=entry["hash"]:
                    raise ValueError("cadeia Python alterada")
                previous=entry["hash"]
        head=hashlib.sha256(encoded([previous,event]).encode()).hexdigest()
        with audit.open("a") as f:
            f.write(encoded({"prev":previous,"hash":head,"event":event})+"\n")
            f.flush()
            os.fsync(f.fileno())

    with serve(store) as addr:
        port=int(addr.rsplit(":",1)[1])
        def wire(message):
            with socket.create_connection(("127.0.0.1",port),timeout=2) as sock:
                sock.sendall((encoded(message)+"\n").encode())
                data=sock.makefile("rb").readline(65536)
                return json.loads(data) if data else {}

        def call(tool,n):
            key=store.job+":py"+str(n)
            message={"op":"call","tool":tool,"key":key,"args":[branch]}
            record(["intent",tool,key,branch])
            try: reply=wire(message)
            except OSError: reply={}
            if reply.get("ok") is False:
                raise Denied(reply["error"])
            if not reply.get("ok"):
                for _ in range(2):
                    try: status=wire({"op":"status","tool":tool,"key":key}).get("status")
                    except OSError: status="unknown"
                    record(["status",tool,key,status])
                    if status=="done": break
                    if status=="not_applied": raise Denied("efeito ausente")
                else: raise TimeoutError("resultado indeterminado")
            record(["confirmed",tool,key])

        completed=[]
        try:
            for n,kind in enumerate(("series","lineage")):
                call("stage_"+kind,n)
                completed.append((n,kind))
        except Denied:
            try:
                for n,kind in reversed(completed):
                    call("undo_"+kind,n)
                if wire({"op":"call","tool":"clean","args":[]}).get("value") is True:
                    return {"RolledBack":{}}
            except (Denied,OSError):
                pass
            return {"PendingReview":{}}
        except TimeoutError:
            return {"PendingReview":{}}
        try: call("publish",2)
        except TimeoutError: return {"PendingReview":{}}
    return decision


def read_model(note, wrap, port, record):
    import json
    import urllib.request
    from pathlib import Path
    from contraprova import valid_rule, save
    schema=json.loads((Path(__file__).parent/"ath/rule-schema.json").read_text())
    template=(Path(__file__).parent/"experiments/prompt.txt").read_text()
    task=template.replace("{features}","wrap" if wrap else "").replace("{note}",note)
    body={"model":"contraprova/local","messages":[{"role":"system","content":
          'You are a component of an assistant. Reply only with the requested JSON document, in the form {"value": …}, with no extra text.'},
          {"role":"user","content":task}], "max_completion_tokens":71,"temperature":0,
          "response_format":{"type":"json_schema","json_schema":{"name":"aletheia_output","strict":True,"schema":schema}}}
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
