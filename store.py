"""SQLite artifact store and the localhost tool protocol spoken by ARX."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import socketserver
import sqlite3
import threading


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(encoded(value).encode()).hexdigest()


def connect(path):
    db = sqlite3.connect(path, timeout=15, isolation_level=None)
    db.row_factory = sqlite3.Row
    return db


def initialize(path):
    with connect(path) as db:
        db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS catalog(id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER NOT NULL, epoch INTEGER NOT NULL);
            INSERT OR IGNORE INTO catalog VALUES(1,0,0);
            CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, base INTEGER, epoch INTEGER, bundle TEXT, hash TEXT);
            CREATE TABLE IF NOT EXISTS stage(job TEXT, kind TEXT, branch INTEGER, value TEXT, PRIMARY KEY(job,kind));
            CREATE TABLE IF NOT EXISTS releases(version INTEGER PRIMARY KEY, job TEXT UNIQUE, body TEXT, lineage TEXT, hash TEXT);
            CREATE TABLE IF NOT EXISTS receipts(key TEXT PRIMARY KEY, job TEXT, tool TEXT, args TEXT);
            CREATE TABLE IF NOT EXISTS faults(job TEXT, tool TEXT, fault TEXT, PRIMARY KEY(job,tool,fault));
        """)


@contextmanager
def tx(path):
    db = connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def version(path):
    with connect(path) as db:
        return tuple(db.execute("SELECT version,epoch FROM catalog").fetchone())


def register(path, job, base, epoch, bundle):
    with tx(path) as db:
        db.execute("INSERT INTO jobs VALUES(?,?,?,?,?)", (job, base, epoch, encoded(bundle), digest(bundle)))


def export(path, number=None):
    with connect(path) as db:
        row = db.execute("SELECT * FROM releases WHERE version=coalesce(?,(SELECT version FROM catalog))", (number,)).fetchone()
        if not row:
            raise ValueError("sem versão publicada")
        data = {"version": row["version"], "series": json.loads(row["body"]), "lineage": json.loads(row["lineage"])}
        if digest(data) != row["hash"]:
            raise ValueError("integridade do artefato inválida")
        return data


class Denied(ValueError):
    pass


class Inspection:
    """One job-scoped readonly snapshot, consistent across both Inspector tool calls."""

    def __init__(self, path, job):
        uri = Path(path).resolve().as_uri() + "?mode=ro"
        db = sqlite3.connect(uri, uri=True, timeout=15)
        try:
            self.catalog, self.visible, self.pieces = db.execute(
                """SELECT version,
                          coalesce((SELECT version FROM releases WHERE job = ?), 0),
                          (SELECT count(*) FROM stage WHERE job = ?)
                   FROM catalog WHERE id = 1""", (job, job)
            ).fetchone()
        finally:
            db.close()

    def fault(self, tool, name):
        return False

    def request(self, req):
        if req["op"] == "state":
            return {"ok": True, "value": {"version": self.catalog}}
        values = {"visible_version": self.visible, "remaining": self.pieces}
        if req["op"] == "call" and req.get("tool") in values and not req.get("args"):
            return {"ok": True, "value": values[req["tool"]]}
        raise Denied("inspetor admite apenas leitura")


