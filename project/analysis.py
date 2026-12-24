"""Воспроизводимый описательный анализ HMDA. Запуск: python analysis.py."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

# Используем локальный кеш, чтобы скрипт работал и в окружении с read-only HOME.
ROOT = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".matplotlib-cache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATA_PATH = ROOT / "data" / "decisions.csv"
SQL_PATH = ROOT / "sql" / "denial_rate.sql"
OUT = ROOT / "outputs"
SHA256 = "496a279949f3b44f4ba28a38a7e63fecf9b9a75576da010bd151b2d430148531"
DEFAULT_BINS = [0, 250_000, 500_000, 750_000, float("inf")]
DEFAULT_LABELS = ["≤ 250", "250–500", "500–750", "> 750"]
DEFAULT_GROUPS = [1, 2, 3, 4]
ALT_BINS = [0, 300_000, 600_000, 900_000, float("inf")]
ALT_LABELS = ["≤ 300", "300–600", "600–900", "> 900"]
PALETTE = {"ink": "#18293B", "muted": "#52647A", "teal": "#147D80", "amber": "#D97706",
           "grid": "#DCE5EC", "light": "#DCEEF0", "white": "#FFFFFF"}


def load_data(path: Path = DATA_PATH) -> pd.DataFrame:
    """Загружаем неизменённую учебную таблицу и проверяем целостность."""
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Контрольная сумма файла не совпала: проверьте снимок данных")
    return pd.read_csv(path, dtype={"lei": "string", "county_code": "string"})


def audit(df: pd.DataFrame) -> dict:
    """Проверяем состав данных, поля, пропуски и ключи (source_row)."""
    cols = ["source_row", "activity_year", "lei", "county_code",
            "action_taken", "loan_amount", "income"]
    assert df.columns.tolist() == cols, "Изменилась структура"
    assert len(df) == 6830, "Неожиданное количество строк"
    assert df.source_row.notna().all() and df.source_row.is_unique
    assert df.activity_year.eq(2023).all()
    assert df.county_code.eq("11001").all()
    assert df.action_taken.isin([1, 2, 3]).all()
    assert df.loan_amount.notna().all() and df.loan_amount.gt(0).all()
    assert df.lei.notna().all()
    outcome = df.action_taken.value_counts().sort_index()
    assert outcome.to_dict() == {1: 5956, 2: 183, 3: 691}
    return {
        "rows": len(df),
        "columns": len(df.columns),
        "unique_source_rows": int(df.source_row.nunique()),
        "duplicate_source_rows": int(df.source_row.duplicated().sum()),
        "unique_lei": int(df.lei.nunique()),
        "missing_by_column": {str(k): int(v) for k, v in df.isna().sum().items()},
        "nonpositive_loan_amount": int(df.loan_amount.le(0).sum()),
        "nonpositive_income_among_known": int(df.income.le(0).sum()),
        "action_counts": {str(k): int(v) for k, v in outcome.items()},
        "all_denial_pct": 100 * float(df.action_taken.eq(3).mean()),
        "loan_amount_usd": {str(k): float(v) for k, v in df.loan_amount.describe(
            percentiles=[.25, .5, .75]).items()},
    }


def select_population(df: pd.DataFrame) -> pd.DataFrame:
    """Отбор решений о покупке жилья; цель уже задана в исходном снимке."""
    keep = (
        df.activity_year.eq(2023)
        & df.county_code.eq("11001")
        & df.action_taken.isin([1, 2, 3])
        & df.loan_amount.gt(0)
    )
    selected = df.loc[keep].copy()
    selected["denied"] = selected.action_taken.eq(3).astype("int64")
    return selected


def summarize(df: pd.DataFrame, bins: list[float] = DEFAULT_BINS,
              labels: list[str] = DEFAULT_LABELS) -> pd.DataFrame:
    """Рассчитываем n, число и долю отказов в каждом диапазоне суммы."""
    frame = df.copy()
    # pd.cut с right=True: правая граница включается, левая — нет.
    frame["amount_group_id"] = pd.cut(frame.loan_amount, bins=bins,
                                      labels=DEFAULT_GROUPS, right=True)
    assert frame.amount_group_id.notna().all()
    result = (
        frame.groupby("amount_group_id", observed=True, sort=True)
        .agg(n=("denied", "size"), denied=("denied", "sum"),
             missing_income=("income", lambda series: int(series.isna().sum())))
        .reset_index()
    )
    result["amount_group_id"] = result.amount_group_id.astype(int)
    result["amount_group"] = labels
    result["denial_pct"] = 100.0 * result.denied / result.n
    result["missing_income_pct"] = 100.0 * result.missing_income / result.n
    assert result.n.sum() == len(frame)
    assert result.denied.sum() == frame.denied.sum()
    return result[["amount_group_id", "amount_group", "n", "denied", "denial_pct",
                   "missing_income", "missing_income_pct"]]


def sql_comparison(df: pd.DataFrame, summary: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Расчёт той же доли через независимую агрегацию SQLite и сверка с pandas."""
    with sqlite3.connect(":memory:") as conn:
        df.to_sql("decisions", conn, index=False, if_exists="replace")
        sql = pd.read_sql_query(SQL_PATH.read_text(encoding="utf-8"), conn)
    expected = summary[["amount_group_id", "n", "denied", "denial_pct"]]
    pd.testing.assert_frame_equal(sql, expected, check_dtype=False, check_exact=False,
                                  atol=1e-12, rtol=0)
    check = {
        "groups_checked": len(sql),
        "all_counts_equal": bool(np.array_equal(sql.n, expected.n)),
        "all_denied_equal": bool(np.array_equal(sql.denied, expected.denied)),
        "max_abs_difference_percentage_points": float(
            np.max(np.abs(sql.denial_pct - expected.denial_pct))),
    }
    return sql, check


