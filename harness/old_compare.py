#!/usr/bin/env python3
"""Start v0.8.4 on a byte-copy of the latest pre-activation store (height 44) and compare."""
import json, os, sys, time, datetime, subprocess
sys.path.insert(0, os.path.dirname(__file__))
import mn
BASE = "/home/user/xrc-run"
EVID = os.path.join(BASE, "evidence")
PORT = "oldrefcheck"
LOG = os.path.join(EVID, "old_compare.log")

def log(*a):
    line = datetime.datetime.utcnow().isoformat() + " " + " ".join(str(x) for x in a)
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")

def sh(ip, cmd, timeout=180, input_bytes=None):
    r = subprocess.run(["/tmp/nssh", ip, cmd], input=input_bytes, capture_output=True, timeout=timeout)
    if r.returncode != 0:
        log("ssh rc", r.returncode, cmd, r.stderr.decode(errors="replace")[-500:])
    return r.stdout.decode(errors="replace")

def main():
    # Port 20201 is an SSH tunnel to node107:10103 (oldrefcheck RPC).
    target = {n: 20201 for n in ("oldrefcheck",)}
    # Query through a local tunnel using a temporary helper.
    import urllib.request
    def rpc(method, params=None):
        body = json.dumps({"jsonrpc":"2.0","method":method,"params":params or [],"id":1}).encode()
        req = urllib.request.Request("http://127.0.0.1:20201/", data=body, headers={"Content-Type":"application/json"})
        return json.loads(urllib.request.urlopen(req, timeout=30).read().decode()).get("result")
    end = time.time() + 180
    height = -1
    while time.time() < end:
        try:
            height = int(rpc("xdag_blockNumber"))
            if height >= 54:
                break
        except Exception:
            pass
        time.sleep(2)
    log("oldrefcheck height", height)
    rec = {"height": height,
           "status": rpc("xdag_getStatus"),
           "totalBalance": rpc("xdag_getTotalBalance"),
           "balances": None,
           "blocks": {}}
    state = json.load(open(os.path.join(BASE, "state.json")))
    rec["balances"] = {name: rpc("xdag_getBalance", [addr]) for name, addr in state["accounts"].items()}
    for h in range(1, min(54, height) + 1):
        rec["blocks"][str(h)] = rpc("xdag_getBlockByNumber", [str(h), "0"])
    json.dump(rec, open(os.path.join(EVID, "old_compare.json"), "w"), indent=1, sort_keys=True)
    # Compare with the latest build's preactivation snapshot.
    latest = json.load(open(os.path.join(EVID, "snapshots", "preactivation-h54-node2.json")))
    problems = []
    for name in state["accounts"]:
        a = rec["balances"].get(name); b = latest["balances"].get(name)
        if a != b:
            problems.append(("balance", name, a, b))
    for h in range(1, 55):
        a = (rec["blocks"].get(str(h)) or {}).get("hash")
        b = (latest["blocks"].get(str(h)) or {}).get("hash")
        if a != b:
            problems.append(("block", h, a, b))
    print("problems", problems[:10], "count", len(problems))
    log("problems", len(problems))
    json.dump({"problems": problems[:50], "count": len(problems)},
              open(os.path.join(EVID, "old_compare_diff.json"), "w"), indent=1, sort_keys=True)

if __name__ == "__main__":
    main()
