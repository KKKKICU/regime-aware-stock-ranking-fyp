# Exploration log (Protocol 2 §5)

**Budget:** 8 explorations, development sample only. Each counts as a variant.

**Promotion:** at most 2 may be promoted to the Phase C confirmation. Each is frozen (commit hash + parameters) in a
dated PROTOCOL §9 amendment **before** any Phase C strategy output is computed.

| # | Date | Idea | Settings | Result | Promoted? |
|---|---|---|---|---|---|
| 1 | 2026-11-29 | E7 low volatility (A2) | top-10 lowest `vol63`, 10 bps | **lower risk, lower Sharpe**: vol 12.6% vs 17.0%, max DD −16% vs −24%, Sharpe 0.44 vs 0.82, β 0.43, α −0.4% (t −0.1), DSR 0.13 | No |
| 2 | 2026-11-29 | E8 beta-capped ML (A2) | ENS-F2 top-10 among `beta126` ≤ 1, 10 bps | **no improvement**: Sharpe 0.43, ΔSharpe CI [−0.91, −0.01], realised β 1.03, α −5.1% (t −1.1) | No |
| 3 | 2026-11-29 | E9 diversified ML (A2) | ENS-F2 top-50, 10 bps | **no improvement**: Sharpe 0.46, ΔSharpe CI [−0.62, −0.17], vol 27.5%, max DD −39%, β 1.49, α −8.1% (t −2.8) | No |
| 4 | 2026-11-29 | E10 inverse-vol weights (A3) | ENS-F2 top-10, weight ∝ 1/`vol63`, 10 bps | vs base **directional**: Sharpe 0.69 vs 0.62, CI [−0.01, +0.17], vol 30.1% vs 32.7%, max DD −34% vs −37%, α −0.3% (t −0.1); vs index **no improvement**; DSR 0.30 | No |
| 5 | 2026-11-29 | E11 sized to index risk (A3) | ENS-F2 top-10 at e = min(1, σ_SPX/σ_port), 126 sessions, 10 bps | vs base **directional**: Sharpe 0.66, CI [−0.04, +0.13], vol 18.7%, max DD −20% (index −24%), β 0.93, avg exposure 0.62; vs index **no improvement**; DSR 0.28 | No |
| 6 | 2026-11-29 | E3 vol-forecast screen (A3, pre-declared) | OLS vol forecast; 10 lowest-forecast of ENS-F2 top-20, 10 bps | vs base **lower risk, lower Sharpe**: Sharpe 0.58, vol 22.9%; forecast Spearman 0.67 vs 0.65 for `vol63`; vs index **no improvement**; DSR 0.21 | No |
| 7 | 2026-12-08 | E12 regime-aware system (A4, post-hoc) | ENS-F2 top-10 at R1 exposure (50% when SPX TR < 10-month average), 10 bps | vs base **no improvement**: Sharpe 0.53 vs 0.62, CI [−0.26, +0.06], vol 24.1%, max DD −27.4% vs −36.5%, β 1.12; vs index **no improvement**; DSR 0.17 | No (Phase C already run) |
| 8 | 2026-12-08 | E13 ENS + R2 (A4, post-hoc) | ENS-F2 top-10 at R2 exposure (16% vol target), 10 bps | vs base **no improvement**: Sharpe 0.45, CI [−0.38, +0.01], max DD −31.0%; vs index **no improvement** (CI [−0.74, −0.12]); DSR 0.13 | No |

**After E7–E9 (run 2026-11-29, notebook 09):** 3 of 8 used; project variant count 61; nothing promoted.

**After E10, E11, E3 (run 2026-11-29, notebook 10):** 6 of 8 used; project variant count 64; nothing promoted.

**After E12, E13 (run 2026-12-08, notebook 11):** 8 of 8 used; project variant count 66; nothing promoted.
