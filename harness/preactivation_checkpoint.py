#!/usr/bin/env python3
"""Freeze the chain at the last pre-activation height (44), collect a cross-version
checkpoint, and archive node2's database before activation."""
import json, os, subprocess, sys, time, datetime, hashlib
sys.path.insert(0, os.path.dirname(__file__))
import mn, nodecmd, snapshot
BASE = "/home/user/xrc-run"
EVID = os.path.join(BASE, "evidence")
TARGET = 54
LOG = os.path.join(EVID, "preactivation_checkpoint.log")

def log(*a):
    line = datetime.datetime.utcnow().isoformat() + " " + " ".join(str(x) for x in a)
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")

def main():
    state = json.load(open(os.path.join(BASE, "state.json")))
    # Poll until all three nodes have the same tip at height 44.
    while True:
        try:
            hs = {n: mn.block_number(n) for n in ("node1","node2","node3")}
            if min(hs.values()) >= TARGET:
                if max(hs.values()) > TARGET:
                    log("missed target: heights", hs)
                    return
                if len(set(hs.values())) == 1:
                    h = next(iter(hs.values()))
                    hashes = {n: mn.header(n, h).get("hash") for n in ("node1","node2","node3")}
                    if len(set(hashes.values())) == 1:
                        break
        except Exception as e:
            log("poll error", repr(e))
        time.sleep(1)
    log("all nodes at pre-activation height", TARGET)
    result = {"phase": "preactivation_checkpoint", "height": TARGET,
              "hashes": hashes}
    # Stop node1 (the miner) to freeze the chain before the activation height.
    nodecmd.stop("node1")
    log("node1 stopped at", TARGET)
    # Collect the state of the two nodes that remain available.
    for n in ("node2","node3"):
        rec = snapshot.collect(n, TARGET, state, include_blocks=True)
        rec["label"] = "preactivation-h54"
        json.dump(rec, open(os.path.join(EVID, "snapshots", f"preactivation-h54-{n}.json"), "w"), indent=1, sort_keys=True)
    # Archive node2's store while the chain is frozen at height 44.
    nodecmd.stop("node2")
    log("node2 stopped for archive")
    arch = os.path.join(EVID, "preactivation-h54-node2.tgz")
    r = subprocess.run(["/tmp/nssh", "106",
                        "tar czf - -C /home/node/xrc-mn/node2/devnet/rocksdb xdagdb"],
                       capture_output=True, timeout=300)
    open(arch, "wb").write(r.stdout)
    result["archive"] = arch
    result["archiveSha256"] = hashlib.sha256(r.stdout).hexdigest()
    result["archiveBytes"] = len(r.stdout)
    log("archived node2 store", len(r.stdout), result["archiveSha256"][:16])
    nodecmd.start("node2")
    nodecmd.start("node1")
    log("node2/node1 restarted")
    # Collect all three before node1 resumes block generation (it waits ~100 s after start).
    for n in ("node1","node2","node3"):
        end = time.time() + 90
        while time.time() < end and mn.block_number(n) < TARGET:
            time.sleep(2)
        rec = snapshot.collect(n, TARGET, state, include_blocks=True)
        rec["label"] = "preactivation-h54"
        json.dump(rec, open(os.path.join(EVID, "snapshots", f"preactivation-h54-{n}.json"), "w"), indent=1, sort_keys=True)
        log("collected", n, "height", mn.block_number(n))
    json.dump(result, open(os.path.join(EVID, "preactivation_checkpoint.json"), "w"), indent=1, sort_keys=True)
    log("checkpoint complete")

if __name__ == "__main__":
    main()
