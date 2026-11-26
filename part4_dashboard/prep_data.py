"""prep_data.py - compute the dashboard numbers from data.csv (pandas).

What it does:
  1. Reads data.csv as TEXT first, so "None" (deck) stays text and is not
     turned into a missing value by pandas.
  2. Checks the table: 16 rows, 17 columns, no blank cells, numbers are
     numbers, dates are valid ISO dates.
  3. Adds one row of metrics per project.
  4. Summarises the projects in two ways, side by side:
       "weighted"  = sum / sum (ratio of totals)
       "simple"    = simple average of the project values
  5. Writes validation.csv (long format) so each number can be checked in Power BI.

Units and conventions:
  * Percentages are stored in percent units: 17.89 means 17.89 %.
  * Tons = actual_weight_lb / 2000 (US short ton).
  * days_late = max(0, actual_ship - promised_ship) in calendar days.
    Early shipments count as 0 days late.
  * on_time = actual_ship <= promised_ship (the same day counts as on time).
  * "Avg days late" has TWO versions, and the name always says which one:
      HEADLINE  avg_days_late              = total days late / number of LATE shipments
      SECONDARY avg_days_late_all_projects = total days late / ALL projects
                                             (on-time projects count as 0 days)
    The second one is always smaller, because the on-time projects pull it down.

Run from the M_USBridge_Exercise folder:
  python part4_dashboard/prep_data.py
"""

from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
DATA_PATH = HERE / "data.csv"
VALIDATION_PATH = HERE / "validation.csv"

EXPECTED_ROWS = 16
EXPECTED_COLUMNS = [
    "project", "bridge_type", "scope", "span_ft", "width_ft", "deck", "finish",
    "customer_type", "state", "contract_usd", "est_weight_lb", "actual_weight_lb",
    "est_hours", "actual_hours", "promised_ship", "actual_ship", "ncrs",
]
NUMERIC_COLUMNS = [
    "span_ft", "width_ft", "contract_usd", "est_weight_lb", "actual_weight_lb",
    "est_hours", "actual_hours", "ncrs",
]
DATE_COLUMNS = ["promised_ship", "actual_ship"]
# Columns used as divisors or amounts: must be greater than 0.
POSITIVE_COLUMNS = ["est_weight_lb", "actual_weight_lb", "est_hours", "actual_hours", "contract_usd"]

POUNDS_PER_TON = 2000  # US short ton


def check(condition, message):
    """Stop with a clear message if a data check fails."""
    if not condition:
        raise ValueError(message)


# ---------------------------------------------------------------------------
# 1-2. Load and validate
# ---------------------------------------------------------------------------

def load_projects(path=DATA_PATH):
    """Read the CSV as text, check it, then convert the types."""
    # keep_default_na=False: the text "None" in the deck column stays "None".
    # na_values=[""]: only a truly empty cell becomes missing (NaN).
    df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])

    check(list(df.columns) == EXPECTED_COLUMNS,
          f"Columns differ from the expected 17 names: {list(df.columns)}")
    check(len(df) == EXPECTED_ROWS, f"Expected {EXPECTED_ROWS} rows, found {len(df)}")
    check(not df.isna().any().any(), "Blank cells found in the data")
    check(df["project"].is_unique, "Duplicate project IDs found")

    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="raise").astype("int64")
    for col in DATE_COLUMNS:
        df[col] = pd.to_datetime(df[col], format="%Y-%m-%d", errors="raise")

    for col in POSITIVE_COLUMNS:
        check((df[col] > 0).all(), f"Column {col} has a zero or negative value")
    return df


# ---------------------------------------------------------------------------
# 3. One row of metrics per project
# ---------------------------------------------------------------------------

def add_project_metrics(df):
    """Return a copy of df with one column per project-level metric."""
    out = df.copy()
    out["on_time"] = out["actual_ship"] <= out["promised_ship"]
    out["days_vs_promise"] = (out["actual_ship"] - out["promised_ship"]).dt.days
    out["days_late"] = out["days_vs_promise"].clip(lower=0)
    out["hours_var_pct"] = (out["actual_hours"] - out["est_hours"]) / out["est_hours"] * 100
    out["weight_var_pct"] = (out["actual_weight_lb"] - out["est_weight_lb"]) / out["est_weight_lb"] * 100
    out["tons"] = out["actual_weight_lb"] / POUNDS_PER_TON
    out["hours_per_ton"] = out["actual_hours"] / out["tons"]
    # Contract value only counts when the shipment was late.
    out["late_contract_usd"] = out["contract_usd"].where(~out["on_time"], 0)
    return out


