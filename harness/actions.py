#!/usr/bin/env python3
"""Named actions for the post-activation workload. Each action updates state.json/events.jsonl."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import mn, ops

BASE = "/home/user/xrc-run"
ERC20 = open("/home/user/xdagj/src/test/resources/solidity/erc20.con").read().strip()
COUNTER = "600a600c600039600a6000f360005460010160005500"
REVERTER = "6005600c60003960056000f360006000fd"
OOG = "6004600c60003960046000f35b600056"
RETURN42 = "600a600c600039600a6000f3602a60005260206000f3"
ZERO32 = "0x" + "00"*32

def addr_pad(hex40):
    return "0"*24 + hex40

def data_balance_of(hex40):
    return "0x70a08231" + addr_pad(hex40)

def data_transfer(hex40, amount):
    return "0xa9059cbb" + addr_pad(hex40) + format(amount, "064x")

def add_tx(state, label, res):
    if res.get("ok") and res.get("txHash"):
        if res["txHash"] not in state["txs"]:
            state["txs"].append(res["txHash"])
    ops.save_state(state)

def deploy_action(node, code, gas, price, label, contract_key=None):
    state = ops.load_state()
    res = ops.deploy(node, code, gas, price, 0, label, wait_node="node1")
    if res.get("ok") and contract_key:
        state["contracts"][contract_key] = res["contract"]
    add_tx(state, label, res)
    print(json.dumps({"label": label, "ok": res.get("ok"), "contract": res.get("contract"),
                      "txHash": res.get("txHash"), "receiptFound": isinstance(res.get("receipt"), dict) and res["receipt"].get("found"),
                      "success": res.get("receipt", {}).get("success") if isinstance(res.get("receipt"), dict) else None,
                      "gasUsed": res.get("receipt", {}).get("gasUsed") if isinstance(res.get("receipt"), dict) else None,
                      "error": res.get("receipt", {}).get("error") if isinstance(res.get("receipt"), dict) else None}, sort_keys=True))
    return res

def call_action(node, contract, data, gas, price, value, label):
    state = ops.load_state()
    res = ops.call(node, contract, data, gas, price, value, label, wait_node="node1")
    add_tx(state, label, res)
    rc = res.get("receipt") if isinstance(res.get("receipt"), dict) else {}
    print(json.dumps({"label": label, "ok": res.get("ok"), "txHash": res.get("txHash"),
                      "found": rc.get("found"), "success": rc.get("success"), "gasUsed": rc.get("gasUsed"),
                      "error": rc.get("error"), "returnData": rc.get("returnData")}, sort_keys=True))
    return res

def legacy_action(node, to, value, remark, label=None):
    state = ops.load_state()
    res = ops.send_legacy_wait(node, to, value, remark)
    if res.get("ok"):
        state.setdefault("legacy_txs", []).append({"node": node, "to": to, "value": value, "remark": remark,
                                                   "txBlocks": res.get("txBlocks"), "height": res.get("confirmedHeight")})
        ops.save_state(state)
    ops.event({"kind": "legacy_result", "label": label or remark, "node": node, "to": to,
               "value": value, "remark": remark, "result": res})
    print(json.dumps({"label": label or remark, "ok": res.get("ok"), "txBlocks": res.get("txBlocks"),
                      "balanceAfter": res.get("balanceAfter"), "height": res.get("confirmedHeight")}, sort_keys=True))
    return res

def main():
    state = ops.load_state()
    acct = state["accounts"]
    act = sys.argv[1] if len(sys.argv) > 1 else ""
    if act == "topup":
        legacy_action("node3", "node1", 300, "fund node1 for post-activation workload", "topup-node1")
    elif act == "fund-node2":
        legacy_action("node1", "node2", 100, "fund node2 for post-activation workload", "fund-node2")
    elif act == "deploy-counter":
        deploy_action("node1", COUNTER, 500000, 1000, "deploy-counter", "counter")
    elif act == "deploy-reverter":
        deploy_action("node1", REVERTER, 200000, 1000, "deploy-reverter", "reverter")
    elif act == "deploy-oog":
        deploy_action("node1", OOG, 500000, 1000, "deploy-oog", "oog")
    elif act == "deploy-erc20":
        deploy_action("node1", ERC20, 5000000, 300, "deploy-erc20", "erc20")
    elif act == "deploy-counter-node2":
        deploy_action("node2", COUNTER, 500000, 1000, "deploy-counter-node2", "counter2")
    elif act == "deploy-return42":
        deploy_action("node1", RETURN42, 300000, 1000, "deploy-return42", "return42")
    elif act == "counter-node1":
        call_action("node1", state["contracts"]["counter"], "0x", 200000, 1000, 0, "call-counter-node1")
    elif act == "counter-node2":
        call_action("node2", state["contracts"]["counter"], "0x", 200000, 1000, 0, "call-counter-node2")
    elif act == "counter-node3":
        call_action("node3", state["contracts"]["counter"], "0x", 200000, 1000, 0, "call-counter-node3")
    elif act == "counter-value":
        call_action("node1", state["contracts"]["counter"], "0x", 200000, 1000, 4294967296, "call-counter-with-value")
    elif act == "reverter-node1":
        call_action("node1", state["contracts"]["reverter"], "0x", 200000, 1000, 0, "call-reverter-node1")
    elif act == "reverter-node3":
        call_action("node3", state["contracts"]["reverter"], "0x", 200000, 1000, 0, "call-reverter-node3")
    elif act == "oog-node1":
        call_action("node1", state["contracts"]["oog"], "0x", 50000, 1000, 0, "call-oog-node1")
    elif act == "oog-node2":
        call_action("node2", state["contracts"]["oog"], "0x", 50000, 1000, 0, "call-oog-node2")
    elif act == "erc20-total-supply":
        call_action("node1", state["contracts"]["erc20"], "0x18160ddd", 500000, 1000, 0, "erc20-totalSupply")
    elif act == "erc20-balance-node1":
        call_action("node1", state["contracts"]["erc20"], data_balance_of(acct["node1"]), 500000, 1000, 0, "erc20-balanceOf-node1")
    elif act == "erc20-balance-node2":
        call_action("node1", state["contracts"]["erc20"], data_balance_of(acct["node2"]), 500000, 1000, 0, "erc20-balanceOf-node2")
    elif act == "erc20-transfer-node2":
        call_action("node1", state["contracts"]["erc20"], data_transfer(acct["node2"], 1000), 300000, 1000, 0, "erc20-transfer-node2")
    elif act == "pre-xrc1-burst":
        # Three legacy remarks beginning with XRC1, submitted back-to-back from one sender.
        # Before the fix these were mistaken for XRC transactions and could stall the orphan queue.
        node = "node1"; to = "node2"
        remarks = ["XRC1 preactivation latest memo 01", "XRC1 preactivation latest memo 02",
                   "XRC1 preactivation latest memo 03"]
        before = mn.balance(node, acct[node])
        sends = []
        for remark in remarks:
            r = ops.send_legacy(node, to, 1, remark)
            sends.append({"remark": remark, "rpc": r, "height": mn.block_number(node)})
            time.sleep(0.2)
        deadline = time.time() + 420
        bal = before
        while time.time() < deadline:
            bal = mn.balance(node, acct[node])
            try:
                drop = float(before) - float(bal)
            except Exception:
                drop = 0
            if drop >= 2.95:
                break
            time.sleep(3)
        state = ops.load_state()
        state.setdefault("legacy_txs", []).append({"node": node, "to": to, "value": 3,
                                                   "remarks": remarks, "burst": True,
                                                   "sends": sends, "height": mn.block_number(node)})
        ops.save_state(state)
        ops.event({"kind": "legacy_burst", "label": "pre-xrc1-burst", "node": node, "remarks": remarks,
                   "balanceBefore": before, "balanceAfter": bal, "height": mn.block_number(node), "sends": sends})
        print(json.dumps({"label": "pre-xrc1-burst", "balanceBefore": before, "balanceAfter": bal,
                          "height": mn.block_number(node), "sends": [s.get("rpc") for s in sends]}, sort_keys=True))
    elif act == "transfer-node1-node2":
        legacy_action("node1", "node2", 1, "workload transfer node1 to node2")
    elif act == "transfer-node2-node3":
        legacy_action("node2", "node3", 1, "workload transfer node2 to node3")
    elif act == "transfer-node3-node1":
        legacy_action("node3", "node1", 1, "workload transfer node3 to node1")
    elif act == "counter2-node2":
        call_action("node2", state["contracts"]["counter2"], "0x", 200000, 1000, 0, "call-counter2-node2")
    elif act == "oog-burst":
        # Two concurrent 10M-gas out-of-gas calls from node1 and node2.
        import threading
        results = {}
        def one(node):
            results[node] = call_action(node, state["contracts"]["oog"], "0x", 10000000, 1000, 0,
                                        "oog-burst-" + node)
        ts = [threading.Thread(target=one, args=(n,)) for n in ("node1", "node2")]
        for t in ts: t.start()
        for t in ts: t.join()
        print(json.dumps({"burst": {k: v.get("txHash") for k, v in results.items()}}, sort_keys=True))
    else:
        print("unknown action", act)
        sys.exit(2)

if __name__ == "__main__":
    main()