def configure_plot():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 12,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.spines.left": False, "axes.spines.bottom": False,
        "axes.labelcolor": PALETTE["muted"], "xtick.color": PALETTE["ink"],
        "ytick.color": PALETTE["muted"], "text.color": PALETTE["ink"],
        "figure.facecolor": PALETTE["white"], "axes.facecolor": PALETTE["white"],
        "axes.titlecolor": PALETTE["ink"], "axes.titleweight": "bold",
    })


def draw_denial_chart(summary: pd.DataFrame, out: Path) -> None:
    configure_plot()
    fig, ax = plt.subplots(figsize=(10.4, 5.5))
    xs = np.arange(4)
    bars = ax.bar(xs, summary.denial_pct, width=.57,
                  color=[PALETTE["amber"]] + [PALETTE["teal"]] * 3, zorder=3)
    for bar, (_, row) in zip(bars, summary.iterrows()):
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+.45,
                f"{row.denial_pct:.1f}%\n{int(row.denied)} / {int(row.n):,}".replace(",", " "),
                ha="center", va="bottom", fontsize=11, fontweight="bold")
    ax.set_xticks(xs, summary.amount_group)
    ax.set_ylim(0, max(summary.denial_pct) * 1.27)
    ax.set_xlabel("Сумма кредита / заявки, тыс. USD")
    ax.set_ylabel("Доля отказов, %")
    ax.set_title("В небольших суммах доля отказов выше", loc="left", pad=17, fontsize=18)
    ax.grid(axis="y", color=PALETTE["grid"], zorder=0)
    fig.text(.11, .02, "HMDA • 2023 • округ Колумбия • покупка жилья • исходы 1–3 • N = 6 830",
             fontsize=10, color=PALETTE["muted"])
    fig.tight_layout(rect=(.03, .055, .99, .98))
    fig.savefig(out, dpi=160, bbox_inches="tight", pad_inches=.2)
    plt.close(fig)


