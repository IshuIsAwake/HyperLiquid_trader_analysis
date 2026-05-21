"""Per-trader analytics for Hyperliquid trades + Fear/Greed sentiment."""
from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import seaborn as sns
from plotly.subplots import make_subplots

sns.set_style("darkgrid")
matplotlib.rcParams["font.size"] = 14
matplotlib.rcParams["figure.figsize"] = (10, 6)
plt.rcParams.update({
    "figure.facecolor": "black",
    "axes.facecolor": "black",
    "text.color": "white",
    "axes.labelcolor": "white",
    "xtick.color": "white",
    "ytick.color": "white",
    "grid.color": "gray",
    "savefig.facecolor": "black",
})
pio.templates["plotly_dark"].layout.paper_bgcolor = "black"
pio.templates["plotly_dark"].layout.plot_bgcolor = "black"
pio.templates.default = "plotly_dark"

SENTIMENT_ORDER = ["Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"]
SENTIMENT_COLORS = {
    "Extreme Fear": "#d62728",
    "Fear": "#ff7f0e",
    "Neutral": "#bdbdbd",
    "Greed": "#9ecae1",
    "Extreme Greed": "#2ca02c",
}


class TraderAnalysis:
    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.fills = self._load(csv_path)
        self.orders = self._collapse_by_order(self.fills)
        self.decisions = self._collapse_by_decision(self.orders)
        self.account = self.fills["Account"].iloc[0] if len(self.fills) else None

    # ---------- preprocessing ----------
    @staticmethod
    def _load(path: str) -> pd.DataFrame:
        df = pd.read_csv(path)
        df["date"] = pd.to_datetime(df["date"])
        return df

    @staticmethod
    def _collapse_by_order(fills: pd.DataFrame) -> pd.DataFrame:
        f = fills.assign(_notional=fills["Execution Price"] * fills["Size Tokens"])
        g = f.groupby("Order ID", sort=False)
        out = g.agg(
            Account=("Account", "first"),
            Coin=("Coin", "first"),
            Direction=("Direction", "first"),
            Side=("Side", "first"),
            Crossed=("Crossed", "first"),
            date=("date", "first"),
            classification=("classification", "first"),
            value=("value", "first"),
            timestamp_ist=("Timestamp IST", "first"),
            size_tokens=("Size Tokens", "sum"),
            size_usd=("Size USD", "sum"),
            closed_pnl=("Closed PnL", "sum"),
            fee=("Fee", "sum"),
            notional=("_notional", "sum"),
            fill_count=("Size Tokens", "size"),
        )
        denom = out["size_tokens"].where(out["size_tokens"] != 0, 1)
        out["exec_price"] = out["notional"] / denom
        return out.drop(columns=["notional"]).reset_index()

    @staticmethod
    def _collapse_by_decision(orders: pd.DataFrame) -> pd.DataFrame:
        o = orders.assign(_notional=orders["exec_price"] * orders["size_tokens"])
        g = o.groupby(["date", "Coin", "Direction"], sort=False)
        out = g.agg(
            Account=("Account", "first"),
            classification=("classification", "first"),
            value=("value", "first"),
            size_tokens=("size_tokens", "sum"),
            size_usd=("size_usd", "sum"),
            closed_pnl=("closed_pnl", "sum"),
            fee=("fee", "sum"),
            notional=("_notional", "sum"),
            fill_count=("fill_count", "sum"),
            order_count=("Order ID", "size"),
        )
        denom = out["size_tokens"].where(out["size_tokens"] != 0, 1)
        out["exec_price"] = out["notional"] / denom
        return out.drop(columns=["notional"]).reset_index()

    # ---------- summary ----------
    def summary(self, verbose: bool = True) -> dict:
        f, o, d = self.fills, self.orders, self.decisions
        net_pnl = d["closed_pnl"].sum()
        fees = d["fee"].sum()
        closes = d[d["closed_pnl"] != 0]
        win_rate = (closes["closed_pnl"] > 0).mean() if len(closes) else float("nan")
        direction_counts = d["Direction"].value_counts()
        dominant = direction_counts.idxmax() if len(direction_counts) else None
        long_dec = d["Direction"].str.contains("Long", case=False, na=False).sum()
        short_dec = d["Direction"].str.contains("Short", case=False, na=False).sum()
        taker_share = (f["Crossed"] == True).mean() if len(f) else float("nan")

        info = {
            "account": self.account,
            "date_range": (d["date"].min(), d["date"].max()),
            "n_fills": len(f),
            "n_orders": len(o),
            "n_decisions": len(d),
            "n_closes": len(closes),
            "n_coins": d["Coin"].nunique(),
            "net_pnl": float(net_pnl),
            "fees": float(fees),
            "net_after_fees": float(net_pnl - fees),
            "win_rate_on_closes": float(win_rate) if pd.notna(win_rate) else None,
            "dominant_direction": dominant,
            "direction_counts": direction_counts.to_dict(),
            "long_decisions": int(long_dec),
            "short_decisions": int(short_dec),
            "taker_share": float(taker_share),
            "fills_per_order": len(f) / max(len(o), 1),
            "orders_per_decision": len(o) / max(len(d), 1),
        }
        if verbose:
            self._print_summary(info)
        return info

    @staticmethod
    def _print_summary(s: dict) -> None:
        verdict = "PROFIT" if s["net_pnl"] > 0 else ("LOSS" if s["net_pnl"] < 0 else "FLAT")
        d0, d1 = s["date_range"]
        wr = s["win_rate_on_closes"]
        wr_s = f"{wr * 100:.1f}%" if wr is not None else "n/a"
        print(f"Account {s['account']}")
        print(f"  Range: {d0.date()} → {d1.date()}  |  Coins: {s['n_coins']}")
        print(f"  Fills: {s['n_fills']:>6}   Orders: {s['n_orders']:>5}   "
              f"Decisions: {s['n_decisions']:>5}   Closes: {s['n_closes']}")
        print(f"  Net PnL: ${s['net_pnl']:>+13,.2f}  ({verdict})")
        print(f"  Fees:    ${s['fees']:>13,.2f}   After fees: ${s['net_after_fees']:>+13,.2f}")
        print(f"  Win rate (on closes): {wr_s}")
        print(f"  Dominant direction: {s['dominant_direction']}  "
              f"(long: {s['long_decisions']}, short: {s['short_decisions']})")
        print(f"  Taker share: {s['taker_share'] * 100:.1f}%   "
              f"Fragmentation: {s['fills_per_order']:.1f} fills/order, "
              f"{s['orders_per_decision']:.1f} orders/decision")

    def __repr__(self) -> str:
        d = self.decisions
        if not len(d):
            return f"<TraderAnalysis empty: {self.account}>"
        return (f"<TraderAnalysis {self.account[:8]}… "
                f"net_pnl=${d['closed_pnl'].sum():+,.0f} "
                f"decisions={len(d)} coins={d['Coin'].nunique()}>")

    # ---------- plotly plots ----------
    def plot_pnl_over_time(self) -> go.Figure:
        daily = (self.decisions.groupby("date")
                 .agg(closed_pnl=("closed_pnl", "sum"),
                      classification=("classification", "first"))
                 .reset_index()
                 .sort_values("date"))
        daily["cum_pnl"] = daily["closed_pnl"].cumsum()
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=daily["date"], y=daily["cum_pnl"], mode="lines",
            line=dict(color="white", width=1.4), name="Cumulative PnL",
        ))
        for cls in SENTIMENT_ORDER:
            sub = daily[daily["classification"] == cls]
            if not len(sub):
                continue
            fig.add_trace(go.Scatter(
                x=sub["date"], y=sub["cum_pnl"], mode="markers",
                marker=dict(color=SENTIMENT_COLORS[cls], size=7,
                            line=dict(color="black", width=0.5)),
                name=cls,
            ))
        fig.update_layout(
            title=f"Cumulative PnL — {self.account[:10]}…",
            xaxis_title="Date", yaxis_title="Cumulative Closed PnL ($)",
            legend_title="Sentiment",
        )
        return fig

    def plot_pnl_by_sentiment(self) -> go.Figure:
        d = self.decisions
        closes = d[d["closed_pnl"] != 0]
        net = (d.groupby("classification")["closed_pnl"].sum()
               .reindex(SENTIMENT_ORDER))
        med = (closes.groupby("classification")["closed_pnl"].median()
               .reindex(SENTIMENT_ORDER))
        colors = [SENTIMENT_COLORS[c] for c in SENTIMENT_ORDER]
        fig = make_subplots(rows=1, cols=2,
                            subplot_titles=("Net PnL", "Median PnL per closing decision"))
        fig.add_trace(go.Bar(x=SENTIMENT_ORDER, y=net.values,
                             marker_color=colors), row=1, col=1)
        fig.add_trace(go.Bar(x=SENTIMENT_ORDER, y=med.values,
                             marker_color=colors), row=1, col=2)
        fig.update_layout(title=f"PnL by sentiment — {self.account[:10]}…",
                          showlegend=False)
        return fig

    def plot_coin_breakdown(self, top_n: int = 15) -> go.Figure:
        agg = (self.decisions.groupby("Coin")
               .agg(net_pnl=("closed_pnl", "sum"),
                    volume_usd=("size_usd", "sum"))
               .sort_values("net_pnl"))
        if len(agg) > top_n:
            agg = pd.concat([agg.head(top_n // 2), agg.tail(top_n - top_n // 2)])
        pnl_colors = ["#d62728" if v < 0 else "#2ca02c" for v in agg["net_pnl"]]
        fig = make_subplots(rows=1, cols=2,
                            subplot_titles=("Net PnL by coin", "Volume by coin"))
        fig.add_trace(go.Bar(x=agg.index, y=agg["net_pnl"],
                             marker_color=pnl_colors), row=1, col=1)
        fig.add_trace(go.Bar(x=agg.index, y=agg["volume_usd"],
                             marker_color="#9ecae1"), row=1, col=2)
        fig.update_layout(title=f"Per-coin breakdown — {self.account[:10]}…",
                          showlegend=False)
        return fig

    def plot_direction_mix(self, by_sentiment: bool = True) -> go.Figure:
        d = self.decisions
        if by_sentiment:
            counts = (d.groupby(["classification", "Direction"]).size()
                      .unstack(fill_value=0)
                      .reindex(SENTIMENT_ORDER))
            fig = go.Figure()
            for direction in counts.columns:
                fig.add_trace(go.Bar(x=counts.index, y=counts[direction],
                                     name=direction))
            fig.update_layout(barmode="stack",
                              title=f"Direction mix by sentiment — {self.account[:10]}…",
                              xaxis_title="Sentiment", yaxis_title="Decisions")
        else:
            counts = d["Direction"].value_counts()
            fig = go.Figure(go.Bar(x=counts.index, y=counts.values,
                                   marker_color="#9ecae1"))
            fig.update_layout(title=f"Direction mix — {self.account[:10]}…",
                              xaxis_title="Direction", yaxis_title="Decisions")
        return fig

    # ---------- decision-level analysis ----------
    def analyze_decisions(self) -> dict:
        d = self.decisions
        by_dir = (d.groupby("Direction")
                  .agg(net_pnl=("closed_pnl", "sum"),
                       median_pnl=("closed_pnl", "median"),
                       n_decisions=("closed_pnl", "size"),
                       avg_size_usd=("size_usd", "mean"),
                       total_volume_usd=("size_usd", "sum"),
                       fill_count=("fill_count", "sum"))
                  .sort_values("net_pnl", ascending=False))
        closes = d[d["closed_pnl"] != 0]
        by_dir["win_rate"] = (closes.groupby("Direction")["closed_pnl"]
                              .apply(lambda s: (s > 0).mean()))

        by_coin_direction = d.pivot_table(
            index="Coin", columns="Direction", values="closed_pnl",
            aggfunc="sum", fill_value=0.0)

        by_sentiment_direction = (d.pivot_table(
            index="classification", columns="Direction", values="closed_pnl",
            aggfunc="sum", fill_value=0.0)
            .reindex(SENTIMENT_ORDER))

        sentiment_direction_counts = (d.pivot_table(
            index="classification", columns="Direction", values="closed_pnl",
            aggfunc="size", fill_value=0)
            .reindex(SENTIMENT_ORDER))

        fragmentation = pd.DataFrame({
            "fills": [len(self.fills)],
            "orders": [len(self.orders)],
            "decisions": [len(d)],
            "fills_per_order": [len(self.fills) / max(len(self.orders), 1)],
            "orders_per_decision": [len(self.orders) / max(len(d), 1)],
            "fills_per_decision": [len(self.fills) / max(len(d), 1)],
        })

        return {
            "by_direction": by_dir,
            "by_coin_direction": by_coin_direction,
            "by_sentiment_direction": by_sentiment_direction,
            "sentiment_direction_counts": sentiment_direction_counts,
            "fragmentation": fragmentation,
        }
