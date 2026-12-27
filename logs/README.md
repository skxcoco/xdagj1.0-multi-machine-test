# Logs

This directory contains the complete raw node logs and the derived log material captured during the
three-node test.

## Contents

| Path | Description |
|---|---|
| `node1/`, `node2/`, `node3/` | Complete raw log directory of each v1.0.0 test node: `console.log`, `execution_status.log`, `xdag-error.log`, `xdag-info.log`. |
| `reference-v0.8.4/old-a/` | Complete raw log directory of v0.8.4 reference node A (192.168.0.107). |
| `reference-v0.8.4/old-b/` | Complete raw log directory of v0.8.4 reference node B (192.168.0.106). |
| `reference-v0.8.4/oldrefcheck/` | Complete raw log directory of the offline v0.8.4 check of the h54 store. |
| `node-log-excerpts.txt` | Selected node log lines, grouped by node and event: XRC engine initialisation, activation, h41 `XRC1` memo inclusion, snapshot import/restart, reorg unwind and the v0.8.4 reference h39/h40 blocks. |
| `per-node-metrics/node1.jsonl` | Monitor records for `node1`, one JSON object per observed main-chain height (78 lines). |
| `per-node-metrics/node2.jsonl` | Monitor records for `node2` (78 lines). |
| `per-node-metrics/node3.jsonl` | Monitor records for `node3` (80 lines; includes the snapshot boot and the reorg fork-B heights). |
| `test-operations/old_phase.log` | Driver log for generating the v0.8.4 reference chain to h40. |
| `test-operations/old_compare.log` | Driver log for opening the h54 store with v0.8.4 (h54, 0 problems). |
| `test-operations/preactivation_checkpoint.log` | Driver log for the h54 pre-activation stop/freeze. |
| `test-operations/snapshot_phase.log` | Driver log for snapshot creation at h82, restore on node 3, advance to h85 and restart. |
| `test-operations/reorg_phase.log` | Driver log for the fork-A/fork-B controlled reorg. |

## Reading the logs

- Times are the node clocks in UTC; a local chrony reference kept them aligned during the test.
- `node1/`, `node2/`, `node3/` and `reference-v0.8.4/` are complete copies of the raw log directories as
  produced on the test VMs. Their SHA-256 checksums match the source files on the nodes.
- `node-log-excerpts.txt` is a curated excerpt collection with the key lines quoted in the reports
  (activation, h41 memos, snapshot import/restart, unwind). The complete per-height observations are in
  `per-node-metrics/`, and the phase results are in `evidence/`.
- `per-node-metrics/*.jsonl` records the RPC state sampled after each new main block. Each record includes
  `height`, `node`, `polledAt`, `header`, `balances`, `contracts`, `gasPrice` and `xrc` (with `baseFee`,
  `lastBlockGasUsed`, `burnedSupplyNative`, `lastAppliedHeight`, `stateDigest`, and related fields).
- `test-operations/*.log` are the harness driver logs for each phase.

## Log file names

| File | Contents |
|---|---|
| `console.log` | Node stdout/stderr message stream. |
| `execution_status.log` | Main-block and TxBlock execution status, including XRC contract transactions. |
| `xdag-info.log` | Main node info log (startup, sync, block and peer events). |
| `xdag-error.log` | Error log (empty for the nodes in this run). |

The raw logs contain only devnet addresses and node addresses; no wallet files, private keys or mnemonics
are present.
