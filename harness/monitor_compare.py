#!/usr/bin/env python3
import json, os, sys
BASE = "/home/user/xrc-run/evidence/monitor"
NODES = ("node1","node2","node3")
recs = {}
for n in NODES:
    path = os.path.join(BASE, n + ".jsonl")
    d = {}
    if os.path.exists(path):
        for line in open(path):
            try:
                r = json.loads(line)
                d[int(r["height"])] = r
            except Exception:
                pass
    recs[n] = d
common = sorted(set(recs["node1"]) & set(recs["node2"]) & set(recs["node3"]))
problems = []
rows = []
for h in common:
    a, b, c = (recs[n][h] for n in NODES)
    def key(r):
        x = r.get("xrc") or {}
        return (r.get("header",{}).get("hash"), x.get("stateDigest"), x.get("baseFee"),
                x.get("lastAppliedHeight"), x.get("burnedSupplyNative"), x.get("lastBlockGasUsed"),
                json.dumps(r.get("balances"), sort_keys=True), json.dumps(r.get("contracts"), sort_keys=True))
    if key(a) != key(b) or key(a) != key(c):
        problems.append((h, key(a), key(b), key(c)))
    x = a.get("xrc") or {}
    rows.append({"height": h, "hash": a.get("header",{}).get("hash"), "digest": x.get("stateDigest"),
                 "baseFee": x.get("baseFee"), "gasUsed": x.get("lastBlockGasUsed"),
                 "burnedNative": x.get("burnedSupplyNative"), "applied": x.get("lastAppliedHeight"),
                 "balances": a.get("balances")})
print("common heights", len(common), "from", common[0] if common else None, "to", common[-1] if common else None)
print("differences", len(problems))
for p in problems[:10]:
    print("DIFF", p[0], p[1], p[2], p[3])
json.dump(rows, open("/home/user/xrc-run/evidence/height_table.json","w"), indent=1, sort_keys=True)
