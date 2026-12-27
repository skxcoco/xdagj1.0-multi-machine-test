#!/usr/bin/env python3
"""Controlled reorganization: node1/node2 build fork A, isolated node3 builds a heavier fork B."""
import json, os, sys, time, datetime
sys.path.insert(0, os.path.dirname(__file__))
import mn, ops, nodecmd
BASE = "/home/user/xrc-run"
EVID = os.path.join(BASE, "evidence")
LOG = os.path.join(EVID, "reorg_phase.log")

def log(*a):
    line = datetime.datetime.utcnow().isoformat() + " " + " ".join(str(x) for x in a)
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")

def same_tip(nodes=("node1","node2","node3"), timeout=900):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        hs = {n: mn.block_number(n) for n in nodes}
        last = hs
        if len(set(hs.values())) == 1 and next(iter(hs.values())) > 0:
            h = next(iter(hs.values()))
            hashes = {n: mn.header(n, h).get("hash") for n in nodes}
            if len(set(hashes.values())) == 1:
                return hs, hashes
        time.sleep(1)
    return last, {}

def diffnum(port):
    s = mn.get_status(port)
    try:
        return int(s["maxdifficulty"] if "maxdifficulty" in s else s.get("netDiff","0"), 16)
    except Exception:
        try:
            return int(s.get("curDiff","0"), 16)
        except Exception:
            return 0

def main():
    state = ops.load_state()
    counter = state["contracts"]["counter"]
    result = {"phase": "controlled_reorg"}
    # Start from a common tip.
    hs, hashes = same_tip(("node1","node2","node3"), 300)
    hR = mn.block_number("node1")
    hashR = mn.header("node1", hR).get("hash")
    log("common tip", hR, hashR, hs)
    result["commonTip"] = {"height": hR, "hash": hashR}
    storage_before = mn.rpc("node1", "xdag_getContractStorage", [counter, "0x"+"00"*32])
    result["counterStorageBefore"] = storage_before

    # Stop the future fork-B node; node1/node2 keep mining fork A.
    nodecmd.stop("node3")
    log("node3 stopped at", hR)
    # Fork A transaction, submitted to node1.
    resA = ops.call("node1", counter, "0x", 200000, 1000, 0, "reorg-forkA-counter", wait_node="node1")
    txA = resA.get("txHash")
    result["forkATx"] = txA
    result["forkAReceiptOnNode1Before"] = resA.get("receipt")
    # Let fork A advance at least two blocks and node2 follow it.
    targetA = hR + 2
    end = time.time() + 600
    while time.time() < end:
        if mn.block_number("node1") >= targetA and mn.block_number("node2") == mn.block_number("node1"):
            h = mn.block_number("node1")
            if mn.header("node1", h).get("hash") == mn.header("node2", h).get("hash"):
                break
        time.sleep(2)
    A = mn.block_number("node1")
    A_diff = mn.get_status("node1").get("curDiff")
    result["forkA"] = {"height": A, "hash": mn.header("node1", A).get("hash"),
                       "topDiff": A_diff,
                       "receiptNode1": mn.rpc("node1","xdag_getXrcReceipt",[txA]),
                       "receiptNode2": mn.rpc("node2","xdag_getXrcReceipt",[txA])}
    log("fork A", A, result["forkA"]["hash"])
    # Stop both fork-A nodes.
    nodecmd.stop("node1"); nodecmd.stop("node2")
    time.sleep(2)
    # Node3 becomes the only miner, starting from the common tip and building fork B.
    nodecmd.set_generate("node3", "true")
    nodecmd.start("node3")
    log("node3 restarted as miner")
    # Wait until node3 starts producing blocks, then submit the fork-B contract call.
    end = time.time() + 600
    while time.time() < end and mn.block_number("node3") <= hR:
        time.sleep(3)
    log("node3 height", mn.block_number("node3"))
    resB = ops.call("node3", counter, "0x", 200000, 1000, 0, "reorg-forkB-counter", wait_node="node3")
    txB = resB.get("txHash")
    result["forkBTx"] = txB
    result["forkBReceiptOnNode3"] = resB.get("receipt")
    # Build B longer/heavier than A.
    targetB = max(A + 2, hR + 4)
    A_diff_int = int(A_diff, 16) if isinstance(A_diff, str) else 0
    end = time.time() + 900
    while time.time() < end:
        hb = mn.block_number("node3")
        if hb >= targetB and diffnum("node3") > A_diff_int:
            break
        time.sleep(4)
    B = mn.block_number("node3")
    result["forkB"] = {"height": B, "hash": mn.header("node3", B).get("hash"),
                       "topDiff": mn.get_status("node3").get("curDiff"),
                       "receiptNode3": mn.rpc("node3","xdag_getXrcReceipt",[txB])}
    log("fork B", B, result["forkB"]["hash"])
    # Restore node1/node2 (node1 must not mine now) and wait for them to reorganize onto B.
    nodecmd.set_generate("node1", "false")
    nodecmd.start("node1"); nodecmd.start("node2")
    log("node1/node2 restarted on fork A")
    hs2, hashes2 = same_tip(("node1","node2","node3"), 900)
    log("tips after reconnect", hs2, hashes2)
    result["afterReorg"] = {"heights": hs2, "hashes": hashes2}
    B2 = mn.block_number("node1")
    # Capture the converged state from node3 immediately, then freeze the chain.
    conv = {}
    for n in ("node1","node2","node3"):
        conv[n] = {
            "hash": mn.header(n, B2).get("hash"),
            "xrc": mn.xrc_status(n),
            "storage0": mn.rpc(n, "xdag_getContractStorage", [counter, "0x"+"00"*32]),
            "balance": mn.rpc(n, "xdag_getBalance", [mn.ADDR[n]]),
            "receiptA": mn.rpc(n, "xdag_getXrcReceipt", [txA]) if txA else None,
            "receiptB": mn.rpc(n, "xdag_getXrcReceipt", [txB]) if txB else None,
        }
    nodecmd.stop("node3")
    log("node3 stopped at convergence")
    result["convergedHeight"] = B2
    result["converged"] = conv
    # Save log excerpts.
    for node in ("node1","node2","node3"):
        ip = nodecmd.NODE[node][0]
        d = nodecmd.NODE[node][1]
        txt = nodecmd.sh(ip, "strings ~/xrc-mn/%s/logs/xdag-info.log | tail -n 800" % d)
        result.setdefault("logTail", {})[node] = txt[-16000:]
    json.dump(result, open(os.path.join(EVID, "reorg_phase.json"), "w"), indent=1, sort_keys=True)
    log("reorg phase complete", B2)

if __name__ == "__main__":
    main()
