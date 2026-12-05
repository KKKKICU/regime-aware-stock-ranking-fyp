# FYP story website: structure draft (for approval)

Drafted 2026-12-01, approved and built 2026-12-02.

**Build:** `.venv/bin/python reports/fyp_final/website/build_site.py` reads the dashboard and Phase C files and writes
`index.html` (the page `template.html` with the data inlined) and `site_data.json`. When `website/portfolio.json`
exists, section 4 switches from the latest picks to the paper-account holdings. Local preview: the `fyp-website`
entry in `.claude/launch.json` (port 8510). Published privately at https://claude.ai/artifact/GzBnw2X3E7f6WLLFFySXhC.
Open questions answered by default: dark look (light when the viewer's system is light); USD only; report mention left to you.

## What it is for
- **The 5-minute version of the project** for a supervisor, a marker, or a visitor at the presentation, who won't open the dashboard.
- **The dashboard stays** the tool for exploring and the demo. The site tells the story in one scroll and links to the dashboard, report and code.
- **Audience:** people with no finance or ML background. Every number has a plain-words label, and the finance term sits underneath.

## Form
- **One page,** scrolling top to bottom with 8 sections. A slim top bar jumps to each section.
- **One self-contained HTML file** with the charts drawn in the page. No server is needed, so the same file can be:
  - published as a private claude.ai artifact link (shareable when you choose);
  - put on GitHub Pages next to the source code for the submission.
- **Works on a phone.**
- **Look:** follows the restyled dashboard so the two feel like one project. Dark charcoal background, serif headings, teal accent, and the same strategy colours (blue = our model, white = S&P 500).

## Licence rule (LSEG)
- **Allowed:** portfolio-level totals (monthly returns of each strategy, risk numbers, costs), plus your own Alpaca paper-trade records (fills, shares, fees).
- **Not allowed:** LSEG stock-level prices or features. The site never shows them.

## Sections

| # | Section | What the visitor sees | Data source |
|---|---|---|---|
| 1 | **The answer** | Title question, a one-sentence answer, 3 big numbers: $10,000 → $39,354 (model) vs $31,905 (index); worst fall −36% vs −24%; reward per unit of risk 0.62 vs 0.82 | `dashboard/monthly.csv` |
| 2 | **How it works** | 4 steps in a row: look at ~500 companies → score each on 38 clues → 5 models vote → buy the top 10, hold a month | text |
| 3 | **More return, more risk** | The growth race: an amount slider ($1k–$100k) and strategy toggles. Below it, a "how far it fell" chart. Then the risk-vs-reward map: return up the side, yearly swing along the bottom, one dot per strategy, with the index's risk-reward line drawn through it | `monthly.csv` |
| 4 | **The portfolio this month** | The 10 stocks bought: ticker, company, sector, shares, price paid, cost, fee, weight, one-line reason. A total row: invested, fees, cash left. Then value today and return since purchase | Alpaca paper account (export script) + `picks.csv` reasons |
| 5 | **What it costs, and how much money you need** | A cost calculator: capital, fee per order, fractional shares on/off. It shows yearly fees as a % of capital, and the minimum capital where fees stay below 1% / 0.5%. Fixed facts: about 6–7 of 10 stocks swapped each month; trading costs of about 1.6% a year are already in the results; the dearest pick is usually about $370 a share | `picks.csv` turnover (aggregate) + calculator |
| 6 | **Why it didn't win, and making it safer** | The model moves 1.6× the market (beta). After allowing for that, the extra return is about zero. Four safer versions as cards: swing, worst fall, reward per unit of risk | `monthly.csv` |
| 7 | **Was it a fair test?** | 6 checks: no peeking, unseen years, failed companies included, costs, rules written first, 64 attempts counted. Then the 2006–2015 decade it never saw: same answer; the market-weather rule cut the 2008 fall by about 21 points | `phase_c/headline.csv`, `c2_rq2_comparison.csv` |
| 8 | **About** | Name, programme, supervisor; links to the report, dashboard and GitHub; the not-investment-advice note | text |

**Honesty notes the site must keep:**
- Section 3 also shows the simple "recent winners" rule, which grew faster than our model (23.9% a year), with a worse worst fall (−35%) than the index.
- None of the 64 versions beat the index on reward per unit of risk.

## Monthly update (after each paper trade)
1. **You:** run the live workbook at the terminal, then `paper_trade.py score`, then `plan`, then `submit` (only you run `submit`).
2. **Me:** a new script, `tools/export_site_portfolio.py`, reads the Alpaca paper account (fills, positions, fees) and writes `website/portfolio.json`. The script reads the keys from `.env` itself; Claude never sees them.
3. **Me:** republish the page.

Until the first trade is submitted (after Thursday's re-run), section 4 shows the September 2026 picks with their reasons and the note "first paper purchase pending". It shows no prices.

## Not in the site
- Stock-level LSEG data.
- Live trading of real money.
- Daily updates: the model decides monthly.

## Open questions for you
1. **Look:** match the dashboard (dark), or a light, printed-report look?
2. **Section 4:** show the portfolio in USD only, or also in MYR?
3. **Report:** mention the site in Chapter 5 (deployment), or keep it as presentation material only?
