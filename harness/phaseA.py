#!/usr/bin/env python3
"""After activation: fund the accounts, deploy contracts and execute the first calls."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import mn, ops, actions

STATE = "/home/user/xrc-run/state.json"

def need(cond, msg):
    if not cond:
        raise SystemExit("FAILED: " + msg)

def wait_activation(height=55):
    end = time.time() + 900
    while time.time() < end:
        if all(mn.block_number(n) >= height for n in ("node1","node2","node3")):
            st = {n: mn.xrc_status(n).get("lastAppliedHeight") for n in ("node1","node2","node3")}
            if all(v == height for v in st.values()):
                return st
            if any(isinstance(v, int) and v > height for v in st.values()):
                return st
        time.sleep(4)
    raise SystemExit("activation timeout")

st = wait_activation(55)
print("activation applied", st, flush=True)

# Fund the two non-mining nodes from the account that holds the consolidated old rewards.
res = actions.legacy_action("node3", "node1", 300, "fund node1 for post-activation workload", "topup-node1")
need(res.get("ok"), "node3->node1 topup")
res = actions.legacy_action("node1", "node2", 100, "fund node2 for post-activation workload", "fund-node2")
need(res.get("ok"), "node1->node2 topup")

# Deployments (including a 6.4 KB ERC-20 with a 16-block payload chain).
for fn, args, label in [
    (actions.deploy_action, ("node1", actions.COUNTER, 500000, 1000, "deploy-counter", "counter"), "deploy-counter"),
    (actions.deploy_action, ("node1", actions.REVERTER, 200000, 1000, "deploy-reverter", "reverter"), "deploy-reverter"),
    (actions.deploy_action, ("node1", actions.OOG, 500000, 1000, "deploy-oog", "oog"), "deploy-oog"),
    (actions.deploy_action, ("node1", actions.ERC20, 5000000, 300, "deploy-erc20", "erc20"), "deploy-erc20"),
    (actions.deploy_action, ("node2", actions.COUNTER, 500000, 1000, "deploy-counter-node2", "counter2"), "deploy-counter-node2"),
]:
    r = fn(*args)
    rc = r.get("receipt") or {}
    need(r.get("ok") and rc.get("found") and rc.get("success"), label)
    time.sleep(2)

# First calls: success, revert, out-of-gas, ERC-20 reads and a token transfer.
r = actions.call_action("node1", ops.load_state()["contracts"]["counter"], "0x", 200000, 1000, 0, "call-counter-node1")
need(r.get("receipt", {}).get("found") and r["receipt"].get("success"), "counter call")
r = actions.call_action("node1", ops.load_state()["contracts"]["reverter"], "0x", 200000, 1000, 0, "call-reverter-node1")
need(r.get("receipt", {}).get("found") and not r["receipt"].get("success"), "reverter call should revert")
r = actions.call_action("node2", ops.load_state()["contracts"]["oog"], "0x", 50000, 1000, 0, "call-oog-node2")
need(r.get("receipt", {}).get("found") and not r["receipt"].get("success"), "out-of-gas call should fail")
r = actions.call_action("node1", ops.load_state()["contracts"]["erc20"], "0x18160ddd", 500000, 1000, 0, "erc20-totalSupply")
need(r.get("receipt", {}).get("found") and r["receipt"].get("success"), "erc20 totalSupply")
r = actions.call_action("node1", ops.load_state()["contracts"]["erc20"],
                        actions.data_transfer(mn.ADDR["node2"], 1000), 300000, 1000, 0,
                        "erc20-transfer-node2")
need(r.get("receipt", {}).get("found") and r["receipt"].get("success"), "erc20 transfer")
r = actions.call_action("node1", ops.load_state()["contracts"]["erc20"],
                        actions.data_balance_of(mn.ADDR["node2"]), 300000, 1000, 0,
                        "erc20-balanceOf-node2")
need(r.get("receipt", {}).get("found") and r["receipt"].get("success"), "erc20 balanceOf node2")

print("phase A complete at heights", {n: mn.block_number(n) for n in ("node1","node2","node3")}, flush=True)
json.dump({"phase": "post_activation_A", "heights": {n: mn.block_number(n) for n in ("node1","node2","node3")}},
          open("/home/user/xrc-run/evidence/phaseA.json", "w"), indent=1, sort_keys=True)
