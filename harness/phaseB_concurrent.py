#!/usr/bin/env python3
"""Concurrent post-snapshot workload: one transaction per sender in each batch."""
import json, os, sys, threading, time
sys.path.insert(0, os.path.dirname(__file__))
import mn, ops, actions

NODES = ("node1","node2","node3")
lock = threading.Lock()

def wait_nodes(height, timeout=300):
    end = time.time() + timeout
    while time.time() < end:
        if all(mn.block_number(n) >= height for n in NODES):
            return True
        time.sleep(2)
    return False

def submit_calls(specs):
    """specs: list of (node, contract, data, gas, price, value, label)."""
    results = []
    def one(spec):
        node, contract, data, gas, price, value, label = spec
        r = mn.rpc(node, "xdag_personal_callContract", [contract, data, str(gas), str(price), str(value)])
        with lock:
            results.append({"node": node, "label": label, "rpc": r,
                            "ok": isinstance(r, dict) and r.get("code") == 0,
                            "txHash": r.get("result", [None,None,None])[2] if isinstance(r, dict) and isinstance(r.get("result"), list) and len(r.get("result")) >= 3 else None})
    ts = [threading.Thread(target=one, args=(s,)) for s in specs]
    for t in ts: t.start()
    for t in ts: t.join()
    pending = {r["txHash"]: r for r in results if r["ok"] and r["txHash"]}
    receipts = {}
    end = time.time() + 900
    while pending and time.time() < end:
        for tx in list(pending):
            rr = mn.rpc("node1", "xdag_getXrcReceipt", [tx])
            if isinstance(rr, dict) and rr.get("found"):
                receipts[tx] = rr
                del pending[tx]
        if pending:
            time.sleep(2)
    maxh = max([rr.get("mainHeight", 0) for rr in receipts.values()] or [0])
    if maxh:
        wait_nodes(maxh)
    state = ops.load_state()
    for r in results:
        if r["txHash"] and r["txHash"] not in state["txs"]:
            state["txs"].append(r["txHash"])
    ops.save_state(state)
    for r in results:
        ops.event({"kind": "xrc_batch", "label": r["label"], "node": r["node"], "rpc": r["rpc"],
                   "txHash": r["txHash"], "receipt": receipts.get(r["txHash"])})
    print(json.dumps({"batch": [r["label"] for r in results],
                      "found": {r["label"]: bool(r["txHash"] in receipts) for r in results},
                      "heights": {r["label"]: receipts.get(r["txHash"], {}).get("mainHeight") for r in results},
                      "success": {r["label"]: receipts.get(r["txHash"], {}).get("success") for r in results},
                      "gas": {r["label"]: receipts.get(r["txHash"], {}).get("gasUsed") for r in results}}, sort_keys=True), flush=True)
    return results, receipts, pending

def submit_legacy(node, to_name, value, remark, label):
    state = ops.load_state()
    r = mn.rpc(node, "xdag_personal_sendTransaction",
               [{"from": None, "to": state["accounts"][to_name], "value": str(value), "remark": remark}])
    return {"node": node, "to": to_name, "value": value, "remark": remark, "label": label, "rpc": r,
            "ok": isinstance(r, dict) and r.get("code") == 0}

def legacy_batch():
    state0 = ops.load_state()
    before = {n: mn.balance(n, state0["accounts"][n]) for n in NODES}
    specs = [("node1","node2",1,"workload transfer node1 to node2","transfer-node1-node2"),
             ("node2","node3",1,"workload transfer node2 to node3","transfer-node2-node3"),
             ("node3","node1",1,"workload transfer node3 to node1","transfer-node3-node1")]
    results = []
    ts = []
    for n, to, v, remark, label in specs:
        def one(n=n, to=to, v=v, remark=remark, label=label):
            r = submit_legacy(n, to, v, remark, label)
            with lock: results.append(r)
        t = threading.Thread(target=one); t.start(); ts.append(t)
    for t in ts: t.join()
    end = time.time() + 420
    while time.time() < end:
        done = True
        for n in NODES:
            cur = mn.balance(n, state0["accounts"][n])
            try:
                if float(cur) > float(before[n]) - 0.3:
                    done = False
            except Exception:
                done = False
        if done: break
        time.sleep(3)
    maxh = max(mn.block_number(n) for n in NODES)
    wait_nodes(maxh)
    state = ops.load_state()
    state.setdefault("legacy_txs", []).append({"batch": True, "specs": specs, "balancesBefore": before,
                                               "balancesAfter": {n: mn.balance(n, state0["accounts"][n]) for n in NODES},
                                               "height": maxh})
    ops.save_state(state)
    for r in results:
        ops.event({"kind": "legacy_batch", "label": r["label"], "node": r["node"], "rpc": r["rpc"]})
    print(json.dumps({"legacy batch": True, "heights": maxh,
                      "balancesAfter": {n: mn.balance(n, state0["accounts"][n]) for n in NODES},
                      "ok": {r["label"]: r["ok"] for r in results}}, sort_keys=True), flush=True)

