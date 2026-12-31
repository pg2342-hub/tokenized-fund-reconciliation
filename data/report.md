# Onchain reconciliation

Data pulled 2026-12-31T20:01:07Z. Status: **1 break**. Chains read: 8 of 8.
Onchain supply, all chains: 702,555,365.09 shares.

## Supply roll by chain

| Chain | Supply | Minted | Burned | Gap | Status |
|---|---:|---:|---:|---:|---|
| ethereum | 670,332,643.39 | 0.00 | 0.00 | n/a | no history |
| arbitrum | 13,472,891.76 | 96,258,291.28 | 82,785,399.52 | 0.00 | ties |
| avalanche | 747,194.71 | 0.00 | 0.00 | n/a | no history |
| base | 155,537.30 | 0.00 | 0.00 | n/a | no history |
| optimism | 1.00 | 76.00 | 75.00 | -0.00 | ties |
| plume | 1.08 | 10,085,263.11 | 10,085,262.03 | 0.00 | ties |
| solana | 16,468,698.92 | 0.00 | 0.00 | n/a | no history |
| stellar | 1,378,396.94 | 5,838,361.10 | 5,347,204.10 | n/a | opening balance |

## Fund tie

| Date | Shares outstanding | Onchain | Offchain | Onchain share |
|---|---:|---:|---:|---:|
| 2026-12-01 | 679,823,490 | 705,851,806 | -26,028,316 | 103.8% |
| 2026-12-02 | 707,266,508 | 705,294,824 | 1,971,684 | 99.7% |

## Findings

