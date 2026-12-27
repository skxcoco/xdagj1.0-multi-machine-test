#!/usr/bin/env python3
"""Stop node2, create a snapshot, restore node3 from it, advance, restart and compare."""
import json, os, subprocess, sys, time, datetime, hashlib
sys.path.insert(0, os.path.dirname(__file__))
import mn

BASE = "/home/user/xrc-run"
EVID = os.path.join(BASE, "evidence")
SNAP = os.path.join(EVID, "snapshots")
os.makedirs(SNAP, exist_ok=True)
LOG = os.path.join(EVID, "snapshot_phase.log")

def log(*a):
    line = datetime.datetime.utcnow().isoformat() + " " + " ".join(str(x) for x in a)
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")

def run(ip, cmd, timeout=180, input_bytes=None):
    r = subprocess.run(["/tmp/nssh", ip, cmd], input=input_bytes, capture_output=True, timeout=timeout)
    if r.returncode != 0:
        log("cmd rc", r.returncode, cmd, (r.stderr or b"")[-500:])
    return r

def sh(ip, cmd, timeout=180):
    r = run(ip, cmd, timeout)
    return (r.stdout or b"").decode(errors="replace")

def wait_node_up(node, min_height=1, timeout=300):
    end = time.time() + timeout
    while time.time() < end:
        h = mn.block_number(node)
        if h >= min_height:
            return h
        time.sleep(3)
    return mn.block_number(node)

def wait_all_same(nodes=("node1","node2","node3"), timeout=1200):
    end = time.time() + timeout
    while time.time() < end:
        hs = {n: mn.block_number(n) for n in nodes}
        if len(set(hs.values())) == 1 and next(iter(hs.values())) > 0:
            return hs
        time.sleep(4)
    return {n: mn.block_number(n) for n in nodes}

def main():
    result = {"phase": "snapshot_restore_restart"}
    hs = wait_all_same(("node1","node2"))
    log("starting snapshot phase at", hs)
    h_before = mn.block_number("node2")
    hash_before = mn.header("node2", h_before).get("hash")
    result["snapshotSourceHeight"] = h_before
    result["snapshotSourceHash"] = hash_before
    # Stop node2 and create the snapshot.
    log(sh("106", "cd ~/xrc-mn/node2 && ./stop.sh"))
    time.sleep(2)
    out = sh("106", "cd ~/xrc-mn/node2 && XDAGJ_WALLET_PASSWORD=xrctestpass ./run.sh --makesnapshot", timeout=300)
    log("make snapshot output:", out[-1200:])
    result["makeSnapshotOutput"] = out
    snap_height = None; next_frame = None
    for line in out.splitlines():
        if line.startswith("snapshot height:"):
            snap_height = int(line.split(":",1)[1].strip())
        if line.startswith("next start frame:"):
            next_frame = line.split(":",1)[1].strip()
    result["snapshotHeight"] = snap_height
    result["nextStartFrame"] = next_frame
    log("snapshot height", snap_height, "next frame", next_frame)
    # Archive the snapshot package locally for evidence.
    arch = os.path.join(EVID, "snapshot-node2-h%s.tgz" % snap_height)
    with open(arch, "wb") as f:
        subprocess.run(["/tmp/nssh", "106", "tar czf - -C /home/node/xrc-mn/node2/devnet/rocksdb/xdagdb SNAPSHOT"],
                       stdout=f, timeout=300)
    result["snapshotArchive"] = arch
    result["snapshotArchiveSha256"] = hashlib.sha256(open(arch,"rb").read()).hexdigest()
    # Restart node2 normally.
    log(sh("106", "cd ~/xrc-mn/node2 && ./start.sh"))
    # Stop node3, back up its database, wipe it, install the snapshot.
    log(sh("107", "cd ~/xrc-mn/node3 && ./stop.sh"))
    time.sleep(2)
    log(sh("107", "cd ~/xrc-mn/node3 && tar czf ~/xrc-mn/node3-db-pre-snapshot.tgz -C devnet/rocksdb xdagdb"))
    log(sh("107", "cd ~/xrc-mn/node3 && rm -rf devnet/rocksdb/xdagdb && mkdir -p devnet/rocksdb/xdagdb"))
    r = run("107", "tar xzf - -C /home/node/xrc-mn/node3/devnet/rocksdb/xdagdb", timeout=300,
            input_bytes=open(arch, "rb").read())
    log("extract snapshot rc", r.returncode, r.stderr.decode(errors="replace")[-500:])
    # Boot node3 from the snapshot using the documented boot arguments.
    boot_cmd = "cd ~/xrc-mn/node3 && XDAGJ_WALLET_PASSWORD=xrctestpass ./start.sh --enablesnapshot true %d %s" % (
        snap_height, next_frame)
    log("starting node3 with boot args", boot_cmd)
    result["bootCommand"] = boot_cmd
    log(sh("107", boot_cmd))
    h_after_boot = wait_node_up("node3", snap_height, timeout=300)
    log("node3 after boot", h_after_boot)
    result["heightAfterSnapshotBoot"] = h_after_boot
    # Let it advance at least three blocks beyond the snapshot and catch up.
    target = snap_height + 3
    end = time.time() + 600
    while time.time() < end and mn.block_number("node3") < target:
        time.sleep(4)
    log("node3 advanced to", mn.block_number("node3"))
    result["heightAfterAdvance"] = mn.block_number("node3")
    # Restart normally, without any snapshot boot arguments.
    log(sh("107", "cd ~/xrc-mn/node3 && ./stop.sh"))
    time.sleep(2)
    log(sh("107", "cd ~/xrc-mn/node3 && ./start.sh"))
    h_restart = wait_node_up("node3", target, timeout=300)
    log("node3 after normal restart", h_restart)
    result["heightAfterRestart"] = h_restart
    # Collect the import/restart log excerpts and wait for all nodes to converge.
    logs = {}
    for node, ip, d in (("node2","106","node2"), ("node3","107","node3")):
        logs[node] = sh(ip, "strings ~/xrc-mn/%s/logs/xdag-info.log | tail -n 400" % d)
    result["logTail"] = {k: v[-12000:] for k, v in logs.items()}
    hs = wait_all_same(("node1","node2","node3"), timeout=1200)
    log("final heights", hs)
    result["finalHeights"] = hs
    if len(set(hs.values())) == 1:
        h = next(iter(hs.values()))
        result["finalHeight"] = h
        result["finalHashes"] = {n: mn.header(n, h).get("hash") for n in ("node1","node2","node3")}
        result["finalXrc"] = {n: mn.xrc_status(n) for n in ("node1","node2","node3")}
    json.dump(result, open(os.path.join(EVID, "snapshot_phase.json"), "w"), indent=1, sort_keys=True)
    log("snapshot phase complete", result.get("finalHeight"))

if __name__ == "__main__":
    main()