def main():
    state = ops.load_state(); c = state["contracts"]
    # Batch 1: success, revert and out-of-gas from three different senders.
    specs = [
        ("node3", c["counter"], "0x", 200000, 1000, 0, "batch-counter-node3"),
        ("node2", c["reverter"], "0x", 200000, 1000, 0, "batch-reverter-node2"),
        ("node1", c["oog"], "0x", 200000, 1000, 0, "batch-oog-node1"),
    ]
    r, rc, pend = submit_calls(specs)
    assert not pend, pend
    by = {x["label"]: x for x in r}
    assert rc[by["batch-counter-node3"]["txHash"]]["success"] is True
    assert rc[by["batch-reverter-node2"]["txHash"]]["success"] is False
    assert rc[by["batch-oog-node1"]["txHash"]]["success"] is False
    # Batch 2: ERC-20 token transfer plus two read-only calls.
    specs = [
        ("node1", c["erc20"], actions.data_transfer(mn.ADDR["node2"], 1000), 300000, 1000, 0, "batch-erc20-transfer"),
        ("node2", c["erc20"], "0x18160ddd", 300000, 1000, 0, "batch-erc20-totalSupply-node2"),
        ("node3", c["erc20"], actions.data_balance_of(mn.ADDR["node1"]), 300000, 1000, 0, "batch-erc20-balanceOf-node1"),
    ]
    r, rc, pend = submit_calls(specs)
    assert not pend, pend
    # Batch 3: counter calls from all nodes and a value-bearing call.
    specs = [
        ("node1", c["counter"], "0x", 200000, 1000, 0, "batch-counter-node1"),
        ("node2", c["counter"], "0x", 200000, 1000, 0, "batch-counter-node2"),
        ("node3", c["counter"], "0x", 200000, 1000, 4294967296, "batch-counter-value-node3"),
    ]
    r, rc, pend = submit_calls(specs)
    assert not pend, pend
    # Batch 4: one ordinary transfer per sender.
    legacy_batch()
    # Batch 5: verify the token transfer and total supply again.
    specs = [
        ("node1", c["erc20"], actions.data_balance_of(mn.ADDR["node2"]), 300000, 1000, 0, "batch-erc20-balanceOf-node2"),
        ("node2", c["erc20"], actions.data_balance_of(mn.ADDR["node1"]), 300000, 1000, 0, "batch-erc20-balanceOf-node1-2"),
        ("node3", c["erc20"], "0x18160ddd", 300000, 1000, 0, "batch-erc20-totalSupply-2"),
    ]
    r, rc, pend = submit_calls(specs)
    assert not pend, pend
    # Burst: two concurrent 10M-gas out-of-gas calls.
    before = {n: mn.rpc(n, "xdag_gasPrice") for n in NODES}
    specs = [
        ("node1", c["oog"], "0x", 10000000, 1000, 0, "batch-oog-burst-node1"),
        ("node2", c["oog"], "0x", 10000000, 1000, 0, "batch-oog-burst-node2"),
    ]
    r, rc, pend = submit_calls(specs)
    after = {n: mn.rpc(n, "xdag_gasPrice") for n in NODES}
    burst = {"before": before, "after": after,
             "receipts": {x["label"]: rc.get(x["txHash"]) for x in r},
             "txHashes": {x["label"]: x["txHash"] for x in r}, "pending": list(pend)}
    json.dump(burst, open("/home/user/xrc-run/evidence/oog_burst.json", "w"), indent=1, sort_keys=True)
    print("phase B concurrent complete", {n: mn.block_number(n) for n in NODES},
          "burst", {x["label"]: rc.get(x["txHash"], {}).get("mainHeight") for x in r},
          "gas", {n: after[n].get("lastBlockGasUsed") for n in after}, flush=True)
    json.dump({"phase": "post_snapshot_concurrent", "heights": {n: mn.block_number(n) for n in NODES}},
              open("/home/user/xrc-run/evidence/phaseB.json", "w"), indent=1, sort_keys=True)

if __name__ == "__main__":
    main()
