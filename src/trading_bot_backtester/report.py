"""Reports: ASCII equity curve, CSV export, self-contained HTML dashboard
(white/orange, inline SVG charts, no external assets)."""
from __future__ import annotations

import csv
import html
import io

from .engine import BacktestResult
from .metrics import max_drawdown


def ascii_curve(equity: list[float], width: int = 72, height: int = 12) -> str:
    step = max(1, len(equity) // width)
    points = equity[::step][:width]
    lo, hi = min(points), max(points)
    rows = []
    for r in range(height):
        threshold = hi - (hi - lo) * r / max(height - 1, 1)
        rows.append("".join("*" if p >= threshold else " " for p in points))
    return "\n".join(rows) + f"\nmin {lo:,.0f}  max {hi:,.0f}  final {equity[-1]:,.0f}"


def equity_csv(result: BacktestResult) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["bar", "equity"])
    writer.writerows(enumerate(result.equity_curve))
    return buf.getvalue()


def _svg_polyline(values: list[float], width: int = 900, height: int = 260,
                  color: str = "#f97316") -> str:
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    step = max(1, len(values) // 450)
    pts = values[::step]
    coords = " ".join(
        f"{i * width / max(len(pts) - 1, 1):.1f},{height - (v - lo) / span * (height - 16) - 8:.1f}"
        for i, v in enumerate(pts))
    return (f'<svg viewBox="0 0 {width} {height}" width="100%" role="img">'
            f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{coords}"/></svg>')


def drawdown_series(equity: list[float]) -> list[float]:
    peak, out = equity[0], []
    for value in equity:
        peak = max(peak, value)
        out.append((value / peak - 1.0) * 100)
    return out


def html_dashboard(result: BacktestResult, title: str = "Backtest Dashboard") -> str:
    perf = result.performance.as_row()
    stats = "".join(f"<tr><th>{html.escape(str(k))}</th><td>{html.escape(str(v))}</td></tr>"
                    for k, v in perf.items())
    trades = "".join(
        f"<tr><td>{html.escape(t.entry_date)}</td><td>{html.escape(t.exit_date)}</td>"
        f"<td>{t.direction:+.0f}</td><td>{t.entry_price:.2f}</td><td>{t.exit_price:.2f}</td>"
        f"<td>{t.pnl:,.2f}</td><td>{html.escape(t.reason)}</td></tr>"
        for t in result.trades)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{html.escape(title)} — {html.escape(result.strategy)}</title>
<style>body{{font-family:system-ui,sans-serif;background:#fff;color:#1f2937;max-width:960px;margin:2rem auto;padding:0 1rem}}
h1,h2{{color:#ea580c}}table{{border-collapse:collapse;width:100%;margin:1rem 0}}
th,td{{border:1px solid #fed7aa;padding:.4rem .6rem;text-align:left}}th{{background:#fff7ed}}
.note{{background:#fff7ed;border-left:4px solid #f97316;padding:.8rem}}</style></head>
<body><h1>{html.escape(title)}</h1><p>Strategy: <b>{html.escape(result.strategy)}</b></p>
<div class="note">Research/backtesting only. Past or synthetic performance does not
predict future results. No profit is promised.</div>
<h2>Equity curve</h2>{_svg_polyline(result.equity_curve)}
<h2>Drawdown %</h2>{_svg_polyline(drawdown_series(result.equity_curve), height=160, color="#dc2626")}
<h2>Performance</h2><table>{stats}</table>
<h2>Trades ({len(result.trades)})</h2>
<table><tr><th>Entry</th><th>Exit</th><th>Dir</th><th>Entry px</th><th>Exit px</th><th>PnL</th><th>Reason</th></tr>
{trades}</table></body></html>"""
