# XDAGJ v1.0.0 (XRC) Multi-Machine Test Report

**Test date:** 2026-12-27 (UTC, node-clock timestamps)
**Tested code:** commit `c5a7587227dd1bd96670e7da7d95b36bd020d5a2` (`fix/xrc-multinode-recovery`)
**Distribution package:** `xdagj-1.0.0-distribution.zip`, SHA-256 `0e91af0224574641728ce75653b424458da59fa036d67891b907bc1987b6f421`
**Previous-release binary used for comparison:** `xdagj-0.8.4-executable.jar`, SHA-256 `8f01e6e8b8f7dfe4a53f7164288cc0124720366af592f4d574c56e26accd39aa`
**Overall result: PASS.** No XRC consensus, snapshot-recovery or reorg divergence was observed in the
three-node run.

---

## 1. Summary

Three independent virtual machines ran XDAGJ v1.0.0 on an isolated devnet (`chainId = 22598`) with a
pre-activation history generated and checked against the available previous release (v0.8.4). The chain was
activated at main-chain height **55** and the test finished at height **120**.

The decisive results:

- **Pre-activation history (h1–54).** v0.8.4 generated h1–40, including three ordinary transfers whose
  32-byte remarks begin with `XRC1`. The v1.0.0 nodes loaded that store, continued to h54, and included three
  more ordinary `XRC1` remarks at h41. At h54 all three nodes had identical block hashes 1–54, balances,
  contract state (inactive; state digest zero) and base fee (200). A v0.8.4 binary opened a byte-copy of the
  same h54 store and reported identical block hashes 1–54 and identical test-account balances (0 differences).
- **Post-activation agreement (h55–120).** All three nodes agreed at every common height on main block hash,
  `xdag_xrcStatus.stateDigest`, base fee, last-block gas used, burned supply, account balances, contract
  code/storage/balances and XRC receipts. A full block-hash comparison at height 120 covered blocks 1–120
  with zero differences.
- **Workload.** Five contracts were deployed, including a 6.4 KB ERC-20 with a 16-block payload chain.
  Twenty XRC transactions in the main workload (contract creations, successful calls, reverts and out-of-gas
  calls), ordinary transfers from all three senders, a
  multi-sender concurrent batch, a 20,000,000-gas block (two concurrent 10M-gas out-of-gas calls) and
  ERC-20 `totalSupply`/`balanceOf` calls were executed.
- **Snapshot recovery.** Node 3 was wiped and restored from a snapshot taken on node 2 at height 82. It
  advanced to height 85, restarted normally (no snapshot boot arguments), and matched the continuously
  running nodes. The snapshot node advanced three blocks before restart.
- **Controlled reorg.** Node 1/2 built fork A to height 115, node 3 built a heavier fork B to height 119.
  Nodes 1 and 2 then unwound from 115 to 112 (logged `unwind number = 3`) and all three converged at height
  120. The fork-A receipt was absent on all nodes, the fork-B receipt was present on all nodes, and the
  counter contract storage (6) and XRC state digest were identical on all nodes.
- **Build/tests.** `mvn -o test`: **715 tests, 0 failures, 0 errors, 0 skipped**.

## 2. Scope and test basis

This report documents a sustained workload of ordinary transfers, contract
deployments and calls; pre-activation history including ordinary `XRC1` remarks compared with the previous
release; post-activation comparison of main block hashes, contract state digests, balances, base fees, burned
fees and miner tips; snapshot restore/advance/restart; and a controlled reorganization.

The network was a private devnet. All coins were test funds produced by devnet mining; no mainnet funds or
mainnet nodes were involved.

## 3. Topology and environment

| Role | Host / IP | Software | Notes |
|---|---|---|---|
| Miner / continuous node | `node1`, 192.168.0.105 | XDAGJ v1.0.0 | `node.generate.block.enable = true`; default wallet `Fk7xd9mWwNuPs62dL7ztUDjmNw8vRd6J6` |
| Snapshot source / continuous node | `node2`, 192.168.0.106 | XDAGJ v1.0.0 | Non-mining; snapshot made at h82; wallet `G2LymnosfanWZVcYas16tyH5eaSVRt3Cr` |
| Snapshot restore target / fork-B miner | `node3`, 192.168.0.107 | XDAGJ v1.0.0 | Non-mining until the reorg, then mining fork B; wallet `LAuBQ2TFEdhYhtJgUAUrMYCF8DH3J4wX6` |
| Reference node A | 192.168.0.107 | XDAGJ v0.8.4 | Generated h1–40 together with reference node B; stopped before the v1.0.0 run |
| Reference node B | 192.168.0.106 | XDAGJ v0.8.4 | Used only to bootstrap the v0.8.4 main chain |

