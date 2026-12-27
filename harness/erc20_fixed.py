#!/usr/bin/env python3
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import mn, ops, actions
import phaseB_concurrent as pb
state = ops.load_state(); c = state["contracts"]
holder = "23a6049381fd2cfb0661d9de206613b83d53d7df"
specs = [
    ("node1", c["erc20"], actions.data_balance_of(holder), 300000, 1000, 0, "erc20-balanceOf-holder-node1"),
    ("node2", c["erc20"], actions.data_balance_of(holder), 300000, 1000, 0, "erc20-balanceOf-holder-node2"),
    ("node3", c["erc20"], "0x18160ddd", 300000, 1000, 0, "erc20-totalSupply-node3"),
]
r, rc, pend = pb.submit_calls(specs)
print("pending", list(pend), flush=True)
for x in r:
    rcpt = rc.get(x["txHash"], {})
    print(json.dumps({"label": x["label"], "txHash": x["txHash"], "found": x["txHash"] in rc,
                      "success": rcpt.get("success"), "gasUsed": rcpt.get("gasUsed"),
                      "returnData": rcpt.get("returnData"), "height": rcpt.get("mainHeight")}, sort_keys=True), flush=True)
json.dump({"phase": "erc20_reads", "results": r, "receipts": rc,
           "heights": {n: mn.block_number(n) for n in ("node1","node2","node3")}},
          open("/home/user/xrc-run/evidence/erc20_reads.json", "w"), indent=1, sort_keys=True)
