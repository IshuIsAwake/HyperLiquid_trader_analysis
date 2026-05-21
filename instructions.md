# Hyperliquid Trader × Fear/Greed — Build Plan

## Task

Explore the relationship between trader performance and market sentiment using two datasets (Hyperliquid trades + Bitcoin Fear/Greed Index) and produce a story-driven submission. Source brief: `DS_TASK.docx`.

## Workspace

`/home/ishu/Projects/Playground/ds_task/`
- `historical_data.csv` — 211,224 trade fills, **32 unique accounts**, May 2023 – May 2025.
- `fear_greed_index.csv` — daily sentiment, columns `timestamp, value, classification, date`. `classification` ∈ {Extreme Fear, Fear, Neutral, Greed, Extreme Greed}.
- `initial_analysis.ipynb` — exploratory notebook; join + initial findings already done. Treat as read-only context.
- `DS_TASK.docx` — original brief.

## Trade data columns

| Column | Notes |
|---|---|
| `Account` | Wallet address (32 unique). |
| `Coin` | Symbol (`@107`-style codes are Hyperliquid internal perpetuals). |
| `Execution Price`, `Size Tokens`, `Size USD` | Per-fill price and size. |
| `Side` | BUY/SELL — raw action. |
| `Direction` | `Open Long` / `Close Long` / `Open Short` / `Close Short` / `Buy` / `Sell`. More informative than `Side`. |
| `Timestamp IST` | `DD-MM-YYYY HH:MM`. Use this for time. |
| `Start Position` | Position before the fill. |
| `Closed PnL` | Realized USD P/L; non-zero only on closes. |
| `Fee` | USD fee. |
| `Crossed` | TRUE = taker, FALSE = maker. |
| `Transaction Hash`, `Order ID` | Identifiers. |
| `Trade ID`, `Timestamp` | **Corrupted by scientific notation in the CSV — do not use as keys.** |

One logical "trade decision" often appears as many rows because the exchange fragments fills across counterparties.

## Existing joined dataframe (`df`)

`historical_data.csv` left-joined with `fear_greed_index.csv` on `date` (derived from `Timestamp IST`). 6 rows had NaN sentiment and were dropped. `df` has all original columns plus `date`, `value`, `classification`.

## Plan

Build a Python class as a reusable per-trader analytics tool, applied to a handful of representative accounts.

### Step 1 — Selection (in `initial_analysis.ipynb` or a new notebook)

From `df`, identify ~5 representative accounts to deep-dive:
- Most profitable
- Least profitable
- Most active (by fill count)
- Most sentiment-divergent (largest PnL gap between Fear and Greed regimes)
- A median/unremarkable account for contrast

Export each selected account's slice to `<account>.csv`.

### Step 2 — The class (separate `.py` file)

Constructor: `TraderAnalysis(csv_path)` — loads one `<account>.csv`.

**Internal preprocessing:** collapse fills into logical decisions by grouping on `(date, Coin, Direction)`. Aggregations:
- `Size USD`, `Size Tokens`, `Closed PnL`, `Fee` → sum
- `Execution Price` → size-weighted average: `sum(price × tokens) / sum(tokens)`
- fill count → `len(group)`
- `classification` → first

Open question to resolve with the user: whether to collapse by `(date, Coin, Direction)` (full-day session) or by tighter time windows (truly one order). Default to same-day for first pass.

**Methods to scope with the user before building** (don't pre-build all):
- `summary()` — trade count, fill count, closed-trade count, net PnL, win rate, date range, coins, long/short ratio.
- `by_sentiment()` — net PnL, trade count, avg size, long/short ratio, win rate per sentiment class.
- `timeline()` — collapsed chronological view with sentiment labels.
- `coin_breakdown()` — performance per coin.
- `plot_pnl_over_time()` — cumulative PnL with sentiment bands.
- `behavioral_profile()` — does behavior shift across regimes? (size, direction mix)
- `__repr__` — quick human-readable summary on print.

Each method should both return data (for downstream comparison across traders) and optionally pretty-print/plot.

### Step 3 — Deep-dive notebook

Separate notebook. Instantiates the class for each selected trader; walks through findings; assembles the cross-trader story for the submission.

## Analytical nuances to respect

- **Mean vs median:** PnL is heavy-tailed. Report both; use median/quantiles for "typical," sum/mean for "total dollars."
- **Day-count normalization:** sentiment regimes span very different numbers of days (14 Extreme Fear vs 193 Greed in this window). Normalize when comparing across regimes.
- **Long-bias × price-direction confound:** longs profit on up-days; Greed days tend to be up-days. Splitting PnL into long-side vs short-side helps untangle.
- **Fragmentation inflates fill counts** but not PnL sums. Be explicit about whether a "count" is fills, decisions, or sessions.
- **Small N (32 accounts):** avoid population-level claims. Per-trader profiling is the honest framing.
- **Correlation, not causation.** Sentiment and price co-move.

## Starting point

Confirm with the user whether to begin with Step 1 (selection) or Step 2 (class skeleton/interface design). Build collaboratively, one method at a time.
