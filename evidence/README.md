# Evidence

Raw JSON results, state snapshots and database archives captured during the test. The per-height metric
streams are in `logs/per-node-metrics/`.

## Phase results

| File | Phase | Contents |
|---|---|---|
| `preactivation_checkpoint.json` | Pre-activation h54 | h54 top hash on all three nodes, archive path/size/SHA-256. |
| `old_compare.json` | v0.8.4 check at h54 | v0.8.4 store status, block hashes 1–54, balances, total balance. |
| `old_compare_diff.json` | v0.8.4 check at h54 | Difference summary: `count: 0`, `problems: []`. |
| `snapshot_phase.json` | Snapshot restore | Snapshot height/source hash, snapshot archive SHA-256, make-snapshot output, boot command, height after snapshot boot / advance / restart, final hashes (h85) and final XRC status. |
| `reorg_phase.json` | Controlled reorg | Common tip h112, fork-A/fork-B hashes and transactions, pre-reorg counter storage, fork-A receipt before and after convergence, fork-B receipt, converged state and receipts, log tails. |
| `oog_burst.json` | 20M-gas block | Base-fee/gas status before and after, receipts and transaction hashes for the two concurrent 10M-gas out-of-gas calls. |
| `erc20_reads.json` | ERC-20 reads | Read-call results at h112 (three nodes) and receipts. |
| `height_table.json` | Comparison | Per-height comparison table (72 entries). |

## State snapshots

`snapshots/` holds per-node RPC snapshots:

- `preactivation-h54-node{1,2,3}.json` — h54 pre-activation comparison (block hashes, balances, XRC status).
- `pre-reorg-node{1,2,3}.json` — full state at the common tip h112 before the reorg.
- `final-blocks-node{1,2,3}.json` — final h120 state, including blocks 1–120, XRC status, contracts and
  receipts.

## Archives

| Archive | Contents |
|---|---|
| `old-reference-h40.tgz` | v0.8.4 reference store at h40 (RocksDB directories). |
| `preactivation-h54-node2.tgz` | v1.0.0 pre-activation store from node 2 at h54, used for the v0.8.4 check. SHA-256 `60294b3dc1507749e358133fb03bea49ee80b6a25692dda081977174a223d5b7`. |
| `snapshot-node2-h82.tgz` | Snapshot package generated on node 2 at h82 (`SNAPSHOT/`). SHA-256 `f6fac0c2e09cb54c79edf4b19717c11346d8dc5248520b7ea19e9249a1df5886`. |

No wallet files, private keys or mnemonics are contained in these archives or snapshots.

Some captured JSON records contain the test-host paths under which the files were originally written
(`/home/user/xrc-run/…`); those paths are historical metadata only.
