# Hyperliquid Trader × Fear/Greed — Per-Trader Analysis

A small Python tool for exploring the relationship between individual trader
behavior on Hyperliquid and the Bitcoin Fear/Greed Index. The dataset spans
**211,224 trade fills across 32 accounts** (May 2023 – May 2025), already joined
to daily sentiment classifications.

The headline piece is `TraderAnalysis` — a class that turns one account's raw
fill log into a readable per-trader profile: profitability, trading style,
sentiment-conditional behavior, and per-coin breakdowns.

## Data

| File | What it is |
|---|---|
| `historical_data.csv` | Raw fills, all 32 accounts. |
| `fear_greed_index.csv` | Daily sentiment (`Extreme Fear`–`Extreme Greed`) with numeric `value`. |
| `account_data/user_{0..31}.csv` | Per-account slices, **already merged with sentiment** (`date`, `value`, `classification`). |
| `initial_analysis.ipynb` | Exploratory join + first-pass findings. |
| `individual_trader_analysis.ipynb` | Per-trader deep-dive using the class. |
| `instructions.md` | Build brief and analytical nuances. |

One logical trade decision shows up as many rows — the exchange fragments fills
across counterparties. The tool collapses this in two stages before any
analysis.

## The tool — `trader_analysis.py`

```python
from trader_analysis import TraderAnalysis

ta = TraderAnalysis("account_data/user_0.csv")
ta.summary()
ta.plot_pnl_over_time().show()
out = ta.analyze_decisions()
out["by_sentiment_direction"]
```

### Two-stage collapse

The constructor builds three views of the same data:

1. `self.fills` — raw rows from the CSV.
2. `self.orders` — collapsed by `Order ID`. Sizes/PnL/fees summed,
   execution price re-computed as a size-weighted average.
3. `self.decisions` — orders collapsed by `(date, Coin, Direction)`. This is
   the analysis grain — one row per same-day directional bet on a coin.

### Methods

| Method | What it returns |
|---|---|
| `summary(verbose=True)` | Profit vs. loss verdict, net PnL, fees, win rate on closes, dominant `Direction`, long/short bias, taker share, fragmentation. Dict. |
| `analyze_decisions()` | Dict of DataFrames: `by_direction`, `by_coin_direction`, `by_sentiment_direction`, `sentiment_direction_counts`, `fragmentation`. |
| `plot_pnl_over_time()` | Cumulative PnL line with each day's marker colored by sentiment. |
| `plot_pnl_by_sentiment()` | Net + median PnL bars per sentiment class. |
| `plot_coin_breakdown(top_n=15)` | Per-coin PnL and volume. |
| `plot_direction_mix(by_sentiment=True)` | Stacked decision counts per `Direction`, optionally split by sentiment. |
| `__repr__` | One-liner for notebooks. |

All plots are Plotly figures on the dark theme — call `.show()` in a notebook
or `.write_html(...)` to export.

### Styling

`trader_analysis.py` applies a black-background theme (matplotlib + seaborn +
`plotly_dark`) on import. Importing the module is enough; no extra setup needed
in the notebook.

## Analytical caveats

- **Heavy-tailed PnL** — both mean and median are reported; trust the median for
  "typical decision," the sum for "total dollars."
- **Sentiment regimes are unevenly sized** in this window (14 Extreme Fear days
  vs. 193 Greed days). Normalize before comparing across regimes.
- **Long-bias × price-direction confound** — longs profit on up-days and Greed
  days tend to be up-days. Direction-split PnL helps untangle.
- **Fragmentation inflates fill counts** but not PnL sums. The summary
  distinguishes fills / orders / decisions explicitly.
- **N = 32 accounts.** Per-trader profiling is the honest framing — no
  population-level claims.

## Requirements

`pandas`, `plotly`, `matplotlib`, `seaborn`.