- **review** ethereum: supply read, but no mint and burn history from this source. Supply counts in the fund tie; this chain's flows are not in the daily view. history not read: eth_getLogs failed: https://ethereum-rpc.publicnode.com: HTTP Error 403: Forbidden; explorers: eth.blockscout.com: HTTP Error 403: Forbidden; api.routescan.io: supply at its last block failed (explorer is 1570872 blocks behind the node); tail failed (eth_getLogs failed: https://eth.llamarpc.com: HTTP Error 525: <none>)
- **review** avalanche: supply read, but no mint and burn history from this source. Supply counts in the fund tie; this chain's flows are not in the daily view. history not read: eth_getLogs failed: https://avalanche.drpc.org: HTTP Error 400: Bad Request; explorers: api.routescan.io: supply at its last block failed (explorer is 74796 blocks behind the node); tail failed (eth_getLogs failed: https://avalanche-c-chain-rpc.publicnode.com: HTTP Error 403)
- **review** base: supply read, but no mint and burn history from this source. Supply counts in the fund tie; this chain's flows are not in the daily view. history not read: eth_getLogs failed: https://base-rpc.publicnode.com: HTTP Error 403: Forbidden; explorers: base.blockscout.com: HTTP Error 403: Forbidden; api.routescan.io: explorer: chain not supported
- **review** solana: supply read, but no mint and burn history from this source. Supply counts in the fund tie; this chain's flows are not in the daily view. 
- **review** stellar: public history starts 2025-11-24; 887,239.93 shares were issued before then. The public node keeps a rolling window, so the roll ties only from that date. Confirm the opening balance against the transfer agent or a full-history source.
- **info** 6 chain moves (113 shares) reclassified out of subscriptions and redemptions. Counted as mints and burns, these would overstate both sides of the fund's onchain flows.
- **break** 2026-12-01: 26,028,316 more shares onchain than the fund reports outstanding. Tokens exist that the official register does not count.
- **info** 59 of 254 published days since 2025-11-24 tie to the dollar; 47 more within $1,000; 0 are timing that reverses within a week. Onchain net new shares (chain moves left out) against the fund's daily net shareholder cash flow. No event history from ethereum, avalanche, base, solana, so flows there show as differences.
- **review** 2025-11-24: fund published -15,001,411.05, onchain net new -1,411.05 (+15,000,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-11-25: fund published -14,995,186.07, onchain net new +4,813.93 (+15,000,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-01: fund published +51,224,952.27, onchain net new +104,407.11 (-51,120,545.16). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-02: fund published -6,029,029.39, onchain net new -3,396.39 (+6,025,633.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-04: fund published +24,753,136.50, onchain net new +5,951.50 (-24,747,185.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-05: fund published -67,894.00, onchain net new +32,106.00 (+100,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-08: fund published -217,297.61, onchain net new -17,297.61 (+200,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-09: fund published -24,994,000.00, onchain net new +6,000.00 (+25,000,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-10: fund published -100,000.00, onchain net new +0.00 (+100,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-12: fund published -100,000.00, onchain net new +0.00 (+100,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-16: fund published -197,498.65, onchain net new +2,501.35 (+200,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-19: fund published +12,704,006.18, onchain net new +1,285.55 (-12,702,720.63). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-22: fund published +3,622,119.31, onchain net new +4,369.01 (-3,617,750.30). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-23: fund published +4,010,745.58, onchain net new -7,100.00 (-4,017,845.58). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-24: fund published +8,334,667.01, onchain net new -382.17 (-8,335,049.18). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-29: fund published -1,046,014.09, onchain net new -45,988.00 (+1,000,026.09). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-30: fund published +93,410.61, onchain net new +2,051.54 (-91,359.07). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2025-12-31: fund published +750,368.46, onchain net new +368.46 (-750,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-01-02: fund published +1,139,145.24, onchain net new +72,100.60 (-1,067,044.64). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-01-05: fund published +2,173,556.69, onchain net new -4,133.59 (-2,177,690.28). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-01-20: fund published +486,492.20, onchain net new -13,517.80 (-500,010.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-01-27: fund published -4,196,417.98, onchain net new +3,582.02 (+4,200,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-02-02: fund published +1,123,172.81, onchain net new +29,077.48 (-1,094,095.33). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-02-04: fund published +1,728,791.69, onchain net new -21,208.31 (-1,750,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-02-05: fund published -653,634.20, onchain net new +47,365.80 (+701,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-02-06: fund published +3,007,016.60, onchain net new +7,016.60 (-3,000,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-02-13: fund published +2,174,734.20, onchain net new -25,265.80 (-2,200,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-02-23: fund published -511,650.95, onchain net new -11,650.95 (+500,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-02-24: fund published -600,413.40, onchain net new -413.40 (+600,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-02-25: fund published -275,873.37, onchain net new -873.37 (+275,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-02: fund published +1,032,949.34, onchain net new +65,827.29 (-967,122.05). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-03: fund published +47,141,070.15, onchain net new -2,477.26 (-47,143,547.41). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-05: fund published -995,329.44, onchain net new +4,710.57 (+1,000,040.01). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-06: fund published +439,970.34, onchain net new +39,170.34 (-400,800.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-09: fund published -2,420,960.56, onchain net new +15,020.87 (+2,435,981.43). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-11: fund published -18,724,030.73, onchain net new +969.27 (+18,725,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-12: fund published -10,046,712.69, onchain net new -1,728.71 (+10,044,983.98). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-13: fund published -74,420.23, onchain net new +27,386.02 (+101,806.25). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-17: fund published -2,971,039.40, onchain net new +665.60 (+2,971,705.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-19: fund published +15,001,477.36, onchain net new +1,477.36 (-15,000,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-23: fund published -5,942,646.95, onchain net new +57,353.05 (+6,000,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-27: fund published +500,377.61, onchain net new +359.61 (-500,018.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-30: fund published +80,005,888.00, onchain net new +5,893.00 (-79,999,995.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-03-31: fund published -4,760,546.00, onchain net new +6,836.59 (+4,767,382.59). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-01: fund published +1,027,694.70, onchain net new +37,056.34 (-990,638.36). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-02: fund published +17,564,576.80, onchain net new +63,986.24 (-17,500,590.56). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-06: fund published +4,863,890.49, onchain net new -17,804.51 (-4,881,695.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-13: fund published +9,999,172.99, onchain net new -1,792.01 (-10,000,965.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-14: fund published -828,836.67, onchain net new +126,841.33 (+955,678.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-15: fund published +229,291.90, onchain net new -20,712.10 (-250,004.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-21: fund published -2,798,483.42, onchain net new -350.00 (+2,798,133.42). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-27: fund published +12,342.98, onchain net new +57,248.97 (+44,905.99). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-28: fund published -265.63, onchain net new +1,729.37 (+1,995.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-29: fund published +9,806,505.00, onchain net new +4,257.00 (-9,802,248.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-04-30: fund published +9,348,408.02, onchain net new +23,974.20 (-9,324,433.82). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-01: fund published +101,267,348.05, onchain net new +20,717.38 (-101,246,630.67). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-08: fund published -2,328,372.86, onchain net new +474.61 (+2,328,847.47). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-11: fund published -4,251,736.46, onchain net new +73,363.54 (+4,325,100.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-13: fund published -7,808,683.80, onchain net new -2,723.91 (+7,805,959.89). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-14: fund published -10,309,571.72, onchain net new -1,555.30 (+10,308,016.42). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-15: fund published -3,980,350.24, onchain net new +19,649.77 (+4,000,000.01). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-18: fund published +1,039,215.42, onchain net new +0.00 (-1,039,215.42). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-19: fund published +180,255.37, onchain net new +39,370.80 (-140,884.57). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-20: fund published +194,530.00, onchain net new -5,470.00 (-200,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-26: fund published -7,503,397.59, onchain net new -50,022.47 (+7,453,375.12). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-27: fund published -95,641.14, onchain net new +4,358.86 (+100,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-28: fund published -33,015,149.43, onchain net new -15,149.43 (+33,000,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-05-29: fund published +15,857.33, onchain net new +13,257.33 (-2,600.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-01: fund published -15,186,658.92, onchain net new +35,976.73 (+15,222,635.65). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-03: fund published -13,579,970.63, onchain net new -71,277.29 (+13,508,693.34). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-05: fund published +502,400.40, onchain net new +0.40 (-502,400.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-09: fund published -5,035,572.58, onchain net new -29,410.91 (+5,006,161.67). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-10: fund published -63,698.21, onchain net new -77,702.00 (-14,003.79). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-11: fund published -79,997,999.00, onchain net new +1.00 (+79,998,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-15: fund published -5,199,061.58, onchain net new -31,558.51 (+5,167,503.07). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-16: fund published +14,818.36, onchain net new -10,180.64 (-24,999.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-17: fund published -157,754.39, onchain net new +7,246.61 (+165,001.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-22: fund published -26,211,693.04, onchain net new -11,943.04 (+26,199,750.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-23: fund published -601,025.70, onchain net new +2,099.61 (+603,125.31). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-29: fund published -24,993,953.09, onchain net new +6,314.51 (+25,000,267.60). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-06-30: fund published -21,963,579.24, onchain net new +36,418.76 (+21,999,998.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-01: fund published -2,834,107.96, onchain net new +35,471.23 (+2,869,579.19). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-02: fund published +706.15, onchain net new -4,293.85 (-5,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-09: fund published +50,008,539.00, onchain net new +8,539.00 (-50,000,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-14: fund published +516,191.83, onchain net new +507,291.83 (-8,900.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-15: fund published +19,604.05, onchain net new -480,395.95 (-500,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-16: fund published +8.33, onchain net new -4,991.67 (-5,000.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-20: fund published -77,810.61, onchain net new -2,224.56 (+75,586.05). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-23: fund published +1,024,464.11, onchain net new -605.84 (-1,025,069.95). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-24: fund published +976,704.75, onchain net new -23,285.25 (-999,990.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-28: fund published -1,850,294.00, onchain net new -244.00 (+1,850,050.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-07-29: fund published +198,615.89, onchain net new -1,484.09 (-200,099.98). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-03: fund published -431,311.73, onchain net new +45,078.42 (+476,390.15). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-05: fund published +2,044.87, onchain net new -455.13 (-2,500.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-06: fund published -193,686.09, onchain net new +237.41 (+193,923.50). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-07: fund published +1,001,156.65, onchain net new +1,157.65 (-999,999.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-13: fund published -807,139.86, onchain net new -2,265.70 (+804,874.16). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-18: fund published +3,990,291.43, onchain net new -14,714.32 (-4,005,005.75). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-19: fund published +995,139.52, onchain net new -4,861.48 (-1,000,001.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-21: fund published -283,509.30, onchain net new +66,489.70 (+349,999.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-25: fund published -851,803.70, onchain net new -1,804.70 (+849,999.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-26: fund published +250,241,039.18, onchain net new +98,514.14 (-250,142,525.04). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-08-27: fund published +1,189,786.50, onchain net new +1,187,285.50 (-2,501.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-01: fund published +200,400,806.16, onchain net new -165,246.31 (-200,566,052.47). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-14: fund published +10,018,809.51, onchain net new +18,806.51 (-10,000,003.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-15: fund published -864,050.91, onchain net new +130,948.09 (+994,999.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-17: fund published -229,606.00, onchain net new -99,607.00 (+129,999.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-21: fund published +25,120.57, onchain net new +117.57 (-25,003.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-22: fund published -680,784.90, onchain net new -879.13 (+679,905.77). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-24: fund published -5,042,610.94, onchain net new -4,493.00 (+5,038,117.94). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-25: fund published +225,197.08, onchain net new +24,995.17 (-200,201.91). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-29: fund published -79,977.04, onchain net new +17.96 (+79,995.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-09-30: fund published +1,832,762.76, onchain net new +1,827,757.76 (-5,005.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-01: fund published -825,612.92, onchain net new -1,752,657.29 (-927,044.37). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-05: fund published +9,905,531.94, onchain net new +9,889,525.94 (-16,006.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-06: fund published -8,121,645.37, onchain net new -9,421,775.37 (-1,300,130.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-08: fund published -210,098.79, onchain net new -1,211,193.25 (-1,001,094.46). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-13: fund published +3,779,917.59, onchain net new +3,818,447.76 (+38,530.17). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-14: fund published +30,842,767.13, onchain net new -257,173.84 (-31,099,940.97). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-15: fund published -201,323,131.68, onchain net new -1,331,728.14 (+199,991,403.54). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-19: fund published -199,241,777.90, onchain net new +538,194.13 (+199,779,972.03). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-20: fund published -541,588.01, onchain net new -442,539.01 (+99,049.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-21: fund published -97,156,322.31, onchain net new +2,842,676.69 (+99,998,999.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-22: fund published -2,534,804.07, onchain net new -2,916,948.00 (-382,143.93). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-23: fund published -12,575.76, onchain net new -1,487.23 (+11,088.53). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-26: fund published +1,198,507.84, onchain net new +566,833.86 (-631,673.98). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-27: fund published -1,841,649.53, onchain net new -1,001,383.81 (+840,265.72). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-29: fund published -101,845,778.84, onchain net new -1,984,825.42 (+99,860,953.42). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-10-30: fund published +7,347,427.30, onchain net new +2,342,426.30 (-5,005,001.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-02: fund published +265,045.15, onchain net new -496,313.01 (-761,358.16). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-03: fund published -2,166,097.96, onchain net new -1,283,477.43 (+882,620.53). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-04: fund published +1,863,302.13, onchain net new +1,263,322.17 (-599,979.96). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-05: fund published -366,661.36, onchain net new -984,125.08 (-617,463.72). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-06: fund published -953,668.66, onchain net new -963,846.99 (-10,178.33). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-10: fund published +976,321.12, onchain net new +876,461.65 (-99,859.47). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-12: fund published +5,712,113.97, onchain net new +572,038.27 (-5,140,075.70). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-13: fund published +1,572,651.11, onchain net new -1,427,439.36 (-3,000,090.47). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-16: fund published +8,599,299.59, onchain net new +936,102.62 (-7,663,196.97). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-17: fund published -4,816,922.20, onchain net new -21,161.20 (+4,795,761.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-18: fund published -550,990.34, onchain net new -430,993.34 (+119,997.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-19: fund published -7,953,967.03, onchain net new -218,471.91 (+7,735,495.12). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-20: fund published +3,601,342.11, onchain net new -398,658.89 (-4,000,001.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-23: fund published +3,085,689.87, onchain net new +1,085,686.87 (-2,000,003.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-24: fund published -998,538.82, onchain net new -292,002.78 (+706,536.04). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-25: fund published -1,121,236.54, onchain net new -521,237.54 (+599,999.00). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-27: fund published +2,681,644.89, onchain net new -635,468.32 (-3,317,113.21). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-11-30: fund published -1,728,779.49, onchain net new +267,922.15 (+1,996,701.64). Ask the transfer agent which holders moved that day, and on which chain.
- **review** 2026-12-01: fund published +3,429,736.75, onchain net new +2,633,433.13 (-796,303.62). Ask the transfer agent which holders moved that day, and on which chain.
- **info** 12 weekend rows on the fund page repeat the Friday before them. Month-end Saturdays and Sundays carry a copy of Friday's flow. Left out here; summed, they double count.
