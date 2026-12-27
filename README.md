# XDAGJ v1.0.0 (XRC) Multi-Machine Test Evidence

This repository collects the test report, logs, configurations, harness and raw evidence for the
three-machine validation of **XDAGJ v1.0.0 with XRC smart contracts**.

- **Report:** [English](XRC_MultiMachine_Test_Report_v1.0.0.md)
- **Distribution package:** [`xdagj-1.0.0-distribution.zip`](https://github.com/skxcoco/xdagj1.0-multi-machine-test/releases/download/v1.0.0/xdagj-1.0.0-distribution.zip) (release asset)
- **Tested commit:** `c5a7587227dd1bd96670e7da7d95b36bd020d5a2` (branch `fix/xrc-multinode-recovery`)

## At a glance

| Item | Value |
|---|---|
| Network | Private devnet, `chainId = 22598` |
| Nodes | Three independent machine: `node1` 192.168.0.105 (miner), `node2` 192.168.0.106 (snapshot source), `node3` 192.168.0.107 (snapshot target, fork-B miner) |
| XRC activation height | **55** |
| Final height | **120** |
| Final XRC state digest | `0x14172b981eb79c142a5dcae3f5d54fbe672a79b4166fa8c4b891165da899afbd` |
| Automated tests | **715 passed**, 0 failed, 0 errors, 0 skipped (`mvn -o test`) |

## Results

- **Pre-activation history (h1–54).** v0.8.4 generated h1–40, including three ordinary transfers whose
  32-byte remarks begin with `XRC1`. The v1.0.0 nodes loaded that store, continued to h54 and included three
  more ordinary `XRC1` remarks at h41. At h54 all three nodes had identical main-block hashes 1–54, balances,
  contract state (inactive) and base fee (200). A v0.8.4 binary opened a byte-copy of the same h54 store and
  reported identical hashes 1–54 and balances (0 differences).
- **Post-activation agreement (h55–120).** At every common height, all three nodes agreed on main-block hash,
  XRC state digest, base fee, last-block gas used, burned supply, account balances, contract
  code/storage/balances and XRC receipts. A full block-hash comparison at height 120 covered blocks 1–120
  with zero differences.
- **Workload.** Five contracts were deployed, including a 6.4 KB ERC-20 with a 16-block payload chain; the
  main workload contains 20 XRC transactions (contract creations, successful calls, reverts, out-of-gas
  calls). Ordinary transfers from all three senders, a multi-sender concurrent batch, a 20,000,000-gas block
  (two concurrent 10M-gas out-of-gas calls) and ERC-20 `totalSupply`/`balanceOf` calls were also executed.
- **Snapshot recovery.** `node3` was wiped and restored from a snapshot taken on `node2` at height 82. It
  advanced to height 85, restarted normally (no snapshot boot arguments) and matched the continuously
  running nodes.
- **Controlled reorg.** `node1`/`node2` built fork A to height 115, `node3` built a heavier fork B to
  height 119. Nodes 1 and 2 unwound from 115 to 112 (`unwind number = 3`) and all three converged at
  height 120. The fork-A receipt was absent on all nodes; the fork-B receipt was present on all nodes.
- **Build/tests.** `mvn -o test`: 715 tests, 0 failures, 0 errors, 0 skipped.

Key hashes are listed in Appendix B of the report.

## Repository layout

```text
.
├── README.md            repository overview (this file)
├── XRC_MultiMachine_Test_Report_v1.0.0.md
├── logs/                                full raw node logs, captured excerpts, per-node metrics, operation logs
├── evidence/                            raw JSON state snapshots, phase results and archives
├── configs/                             node, fork-B and v0.8.4 reference configurations
├── harness/                             test harness and node control scripts as run
├── checksums/                           SHA-256 checksum for the release artifact
└── SHA256SUMS                           checksums for the distribution package and the report
```

See [logs/README.md](logs/README.md), [evidence/README.md](evidence/README.md),
[configs/README.md](configs/README.md) and [harness/README.md](harness/README.md) for details.

## Release artifact

The distribution package is provided as a release asset:

| Artifact | SHA-256 |
|---|---|
| [`xdagj-1.0.0-distribution.zip`](https://github.com/skxcoco/xdagj1.0-multi-machine-test/releases/download/v1.0.0/xdagj-1.0.0-distribution.zip) | `0e91af0224574641728ce75653b424458da59fa036d67891b907bc1987b6f421` |

The package contains the executable jar built from the tested commit and used in the three-node run. The
SHA-256 value is also recorded in [`checksums/release-artifacts.sha256`](checksums/release-artifacts.sha256);
the local `SHA256SUMS` covers the package and the report.

## Reproducing

Build the tested commit and run the automated tests:

```bash
mvn -o -DskipTests package
mvn -o test
```

[report](XRC_MultiMachine_Test_Report_v1.0.0.md#9-reproduction-notes)
