"""Replay real proposals and search the whole measurement language on each published batch."""
import argparse
from pathlib import Path
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import contraprova as app
from probe import audit


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    cases = {r["id"]:r for r in app.load(app.ROOT/"experiments/holdout.json")}
    cases["linux"] = app.load(app.ROOT/"evidence/linux/input.json")
    summary = []
    for r in app.load(app.ROOT/"evidence/holdout/results.json"):
        if r["engine"] != "ath" or "Published" not in r["verdict"]:
            continue
        name = r["case"]
        data = {k:cases[name][k] for k in ("manuals","allow_wrap","samples","anchors")}
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            j = app.prepare(state,data,replay=app.ROOT/"evidence/holdout"/name/"ath")
            assert app.execute(state,j)["verdict"] == r["verdict"]
            result = audit(state,j,None,out/name)
        summary.append({"case":name, "published_correct":r["published_correct"],
                        "relation":result["relation"], "interval":result.get("interval")})
    app.save(out/"summary.json",summary)
    for item in summary:
        print(item)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
