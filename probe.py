"""Search the actual emitted transducer for an input distinguishing two recipes."""
import ast
import operator
from pathlib import Path
import tempfile


def load_transducer():
    import contraprova as app
    with tempfile.TemporaryDirectory() as tmp:
        emitted=Path(tmp)/"transducer.py"
        app.ath(tmp,"emit",app.PROGRAM/"transduce.ath","--target","py","--out",emitted)
        tree=ast.parse(emitted.read_text())
    code=next(n.value.value for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=="CODEX_ROOT")
    # This exact program has every intermediate in [-10^12,10^12]. Its mathematical
    # integer arithmetic therefore agrees with signed 64-bit ARX. Re-audit on change.
    app.require(code=="aaca8d1b7b3b241fa02a1211797306e9c9ec7353aa4e7a75132edf0e6599cc7e","transdutor fora do fragmento auditado")
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="on_Transducer_step")
    return code, fn


def symbolic(fn, rule, coords):
    import z3
    env=dict(zip([a.arg for a in fn.args.args[1:]],[rule,*coords]))
    def expr(e,scope):
        if isinstance(e,ast.Constant):return e.value
        if isinstance(e,ast.Name):return scope[e.id]
        if isinstance(e,ast.Compare) and len(e.ops)==1 and isinstance(e.ops[0],ast.Eq):
            return expr(e.left,scope)==expr(e.comparators[0],scope)
        if isinstance(e,ast.UnaryOp) and isinstance(e.op,ast.Not):
            val=expr(e.operand,scope)
            return not val if isinstance(val,bool) else z3.Not(val)
        if isinstance(e,ast.Call) and isinstance(e.func,ast.Attribute) and isinstance(e.func.value,ast.Name) and e.func.value.id=="R":
            fn_name=e.func.attr
            args=[expr(a,scope) for a in e.args]
            if fn_name=="variant":return next(iter(args[0]))
            if fn_name=="bind":return next(iter(args[0].values()))[args[1]]
            if fn_name in ("cond","bool_operand"):return args[0]
            if fn_name=="unop" and args[0]=="neg":return -args[1]
            if fn_name=="binop":
                ops={"+":operator.add,"-":operator.sub,"*":operator.mul,"==":operator.eq,"<":operator.lt,">=":operator.ge}
                return ops[args[0]](*args[1:])
        raise ValueError("expressão fora do fragmento: "+ast.dump(e))

    def block(stmts,scope):
        for stmt in stmts:
            if isinstance(stmt,ast.Assign) and len(stmt.targets)==1 and isinstance(stmt.targets[0],ast.Name):
                scope[stmt.targets[0].id]=expr(stmt.value,scope)
            elif isinstance(stmt,ast.If):
                test=expr(stmt.test,scope)
                if isinstance(test,bool):
                    block(stmt.body if test else stmt.orelse,scope)
                else:
                    yes,no=scope.copy(),scope.copy()
                    block(stmt.body,yes);block(stmt.orelse,no)
                    for name in yes.keys() & no.keys():
                        if yes[name] is no[name]:scope[name]=yes[name]
                        else:scope[name]=z3.If(test,yes[name],no[name])
            elif isinstance(stmt,ast.Return):
                scope["$result"]=expr(stmt.value,scope)
            else:
                raise ValueError("instrução fora do fragmento: "+ast.dump(stmt))
    block(fn.body,env)
    return env["$result"]


def distinguish(root, job, opponent, bound, monotone, target):
    import z3
    import contraprova as app

    app.require(0<=bound<=app.LIMIT,"domínio fora do contrato")
    app.require(len(job)==32 and all(c in "0123456789abcdef" for c in job),"ID inválido")
    with app.connect(Path(root)/"catalog.sqlite") as db:
        row=db.execute("SELECT bundle,hash FROM jobs WHERE id=?",(job,)).fetchone()
    app.require(row is not None,"trabalho ausente")
    import json
    bundle=json.loads(row["bundle"])
    app.require(app.digest(bundle)==row["hash"],"bundle adulterado")
    rules=bundle["rules"] if opponent is None else [bundle["rules"][0],opponent]
    for rule in rules: app.valid_rule(rule,True)
    app.require(all("Abstain" not in r for r in rules),"abstenção não é um programa de medição")
    out=Path(target).resolve()
    out.mkdir(parents=True,exist_ok=False)
    code,fn=load_transducer()
    coords=z3.Ints("a_before a_after b_before b_after")
    x,y=[symbolic(fn, rule, coords) for rule in rules]
    solver=z3.Solver()
    solver.set(timeout=10000)
    for v in coords:solver.add(v>=0,v<=bound)
    if monotone:solver.add(coords[1]>=coords[0],coords[3]>=coords[2])
    solver.add(x!=y)
    (out/"query.smt2").write_text(solver.to_smt2())
    result={"program":code,"rules":rules,"max_reading":bound,"monotone":monotone,"z3":z3.get_version_string()}
    def check():
        answer=solver.check()
        app.require(answer!=z3.unknown,"solver inconclusivo: "+solver.reason_unknown())
        return answer==z3.sat
    if not check():
        result["relation"]="equivalent_on_domain"
    else:
        low,high=-1,bound
        while high-low>1:
            mid=(low+high)//2
            solver.push();solver.add(*[v<=mid for v in coords])
            feasible=check()
            solver.pop()
            if feasible:high=mid
            else:low=mid
        solver.add(*[v<=high for v in coords])
        app.require(check(),"a testemunha desapareceu")
        model=solver.model()
        values=[model.eval(v).as_long() for v in coords]
        predicted=[model.eval(z3.IntVal(t) if isinstance(t,int) else t).as_long() for t in (x,y)]
        actual=[app.invoke(out,"transduce","check-"+str(n),[app.literal(rule),*map(str,values)]) for n,rule in enumerate(rules)]
        app.require(actual==predicted and actual[0]!=actual[1],"contraexemplo não reproduziu no ARX")
        result.update(relation="distinguished",minimum_peak=high,previous=[values[0],values[2]],
                      current=[values[1],values[3]],outputs=actual)
    app.save(out/"result.json",result)
    return result


