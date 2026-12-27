#!/usr/bin/env python3
import argparse, json, os, sys
BASE = "/home/user/xrc-run/evidence/snapshots"

XRC_KEYS = ["activationHeight", "chainId", "evmVersion", "blockGasLimit", "blockGasTarget",
            "baseFee", "suggestedGasPrice", "lastBlockGasUsed", "lastAppliedHeight",
            "stateDigest", "stateCorrupted", "burnedSupplyNative", "storageDepositPoolNative"]

def load(label, node):
    return json.load(open(os.path.join(BASE, f"{label}-{node}.json")))

def diff(label, nodes=("node1","node2","node3")):
    recs = {n: load(label, n) for n in nodes}
    problems = []
    refn = nodes[0]; ref = recs[refn]
    for n in nodes[1:]:
        rec = recs[n]
        for k in XRC_KEYS:
            a = ref.get("xrcStatus", {}).get(k); b = rec.get("xrcStatus", {}).get(k)
            if a != b:
                problems.append((n, "xrcStatus."+k, a, b))
        if ref.get("balances") != rec.get("balances"):
            problems.append((n, "balances", ref.get("balances"), rec.get("balances")))
        if ref.get("contracts") != rec.get("contracts"):
            problems.append((n, "contracts", ref.get("contracts"), rec.get("contracts")))
        # blocks
        rb = ref.get("blocks", {}); nb = rec.get("blocks", {})
        for h in sorted(set(rb) | set(nb), key=lambda x: int(x)):
            a = (rb.get(h) or {}).get("hash"); b = (nb.get(h) or {}).get("hash")
            if a != b:
                problems.append((n, f"block {h} hash", a, b))
        # receipts
        rr = ref.get("receipts", {}); nr = rec.get("receipts", {})
        for tx in sorted(set(rr) | set(nr)):
            if rr.get(tx) != nr.get(tx):
                problems.append((n, f"receipt {tx}", rr.get(tx), nr.get(tx)))
    print(f"label {label}: compared {len(nodes)} nodes")
    for n in nodes:
        r = recs[n]
        print(" ", n, "head", r["status"]["nmain"], "xrcHeight", r["xrcStatus"].get("lastAppliedHeight"),
              "digest", r["xrcStatus"].get("stateDigest"), "baseFee", r["xrcStatus"].get("baseFee"),
              "burned", r["xrcStatus"].get("burnedSupplyNative"))
    if problems:
        print("DIFFERENCES:", len(problems))
        for p in problems[:40]:
            print("  ", p)
    else:
        print("NO DIFFERENCES in compared fields")
    return problems

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("label")
    ap.add_argument("--nodes", default="node1,node2,node3")
    a = ap.parse_args()
    diff(a.label, tuple(a.nodes.split(",")))