Each node VM had 8 vCPUs, 5.3 GiB RAM and a 12 GB root filesystem, Ubuntu 26.10, Linux 7.3.0-9-generic and
OpenJDK 21.0.13.1. The build host used OpenJDK 21.0.12.1+1 and Maven 3.9.16. The three nodes were on the same
192.168.0.0/24 LAN and were the only peers of the devnet.

All times in quoted logs are the **node clocks in UTC**. A local chrony reference on node 1 and chrony
clients on nodes 2 and 3 kept the clocks aligned during the run.

## 4. Configuration and artifacts

Relevant devnet configuration (identical except for node identity, IP and the mining flag):

```hocon
admin.telnet.ip = 127.0.0.1
admin.telnet.port = 6001
admin.telnet.password = ***             # redacted
pool.ws.port = 7001
node.ip = 192.168.0.105                 # node2: .106, node3: .107
node.port = 8001
node.tag = xrc-node1
node.maxInboundConnectionsPerIp = 8
node.whiteIPs = ["192.168.0.105:8001","192.168.0.106:8001","192.168.0.107:8001"]
node.generate.block.enable = true       # node1 only; node2/node3 false (node3 true only for fork B)
node.transaction.history.enable = false
rpc.http.enabled = true
rpc.http.host = 127.0.0.1
rpc.http.port = 10001
rpc.ws.port = 10002
randomx.flags.fullmem = false
xrc.enabled = true
xrc.activationHeight = 55
xrc.chainId = 22598
xrc.maxGasLimit = 10000000
xrc.maxPayloadChunks = 64
xrc.abortHeight = -1
xrc.archive = false
```

Protocol constants (code, not configurable): block gas limit 30,000,000; block gas target 15,000,000;
initial base fee 200 native units/gas; minimum base fee 100; base fee burn 100%; per-transaction gas cap
10,000,000; payload cap 64 blocks (26 KB); storage deposit 100,000 native units/byte.

Artifact checksums:

| Artifact | SHA-256 |
|---|---|
| `xdagj-1.0.0-distribution.zip` | `0e91af0224574641728ce75653b424458da59fa036d67891b907bc1987b6f421` |
| `xdagj-0.8.4-executable.jar` (reference) | `8f01e6e8b8f7dfe4a53f7164288cc0124720366af592f4d574c56e26accd39aa` |
| `old-reference-h40.tgz` (v0.8.4 store, h40) | `bf63c60d20af1a64b4bbb255bbbc523f449da0e74d38194bf568ae30f4996953` |
| `preactivation-h54-node2.tgz` (v1.0.0 store, h54) | `60294b3dc1507749e358133fb03bea49ee80b6a25692dda081977174a223d5b7` |
| `snapshot-node2-h82.tgz` (snapshot package at h82) | `f6fac0c2e09cb54c79edf4b19717c11346d8dc5248520b7ea19e9249a1df5886` |
| node 1 / node 2 / node 3 `xdag-devnet.conf` | `9b7b57fc…` / `ba78eceb…` / `0a13cb3e…` |

The build and test commands were run from the tested checkout:

```bash
mvn -o -DskipTests package
mvn -o test
```

`mvn -o test` output ended with `Tests run: 715, Failures: 0, Errors: 0, Skipped: 0` and `BUILD SUCCESS`.

## 5. Reference chain and pre-activation history

### 5.1 v0.8.4 reference chain (h1–40)

Two v0.8.4 nodes generated the reference history. The v0.8.4 wallet requires 32 epochs for mining-reward
maturity, so the reference chain was run to h40 after consolidating mature rewards with the v0.8.4
`xfertonew` command. The final reference block was:

- height 40, full hash `22bbdff127667adbe7df5e60755ee5d71ccca039cd4caca0e8a61d9342245055`
- node-log time 03:48:16.776.

The three legacy memos were submitted as ordinary v0.8.4 transfers of 4 XDAG each from reference node A to
the node 1 account. They were packaged in main block h39, whose execution log shows three applied TxBlocks:

```text
03:47:12.225 - ========== Main Block: 0x0000000000000000e4780748a00464e10fdae197d59c650bd407a94cefc8915a ==========
03:47:12.226 - TxBlock   | Hash: 0x0000000000000000020fe688467917e6a6c7123e3cddc7be171b996523f4385e | State: 1
03:47:12.226 - TxBlock   | Hash: 0x00000000000000009368b3a3375eadb7e439f3ad4892f8cb47ada608d3df8904 | State: 1
03:47:12.226 - TxBlock   | Hash: 0x0000000000000000297b95469667e3b0b7deb4a5ae2f7513d740b508102033f6 | State: 1
```

