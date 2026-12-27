#!/usr/bin/env python3
import argparse, hashlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import mn

BASE = "/home/user/xrc-run"
STATE = os.path.join(BASE, "state.json")
OUT = os.path.join(BASE, "evidence", "snapshots")
os.makedirs(OUT, exist_ok=True)

def compact_header(h):
    if not isinstance(h, dict):
        return h
    keys = ("height", "hash", "address", "blockTime", "timeStamp", "diff", "remark", "flags", "state", "type")
    return {k: h.get(k) for k in keys}

def collect(node, height, state, include_blocks=True, heights=None):
    port = mn.PORTS[node]
    rec = {"node": node, "label": None, "collectedAt": int(time.time()*1000), "requestedHeight": height}
    rec["status"] = mn.get_status(port)
    rec["xrcStatus"] = mn.xrc_status(port)
    rec["gasPrice"] = mn.rpc(port, "xdag_gasPrice")
    rec["totalBalance"] = mn.rpc(port, "xdag_getTotalBalance")
    rec["balances"] = {name: mn.balance(port, addr) for name, addr in state.get("accounts", {}).items()}
    rec["contracts"] = {}
    for name, addr in state.get("contracts", {}).items():
        acc = mn.rpc(port, "xdag_getContractAccount", [addr])
        s0 = mn.rpc(port, "xdag_getContractStorage", [addr, "0x" + "00"*32])
        code = mn.rpc(port, "xdag_getContractCode", [addr])
        code_info = None
        if isinstance(code, str):
            code_info = {"length": len(code), "sha256": hashlib.sha256(code.encode()).hexdigest(), "prefix": code[:80]}
        else:
            code_info = code
        rec["contracts"][name] = {"account": acc, "storage0": s0, "code": code_info}
    rec["receipts"] = {}
    for tx in state.get("txs", []):
        rec["receipts"][tx] = mn.rpc(port, "xdag_getXrcReceipt", [tx])
    if include_blocks:
        rec["blocks"] = {}
        hs = heights if heights is not None else range(1, height + 1)
        for h in hs:
            if h > height:
                break
            rec["blocks"][str(h)] = compact_header(mn.header(port, h))
    return rec

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--height", type=int, required=True)
    ap.add_argument("--nodes", default="node1,node2,node3")
    ap.add_argument("--no-blocks", action="store_true")
    ap.add_argument("--heights", default="")
    args = ap.parse_args()
    state = json.load(open(STATE))
    heights = [int(x) for x in args.heights.split(",") if x] if args.heights else None
    for node in args.nodes.split(","):
        rec = collect(node, args.height, state, not args.no_blocks, heights)
        rec["label"] = args.label
        path = os.path.join(OUT, f"{args.label}-{node}.json")
        with open(path, "w") as f:
            json.dump(rec, f, indent=1, sort_keys=True)
        print("wrote", path, "height", mn.block_number(node), "xrc", rec["xrcStatus"].get("lastAppliedHeight") if isinstance(rec["xrcStatus"], dict) else None)

if __name__ == "__main__":
    main()
