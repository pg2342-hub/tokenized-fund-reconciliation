"""Plain-text break report for an ops analyst."""

from __future__ import annotations


def markdown(rep: dict) -> str:
    lines = [
        "# Onchain reconciliation",
        "",
        f"Data pulled {rep['fetched_at']}. Status: **{rep['status']}**. Chains read: {rep['chains_read']} of {rep['chains_listed']}.",
        f"Onchain supply, all chains: {rep['supply_total']:,.2f} shares.",
        "",
        "## Supply roll by chain",
        "",
        "| Chain | Supply | Minted | Burned | Gap | Status |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for r in rep["rolls"]:
        gap = f"{r['gap']:,.2f}" if "gap" in r else "n/a"
        lines.append(f"| {r['chain']} | {r['supply']:,.2f} | {r['minted']:,.2f} | {r['burned']:,.2f} | {gap} | {r['status']} |")
    lines += ["", "## Fund tie", "", "| Date | Shares outstanding | Onchain | Offchain | Onchain share |", "|---|---:|---:|---:|---:|"]
    for t in rep["ties"]:
        share = f"{t['share_onchain']:.1%}" if t["share_onchain"] is not None else "n/a"
        lines.append(f"| {t['date']} | {t['shares_outstanding']:,.0f} | {t['onchain']:,.0f} | {t['offchain']:,.0f} | {share} |")
    lines += ["", "## Findings", ""]
    for f in rep["findings"] or [{"severity": "info", "title": "None"}]:
        lines.append(f"- **{f['severity']}** {f['title']}" + (f". {f['detail']}" if f.get("detail") else ""))
    return "\n".join(lines) + "\n"