The remarks were `XRC1 preactivation legacy memo 01/02/03` (32-byte printable remarks). v0.8.4 treated them
as ordinary transfers, as expected before the XRC namespace is activated.

### 5.2 v1.0.0 continuation (h41–54)

The v1.0.0 nodes were started from a copy of the v0.8.4 h40 store. They produced:

- h41 at 04:32:00.551, low hash `bed855e5d90954a0d221c708e68498a75a43f72e2ddb8812`
- h54 at 04:45:52.030, full hash `22061dfdf7327465ec02eca3d497bb5eb4384b30f05ad177205dd0fe65701a1d`.

At h41, node 1 applied three ordinary transfers with remarks `XRC1 preactivation latest memo 01/02/03`
(1 XDAG each, to the node 2 account):

```text
04:32:00.551 - ========== Main Block: 0x0000000000000000bed855e5d90954a0d221c708e68498a75a43f72e2ddb8812 ==========
04:32:00.553 - TxBlock   | Hash: 0x000000000000000063d32b55043f11e399fe6eed5b2c71867806ddf8a318eaaf | State: 1
04:32:00.553 - TxBlock   | Hash: 0x00000000000000002486df4158a90cdd3b0f7447838cc1ec7b43c4f621ae2302 | State: 1
04:32:00.554 - TxBlock   | Hash: 0x00000000000000002dfcde388a50625d642afb62dbcf8029f6b9d54bb25ba82f | State: 1
```

These three transactions were submitted back-to-back from the same sender. They were all included in h41 and
applied as legacy transfers, demonstrating that ordinary `XRC1` remarks do not stall the pre-activation
packing path.

### 5.3 Pre-activation comparison at h54

At h54 the three v1.0.0 nodes were stopped/frozen at a common height. The following were compared from their
RPC snapshots:

- main block hashes 1–54 (all identical);
- account balances of all three test wallets (identical);
- contract state (inactive): `lastAppliedHeight = -1`, `stateDigest = 0x00…00`, `baseFee = 200`;
- the full block-hash comparison later at height 120 also covered h1–54 and was identical.

A second, offline previous-release check was performed with the v0.8.4 binary and a byte-copy of the h54
store. v0.8.4 opened the store at height 54 and reported:

- block hashes 1–54: **0 differences** against the v1.0.0 h54 snapshot;
- balances of the three test accounts: **0 differences**;
- status: `nmain = 54`.

The comparison data is in `old_compare.json` / `old_compare_diff.json` (evidence, §10).

**Method note.** The v0.8.4 and v1.0.0 wire versions are deliberately incompatible, so a live v0.8.4/v1.0.0
P2P sync was not possible. The pre-activation check therefore used: (a) a common store generated by v0.8.4
and continued by v1.0.0, (b) a v0.8.4 binary that re-opened the extended pre-activation store, and (c) the
block-level `XrcActivationReplayTest` in the 715-test suite. The state hashes, balances and the
previous-release binary's report agree before activation.

## 6. Activation and post-activation workload

### 6.1 Activation

Main block h55 was produced at 04:50:08.747 and applied by all three nodes:

- full hash `c1eb219ef34160f37bed66264000866e68f36133bbb92ce910bb43df3f451f68`;
- `xdag_xrcStatus.lastAppliedHeight = 55`, `stateCorrupted = false` on all nodes;
- base fee after h55 was 175 (the activation block itself contained no XRC transaction).

The base-fee decay from the initial 200 to the floor of 100 under empty blocks:

| Height | 55 | 56 | 57 | 58 | 59 | 60 |
|---|---:|---:|---:|---:|---:|---:|
| Base fee for the next block | 175 | 154 | 135 | 119 | 105 | 100 |

The gas market later reacted to a high-usage block; see §6.3.

### 6.2 Contract deployments

The deployment transactions all succeeded. The 6.4 KB ERC-20 carried a 16-block payload chain and was
accepted on all nodes.

| Contract | Address | Deployer | Height | Gas used | Gas price | Burned (native) | Miner tip (native) | Runtime code |
|---|---|---|---:|---:|---:|---:|---:|---:|
| counter | `JsEQ5CcyEmXyD3jTdatDGo63Qh9ZDJobf` | node1 | 64 | 86,795 | 1000 | 8,679,500 | 78,115,500 | 10 bytes |
| reverter | `JczoG3zU51uyLbh3nLxSXZxPt7ncSVP54` | node1 | 67 | 85,519 | 1000 | 8,551,900 | 76,967,100 | 5 bytes |
| oog | `FVsUwehMfAnGLpTCbrRu96Lk7BactiHvd` | node1 | 70 | 85,315 | 1000 | 8,531,500 | 76,783,500 | 4 bytes |
| ERC-20 (`TEST`, 100,000,000 × 10¹⁸) | `NgkBQm2PWjsQheYf1GdaqpPuNVHeqHHbi` | node1 | 73 | 2,205,867 | 300 | 220,586,700 | 441,173,400 | 5,775 bytes |
| counter2 | `7LHDNeFisvTHHpHciEs8DFoT4QDoRYX1W` | node2 | 76 | 86,795 | 1000 | 8,679,500 | 78,115,500 | 10 bytes |