def draw_sensitivity_chart(sensitivity: pd.DataFrame, alt: pd.DataFrame, out: Path) -> None:
    configure_plot()
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.7), sharey=True)
    x = np.arange(4)
    w = .32
    a = axes[0]
    a.bar(x-w/2, sensitivity.denial_pct_all, width=w,
          color=PALETTE["teal"], label="Все записи", zorder=3)
    a.bar(x+w/2, sensitivity.denial_pct_known, width=w,
          color="#7EA9AB", label="Доход известен", zorder=3)
    a.set_xticks(x, sensitivity.amount_group)
    a.set_xlabel("Исходные диапазоны, тыс. USD")
    a.set_ylabel("Доля отказов, %")
    a.set_title("A. Исключение пропусков дохода", loc="left", fontsize=15, pad=14)
    a.legend(loc="upper right", fontsize=10, frameon=False)
    for i, (v, k) in enumerate(zip(sensitivity.denial_pct_all, sensitivity.denial_pct_known)):
        a.text(i-w/2, v+.38, f"{v:.1f}", ha="center", fontsize=9)
        a.text(i+w/2, k+.38, f"{k:.1f}", ha="center", fontsize=9)
    b = axes[1]
    b.bar(x, alt.denial_pct, width=.57, color=PALETTE["teal"], zorder=3)
    b.set_xticks(x, alt.amount_group)
    b.set_xlabel("Альтернативные диапазоны, тыс. USD")
    b.set_title("Б. Другие границы групп", loc="left", fontsize=15, pad=14)
    for i, (_, row) in enumerate(alt.iterrows()):
        b.text(i, row.denial_pct+.4, f"{row.denial_pct:.1f}%\nn={int(row.n):,}".replace(",", " "),
               ha="center", fontsize=10, fontweight="bold")
    for ax in axes:
        ax.set_ylim(0, max(sensitivity.denial_pct_all.max(), alt.denial_pct.max()) * 1.3)
        ax.grid(axis="y", color=PALETTE["grid"], zorder=0)
    fig.text(.07, .02, "HMDA 2023, округ Колумбия. Устойчивость описательного результата; не доказательство причинности.",
             fontsize=10, color=PALETTE["muted"])
    fig.tight_layout(rect=(0, .05, 1, 1), w_pad=3)
    fig.savefig(out, dpi=160, bbox_inches="tight", pad_inches=.2)
    plt.close(fig)


def run() -> dict:
    OUT.mkdir(exist_ok=True)
    figs = ROOT / "images"
    figs.mkdir(exist_ok=True)
    data = load_data()
    quality = audit(data)
    pop = select_population(data)
    assert len(pop) == len(data)
    summary = summarize(pop)
    known = summarize(pop.dropna(subset=["income"]))
    alt = summarize(pop, ALT_BINS, ALT_LABELS)
    sensitivity = summary[["amount_group_id", "amount_group", "n", "denial_pct"]].merge(
        known[["amount_group_id", "n", "denial_pct"]], on="amount_group_id",
        how="inner", validate="one_to_one", suffixes=("_all", "_known"))
    sensitivity["delta_pp"] = sensitivity.denial_pct_known - sensitivity.denial_pct_all
    assert sensitivity.n_known.sum() == pop.income.notna().sum()
    sql, check = sql_comparison(data, summary)
    outcomes = (
        pop.groupby("action_taken").loan_amount
        .agg(n="size", median_usd="median", min_usd="min", max_usd="max").reset_index()
    )
    outcomes["outcome"] = outcomes.action_taken.map({1: "Выдано", 2: "Одобрено, не принято", 3: "Отказано"})

    summary.to_csv(OUT / "group_summary.csv", index=False, float_format="%.10f")
    sensitivity.to_csv(OUT / "sensitivity_known_income.csv", index=False, float_format="%.10f")
    alt.to_csv(OUT / "sensitivity_alt_bins.csv", index=False, float_format="%.10f")
    sql.to_csv(OUT / "sql_result.csv", index=False, float_format="%.10f")
    outcomes.to_csv(OUT / "eda_outcomes.csv", index=False)
    (OUT / "quality.json").write_text(json.dumps(quality, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "sql_check.json").write_text(json.dumps(check, indent=2, ensure_ascii=False), encoding="utf-8")
    draw_denial_chart(summary, figs / "01_denial_by_amount.png")
    draw_sensitivity_chart(sensitivity, alt, figs / "02_sensitivity.png")

    print("HMDA: учебный снимок, число решений =", len(pop))
    print(summary[["amount_group", "n", "denied", "denial_pct"]].to_string(index=False,
          formatters={"denial_pct": "{:.2f}".format}))
    print("\nSQL и pandas совпадают:", check)
    print("Таблицы сохранены в outputs/, графики — в images/")
    return {"quality": quality, "summary": summary, "known": known, "alternative": alt,
            "sensitivity": sensitivity, "sql": sql, "check": check, "outcomes": outcomes}


if __name__ == "__main__":
    run()
