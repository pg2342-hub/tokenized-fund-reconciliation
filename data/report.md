# Onchain reconciliation

Data pulled 2026-12-03T07:01:01Z. Status: **2 breaks**. Chains read: 6 of 8.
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
| 2026-12-01 | 679,823,490 | 678,777,305 | 1,046,185 | 99.8% |
| 2026-12-02 | 707,266,508 | 706,220,323 | 1,046,185 | 99.9% |

## Findings

- **break** avalanche: no reading (error). SourceError: eth_getLogs failed: https://avalanche.drpc.org: HTTP Error 400: Bad Request; explorers: api.routescan.io: invalid literal for int() with base 16: '0x' (line 137)
- **break** base: no reading (error). ValueError: invalid literal for int() with base 16: '0x' (line 124)
- **review** solana: supply read, but no mint and burn history from this source. Supply counts in the fund tie; this chain's flows are not in the daily view.
- **review** stellar: public history starts 2025-10-22; 958,805.95 shares were issued before then. The public node keeps a rolling window, so the roll ties only from that date. Confirm the opening balance against the transfer agent or a full-history source.
- **info** 99 chain moves (6,652,300 shares) reclassified out of subscriptions and redemptions. Counted as mints and burns, these would overstate both sides of the fund's onchain flows.
- **info** 196 of 276 published days since 2025-10-22 tie to the dollar; 50 more within $1,000; 8 are timing that reverses within a week. Onchain net new shares (chain moves left out) against the fund's daily net shareholder cash flow. No event history from avalanche, base, solana, so flows there show as differences.
- **review** 2026-07-23: fund published +1,024,464.11, onchain net new +999,459.11 (-25,005.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-29: fund published +198,615.89, onchain net new -1,384.11 (-200,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-19: fund published +995,139.52, onchain net new -4,860.48 (-1,000,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-01: fund published +200,400,806.16, onchain net new +200,398,417.72 (-2,388.44). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-21: fund published +25,120.57, onchain net new +120.57 (-25,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-29: fund published -79,977.04, onchain net new +22.96 (+80,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-13: fund published +3,779,917.59, onchain net new +3,820,949.76 (+41,032.17). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-14: fund published +30,842,767.13, onchain net new +30,742,770.13 (-99,997.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-15: fund published -201,323,131.68, onchain net new -201,326,727.14 (-3,595.46). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-20: fund published -541,588.01, onchain net new -561,588.01 (-20,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-21: fund published -97,156,322.31, onchain net new -97,137,322.31 (+19,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-22: fund published -2,534,804.07, onchain net new -2,816,972.00 (-282,167.93). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-23: fund published -12,575.76, onchain net new -1,534.23 (+11,041.53). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-26: fund published +1,198,507.84, onchain net new +1,327,531.84 (+129,024.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-27: fund published -1,841,649.53, onchain net new -1,701,362.81 (+140,286.72). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-29: fund published -101,845,778.84, onchain net new -101,784,804.42 (+60,974.42). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-06: fund published -953,668.66, onchain net new -253,830.02 (+699,838.64). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-12: fund published +5,712,113.97, onchain net new +5,772,114.97 (+60,001.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-19: fund published -7,953,967.03, onchain net new -8,520,493.87 (-566,526.84). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-24: fund published -998,538.82, onchain net new -941,001.78 (+57,537.04). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-27: fund published +2,681,644.89, onchain net new -60,067.00 (-2,741,711.89). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-12-01: fund published +3,429,736.75, onchain net new +3,392,439.62 (-37,297.13). Ask the transfer agent which holders moved that day, and on which chain.
- **info** 12 weekend rows on the fund page repeat the Friday before them. Month-end Saturdays and Sundays carry a copy of Friday's flow. Left out here; summed, they double count.