The ERC-20 deployment's fee was 661,760,100 native units (0.1541 XDAG); its receipt carried a `Transfer`
log for the total supply. The deployment accepted 12,852 hex characters of init code (6,426 bytes), i.e. a
16-block payload chain. The constructor of this test fixture mints the supply to the fixed address
`0x23a6049381fd2cfb0661d9de206613b83d53d7df`; the test verified `totalSupply` and `balanceOf`.

The final storage-deposit pool was 602,800,000 native units; the counter contract held 1 XDAG received from
the value-bearing call. The final contract balances/storage are in §6.6.

### 6.3 XRC calls, reverts and out-of-gas

The complete 20-receipt table is in Appendix A. Highlights:

- **h79** — `counter` call from node1: success, gas 72,892.
- **h82** — `reverter` call from node1: **failure** with `execution reverted`, gas 52,814. The receipt is
  persisted and the counter storage is unchanged by this call.
- **h90** — three concurrent calls from three different senders in one main block:
  `counter` success (node3), `reverter` failed (node2), `oog` failed with `out of gas` (node1, 200,000 gas).
- **h93** — ERC-20 `totalSupply` call from node2, success.
- **h96** — three concurrent `counter` calls from node1, node2 and node3; one carried 1 XDAG of value and
  succeeded. The counter contract balance increased by 1 XDAG.
- **h105** — ERC-20 `totalSupply` from node3, success.
- **h108** — two concurrent 10,000,000-gas `oog` calls from node1 and node2, both failed with
  `out of gas` in the **same** main block. The block used 20,000,000 gas, raised the next base fee from 100
  to 104, and returned to 100 when the following block was empty. Receipts:
  - fee paid 10,000,000,000 native each;
  - fee burned 1,000,000,000 native each;
  - miner tip 9,000,000,000 native each;
  - both receipt `mainHeight = 108`.
- **h112** — corrected ERC-20 read calls from all three senders: `balanceOf(holder)` and `totalSupply`
  all returned `0x52b7d2dcc80cd2e4000000` (100,000,000 × 10¹⁸); gas 55,249 / 55,249 / 53,889.

The two 10M-gas calls used the same block budget and exercised the aggregate block gas limit. The 20M-gas
block's effect on the gas market was observable on all nodes (`lastBlockGasUsed = 20000000`, next
`baseFee = 104`), then the fee decayed back to the floor.

### 6.4 Ordinary transfers and multi-sender concurrency

Two funding transfers were made after activation:

- node3 → node1, 300 XDAG, h58;
- node1 → node2, 100 XDAG, h61.

At h99 three ordinary transfers (1 XDAG each) were submitted concurrently, one per node:

- node1 → node2;
- node2 → node3;
- node3 → node1.

They were included in main block h99 (full hash
`b128bec0fd0ab9b5efe6a7526a374b17bc9a65cb9b1f3eca682aa2fcbb600253`). The node1 execution log shows the
three applied TxBlocks in that block.

### 6.5 Hash / state-digest agreement at confirmed heights

The three nodes' monitors polled all three RPC endpoints after every new main block. Across the 72 common
heights in the 40–112 range that had records for all three nodes, the following were compared with **zero
differences**:

- main block hash;
- `xdag_xrcStatus.stateDigest` and `lastAppliedHeight`;
- `baseFee`, `lastBlockGasUsed`, `burnedSupplyNative`;
- account balances, contract code/storage/balances.

In addition, the final full-block snapshot at height 120 compared blocks 1–120, all receipts, all balances
and all contract state across the three nodes: **zero differences**.

Selected heights (node 1 and node 2/3 agreed at every row):

