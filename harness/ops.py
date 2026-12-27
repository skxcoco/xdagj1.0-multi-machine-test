#!/usr/bin/env python3
import json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import mn

BASE = "/home/user/xrc-run"
EVENTS = os.path.join(BASE, "evidence", "events.jsonl")

def event(rec):
    os.makedirs(os.path.dirname(EVENTS), exist_ok=True)
    rec = dict(rec)
    rec.setdefault("at", int(time.time()*1000))
    with open(EVENTS, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")

def load_state():
    return json.load(open(os.path.join(BASE, "state.json")))

def save_state(state):
    tmp = os.path.join(BASE, "state.json.tmp")
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1, sort_keys=True)
    os.replace(tmp, os.path.join(BASE, "state.json"))

def send_legacy(node, to_name, value, remark, old=False, password="xrctestpass"):
    state = load_state()
    req = {"from": None, "to": state["accounts"][to_name], "value": str(value), "remark": remark}
    params = [req] if not old else [req, password]
    r = mn.rpc(node, "xdag_personal_sendTransaction", params)
    rec = {"kind": "legacy", "node": node, "to": to_name, "value": value, "remark": remark,
           "heightAtSubmit": mn.block_number(node), "rpc": r}
    event(rec)
    return r

def send_legacy_wait(node, to_name, value, remark, old=False, timeout=300):
    state = load_state()
    before = mn.balance(node, state["accounts"][node])
    r = send_legacy(node, to_name, value, remark, old=old)
    results = r.get("result") if isinstance(r, dict) else None
    if not (isinstance(r, dict) and r.get("code") == 0 and isinstance(results, list)):
        return {"ok": False, "rpc": r}
    addrs = [x for x in results if isinstance(x, str) and not x.startswith("The") and "invalid" not in x.lower()]
    deadline = time.time() + timeout
    while time.time() < deadline:
        cur = mn.balance(node, state["accounts"][node])
        try:
            if float(cur) < float(before) - value * 0.5:
                return {"ok": True, "rpc": r, "txBlocks": addrs, "balanceBefore": before, "balanceAfter": cur,
                        "confirmedHeight": mn.block_number(node)}
        except Exception:
            pass
        time.sleep(2)
    return {"ok": False, "rpc": r, "timeout": True, "balanceBefore": before,
            "balanceAfter": mn.balance(node, state["accounts"][node])}

def xrc_rpc(node, method, params):
    return mn.rpc(node, method, params)

def xrc_submit_wait(node, method, params, label, wait_node="node1", timeout=900):
    r = mn.rpc(node, method, params)
    rec = {"kind": "xrc", "label": label, "node": node, "method": method,
           "heightAtSubmit": mn.block_number(node), "rpc": r}
    event(rec)
    res = r.get("result") if isinstance(r, dict) else None
    if not (isinstance(r, dict) and r.get("code") == 0 and isinstance(res, list) and len(res) >= 3):
        return {"ok": False, "rpc": r}
    tx_hash = res[2]
    receipt = mn.wait_receipt(wait_node, tx_hash, timeout=timeout)
    event({"kind": "receipt", "label": label, "txHash": tx_hash, "waitNode": wait_node, "receipt": receipt})
    return {"ok": True, "rpc": r, "txHash": tx_hash, "contract": res[1], "receipt": receipt}

def deploy(node, init_code, gas, gas_price, value, label, wait_node="node1"):
    return xrc_submit_wait(node, "xdag_personal_deployContract",
                           [init_code, str(gas), str(gas_price), str(value)], label, wait_node)

def call(node, contract, data, gas, gas_price, value, label, wait_node="node1"):
    return xrc_submit_wait(node, "xdag_personal_callContract",
                           [contract, data, str(gas), str(gas_price), str(value)], label, wait_node)

def collect_receipts(state, port_list=("node1","node2","node3")):
    out = {}
    for tx in state.get("txs", []):
        out[tx] = {n: mn.rpc(n, "xdag_getXrcReceipt", [tx]) for n in port_list}
    return out

def all_heads(nodes=("node1","node2","node3")):
    return {n: mn.block_number(n) for n in nodes}

def wait_same_height(nodes=("node1","node2","node3"), timeout=1200, poll=3):
    end = time.time() + timeout
    while time.time() < end:
        hs = all_heads(nodes)
        vals = set(hs.values())
        if len(vals) == 1 and next(iter(vals)) > 0:
            return hs
        time.sleep(poll)
    return all_heads(nodes)
