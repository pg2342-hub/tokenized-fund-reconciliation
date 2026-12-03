# Onchain reconciliation

Data pulled 2026-12-03T06:54:11Z. Status: **3 breaks**. Chains read: 6 of 8.
Onchain supply, all chains: 706,220,322.75 shares.

## Supply roll by chain

| Chain | Supply | Minted | Burned | Gap | Status |
|---|---:|---:|---:|---:|---|
| ethereum | 685,268,585.17 | 2,163,266,743.01 | 1,477,998,157.84 | 0.00 | ties |
| arbitrum | 15,756,171.26 | 82,859,274.06 | 67,103,102.80 | -0.00 | ties |
| optimism | 1.00 | 76.00 | 75.00 | 0.00 | ties |
| plume | 1.08 | 10,085,263.11 | 10,085,262.03 | 0.00 | ties |
| solana | 3,360,988.26 | 0.00 | 0.00 | n/a | no history |
| stellar | 1,834,575.98 | 5,736,293.98 | 4,860,523.95 | n/a | opening balance |

## Fund tie

| Date | Shares outstanding | Onchain | Offchain | Onchain share |
|---|---:|---:|---:|---:|
| 2026-09-23 | 1,225,672,163 | 1,232,596,037 | -6,923,874 | 100.6% |

## Findings

- **break** avalanche: no reading (error). SourceError: eth_getLogs failed: https://avalanche.drpc.org: HTTP Error 400: Bad Request (line 76)
- **break** base: no reading (error). SourceError: eth_getLogs failed: https://base-rpc.publicnode.com: HTTP Error 403: Forbidden (line 76)
- **review** solana: supply read, but no mint and burn history from this source. Supply counts in the fund tie; this chain's flows are not in the daily view.
- **review** stellar: public history starts 2025-10-22; 958,805.95 shares were issued before then. The public node keeps a rolling window, so the roll ties only from that date. Confirm the opening balance against the transfer agent or a full-history source.
- **info** 99 chain moves (6,652,300 shares) reclassified out of subscriptions and redemptions. Counted as mints and burns, these would overstate both sides of the fund's onchain flows.
- **break** 2026-09-23: 6,923,874 more shares onchain than the fund reports outstanding. Tokens exist that the official register does not count.
