"""Command line for semantic reconstruction of bounded integer telemetry batches."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import uuid

import reference
from store import Inspection, Store, connect, digest, encoded, export, initialize, register, serve, tx, version

ROOT = Path(__file__).resolve().parent
PROGRAM = ROOT / "ath"
LIMIT = 10**9
# Z3's Python bindings share one global context; audits in one process run one at a time.
AUDIT_LOCK = threading.Lock()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+"\n",encoding="utf-8")
    temp.replace(path)


def require(ok, why):
    if not ok:
        raise ValueError(why)


def validate(data):
    notes = data["manuals"]
    require(isinstance(notes,list) and len(notes)==2 and all(isinstance(x,str) and 0<len(x.encode())<=1600 for x in notes), "dois manuais UTF-8 de até 1600 bytes")
    require(type(data["allow_wrap"]) is bool, "allow_wrap deve ser booleano")
    samples = data["samples"]
    require(isinstance(samples,list) and 2<=len(samples)<=129, "use entre 2 e 129 amostras ordenadas")
    require(all(isinstance(row,list) and len(row)==2 and all(type(n) is int and 0<=n<=LIMIT for n in row) for row in samples), "leituras devem ser pares de inteiros de 0 a 10^9")
    require(isinstance(data["anchors"],dict) and all(k.isascii() and k.isdigit() and str(int(k))==k and 1<=int(k)<len(samples) and type(v) is int and -1<=v<=10**12 for k,v in data["anchors"].items()), "testemunha inválida")


def valid_rule(rule, wrap):
    require(isinstance(rule,dict) and len(rule)==1, "receita inválida")
    mode, fields = next(iter(rule.items()))
    if mode=="Abstain":
        require(fields=={}, "abstenção inválida")
        return
    require(mode in ("Restart","Interval","UnknownDrop","Rollover"), "operação desconhecida")
    expected = {"lane","gain","modulus"} if mode=="Rollover" else {"lane","gain"}
    require(isinstance(fields,dict) and fields.keys()==expected and all(type(v) is int for v in fields.values()), "campos inválidos")
    require(fields["lane"] in (0,1) and 1<=fields["gain"]<=1000, "canal ou ganho inválido")
    if mode=="Rollover":
        require(wrap and 2<=fields["modulus"]<=LIMIT, "módulo sem suporte físico")


def literal(rule):
    name, fields = next(iter(rule.items()))
    return name+" {"+", ".join(f"{k}: {str(v).lower() if type(v) is bool else v}" for k,v in fields.items())+"}"


def ath(work, *args):
    binary=shutil.which(os.environ.get("ATHC","athc"))
    require(binary, "defina ATHC para o executável da tag experimental")
    env={k:v for k,v in os.environ.items() if k not in ("OPENAI_API_KEY","ATH_API_KEY","GROQ_API_KEY","ALETHEIA_EXTRA_BODY")}
    p=subprocess.run([str(Path(binary).resolve()),*map(str,args)],cwd=work,capture_output=True,text=True,env=env,timeout=180)
    if p.returncode:
        raise RuntimeError(f"athc {args[0]} terminou com {p.returncode}\n{p.stdout[-2600:]}{p.stderr[-800:]}")
    return p.stdout


def journal(path):
    entries=[json.loads(s) for s in path.read_text().splitlines()]
    require(entries and entries[0]["kind"]=="start" and entries[-1]["kind"]=="end","journal incompleto")
    return entries


def invoke(work, program, name, args, options=(), command="run"):
    target=work/(name+".jsonl")
    cliargs=[part for v in args for part in ("--arg",v)]
    ath(work,command,PROGRAM/(program+".ath"),*cliargs,*options,"--journal",target)
    ath(work,"verify-journal",target)
    return journal(target)[-1]["detail"]["result"]


def interpret(work, data, engine, port, replay, scripts):
    save(work/"world.json",{"inventories":{"features":["wrap"] if data["allow_wrap"] else []}})
    rules=[]
    for i,note in enumerate(data["manuals"]):
        name=f"reader-{i}"
        if engine=="python" and not scripts and not replay:
            rule=reference.read_model(note,data["allow_wrap"],port,work/(name+".http.json"))
        else:
            opts=["--world",work/"world.json"]
            if replay:
                tape=Path(replay).resolve()/(name+".cassette.json")
                cas=load(tape)
                require(cas["manifest"]["args"]==[note] and cas["manifest"]["world"]==load(work/"world.json"),"cassete de outra entrada")
                opts+=["--replay",tape]
            elif scripts is not None:
                rule=scripts[i]
                mode,fields=next(iter(rule.items()))
                fixture=work/(name+".models.json")
                save(fixture,{"reader":[{"kind":mode,**fields}]*2})
                if engine=="python":
                    try: valid_rule(rule,data["allow_wrap"])
                    except ValueError: rule={"Abstain":{}}
                    rules.append(rule)
                    continue
                opts+=["--provider","scripted","--models",fixture]
            else:
                opts+=["--provider","openai","--base-url",f"http://127.0.0.1:{port}/v1","--model","contraprova/local",
                       "--constraint","json-schema","--schema","full","--record",work/(name+".cassette.json")]
            rule=invoke(work,"synthesize",name,[json.dumps(note,ensure_ascii=False)],opts)
        valid_rule(rule,data["allow_wrap"])
        rules.append(rule)
    return rules


def render(work, engine, rules, samples):
    traces=[[],[]]
    # Share computed arithmetic for equal rules and equal pairs inside this one batch.
    cache={}
    for i,rule in enumerate(rules):
        for j,(prev,now) in enumerate(zip(samples,samples[1:]),1):
            numbers=[prev[0],now[0],prev[1],now[1]]
            key=(encoded(rule),*numbers)
            if key not in cache:
                cache[key]=(reference.step(rule,*numbers) if engine=="python" else
                    invoke(work,"transduce",f"row-{i}-{j}",[literal(rule),*map(str,numbers)]))
            traces[i].append(cache[key])
    return traces


def prepare(root, data, engine="ath", port=18381, replay=None, scripts=None, job=None):
    validate(data)
    require(1<=port<=65535,"porta local inválida")
    if scripts is not None:
        require(isinstance(scripts,list) and len(scripts)==2,"forneça duas receitas de ensaio")
    root=Path(root).resolve()
    root.mkdir(parents=True,exist_ok=True)
    db=root/"catalog.sqlite"
    initialize(db)
    base,epoch=version(db)
    job=job or uuid.uuid4().hex
    work=root/job
    work.mkdir(mode=0o700)
    save(work/"input.json",data)
    start=time.monotonic()
    rules=interpret(work,data,engine,port,replay,scripts)
    interpreted=time.monotonic()
    traces=render(work,engine,rules,data["samples"])
    bundle={"source":digest(data),"rules":rules,"traces":traces,"anchors":data["anchors"],"engine":engine,
            "input_mode":"replay" if replay else "scripted" if scripts is not None else "live"}
    register(db,job,base,epoch,bundle)
    save(work/"timing.json",{"inference_s":interpreted-start,"transduce_s":time.monotonic()-interpreted})
    return job


def fits(rule, trace, anchors):
    return len(anchors)>=2 and "Abstain" not in rule and all(trace[int(k)-1]==v for k,v in anchors.items())


def audit_gate(root, job, bundle, data):
    """Run the identifiability audit on every branch the witnesses support, before curation.

    The result is durable (audit.json) and bound to the bundle source. Code 0 means the
    batch is identified, k>0 that another recipe fitting every witness changes interval k,
    -1 that the audit was inconclusive, unavailable or the branch is unsupported."""
    work=root/job
    path=work/"audit.json"
    if path.exists():
        gate=load(path)
        require(gate["source"]==bundle["source"],"auditoria de outra entrada")
        return gate
    gate={"source":bundle["source"],"branches":{}}
    try:
        from probe import audit
        import z3  # noqa: F401
    except ImportError:
        audit=None
        gate["unavailable"]="instale requirements-probe.txt: sem auditoria nenhuma série é publicada"
    for b,(rule,trace) in enumerate(zip(bundle["rules"],bundle["traces"])):
        entry={"code":-1}
        if audit is not None and fits(rule,trace,bundle["anchors"]):
            target=work/f"audit-{b}"
            if target.exists():
                shutil.rmtree(target)
            try:
                with AUDIT_LOCK:
                    found=audit(root,job,b,target)
            except (ValueError,RuntimeError,subprocess.TimeoutExpired) as err:
                entry["error"]=str(err)[:400]
            else:
                entry["relation"]=found["relation"]
                if found["relation"]=="identified_on_batch":
                    entry["code"]=0
                elif found["relation"]=="underdetermined":
                    entry.update(code=found["interval"],alternative=found["alternative"],series=found["series"])
        gate["branches"][str(b)]=entry
    save(path,gate)
    return gate


def cleared(gate):
    return [int(b) for b,e in gate["branches"].items() if e["code"]==0]


def execute(root,job,resume=False,kill=None):
    root=Path(root).resolve()
    require(len(job)==32 and all(c in "0123456789abcdef" for c in job),"ID inválido")
    work=root/job
    with (work/"execution.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if (work/"result.json").exists():
            return load(work/"result.json")
        return execute_locked(root,job,resume,kill)


def execute_locked(root,job,resume,kill):
    work,db=root/job,root/"catalog.sqlite"
    with connect(db) as connection:
        row=connection.execute("SELECT bundle,hash FROM jobs WHERE id=?",(job,)).fetchone()
    require(row is not None,"trabalho ausente")
    bundle=json.loads(row["bundle"])
    require(digest(bundle)==row["hash"] and digest(load(work/"input.json"))==bundle["source"],"entrada alterada desde a preparação")
    store=Store(db,job)
    samples=load(work/"input.json")["samples"]
    rules,traces,anchors=(bundle[k] for k in ("rules","traces","anchors"))
    start=time.monotonic()
    gate=audit_gate(root,job,bundle,load(work/"input.json"))
    audited=time.monotonic()
    # The curator sees only this snapshot: features plus the branches the audit cleared.
    world=load(work/"world.json")
    world.setdefault("inventories",{})["identified"]=[str(b) for b in cleared(gate)]
    save(work/"curation-world.json",world)
    if bundle["engine"]=="python":
        verdict=reference.execute(store,rules,traces,anchors,samples,gate)
    else:
        rows=[literal({"Pixel":{"idx":n,"x":x,"y":y,"anchor":anchors.get(str(n),-2),
                               "fallA":samples[n][0]<samples[n-1][0],"fallB":samples[n][1]<samples[n-1][1]}}) for n,(x,y) in enumerate(zip(*traces),1)]
        args=["["+ ",".join(rows)+"]",*["false" if "Abstain" in r else "true" for r in rules],*[str(next(iter(r.values())).get("lane",0)) for r in rules]]
        with serve(store) as address:
            opts=["--run-id",job,"--wal",work/"curator.wal","--host",address,"--trusted",work/"curation-world.json","--timeout","2"]
            if kill:
                opts+=["--kill-at",kill]
            verdict=invoke(work,"curate","resumed" if resume else "curator",args,opts,"resume" if resume else "run")
    outcome={"job":job,"verdict":verdict,"engine":bundle["engine"],"input_mode":bundle["input_mode"],"rules":rules,
             "audit":{b:{k:v for k,v in e.items() if k!="series"} for b,e in gate["branches"].items()}}
    if "unavailable" in gate:
        outcome["audit_unavailable"]=gate["unavailable"]
    if "Ask" in verdict or "Boundary" in verdict:
        idx=next(iter(verdict.values()))["idx"]
        outcome["question"]={"interval":idx,"predictions":[t[idx-1] for t in traces],"sample_pair":load(work/"input.json")["samples"][idx-1:idx+1]}
    if "Unidentified" in verdict:
        idx=verdict["Unidentified"]["idx"]
        branch=next(int(b) for b,e in gate["branches"].items() if e["code"]==idx)
        rival=gate["branches"][str(branch)]
        outcome["question"]={"interval":idx,"predictions":[traces[branch][idx-1],rival["series"][idx-1]],
                             "recipes":[rules[branch],rival["alternative"]],"sample_pair":samples[idx-1:idx+1]}
    if "Published" in verdict:
        with connect(db) as connection:
            rev=connection.execute("SELECT version FROM releases WHERE job=?",(job,)).fetchone()
        require(rev is not None,"o catálogo não contém o efeito confirmado")
        outcome["version"]=rev[0]
    outcome["audit_s"]=audited-start
    outcome["curate_s"]=time.monotonic()-audited
    save(work/"result.json",outcome)
    return outcome


def testify(root, parent, idx, value):
    root=Path(root).resolve()
    require(len(parent)==32 and all(c in "0123456789abcdef" for c in parent),"ID inválido")
    db=root/"catalog.sqlite"
    with connect(db) as conn:
        old=conn.execute("SELECT * FROM jobs WHERE id=?",(parent,)).fetchone()
    require(old is not None,"trabalho ausente")
    bundle=json.loads(old["bundle"])
    data=load(root/parent/"input.json")
    require(digest(bundle)==old["hash"] and digest(data)==bundle["source"],"origem adulterada")
    result=load(root/parent/"result.json")
    require(result.get("question",{}).get("interval")==idx and str(idx) not in data["anchors"],"a pergunta pendente trata de outro intervalo")
    data["anchors"][str(idx)]=value
    validate(data)
    job=uuid.uuid4().hex
    work=root/job
    work.mkdir(mode=0o700)
    save(work/"input.json",data)
    shutil.copyfile(root/parent/"world.json",work/"world.json")
    bundle.update(source=digest(data),anchors=data["anchors"],parent_job=parent,parent_hash=old["hash"],input_mode="follow-up")
    register(db,job,old["base"],old["epoch"],bundle)
    return execute(root,job)


def main():
    p=argparse.ArgumentParser(description="Contraprova · reconstrução de telemetria")
    p.add_argument("--state",type=Path,default=Path(".contraprova"))
    sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("run","prepare"):
        q=sub.add_parser(name)
        q.add_argument("input",type=Path)
        q.add_argument("--engine",choices=("ath","python"),default="ath")
        g=q.add_mutually_exclusive_group()
        g.add_argument("--local-port",type=int,default=18381)
        g.add_argument("--script",type=Path)
        g.add_argument("--replay",type=Path)
    for name in ("commit","resume"):
        sub.add_parser(name).add_argument("job")
    q=sub.add_parser("probe",help="gerar um ensaio discriminante com Z3 e confirmar no ARX")
    q.add_argument("job");q.add_argument("--against",type=Path)
    q.add_argument("--max-reading",type=int,default=LIMIT);q.add_argument("--monotone",action="store_true")
    q.add_argument("--out",type=Path,required=True)
    q=sub.add_parser("audit",help="buscar outra receita compatível que mudaria o lote")
    q.add_argument("job")
    q.add_argument("--branch",type=int,choices=(0,1))
    q.add_argument("--out",type=Path,required=True)
    sub.add_parser("inspect").add_argument("job")
    w=sub.add_parser("witness")
    w.add_argument("job")
    w.add_argument("interval",type=int)
    w.add_argument("value",type=int)
    sub.add_parser("export").add_argument("--version",type=int)
    sub.add_parser("status")
    sub.add_parser("revoke")
    args=p.parse_args()
    if args.cmd in ("run","prepare"):
        job=prepare(args.state,load(args.input),args.engine,args.local_port,args.replay,load(args.script) if args.script else None)
        print("job "+job,file=sys.stderr,flush=True)
        value=execute(args.state,job) if args.cmd=="run" else {"prepared":job}
    elif args.cmd=="probe":
        try: from probe import distinguish; import z3
        except ImportError as err: raise ValueError("instale requirements-probe.txt para usar probe") from err
        value=distinguish(args.state,args.job,load(args.against) if args.against else None,args.max_reading,args.monotone,args.out)
    elif args.cmd=="audit":
        try: from probe import audit; import z3
        except ImportError as err: raise ValueError("instale requirements-probe.txt para usar audit") from err
        value=audit(args.state,args.job,args.branch,args.out)
    elif args.cmd=="inspect":
        job=args.job
        require(len(job)==32 and all(c in "0123456789abcdef" for c in job),"ID inválido")
        work=args.state.resolve()/job
        require(work.is_dir(),"trabalho ausente")
        with serve(Inspection(args.state/"catalog.sqlite",job)) as addr:
            value=invoke(work,"inspect","inspection-"+uuid.uuid4().hex,[],["--host",addr,"--trusted",work/"world.json"])
    elif args.cmd=="witness":
        value=testify(args.state,args.job,args.interval,args.value)
    elif args.cmd in ("commit","resume"):
        value=execute(args.state,args.job,resume=args.cmd=="resume")
    else:
        db=args.state.resolve()/"catalog.sqlite"
        require(db.exists(),"catálogo inexistente")
        if args.cmd=="export":
            value=export(db,args.version)
        elif args.cmd=="revoke":
            with tx(db) as conn:
                conn.execute("UPDATE catalog SET epoch=epoch+1")
            value={"epoch":version(db)[1]}
        else:
            v,e=version(db)
            value={"version":v,"epoch":e}
    print(json.dumps(value,ensure_ascii=False,indent=2))


if __name__=="__main__":
    try: main()
    except (OSError,ValueError,KeyError,TypeError,RuntimeError,subprocess.TimeoutExpired) as e: sys.exit(str(e))
