# Test harness

The scripts in this directory are the harness as it was run during the three-node test. They are included
for inspection and reproducibility; they are not a self-contained turnkey reproduction.

## Files

| File | Purpose |
|---|---|
| `run.sh`, `start.sh`, `stop.sh` | Start/stop an XDAGJ node (`run.sh` runs `io.xdag.Bootstrap`; the jar defaults to `xdagj-1.0.0-executable.jar` and can be overridden with `XDAG_JAR`). |
| `log4j2.xml`, `druid.properties` | Node logging and database-pool configuration used during the run. |
| `WalletInit.java` | Small helper used to initialise a devnet HD wallet. |
| `mn.py` | RPC helpers (JSON-RPC over loopback tunnels) and polling/wait helpers. |
| `ops.py` | Ordinary-transfer helpers and `state.json`/`events.jsonl` bookkeeping. |
| `actions.py` | Named post-activation workload actions (deploys, calls, ERC-20 reads). |
| `monitor.py` | Per-height polling of all three nodes into `per-node-metrics/*.jsonl`. |
| `compare.py`, `monitor_compare.py` | Snapshot and per-height comparison helpers. |
| `old_phase.py`, `old_compare.py` | v0.8.4 reference chain generation and the h54 offline check. |
| `preactivation_checkpoint.py` | Stop/freeze and compare at h54. |
| `snapshot.py`, `snapshot_phase.py` | Snapshot creation, cross-machine restore, advance and restart. |
| `phaseA.py`, `phaseB_concurrent.py`, `reorg_phase.py` | Controlled reorg: fork A, fork B and convergence. |
| `erc20_fixed.py` | ERC-20 read-call driver. |
| `nodecmd.py`, `admin.py` | SSH command helper and admin-console client. |

## Environment expected by the scripts

The scripts were run from `/home/user/xrc-run` on the orchestration host, with the node shells reached over
SSH. In particular:

- `/tmp/nssh <host-suffix> <command>` was a small SSH wrapper for the node VMs; `nodecmd.py` and several
  phase scripts call it. The wrapper itself is not included.
- The Python scripts connect to RPC through local loopback ports: `node1` → 20001, `node2` → 20002,
  `node3` → 20003, the v0.8.4 reference nodes → 20101/20102, and the v0.8.4 offline check → 20201. These were
  SSH local-forward tunnels to each node's `127.0.0.1:10001`-style RPC endpoint; the exact tunnel commands
  were issued manually and are not included.
- `state.json` (wallet addresses, test wallet password) and `events.jsonl` are intentionally not included,
  so the scripts need those values supplied before rerunning. The test account addresses are listed in
  `mn.py`; no wallet files or private keys are included.
- The tested executable jar is not stored separately in this repository. It is included in the
  `xdagj-1.0.0-distribution.zip` release asset; extract it and place it next to `run.sh`.

The full step sequence is in §9 of the reports. The phase results and logs produced by these scripts are in
`evidence/` and `logs/`.