| Height | Main block hash (prefix) | XRC height | State digest (prefix) | Base fee | Last block gas | Burned supply (native) |
|---:|---|---:|---|---:|---:|---:|
| 54 | `22061dfdf7327465…` | -1 | `0x0000000000000000…` | 200 | 0 | 0 |
| 55 | `c1eb219ef34160f3…` | 55 | `0xd5b271dbe8edcff4…` | 175 | 0 | 0 |
| 60 | `8dee884a86e69546…` | 60 | `0xc0e96513e27bf558…` | 100 | 0 | 0 |
| 64 | `8331fb62db07cddf…` | 64 | `0x9835bcc68c0ef934…` | 100 | 86,795 | 8,679,500 |
| 67 | `70cbb04c3287127d…` | 67 | `0x49daf91c985bde9d…` | 100 | 85,519 | 17,231,400 |
| 70 | `8c10dac96460434c…` | 70 | `0x6b07720dffc6f19f…` | 100 | 85,315 | 25,762,900 |
| 73 | `e86fc40957f0fce3…` | 73 | `0x1408e4d1aaddff6a…` | 100 | 2,205,867 | 246,349,600 |
| 76 | `58da22b5a87f0847…` | 76 | `0x86ef2c55198fe57e…` | 100 | 86,795 | 255,029,100 |
| 79 | `f21d00d09a30d5c5…` | 79 | `0x1eff332806282387…` | 100 | 72,892 | 262,318,300 |
| 82 | `73dc0a3d5487552c…` | 82 | `0x419fcd6350f15ed8…` | 100 | 52,814 | 267,599,700 |
| 85 | `1b0f665d3fa7d289…` | 85 | `0x320313b5a2b51a70…` | 100 | 0 | 267,599,700 |
| 90 | `be225e0271644273…` | 90 | `0x0942f6c339d8d554…` | 100 | 310,706 | 298,670,300 |
| 93 | `acaf71409e0150b0…` | 93 | `0x75389e48aae5c45a…` | 100 | 53,889 | 304,059,200 |
| 96 | `abb093f69e717197…` | 96 | `0x6d93be7150dccb23…` | 100 | 173,740 | 321,433,200 |
| 105 | `0cb8f773550a1282…` | 105 | `0xd576204ae961021d…` | 100 | 53,889 | 326,822,100 |
| 108 | `8ee6f6fa368ed8ea…` | 108 | `0x15f9eb61d136c889…` | 104 | 20,000,000 | 2,326,822,100 |
| 112 | `1c65494cb9cd9c86…` | 112 | `0x74491532cb252c1f…` | 100 | 164,387 | 2,343,260,800 |
| 120 | `3220cd8cbce871f7…` | 120 | `0x14172b981eb79c14…` | 100 | 0 | 2,349,050,000 |

### 6.6 Final state at height 120

After the controlled reorg and node 3's restart, all three nodes were frozen at height 120:

- final main block hash `3220cd8cbce871f7aaf0634d5a871c8e763418596058653bd229d69b096548d3`;
- `xdag_xrcStatus.stateDigest = 0x14172b981eb79c142a5dcae3f5d54fbe672a79b4166fa8c4b891165da899afbd`;
- `lastAppliedHeight = 120`, `stateCorrupted = false`;
- `baseFee = 100`, `suggestedGasPrice = 112`;
- `burnedSupplyNative = 2349050000`, `burnedSupply = 0.546930823 XDAG`;
- `storageDepositPoolNative = 602800000`;
- account balances: node1 210.266067977 XDAG, node2 100.100065777 XDAG, node3 2758.746585112 XDAG;
- counter storage slot 0 = 6, counter balance = 1 XDAG; counter2 storage 0; reverter and oog storage 0;
- ERC-20 code size 5,775 bytes, `totalSupply` and `balanceOf` returning 100,000,000 × 10¹⁸.

The final state and all 20 XRC receipts were identical on node1, node2 and node3.
At the end of the capture the three v1.0.0 nodes were left running with block generation disabled at
height 120; the v0.8.4 reference nodes were stopped.

## 7. Snapshot restore, advance and restart

Node 2 was stopped and a snapshot was created with `--makesnapshot`:

- snapshot height: **82**;
- source block hash: `73dc0a3d5487552cb23a72de362d2f7912e68f6441b13a32fb138d2ec4cccb81`;
- XRC last applied height at the snapshot: 82;
- state digest at the snapshot: `0x419fcd6350f15ed890a9ad0fe9cb439a8abf3467e0354486f184b7b3c6aba5c3`;
- `next start frame`: `1acc27e0000`;
- snapshot archive SHA-256 `f6fac0c2e09cb54c79edf4b19717c11346d8dc5248520b7ea19e9249a1df5886`.

Node 3's store was backed up, wiped, and replaced with the snapshot package from node 2. It was restarted
with the documented boot arguments:

```text
./start.sh --enablesnapshot true 82 1acc27e0000
```

The node 3 console and log show the import and the retained state:

```text
enable snapshot:true
init snapshot...
init snapshotJ done
Our balance: 37888.400000000
All amount: 83967.998577568
```

