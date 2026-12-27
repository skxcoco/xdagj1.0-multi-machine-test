# Configurations

The node configuration files used during the test. Paths and credentials are as run on the devnet.

## v1.0.0 test nodes

| Path | Host | Role | Block generation |
|---|---|---|---|
| `node1/xdag-devnet.conf` | 192.168.0.105 | Continuous node, miner | `node.generate.block.enable = true` |
| `node2/xdag-devnet.conf` | 192.168.0.106 | Continuous node, snapshot source at h82 | `false` |
| `node3/xdag-devnet.conf` | 192.168.0.107 | Snapshot restore target | `false` |
| `node3-forkb/xdag-devnet.conf` | 192.168.0.107 | Fork-B miner during the controlled reorg | `true` |

`node3-forkb` is the same file as `node3` except for `node.generate.block.enable`; it was used when node 3
was restarted as the only miner to build the heavier fork B.

Common v1.0.0 settings:

- `xrc.enabled = true`
- `xrc.activationHeight = 55`
- `xrc.chainId = 22598`
- `xrc.maxGasLimit = 10000000`
- `xrc.maxPayloadChunks = 64`
- `xrc.abortHeight = -1`
- `xrc.archive = false`
- admin telnet bound to `127.0.0.1:6001`, RPC HTTP on `127.0.0.1:10001`, node P2P on port `8001`
- `node.whiteIPs` limited to the three test nodes

## v0.8.4 reference nodes

| Path | Host | Role |
|---|---|---|
| `reference-v0.8.4/old-a/xdag-devnet.conf` | 192.168.0.107 | Reference chain node A (P2P port 8111) |
| `reference-v0.8.4/old-b/xdag-devnet.conf` | 192.168.0.106 | Reference chain node B (P2P port 8112) |
| `reference-v0.8.4/oldrefcheck/xdag-devnet.conf` | 127.0.0.1 | Offline v0.8.4 check of the h54 store, block generation disabled |

The old-a/old-b pair generated the reference chain to h40. `oldrefcheck` was used to open a byte-copy of
the h54 store with the v0.8.4 binary.

## Credentials

The configurations contain the disposable devnet admin/wallet test credentials used for this isolated
network (`xrc-admin-pass` admin password, test wallet passwords). They are not production credentials. No
wallet files, private keys or mnemonics are included in this repository.

The tests were run with `admin.telnet.ip = 127.0.0.1` and `rpc.http.host = 127.0.0.1`, so admin and RPC
access were only reachable from the node itself or through a tunnel.
