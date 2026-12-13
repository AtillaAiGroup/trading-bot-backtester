# Risk guide

- **Costs first.** Commission, slippage and spread are charged on every
  fill. A strategy that only works at zero cost does not work.
- **Position sizing.** `max_position_fraction` caps exposure;
  `risk_per_trade / stop_distance` caps shares so a stop-out loses at
  most that fraction of equity.
- **Stops.** Stop-loss / take-profit are checked intrabar against
  high/low. Gap-through-stop slippage beyond the stop price is not
  modelled — real fills can be worse.
- **Kill-switch.** Trading halts (and any position closes) once equity
  drawdown from peak exceeds `max_drawdown_kill`.
- **Overfitting.** Parameter sweeps on the same data you report are
  curve-fitting. Use walk-forward folds and keep parameters few.
- **Synthetic data.** GBM regimes have no fat tails, jumps, halts,
  borrow costs or market impact. Validate on real data you trust,
  then paper-trade, before risking anything.
