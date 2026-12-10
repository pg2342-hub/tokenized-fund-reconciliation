# Onchain reconciliation

Data pulled 2026-12-10T03:22:54Z. Status: **2 breaks**. Chains read: 8 of 8.
Onchain supply, all chains: 711,316,639.14 shares.

## Supply roll by chain

| Chain | Supply | Minted | Burned | Gap | Status |
|---|---:|---:|---:|---:|---|
| ethereum | 690,680,841.11 | 2,168,680,000.95 | 1,477,999,159.84 | 0.00 | ties |
| arbitrum | 13,468,995.30 | 91,120,651.17 | 77,651,655.87 | -0.00 | ties |
| avalanche | 976,282.93 | 2,433,648.53 | 1,457,365.61 | 0.00 | ties |
| base | 153,191.94 | 0.00 | 0.00 | n/a | no history |
| optimism | 1.00 | 76.00 | 75.00 | 0.00 | ties |
| plume | 1.08 | 10,085,263.11 | 10,085,262.03 | 0.00 | ties |
| solana | 4,264,125.73 | 0.00 | 0.00 | n/a | no history |
| stellar | 1,773,200.05 | 5,777,586.61 | 4,904,136.17 | n/a | opening balance |

## Fund tie

| Date | Shares outstanding | Onchain | Offchain | Onchain share |
|---|---:|---:|---:|---:|
| 2026-12-01 | 679,823,490 | 680,726,717 | -903,227 | 100.1% |
| 2026-12-02 | 707,266,508 | 708,169,735 | -903,227 | 100.1% |

## Findings

- **review** base: supply read, but no mint and burn history from this source. Supply counts in the fund tie; this chain's flows are not in the daily view. history not read: eth_getLogs failed: https://base-rpc.publicnode.com: HTTP Error 403: Forbidden; explorers: base.blockscout.com: HTTP Error 403: Forbidden; api.routescan.io: supply at its last block failed (explorer is 68411957 blocks behind the node); tail failed (eth_getLogs failed: https://mainnet.base.org: HTTP Error 429: Too Many Requests)
- **review** solana: supply read, but no mint and burn history from this source. Supply counts in the fund tie; this chain's flows are not in the daily view. 
- **review** stellar: public history starts 2025-10-29; 899,749.61 shares were issued before then. The public node keeps a rolling window, so the roll ties only from that date. Confirm the opening balance against the transfer agent or a full-history source.
- **info** 78 chain moves (6,624,244 shares) reclassified out of subscriptions and redemptions. Counted as mints and burns, these would overstate both sides of the fund's onchain flows.
- **break** 2026-12-01: 903,227 more shares onchain than the fund reports outstanding. Tokens exist that the official register does not count.
- **break** 2026-12-02: 903,227 more shares onchain than the fund reports outstanding. Tokens exist that the official register does not count.
- **info** 202 of 271 published days since 2025-10-29 tie to the dollar; 51 more within $1,000; 10 are timing that reverses within a week. Onchain net new shares (chain moves left out) against the fund's daily net shareholder cash flow. No event history from base, solana, so flows there show as differences.
- **review** 2025-10-29: fund published +1,301.99, onchain net new +2,304.75 (+1,002.76). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-23: fund published +1,024,464.11, onchain net new +999,459.11 (-25,005.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-21: fund published +25,120.57, onchain net new +120.57 (-25,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-14: fund published +30,842,767.13, onchain net new +30,742,770.13 (-99,997.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-06: fund published -953,668.66, onchain net new -253,830.02 (+699,838.64). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-19: fund published -7,953,967.03, onchain net new -8,520,493.87 (-566,526.84). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-27: fund published +2,681,644.89, onchain net new -111,067.00 (-2,792,711.89). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-12-01: fund published +3,429,736.75, onchain net new +3,427,401.47 (-2,335.28). Ask the transfer agent which holders moved that day, and on which chain.
- **info** 12 weekend rows on the fund page repeat the Friday before them. Month-end Saturdays and Sundays carry a copy of Friday's flow. Left out here; summed, they double count.