The XRC engine re-initialised at h82 with state digest `0x419fcd63…`, matching node 2's h82 state. Node 3
then advanced to h85 (three blocks after the snapshot), and was restarted **without** the snapshot boot
arguments. At h85 all three nodes reported:

- block hash `1b0f665d3fa7d2893b64f976015354cb35ec5a96c7f7d39127c398569da1a2e7`;
- XRC state digest `0x320313b5a2b51a7041ef56e42e6e6cb721d9a98beac8156080a50e385f6ecbf4`;
- `lastAppliedHeight = 85`, `baseFee = 100`, `burnedSupplyNative = 267599700`;
- identical account balances, contract state and receipts.

The monitor data shows the same hashes/digests for node 3 at h83, h84 and h85 as for the continuously running
node 1; the full h120 comparison also includes node 3. The node was advanced three blocks and then restarted
normally.

## 8. Controlled reorganization

The common tip was height 112:

- common hash `1c65494cb9cd9c8673b8566ea49dfed024b4a8a7026b03de83ceeb3c2379ebe4`.

Procedure and result:

1. Node 3 was stopped at h112.
2. Nodes 1 and 2 continued and built fork A to h115 (hash
   `d4e99eab0657027d702c69318d47e3f62fb73f1fdea679f99abedbbddaf5e9cc`). A counter call from node 1
   was included at h115 and succeeded (tx
   `0x000000000000000051aabd3faf09d94db80ce1980f1d3aa5cb5b72fa2ddb6e74`; receipt `mainHeight = 115`).
   Fork A top difficulty was `0x1a52687786b`.
3. Nodes 1 and 2 were stopped. Node 3 was started as the only miner and built fork B to h119 (hash
   `f370a906d78c5dcb776127bc34192dea2510e88891aafb6be91e115e09f758e1`). A counter call from node 3 was
   included on fork B at h116 and succeeded (tx
   `0x0000000000000000070f275381c93d0e03e726964645a4c9a291f18200cb0f2d`; receipt `mainHeight = 116`).
   Fork B top difficulty was `0x1a7d330f5c1`.
4. Nodes 1 and 2 were restarted. Both logs show:

```text
06:06:56.190 [XdagClient-thread-1] ... -- XDAG:Before unwind, height = 115, After unwind, height = 112, unwind number = 3
06:07:06.503 [SyncManager-thread-1] ... -- sync done, the last main block number = 120
```

Node 2 logged the same unwind at 06:06:56.182. All three nodes converged at height 120:

- h120 hash `3220cd8cbce871f7aaf0634d5a871c8e763418596058653bd229d69b096548d3`;
- XRC state digest `0x14172b981eb79c142a5dcae3f5d54fbe672a79b4166fa8c4b891165da899afbd` on all three.

Fork-A transaction receipt behaviour on the converged chain:

| Node | Fork-A receipt (h115) | Fork-B receipt (h116) |
|---|---|---|
| node1 | not found | found, success |
| node2 | not found | found, success |
| node3 | not found | found, success |

The counter storage slot 0 was **6** on all three nodes after convergence. The fork-A call was rolled back;
the fork-B call was applied. The converged chain's block at height 115 is the fork-B block
`6526dc12bc75e03cb4996861cb30bb47a41e247cc49c91d10be44cc0914b204c`, not the fork-A block. The fork-A
transaction was not re-included after convergence.

The complete final block-hash comparison at h120 covered blocks 1–120 with no differences. The final state,
receipts, balances and contract state at h120 were identical on all three nodes.

## 9. Reproduction notes

The complete harness, full node logs, captured node-log excerpts, per-node metrics, configurations and raw evidence are
included in this repository under `harness/`, `logs/`, `configs/`, and `evidence/`. The decisive steps were:

1. Build the tested commit and run the tests:

   ```bash
   mvn -o -DskipTests package
   mvn -o test
   ```

2. Create three devnet wallets and a three-node configuration as in §4. Start node 1 with
   `node.generate.block.enable = true` and nodes 2/3 with it false.

3. Establish a common NTP reference (chrony server on node 1, clients on nodes 2/3) and verify offsets are
   small before starting block production.

4. Generate the v0.8.4 reference chain to h40 with two v0.8.4 nodes, consolidate mature rewards with
   `xfertonew`, and send the three ordinary `XRC1` memos. Stop the reference nodes and copy the h40 store to
   the three v1.0.0 nodes.

5. Start the v1.0.0 nodes from h40. Submit the three ordinary `XRC1` memos from node 1; verify their
   inclusion in h41. Freeze at h54 and compare all three nodes; optionally open a copy with v0.8.4.

