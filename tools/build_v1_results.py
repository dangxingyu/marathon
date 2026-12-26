"""Build v1-results.json from the 12 audited Marathon v1 test receipts.

    cd <marathon-bench> && AWS_PROFILE=cw PYTHONPATH=marin:src python3 <site>/tools/build_v1_results.py <site>/v1-results.json
"""
import json, sys
from store import read
from marathon.stats import compare

out = sys.argv[1]
NAME = {"frozen": "Frozen", "naive": "Naive", "replay": "Replay"}
RECIPE = {
    "weekly": {"frozen": "parent, no stream training", "naive": "Muon, lr 3e-4, 2 passes of each week",
               "replay": "Muon, lr 2e-4, 4 passes, half of each batch from earlier weeks"},
    "daily": {"frozen": "parent, no stream training", "naive": "Muon, lr 2e-4, 4 passes of each day",
              "replay": "Muon, lr 2e-4, 4 passes, half of each batch from earlier days"},
}
D = {"generated_at": None, "model": "Nano, 12.2M parameters, shared parent", "seeds": [42, 2026], "tracks": {}}
for t, k in (("weekly", "w"), ("daily", "d")):
    R = {(b, s): read(f"marathon/runs/v4/{t}/tm5-mt-{k}-{b}-s{s}.json") for b in NAME for s in (42, 2026)}
    ps = R[("frozen", 42)]["periods"]
    T = {"labels": [p["id"] for p in ps], "first_test": next(i for i, p in enumerate(ps) if p["half"] == "test"), "series": {}, "rows": []}
    for b in NAME:
        T["series"][b] = [round((a["bpb"] + c["bpb"]) / 2, 5) for a, c in zip(R[(b, 42)]["periods"], R[(b, 2026)]["periods"])]
        sc = [R[(b, s)]["score_test"] for s in (42, 2026)]
        T["rows"].append(dict(key=b, method=NAME[b], recipe=RECIPE[t][b], test=round(sum(sc) / 2, 4), seeds=[round(x, 4) for x in sc],
                              dev=round(sum(R[(b, s)]["score_dev"] for s in (42, 2026)) / 2, 4),
                              minutes=round(sum(R[(b, s)]["total_seconds"] for s in (42, 2026)) / 2 / 60, 1)))
    tid = lambda r: {p["id"]: p["bpb"] for p in r["periods"] if p["half"] == "test"}
    T["vs_naive"] = {s: compare(tid(R[("replay", s)]), tid(R[("naive", s)]), t) for s in (42, 2026)}
    T["rows"].sort(key=lambda r: r["test"])
    for i, r in enumerate(T["rows"]): r["rank"] = i + 1
    D["tracks"][t] = T
import datetime
D["generated_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
open(out, "w").write(json.dumps(D, separators=(",", ":")))
print({t: [(r["method"], r["test"], r["minutes"]) for r in T["rows"]] for t, T in D["tracks"].items()})
