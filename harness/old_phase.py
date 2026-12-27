#!/usr/bin/env python3
"""Reference-chain phase: wait for reward maturity, consolidate rewards on v0.8.4,
send three legacy XRC1 memos, then stop the v0.8.4 nodes."""
import json, os, subprocess, sys, time, datetime
sys.path.insert(0, os.path.dirname(__file__))
import mn, admin

BASE = "/home/user/xrc-run"
LOG = os.path.join(BASE, "evidence", "old_phase.log")
OUT = os.path.join(BASE, "evidence", "old_phase.json")

def log(*a):
    line = datetime.datetime.utcnow().isoformat() + " " + " ".join(str(x) for x in a)
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")

def sh(ip, cmd):
    r = subprocess.run(["/tmp/nssh", ip, cmd], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        log("ssh rc", r.returncode, cmd, r.stdout[-500:], r.stderr[-500:])
    return r.stdout

def header_hash(node, h):
    hdr = mn.header(node, h)
    return hdr.get("hash") if isinstance(hdr, dict) else None

REMARKS = [
    "XRC1 preactivation legacy memo 01",
    "XRC1 preactivation legacy memo 02",
    "XRC1 preactivation legacy memo 03",
]

log("old phase waiting")
# Wait for at least 32 epochs of reward maturity for block 1, height 30, and a common tip.
while True:
    try:
        b1 = mn.header("old1", 1)
        now = time.time()
        age = now - b1["blockTime"] / 1000.0
        h1 = mn.block_number("old1"); h2 = mn.block_number("old2")
        if age >= 2055 and h1 >= 30:
            break
        log("wait", "height", h1, h2, "block1_age_s", round(age,1))
    except Exception as e:
        log("wait error", repr(e))
    time.sleep(15)

log("conditions met at heights", h1, h2, "block1_age_s", round(age,1))
# Stop old2 so the reference node mines the remaining blocks alone.
sh("106", "cd ~/xrc-mn/old2 && ./stop.sh")
log("old2 stopped")
time.sleep(8)
# Consolidate mature mining rewards into the v0.8.4 wallet account (node3's wallet).
acct = mn.ADDR["node3"]
before = mn.balance("old1", acct)
log("balance before consolidation", before)
out = admin.run(26011, "xrc-admin-pass", "xfertonew", timeout=30)
log("xfertonew output", out[-1200:])
funded = False
for attempt in range(8):
    end = time.time() + 180
    while time.time() < end:
        bal = mn.balance("old1", acct)
        try:
            if float(bal) > float(before) + 100:
                funded = True
                log("funded", bal, "attempt", attempt)
                break
        except Exception:
            pass
        time.sleep(5)
    if funded:
        break
    # No mature block belonged to this node yet; try again after more blocks age.
    log("not funded yet, retrying xfertonew", "balance", mn.balance("old1", acct))
    out = admin.run(26011, "xrc-admin-pass", "xfertonew", timeout=30)
    log("xfertonew retry output", out[-600:])
if not funded:
    log("FATAL: consolidation failed")
    sys.exit(1)

# Send three ordinary legacy transactions whose remarks begin with XRC1.
height_before = mn.block_number("old1")
bal_before = mn.balance("old1", acct)
sends = []
for remark in REMARKS:
    req = {"from": None, "to": mn.ADDR["node1"], "value": "4", "remark": remark}
    r = mn.rpc("old1", "xdag_personal_sendTransaction", [req, "xrctestpass"])
    sends.append({"remark": remark, "rpc": r, "height": mn.block_number("old1")})
    log("sent legacy memo", remark, json.dumps(r, sort_keys=True)[:500])
    time.sleep(1)
# Wait until the account balance has dropped by the three 4-XDAG transfers (plus fees).
deadline = time.time() + 420
while time.time() < deadline:
    bal = mn.balance("old1", acct)
    try:
        drop = float(bal_before) - float(bal)
    except Exception:
        drop = 0
    if drop >= 11.9:
        break
    time.sleep(4)
log("memo balance before/after", bal_before, mn.balance("old1", acct), "height", mn.block_number("old1"))
# Allow one more main block so the chain is stable before the snapshot of the store.
target = mn.block_number("old1") + 1
while time.time() < deadline and mn.block_number("old1") < target:
    time.sleep(3)

final_h = mn.block_number("old1")
final_hash = header_hash("old1", final_h)
final_status = mn.get_status("old1")
log("stopping old1 at", final_h, final_hash)
sh("107", "cd ~/xrc-mn/old && ./stop.sh")
result = {
    "phase": "old_reference_chain",
    "stoppedAt": int(time.time()*1000),
    "height": final_h,
    "hash": final_hash,
    "status": final_status,
    "block1": b1,
    "sends": sends,
    "node3Balance": mn.balance("old1", acct),
    "node1Balance": mn.balance("old1", mn.ADDR["node1"]),
    "node2Balance": mn.balance("old1", mn.ADDR["node2"]),
    "remarks": REMARKS,
}
json.dump(result, open(OUT, "w"), indent=1, sort_keys=True)
log("old phase complete", final_h, final_hash)
