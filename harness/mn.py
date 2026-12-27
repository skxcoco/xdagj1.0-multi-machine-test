#!/usr/bin/env python3
"""Helpers for the XRC multi-machine test (local orchestration through SSH tunnels)."""
import json, time, urllib.request, urllib.error

PORTS = {"node1": 20001, "node2": 20002, "node3": 20003,
         "old1": 20101, "old2": 20102}
ADDR = {
    "node1": "Fk7xd9mWwNuPs62dL7ztUDjmNw8vRd6J6",
    "node2": "G2LymnosfanWZVcYas16tyH5eaSVRt3Cr",
    "node3": "LAuBQ2TFEdhYhtJgUAUrMYCF8DH3J4wX6",
}
HEX = {
    "node1": "a1b974d88a2994c62603a946b135a67ce24aef53",
    "node2": "a4cafaeedd278d2053f09cdc75159f3aca35eb11",
    "node3": "d249b0cb1c46c77f8cf14ad780c6c723e1cfa6bd",
}

def url(port):
    if isinstance(port, str):
        port = PORTS[port]
    return f"http://127.0.0.1:{port}/"

def rpc(port, method, params=None, timeout=30):
    body = json.dumps({"jsonrpc": "2.0", "method": method,
                       "params": params if params is not None else [], "id": 1}).encode()
    req = urllib.request.Request(url(port), data=body, headers={"Content-Type": "application/json"})
    last = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read().decode())
            if data.get("error") is not None:
                return {"error": data["error"]}
            return data.get("result")
        except Exception as e:
            last = e
            time.sleep(0.5)
    return {"error": str(last)}

def block_number(port):
    r = rpc(port, "xdag_blockNumber")
    try:
        return int(r)
    except Exception:
        return -1

def wait_height(port, height, timeout=900, poll=3):
    end = time.time() + timeout
    while time.time() < end:
        h = block_number(port)
        if h >= height:
            return h
        time.sleep(poll)
    return block_number(port)

def wait_all_height(ports, height, timeout=900, poll=3):
    end = time.time() + timeout
    while time.time() < end:
        hs = {p: block_number(p) for p in ports}
        if all(v >= height for v in hs.values()):
            return hs
        time.sleep(poll)
    return {p: block_number(p) for p in ports}

def wait_receipt(port, txhash, timeout=900, poll=3):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        r = rpc(port, "xdag_getXrcReceipt", [txhash])
        last = r
        if isinstance(r, dict) and r.get("found"):
            return r
        time.sleep(poll)
    return last

def wait_txblock(port, addr, timeout=900, poll=3):
    end = time.time() + timeout
    while time.time() < end:
        r = rpc(port, "xdag_getBlockByHash", [addr, "0"])
        if isinstance(r, dict) and r.get("state") in ("Accepted", "Main"):
            return r
        time.sleep(poll)
    return r

def xrc_status(port):
    return rpc(port, "xdag_xrcStatus")

def header(port, height):
    return rpc(port, "xdag_getBlockByNumber", [str(height), "0"])

def balance(port, address):
    return rpc(port, "xdag_getBalance", [address])

def get_status(port):
    return rpc(port, "xdag_getStatus")
