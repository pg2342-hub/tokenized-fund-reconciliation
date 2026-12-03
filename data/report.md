# Onchain reconciliation

Data pulled 2026-12-03T05:41:55Z. Status: **5 breaks**. Chains read: 4 of 8.
Onchain supply, all chains: 20,951,736.58 shares.

## Supply roll by chain

| Chain | Supply | Minted | Burned | Gap | Status |
|---|---:|---:|---:|---:|---|
| arbitrum | 15,756,171.26 | 82,859,274.06 | 67,103,102.80 | -0.00 | ties |
| plume | 1.08 | 10,085,263.11 | 10,085,262.03 | 0.00 | ties |
| solana | 3,360,988.26 | 0.00 | 0.00 | n/a | no history |
| stellar | 1,834,575.98 | 5,736,293.98 | 4,016,671.05 | 114,953.05 | break |

## Fund tie

| Date | Shares outstanding | Onchain | Offchain | Onchain share |
|---|---:|---:|---:|---:|
| 2026-09-23 | 1,225,672,163 | 18,655,551 | 1,207,016,612 | 1.5% |

## Findings

- **break** ethereum: no reading (error). SourceError: eth_getBlockByNumber failed: https://cloudflare-eth.com: {'code': -32603, 'message': 'Internal error'}
- **break** avalanche: no reading (error). TypeError: 'NoneType' object is not subscriptable
- **break** base: no reading (error). SourceError: eth_getLogs failed: https://mainnet.base.org: HTTP Error 429: Too Many Requests
- **break** optimism: no reading (error). TypeError: 'NoneType' object is not subscriptable
- **review** solana: supply read, but no mint and burn history from this source. Supply counts in the fund tie; this chain's flows are not in the daily view.
- **break** stellar: supply is +114,953.05 shares off its own mint and burn history. Events are missing from the history (or the token mints outside Transfer events).
- **info** 8 chain moves (30,055 shares) reclassified out of subscriptions and redemptions. Counted as mints and burns, these would overstate both sides of the fund's onchain flows.
