#!/usr/bin/env python3
import json, os, sys, time, hashlib
sys.path.insert(0, os.path.dirname(__file__))
import mn

BASE = "/home/user/xrc-run"
STATE = os.path.join(BASE, "state.json")
OUT = os.path.join(BASE, "evidence", "monitor")
os.makedirs(OUT, exist_ok=True)

def collect(node, port, state, prev_height):
    h = mn.block_number(port)
    if h < 0:
        return prev_height, None
    if prev_height is not None and h == prev_height:
        return prev_height, None
    rec = {"node": node, "polledAt": int(time.time()*1000), "height": h}
    hdr = mn.header(port, h)
    if isinstance(hdr, dict):
        rec["header"] = {k: hdr.get(k) for k in ("height","hash","address","blockTime","timeStamp","diff","remark","flags","state")}
        rec["refs"] = hdr.get("refs")
    rec["status"] = mn.get_status(port)
    rec["xrc"] = mn.xrc_status(port)
    rec["gasPrice"] = mn.rpc(port, "xdag_gasPrice")
    rec["totalBalance"] = mn.rpc(port, "xdag_getBalance", ["Fk7xd9mWwNuPs62dL7ztUDjmNw8vRd6J6"])  # keep helper simple
    rec["totalBalanceAll"] = mn.rpc(port, "xdag_getTotalBalance")
    rec["balances"] = {name: mn.balance(port, addr) for name, addr in state.get("accounts", {}).items()}
    rec["balancesAddress"] = {name: mn.balance(port, addr) for name, addr in state.get("addresses", {}).items()}
    contracts = {}
    for name, addr in state.get("contracts", {}).items():
        acc = mn.rpc(port, "xdag_getContractAccount", [addr])
        s0 = mn.rpc(port, "xdag_getContractStorage", [addr, "0x" + "00"*32])
        code = mn.rpc(port, "xdag_getContractCode", [addr])
        if isinstance(code, str):
            code_info = {"length": len(code), "sha256": hashlib.sha256(code.encode()).hexdigest(), "prefix": code[:80]}
        else:
            code_info = code
        contracts[name] = {"account": acc, "storage0": s0, "code": code_info}
    rec["contracts"] = contracts
    return h, rec

def main():
    state = json.load(open(STATE))
    prev = {}
    while True:
        try:
            state = json.load(open(STATE))
        except Exception:
            pass
        for node in ("node1", "node2", "node3"):
            port = mn.PORTS[node]
            try:
                prev_h, rec = collect(node, port, state, prev.get(node))
                if rec is not None:
                    with open(os.path.join(OUT, node + ".jsonl"), "a") as f:
                        f.write(json.dumps(rec, sort_keys=True) + "\n")
                    print(node, rec["height"], rec["xrc"].get("stateDigest") if isinstance(rec.get("xrc"), dict) else None, flush=True)
                prev[node] = prev_h
            except Exception as e:
                print("monitor error", node, e, flush=True)
        time.sleep(5)

if __name__ == "__main__":
    main()