# ---------------------------------------------------------------------------
# 4. Group summaries: weighted (sum/sum) and simple (average) side by side
# ---------------------------------------------------------------------------

def summarize(df, by=None):
    """One row per group (or one row for all projects when by is None)."""
    groups = [("All projects", df)] if by is None else list(df.groupby(by))
    rows = []
    for name, g in groups:
        n = len(g)
        est_h, act_h = int(g["est_hours"].sum()), int(g["actual_hours"].sum())
        est_w, act_w = int(g["est_weight_lb"].sum()), int(g["actual_weight_lb"].sum())
        tons = act_w / POUNDS_PER_TON
        on_time = int(g["on_time"].sum())
        ncrs = int(g["ncrs"].sum())
        late = n - on_time
        days_late_total = int(g["days_late"].sum())
        rows.append({
            "group": name,
            "n_projects": n,
            "on_time_count": on_time,
            "on_time_pct_weighted": 100 * on_time / n,
            "on_time_pct_simple": 100 * g["on_time"].mean(),
            "est_hours": est_h,
            "actual_hours": act_h,
            "hours_diff": act_h - est_h,
            "hours_var_pct_weighted": 100 * (act_h - est_h) / est_h,
            "hours_var_pct_simple": g["hours_var_pct"].mean(),
            "est_weight_lb": est_w,
            "actual_weight_lb": act_w,
            "weight_diff_lb": act_w - est_w,
            "weight_var_pct_weighted": 100 * (act_w - est_w) / est_w,
            "weight_var_pct_simple": g["weight_var_pct"].mean(),
            "tons": tons,
            "hours_per_ton_weighted": act_h / tons,
            "hours_per_ton_simple": g["hours_per_ton"].mean(),
            "ncrs_total": ncrs,
            "ncrs_per_project_weighted": ncrs / n,
            "ncrs_per_project_simple": g["ncrs"].mean(),
            "late_shipments": late,
            "days_late_total": days_late_total,
            # HEADLINE: late shipments only. Not a number (NaN) if the group has no late shipment.
            "avg_days_late": days_late_total / late if late > 0 else float("nan"),
            # SECONDARY: all projects, on-time projects count as 0 days.
            "avg_days_late_all_projects": days_late_total / n,
            "contract_usd_on_late": int(g["late_contract_usd"].sum()),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 5. Long-format validation.csv (one number per row, easy to check in Power BI)
# ---------------------------------------------------------------------------

# (metric, weighted column, simple column, numerator column, denominator column)
RATIO_SPECS = [
    ("on_time_pct", "on_time_pct_weighted", "on_time_pct_simple", "on_time_count", "n_projects"),
    ("hours_var_pct", "hours_var_pct_weighted", "hours_var_pct_simple", "hours_diff", "est_hours"),
    ("weight_var_pct", "weight_var_pct_weighted", "weight_var_pct_simple", "weight_diff_lb", "est_weight_lb"),
    ("hours_per_ton", "hours_per_ton_weighted", "hours_per_ton_simple", "actual_hours", "tons"),
    ("ncrs_per_project", "ncrs_per_project_weighted", "ncrs_per_project_simple", "ncrs_total", "n_projects"),
]
# (metric, method label) for plain counts and averages
COUNT_SPECS = [
    ("n_projects", "count"),
    ("on_time_count", "count"),
    ("late_shipments", "count"),
    ("ncrs_total", "sum"),
    ("days_late_total", "sum"),
    ("contract_usd_on_late", "sum"),
]

# The two "average days late" versions, with a method text that says which one it is.
AVG_DAYS_LATE_METHOD = "HEADLINE: total days late / late shipments only"
AVG_DAYS_LATE_ALL_METHOD = "SECONDARY: total days late / all projects (on time = 0 days)"

# Column order of validation.csv. n_projects sits right beside the group name,
# so every figure is read together with the number of projects behind it.
VALIDATION_COLUMNS = ["level", "group", "n_projects", "metric", "method",
                      "value", "numerator", "denominator"]


def _row(**kwargs):
    base = {column: None for column in VALIDATION_COLUMNS}
    base.update(kwargs)
    return base


def project_rows(df):
    """validation rows for each project."""
    rows = []
    for _, r in df.iterrows():
        common = {"level": "project", "group": r["project"], "n_projects": 1}
        rows += [
            _row(**common, metric="on_time", method="per project (1 = on time)",
                 value=int(r["on_time"])),
            _row(**common, metric="days_late", method="per project",
                 value=int(r["days_late"])),
            _row(**common, metric="hours_var_pct", method="per project",
                 value=round(r["hours_var_pct"], 4),
                 numerator=int(r["actual_hours"] - r["est_hours"]), denominator=int(r["est_hours"])),
            _row(**common, metric="weight_var_pct", method="per project",
                 value=round(r["weight_var_pct"], 4),
                 numerator=int(r["actual_weight_lb"] - r["est_weight_lb"]),
                 denominator=int(r["est_weight_lb"])),
            _row(**common, metric="hours_per_ton", method="per project",
                 value=round(r["hours_per_ton"], 4),
                 numerator=int(r["actual_hours"]), denominator=round(r["tons"], 4)),
            _row(**common, metric="ncrs", method="per project", value=int(r["ncrs"])),
            _row(**common, metric="late_contract_usd", method="per project",
                 value=int(r["late_contract_usd"])),
        ]
    return rows


def summary_rows(level, summary):
    """validation rows for one group summary (for example, by bridge_type)."""
    rows = []
    for _, r in summary.iterrows():
        common = {"level": level, "group": r["group"], "n_projects": int(r["n_projects"])}
        for metric, w_col, s_col, num_col, den_col in RATIO_SPECS:
            rows.append(_row(**common, metric=metric, method="sum/sum",
                             value=round(r[w_col], 4),
                             numerator=round(r[num_col], 4), denominator=round(r[den_col], 4)))
            rows.append(_row(**common, metric=metric, method="simple average",
                             value=round(r[s_col], 4)))
        for metric, method in COUNT_SPECS:
            rows.append(_row(**common, metric=metric, method=method,
                             value=round(float(r[metric]), 4)))
        # Average days late: headline (late shipments only) and secondary (all projects).
        # The denominator shows how many shipments or projects the average is over.
        rows.append(_row(**common, metric="avg_days_late", method=AVG_DAYS_LATE_METHOD,
                         value=round(float(r["avg_days_late"]), 4),
                         numerator=int(r["days_late_total"]), denominator=int(r["late_shipments"])))
        rows.append(_row(**common, metric="avg_days_late_all_projects", method=AVG_DAYS_LATE_ALL_METHOD,
                         value=round(float(r["avg_days_late_all_projects"]), 4),
                         numerator=int(r["days_late_total"]), denominator=int(r["n_projects"])))
    return rows


def build_outputs(projects):
    """Return (summaries by level, long validation table)."""
    summaries = {
        "all": summarize(projects),
        "bridge_type": summarize(projects, "bridge_type"),
        "scope": summarize(projects, "scope"),
        "customer_type": summarize(projects, "customer_type"),
    }
    rows = project_rows(projects)
    for level, table in summaries.items():
        rows += summary_rows(level, table)
    return summaries, pd.DataFrame(rows, columns=VALIDATION_COLUMNS)


def main():
    projects = add_project_metrics(load_projects())
    summaries, validation = build_outputs(projects)
    validation.to_csv(VALIDATION_PATH, index=False, lineterminator="\n", encoding="utf-8")

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 50)
    print(f"Projects: {len(projects)} | columns in data.csv: {len(EXPECTED_COLUMNS)}")
    print("\n--- Project metrics ---")
    print(projects[["project", "bridge_type", "scope", "on_time", "days_late", "hours_var_pct",
                    "weight_var_pct", "hours_per_ton", "ncrs", "late_contract_usd"]]
          .round(2).to_string(index=False))

    side_by_side = ["group", "n_projects", "on_time_pct_weighted", "on_time_pct_simple",
                    "hours_var_pct_weighted", "hours_var_pct_simple",
                    "weight_var_pct_weighted", "weight_var_pct_simple",
                    "hours_per_ton_weighted", "hours_per_ton_simple",
                    "ncrs_total", "ncrs_per_project_weighted", "ncrs_per_project_simple",
                    "late_shipments", "avg_days_late", "avg_days_late_all_projects",
                    "contract_usd_on_late"]
    for level, table in summaries.items():
        print(f"\n--- By {level} (weighted = sum/sum, simple = average of projects) ---")
        print(table[side_by_side].round(4).to_string(index=False))

    print(f"\nWrote {VALIDATION_PATH} ({len(validation)} rows)")


if __name__ == "__main__":
    main()
