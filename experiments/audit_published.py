"""Replay the recorded Qwen proposals through the mandatory audit gate and count outcomes."""
import argparse
from pathlib import Path
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import contraprova as app
from store import export


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    cases = {r["id"]:r for r in app.load(app.ROOT/"experiments/holdout.json")}
    cases["linux"] = {**app.load(app.ROOT/"evidence/linux/input.json"),
                      "truth":app.load(app.ROOT/"evidence/linux/source.json")["truth"]}
    summary = []
    for name in sorted(cases):
        data = {k:cases[name][k] for k in ("manuals","allow_wrap","samples","anchors")}
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            job = app.prepare(state, data, replay=app.ROOT/"evidence/holdout"/name/"ath")
            result = app.execute(state, job)
            series = export(state/"catalog.sqlite")["series"] if "Published" in result["verdict"] else None
            app.save(out/(name+".json"), {k:v for k,v in result.items() if k != "job" and not k.endswith("_s")})
        summary.append({"case":name, "verdict":result["verdict"], "series":series, "truth":cases[name]["truth"],
                        "published_correct":None if series is None else series == cases[name]["truth"],
                        "question":result.get("question")})
    published = [s for s in summary if s["series"] is not None]
    counts = {"batches":len(summary), "published":len(published),
              "published_wrong":sum(not s["published_correct"] for s in published),
              "held_by_audit":sum("Unidentified" in s["verdict"] or "Unaudited" in s["verdict"] for s in summary)}
    app.save(out/"summary.json", {"counts":counts, "cases":summary})
    for item in summary:
        print(item["case"], item["verdict"], item["series"], item["truth"])
    print(counts)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