def audit(root, job, branch, out):
    """Ask whether every representable single recipe fitting the anchors gives this batch."""
    import json
    import z3
    import contraprova as app

    root = Path(root).resolve()
    app.require(len(job) == 32 and all(c in "0123456789abcdef" for c in job), "ID inválido")
    with app.connect(root/"catalog.sqlite") as db:
        row = db.execute("SELECT bundle,hash FROM jobs WHERE id=?", (job,)).fetchone()
    app.require(row is not None, "trabalho ausente")
    bundle = json.loads(row["bundle"])
    data = app.load(root/job/"input.json")
    app.require(app.digest(bundle) == row["hash"] and app.digest(data) == bundle["source"], "origem adulterada")
    if branch is None:
        result_file = root/job/"result.json"
        app.require(result_file.exists(), "indique --branch para uma execução preparada")
        decision = app.load(result_file)["verdict"]
        app.require("Published" in decision, "indique --branch para uma execução sem publicação")
        branch = decision["Published"]["branch"]
    anchors = {int(k)-1:v for k,v in data["anchors"].items()}
    expected = bundle["traces"][branch]
    app.require(len(anchors) >= 2 and "Abstain" not in bundle["rules"][branch] and
                all(expected[i] == v for i,v in anchors.items()), "ramo sem suporte das testemunhas")
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    code, function = load_transducer()
    steps = [(a[0],b[0],a[1],b[1]) for a,b in zip(data["samples"],data["samples"][1:])]
    modes = ["Interval", "Restart", "UnknownDrop"]
    if data["allow_wrap"]:
        modes.append("Rollover")
    record = {"program":code, "source":bundle["source"], "branch":branch, "expected":expected, "queries":[]}
    gain, modulus = z3.Ints("gain modulus")
    for mode in modes:
        for lane in (0,1):
            params = {"lane":lane, "gain":gain}
            solver = z3.Solver()
            solver.set(timeout=5000)
            solver.add(gain >= 1, gain <= 1000)
            if mode == "Rollover":
                params["modulus"] = modulus
                solver.add(modulus >= 2, modulus <= app.LIMIT)
            trace = [symbolic(function, {mode:params}, pair) for pair in steps]
            solver.add(*[trace[i] == v for i,v in anchors.items()])
            solver.add(z3.Or(*[x != y for x,y in zip(trace,expected)]))
            name = f"{mode}-{lane}.smt2"
            (out/name).write_text(solver.to_smt2())
            answer = solver.check()
            record["queries"].append({"query":name, "result":str(answer)})
            if answer == z3.unknown:
                record["queries"][-1]["reason"] = solver.reason_unknown()
            if answer != z3.sat:
                continue
            model = solver.model()
            rule = {mode:{k:(v if isinstance(v,int) else model.eval(v).as_long()) for k,v in params.items()}}
            app.valid_rule(rule, data["allow_wrap"])
            actual = [app.invoke(out,"transduce",f"interval-{i}",[app.literal(rule),*map(str,pair)])
                      for i,pair in enumerate(steps,1)]
            app.require(all(actual[i] == v for i,v in anchors.items()) and actual != expected,
                        "o rival simbólico não reproduziu no ARX")
            diff = next(i for i,(x,y) in enumerate(zip(actual,expected),1) if x != y)
            record.update(relation="underdetermined", alternative=rule, series=actual, interval=diff)
            app.save(out/"result.json",record)
            return record
    record["relation"] = "inconclusive" if any(q["result"] == "unknown" for q in record["queries"]) else "identified_on_batch"
    app.save(out/"result.json",record)
    return record