6. After activation at h55, deploy contracts with `xdag_personal_deployContract`, and call them with
   `xdag_personal_callContract` (examples below). Use the RPC methods documented in
   [XDAGJ_RPC.md](https://github.com/skxcoco/xdagj/blob/c5a7587227dd1bd96670e7da7d95b36bd020d5a2/docs/XDAGJ_RPC.md).

   ```bash
   # deploy the counter/return-42 style contract
   xdag_personal_deployContract 600a600c600039600a6000f360005460010160005500 500000 1000 0
   # call the counter with 1 XDAG of value (native unit)
   xdag_personal_callContract <counter-address> 0x 200000 1000 4294967296
   # read the ERC-20
   xdag_personal_callContract <erc20-address> 0x18160ddd 500000 1000 0
   ```

7. Create a snapshot on node 2 with `./run.sh --makesnapshot`, copy the `SNAPSHOT/` directory to node 3,
   boot node 3 with `--enablesnapshot true <height> <next-frame>`, let it advance, restart it normally, and
   compare all nodes.

8. For the controlled reorg: stop node 3; let node 1/2 build fork A; stop node 1/2; start node 3 as the
   only miner and build a heavier fork B; restart node 1/2; wait for the unwind and confirm the converged
   state and receipts.

The harness is deterministic apart from block timing; the complete evidence includes the per-height monitor
JSONL, the final block snapshots, snapshot/reorg results and the key log excerpts.

## 10. Repository contents and evidence index

| File | Purpose |
|---|---|
| `logs/node-log-excerpts.txt` | Key per-node log excerpts: activation, h41 memos, snapshot import/restart, reorg unwind |
| `logs/per-node-metrics/node{1,2,3}.jsonl` | Per-height metrics and state comparison |
| `logs/test-operations/` | Operation logs for the reference chain, h54 checkpoint, snapshot, reorg and v0.8.4 comparison |
| `logs/node{1,2,3}/` | Full raw logs of each v1.0.0 node (`console.log`, `execution_status.log`, `xdag-error.log`, `xdag-info.log`) |
| `logs/reference-v0.8.4/` | Full raw logs of the v0.8.4 reference nodes (`old-a`, `old-b`, `oldrefcheck`) |
| `evidence/snapshots/preactivation-h54-node{1,2,3}.json` | Pre-activation h54 comparison |
| `evidence/snapshots/pre-reorg-node{1,2,3}.json` | Full state at the common tip h112 before the controlled reorg |
| `evidence/snapshots/final-blocks-node{1,2,3}.json` | Final h120 comparison, blocks 1–120, receipts, contracts |
| `evidence/old_compare.json`, `old_compare_diff.json` | v0.8.4 check at h54 |
| `evidence/snapshot_phase.json`, `evidence/reorg_phase.json` | Snapshot restore/advance/restart and controlled reorg |
| `evidence/oog_burst.json` | Two-sender 20M-gas block |
| `evidence/preactivation_checkpoint.json` | Pre-activation h54 checkpoint metadata |
| `evidence/height_table.json` | Per-height comparison table |
| `evidence/erc20_reads.json` | ERC-20 read-call results |
| `evidence/old-reference-h40.tgz` | v0.8.4 reference store at h40 |
| `evidence/preactivation-h54-node2.tgz` | v1.0.0 pre-activation store used for the v0.8.4 check |
| `evidence/snapshot-node2-h82.tgz` | Snapshot package |
| `configs/` | Node and reference configuration |
| `harness/` | Test harness and node startup scripts |
| `README.md` | Repository overview and artifact checksums |
| `checksums/release-artifacts.sha256` | SHA-256 checksum for the distribution package |

No wallet files, private keys or mnemonics are included. The configuration and harness contain only the
disposable devnet test credentials used for this isolated network. The account addresses in this report are
disposable devnet test keys.

---

## Appendix A — full XRC receipt table

All 20 persisted XRC receipts at the final state (labels are those used by the harness):

| Height | Label | Op | Success | Gas used | Gas price | Burned (native) | Miner tip (native) | Error |
|---:|---|---|---|---:|---:|---:|---:|---|
| 64 | deploy-counter | CREATE | yes | 86,795 | 1000 | 8,679,500 | 78,115,500 | |
| 67 | deploy-reverter | CREATE | yes | 85,519 | 1000 | 8,551,900 | 76,967,100 | |
| 70 | deploy-oog | CREATE | yes | 85,315 | 1000 | 8,531,500 | 76,783,500 | |
| 73 | deploy-erc20 | CREATE | yes | 2,205,867 | 300 | 220,586,700 | 441,173,400 | |
| 76 | deploy-counter-node2 | CREATE | yes | 86,795 | 1000 | 8,679,500 | 78,115,500 | |
| 79 | call-counter-node1 | CALL | yes | 72,892 | 1000 | 7,289,200 | 65,602,800 | |
| 82 | call-reverter-node1 | CALL | no | 52,814 | 1000 | 5,281,400 | 47,532,600 | execution reverted |
| 90 | batch-counter-node3 | CALL | yes | 57,892 | 1000 | 5,789,200 | 52,102,800 | |
| 90 | batch-oog-node1 | CALL | no | 200,000 | 1000 | 20,000,000 | 180,000,000 | out of gas |
| 90 | batch-reverter-node2 | CALL | no | 52,814 | 1000 | 5,281,400 | 47,532,600 | execution reverted |
| 93 | batch-erc20-totalSupply-node2 | CALL | yes | 53,889 | 1000 | 5,388,900 | 48,500,100 | |
| 96 | batch-counter-node1 | CALL | yes | 57,892 | 1000 | 5,789,200 | 52,102,800 | |
| 96 | batch-counter-node2 | CALL | yes | 57,892 | 1000 | 5,789,200 | 52,102,800 | |
| 96 | batch-counter-value-node3 | CALL | yes | 57,956 | 1000 | 5,795,600 | 52,160,400 | |
| 105 | batch-erc20-totalSupply-2 | CALL | yes | 53,889 | 1000 | 5,388,900 | 48,500,100 | |
| 108 | batch-oog-burst-node1 | CALL | no | 10,000,000 | 1000 | 1,000,000,000 | 9,000,000,000 | out of gas |
| 108 | batch-oog-burst-node2 | CALL | no | 10,000,000 | 1000 | 1,000,000,000 | 9,000,000,000 | out of gas |
| 112 | erc20-balanceOf-holder-node1 | CALL | yes | 55,249 | 1000 | 5,524,900 | 49,724,100 | |
| 112 | erc20-balanceOf-holder-node2 | CALL | yes | 55,249 | 1000 | 5,524,900 | 49,724,100 | |
| 112 | erc20-totalSupply-node3 | CALL | yes | 53,889 | 1000 | 5,388,900 | 48,500,100 | |

The fork-A call at h115 and fork-B call at h116 are intentionally not in this table because they are the
reorganization traffic: the fork-A receipt is absent from the converged state (see §8), while the fork-B
receipt is present on all nodes. The ERC-20 read return data at h112 was
`0x52b7d2dcc80cd2e4000000` for both `balanceOf(holder)` and `totalSupply`.

## Appendix B — key hashes

| Item | Hash |
|---|---|
| Reference v0.8.4 top, h40 | `22bbdff127667adbe7df5e60755ee5d71ccca039cd4caca0e8a61d9342245055` |
| v1.0.0 pre-activation XRC1 memo block, h41 | `bd349e78102c1da8bed855e5d90954a0d221c708e68498a75a43f72e2ddb8812` |
| v1.0.0 pre-activation top, h54 | `22061dfdf7327465ec02eca3d497bb5eb4384b30f05ad177205dd0fe65701a1d` |
| Activation block, h55 | `c1eb219ef34160f37bed66264000866e68f36133bbb92ce910bb43df3f451f68` |
| Snapshot source, h82 | `73dc0a3d5487552cb23a72de362d2f7912e68f6441b13a32fb138d2ec4cccb81` |
| Post-restart, h85 | `1b0f665d3fa7d2893b64f976015354cb35ec5a96c7f7d39127c398569da1a2e7` |
| Ordinary-transfer batch block, h99 | `b128bec0fd0ab9b5efe6a7526a374b17bc9a65cb9b1f3eca682aa2fcbb600253` |
| Pre-reorg common tip, h112 | `1c65494cb9cd9c8673b8566ea49dfed024b4a8a7026b03de83ceeb3c2379ebe4` |
| Fork A top, h115 | `d4e99eab0657027d702c69318d47e3f62fb73f1fdea679f99abedbbddaf5e9cc` |
| Fork B top, h119 | `f370a906d78c5dcb776127bc34192dea2510e88891aafb6be91e115e09f758e1` |
| Final top, h120 | `3220cd8cbce871f7aaf0634d5a871c8e763418596058653bd229d69b096548d3` |
| Final XRC state digest | `0x14172b981eb79c142a5dcae3f5d54fbe672a79b4166fa8c4b891165da899afbd` |
| Fork-B transaction | `0x0000000000000000070f275381c93d0e03e726964645a4c9a291f18200cb0f2d` |
| Fork-A transaction | `0x000000000000000051aabd3faf09d94db80ce1980f1d3aa5cb5b72fa2ddb6e74` |
