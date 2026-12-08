"""Verify ARX journals and cassettes, Python audit chains and recorded requests."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from contraprova import ROOT, ath, digest, encoded, load


def check_python_chain(path):
    previous = "0" * 64
    lines = path.read_text().splitlines()
    assert lines, path
    for line in lines:
        row = json.loads(line)
        expected = hashlib.sha256(encoded([previous, row["event"]]).encode()).hexdigest()
        assert (row["prev"], row["hash"]) == (previous, expected), path
        previous = expected


def main():
    evidence = ROOT/"evidence"
    journals = chains = cassettes = pairs = 0
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp)/"replay.jsonl"
        for entry in evidence.rglob("*.jsonl"):
            if entry.name.startswith("python-"):
                check_python_chain(entry)
                chains += 1
            else:
                # An interrupted handler can leave a valid journal prefix.
                ath(tmp, "verify-journal", entry)
                journals += 1
        for tape in evidence.rglob("*.cassette.json"):
            recorded = load(tape)
            ath(tmp, "replay", tape, "--journal", output)
            assert recorded["journal"].encode() == output.read_bytes(), tape
            cassettes += 1
            if tape.parent.name == "ath":
                partner = tape.parent.parent/"python"/tape.name.replace("cassette","http")
                assert json.loads(recorded["exchanges"][0]["request"]) == load(partner)["request"], tape
                pairs += 1

    cases = {case["id"]:case for case in load(ROOT/"experiments/holdout.json")}
    cases["linux"] = {**load(evidence/"linux/input.json"), "truth":load(evidence/"linux/source.json")["truth"]}
    results = load(evidence/"holdout/results.json")
    assert len(results) == 2*len(cases)
    assert {(r["case"],r["engine"]) for r in results} == {(k,e) for k in cases for e in ("ath","python")}
    for row in results:
        name, engine = row["case"], row["engine"]
        case = cases[name]
        source = {k:case[k] for k in ("manuals","allow_wrap","samples","anchors")}
        outcome = load(evidence/"holdout"/name/engine/"result.json")
        assert row["input_sha256"] == digest(source) and row["truth"] == case["truth"], name
        assert row["verdict"] == outcome["verdict"] and row["rules"] == outcome["rules"], name
        if "Published" in row["verdict"]:
            assert row["published_correct"] == (row["series"] == case["truth"]), name

    print(f"{journals} journals ARX, {chains} cadeias Python, {cassettes} replays exatos, "
          f"{pairs} pares de requisições e {len(results)} resultados conferidos.")


if __name__ == "__main__":
    main()