class Store:
    def __init__(self, path, job):
        self.path, self.job = Path(path), job

    def audit(self, branch):
        """The durable audit verdict for one branch, bound to this job's registered source."""
        gate = self.path.parent/self.job/"audit.json"
        if not gate.exists():
            return -1
        data = json.loads(gate.read_text())
        db = connect(self.path)
        try:
            row = db.execute("SELECT bundle FROM jobs WHERE id=?", (self.job,)).fetchone()
        finally:
            db.close()
        if row is None or data["source"] != json.loads(row["bundle"])["source"]:
            return -1
        return data["branches"].get(str(branch), {"code": -1})["code"]

    def fault(self, tool, name):
        with tx(self.path) as db:
            return db.execute("DELETE FROM faults WHERE job=? AND tool=? AND fault=?",
                              (self.job, tool, name)).rowcount > 0

    def request(self, req):
        op, tool, key = req["op"], req.get("tool"), req.get("key")
        args = req.get("args", [])
        if op == "state":
            return {"ok": True, "value": {"version": version(self.path)[0]}}
        with tx(self.path) as db:
            if op == "call" and tool == "audit_verdict":
                if len(args) != 1 or args[0] not in (0, 1):
                    raise Denied("ramo inválido")
                return {"ok": True, "value": self.audit(args[0])}
            if op == "call" and tool == "clean":
                count = db.execute("SELECT count(*) FROM stage WHERE job=?", (self.job,)).fetchone()[0]
                return {"ok": True, "value": count == 0}
            if op not in ("call", "status") or not isinstance(key, str) or not key.startswith(self.job + ":"):
                raise Denied("chave fora da execução")
            if tool in ("undo_series","undo_lineage"):
                # Legacy ARX reuses the operation key on its inverse. Verify that exact preimage.
                original=db.execute("SELECT tool,args FROM receipts WHERE key=? AND job=?",(key,self.job)).fetchone()
                if not original or original["tool"] != "stage_"+tool[5:] or (op=="call" and original["args"]!=encoded(args)):
                    raise Denied("compensação sem pré-imagem")
                key += "/undo"
            seen = db.execute("SELECT * FROM receipts WHERE key=?", (key,)).fetchone()
            if op == "status":
                return {"status": "done" if seen and seen["tool"] == tool else "not_applied", "value": None}
            if seen:
                if (seen["job"], seen["tool"], seen["args"]) != (self.job, tool, encoded(args)):
                    raise Denied("chave reutilizada para outra carga")
                return {"ok": True, "value": None}
            if len(args) != 1 or type(args[0]) is not int or args[0] not in (0, 1):
                raise Denied("ramo inválido")
            branch = args[0]
            job = db.execute("SELECT * FROM jobs WHERE id=?", (self.job,)).fetchone()
            if job is None:
                raise Denied("trabalho ausente")
            bundle = json.loads(job["bundle"])
            if digest(bundle) != job["hash"]:
                raise Denied("entrada persistente adulterada")
            current, epoch = db.execute("SELECT version,epoch FROM catalog").fetchone()
            if tool in ("undo_series","undo_lineage"):
                db.execute("DELETE FROM stage WHERE job=? AND kind=? AND branch=?",
                           (self.job, tool.removeprefix("undo_"), branch))
            else:
                if job["epoch"] != epoch or job["base"] != current:
                    raise Denied("concessão revogada ou versão obsoleta")
                if tool in ("stage_series","stage_lineage"):
                    kind = tool.removeprefix("stage_")
                    value = (bundle["traces"][branch] if kind == "series" else
                             {"job": self.job, "bundle": job["hash"], "branch":branch,
                              "recipe":bundle["rules"][branch], "source":bundle["source"],
                              "witnesses":bundle["anchors"], "parent":current, "parent_job":bundle.get("parent_job"),
                              "parent_hash":bundle.get("parent_hash")})
                    db.execute("INSERT INTO stage VALUES(?,?,?,?)", (self.job,kind,branch,encoded(value)))
                elif tool == "publish":
                    if self.audit(branch) != 0:
                        raise Denied("série sem veredito de identificação da auditoria")
                    parts = dict(db.execute("SELECT kind,value FROM stage WHERE job=? AND branch=?", (self.job,branch)))
                    if set(parts) != {"series","lineage"}:
                        raise Denied("faltam partes da mesma transação")
                    release = {"version": current+1, "series":json.loads(parts["series"]), "lineage":json.loads(parts["lineage"])}
                    db.execute("INSERT INTO releases VALUES(?,?,?,?,?)", (current+1,self.job,parts["series"],parts["lineage"],digest(release)))
                    db.execute("UPDATE catalog SET version=?", (current+1,))
                    db.execute("DELETE FROM stage WHERE job=?", (self.job,))
                else:
                    raise Denied("ferramenta desconhecida")
            db.execute("INSERT INTO receipts VALUES(?,?,?,?)", (key,self.job,tool,encoded(args)))
        return {"ok":True,"value":None}


@contextmanager
def serve(store):
    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            try:
                req = json.loads(self.rfile.readline(65536))
                tool = req.get("tool", "")
                if req["op"] == "call" and store.fault(tool,"refuse"):
                    raise Denied("falha injetada antes da operação")
                if req["op"] == "status" and (store.fault(tool,"unknown") or store.fault(tool,"unknown_again")):
                    out = {"status":"unknown"}
                else:
                    out = store.request(req)
                if req["op"] == "call" and store.fault(tool,"drop"):
                    return
            except (ValueError, KeyError, sqlite3.Error) as exc:
                out = {"ok":False,"error":str(exc)}
            self.wfile.write((encoded(out)+"\n").encode())
    with socketserver.ThreadingTCPServer(("127.0.0.1",0),Handler) as server:
        worker = threading.Thread(target=server.serve_forever,kwargs={"poll_interval":0.01},daemon=True)
        worker.start()
        try:
            yield "tcp://127.0.0.1:"+str(server.server_address[1])
        finally:
            server.shutdown()
            worker.join()
