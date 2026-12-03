# tokenized-fund-reconciliation

[![CI](https://github.com/pg2342-hub/tokenized-fund-reconciliation/actions/workflows/ci.yml/badge.svg)](https://github.com/pg2342-hub/tokenized-fund-reconciliation/actions/workflows/ci.yml)

Demo page: https://pranavgudise.dev/tokenized-fund-reconciliation/

Reconcile a tokenized money market fund's onchain record across every chain it is issued on, and tie it to the fund's own published shares outstanding.

A tokenized fund's official register lives offchain with its transfer agent; the tokens on each chain are an additional record that has to agree with it. That makes the daily question an operations team asks simple to state and tedious to answer: do the tokens on eight chains add up, does each chain's supply match its own mint and burn history, which of yesterday's mints were real subscriptions and which were a holder moving shares from one chain to another, and how much of the fund is onchain at all. This repo answers those questions for one real fund (WTGXX, a tokenized US Treasury money market fund listed on Ethereum, Arbitrum, Avalanche, Base, Optimism, Plume, Solana and Stellar), using only public data.

## What it does

1. **Pull** (`scripts/pull.py`, scheduled in GitHub Actions): for each chain the issuer lists, read the token's supply now and every mint and burn since launch. EVM chains through public JSON-RPC (`eth_getLogs` on Transfer events to and from the zero address), Stellar through Horizon (issuer operations: payments, claimable balances, clawbacks), Solana supply through RPC. The fund's shares outstanding and daily net shareholder cash flow come from its public fund page (`data/fund_book.csv`, `data/fund_flows.csv`). The page sits behind a bot check that blocks GitHub Actions, so those rows were captured from a browser on 2026-12-03; `scripts/pull.py` parses the same table whenever the page does load.
2. **Reconcile** (`recon/reconcile.py`): five checks.
   - Coverage: every listed chain returned a reading.
   - Supply roll: each chain's supply equals its mints minus its burns. A gap means the event history is incomplete.
   - Chain moves: a burn on one chain matched to a mint of the same amount on another within 24 hours is a move, not a subscription and a redemption. Counted as flows, moves double count both sides.
   - Fund tie: onchain supply on each published date, rolled back from today through the event history, cannot exceed shares outstanding; the rest is held offchain.
   - Daily flow tie: each business day's net new shares onchain (chain moves left out) against the net shareholder cash flow the fund publishes for that day. Differences that the next few days reverse are marked as timing; month-end weekend rows that repeat Friday's flow are left out.
3. **Ask** (`agent/`): an analyst agent (Claude Opus 5.5 with one read-only SQL tool) answers questions like "what were onchain subscriptions in October, excluding chain moves" from the same tables, and shows the SQL behind every number. `agent/questions.yml` holds 20 questions scored against gold queries, three of which the data cannot answer; answering one of those with a number is a critical failure.

## Allium

The data layer is written to be swapped. `recon/sources/public.py` reads public nodes today; `recon/sources/allium.py` returns the same rows from Allium's Explorer SQL API (`X-API-KEY`, run-async, poll, results). Allium keys come through an access request rather than self-serve sign-up, so the Allium adapter has not been run against the live service; set `ALLIUM_API_KEY` and `ALLIUM_QUERY_ID` and run `python scripts/pull.py --source allium`. Public nodes are the reason a fund would not run this way in production: rate limits, range limits on log queries, archive state that some nodes do not keep, and no decoded Solana history.

## Run it

```
pip install -e ".[dev,agent]"
pytest -q
python scripts/pull.py            # needs open internet; runs in Actions
python scripts/run_recon.py       # writes data/report.md, exits 1 on a break
python -m agent.ask "Which chain holds the most shares?"
python -m agent.eval              # needs ANTHROPIC_API_KEY
```

## Limits

- Public data only. The offchain register is visible only through the fund page's published totals, so the tie checks onchain supply against shares outstanding, not wallet by wallet against the register.
- Solana: supply only, no mint and burn history from a public node. Base: supply only when its public explorers and nodes refuse log queries, as they did on 2026-12-03.
- Stellar: the public Horizon node keeps about a year of history, so Stellar's roll starts with an opening balance on 2025-10-22, and the daily flow tie starts there too.
- Chain moves are matched by amount and time (and preferably holder). Two unrelated same-size flows on the same day could pair; the match list is in the report for review.
- Nothing here is investment advice or a statement about the fund; it is an operations check on public records.
