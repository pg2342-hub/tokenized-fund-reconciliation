# Onchain reconciliation

Data pulled 2026-12-03T06:47:18Z. Status: **4 breaks**. Chains read: 5 of 8.
Onchain supply, all chains: 20,951,737.58 shares.

## Supply roll by chain

| Chain | Supply | Minted | Burned | Gap | Status |
|---|---:|---:|---:|---:|---|
| arbitrum | 15,756,171.26 | 82,859,274.06 | 67,103,102.80 | -0.00 | ties |
| optimism | 1.00 | 76.00 | 75.00 | 0.00 | ties |
| plume | 1.08 | 10,085,263.11 | 10,085,262.03 | 0.00 | ties |
| solana | 3,360,988.26 | 0.00 | 0.00 | n/a | no history |
| stellar | 1,834,575.98 | 5,736,293.98 | 4,860,523.95 | 958,805.95 | break |

## Fund tie

| Date | Shares outstanding | Onchain | Offchain | Onchain share |
|---|---:|---:|---:|---:|
| 2026-09-23 | 1,225,672,163 | 18,878,551 | 1,206,793,612 | 1.5% |

## Findings

- **break** ethereum: no reading (error). RangeTooWide: {'code': -32602, 'message': 'eth_getLogs is limited to 0 - 50 blocks range'} (line 60)
- **break** avalanche: no reading (error). RangeTooWide: {'code': -32602, 'message': 'block range too large: total block range in this request exceeds the maximum of 100 blocks'} (line 60)
- **break** base: no reading (error). SourceError: eth_getLogs failed: https://base-rpc.publicnode.com: HTTP Error 403: Forbidden (line 68)
- **review** solana: supply read, but no mint and burn history from this source. Supply counts in the fund tie; this chain's flows are not in the daily view.
- **break** stellar: supply is +958,805.95 shares off its own mint and burn history. Events are missing from the history (or the token mints outside Transfer events).
- **info** 8 chain moves (30,055 shares) reclassified out of subscriptions and redemptions. Counted as mints and burns, these would overstate both sides of the fund's onchain flows.
