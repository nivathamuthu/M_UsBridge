"""make_fallback_pdf.py - fallback dashboard: one PDF page per KPI (matplotlib).

Use this if the Power BI export fails. Every number comes from prep_data.py,
so the charts match validation.csv.

Each page has two panels:
  left  = the KPI by group (weighted and simple average side by side where they differ)
  right = the KPI for each project

Run from the M_USBridge_Exercise folder:
  python part4_dashboard/make_fallback_pdf.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files only, no window needed
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

import prep_data as pdx  # noqa: E402

OUT_PATH = Path(__file__).resolve().parent / "dashboard_fallback.pdf"
FOOTER = ("Source: data.csv (16 projects), computed by prep_data.py. Exercise data. "
          "Percentages are in percent units. n = number of projects in the group.")
A4_LANDSCAPE = (11.69, 8.27)


def group_table(projects):
    """All projects, then each bridge type, as one table."""
    return pd.concat([pdx.summarize(projects), pdx.summarize(projects, "bridge_type")],
                     ignore_index=True)


def scope_table(projects):
    """All projects, then each scope (for the hours-per-ton page)."""
    return pd.concat([pdx.summarize(projects), pdx.summarize(projects, "scope")],
                     ignore_index=True)
# (group_table is the bridge-type table used on the other pages)


def labels_with_n(table):
    return [f"{g} (n={n})" for g, n in zip(table["group"], table["n_projects"])]


def grouped_bars(ax, labels, weighted, simple, title, ylabel,
                 label_a="weighted (sum/sum)", label_b="simple average"):
    """Two bars per group (by default: sum/sum and simple average)."""
    x = list(range(len(labels)))
    width = 0.38
    ax.bar([i - width / 2 for i in x], weighted, width, label=label_a)
    ax.bar([i + width / 2 for i in x], simple, width, label=label_b)
    for i, (w, s) in enumerate(zip(weighted, simple)):
        ax.annotate(f"{w:.2f}", (i - width / 2, w), ha="center", va="bottom", fontsize=7)
        ax.annotate(f"{s:.2f}", (i + width / 2, s), ha="center", va="bottom", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=8)
    ax.set_title(title, fontsize=10)
    ax.set_ylabel(ylabel)
    ax.axhline(0, color="black", linewidth=0.6)
    ax.legend(fontsize=8)


def single_bars(ax, labels, values, title, ylabel, colors=None, fmt="{:.2f}", rotation=20):
    x = list(range(len(labels)))
    ax.bar(x, values, color=colors)
    for i, v in enumerate(values):
        ax.annotate(fmt.format(v), (i, v), ha="center", va="bottom", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=rotation, ha="right", fontsize=7 if rotation > 30 else 8)
    ax.set_title(title, fontsize=10)
    ax.set_ylabel(ylabel)
    ax.axhline(0, color="black", linewidth=0.6)


def ncr_totals_with_rate(ax, table):
    """Total NCRs per group; the rate per project is shown above each bar."""
    single_bars(ax, labels_with_n(table), table["ncrs_total"].tolist(),
                "Total NCRs by group (rate per project above each bar)", "NCRs", fmt="{:.0f}")
    for i, (rate, total) in enumerate(zip(table["ncrs_per_project_weighted"], table["ncrs_total"])):
        shown = f"{rate:.4f}".rstrip("0").rstrip(".")   # 0.625, 1.3125, 2.3333, 1.8
        ax.annotate(f"{shown} per project", (i, total), ha="center", va="bottom",
                    fontsize=7, xytext=(0, 12), textcoords="offset points")


def kpi_page(pdf, heading, left, right, note):
    fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=A4_LANDSCAPE)
    fig.suptitle(heading, fontsize=14, weight="bold")
    left(ax_left)
    right(ax_right)
    fig.text(0.5, 0.07, note, ha="center", fontsize=9)
    fig.text(0.5, 0.02, FOOTER, ha="center", fontsize=7)
    fig.tight_layout(rect=[0, 0.1, 1, 0.94])
    pdf.savefig(fig)
    plt.close(fig)


def main():
    projects = pdx.add_project_metrics(pdx.load_projects())
    types = group_table(projects)
    scopes = scope_table(projects)
    project_ids = projects["project"].tolist()
    late_colors = ["#c0392b" if not on_time else "#7f8c8d" for on_time in projects["on_time"]]

    with PdfPages(OUT_PATH) as pdf:
        # KPI 1: on-time shipments
        kpi_page(
            pdf, "KPI 1 of 6: On-time shipments (%)",
            left=lambda ax: single_bars(ax, labels_with_n(types), types["on_time_pct_weighted"].tolist(),
                                        "On-time % by group", "% on time", fmt="{:.1f}"),
            right=lambda ax: single_bars(ax, project_ids, projects["days_late"].tolist(),
                                         "Days late per project (red = late)", "days late",
                                         colors=late_colors, fmt="{:.0f}", rotation=60),
            note="For counts, weighted and simple averages are identical (one project = one vote).",
        )

        # KPI 2: hours variance
        kpi_page(
            pdf, "KPI 2 of 6: Hours variance (%) = (actual - est) / est",
            left=lambda ax: grouped_bars(ax, labels_with_n(types),
                                         types["hours_var_pct_weighted"].tolist(),
                                         types["hours_var_pct_simple"].tolist(),
                                         "Hours variance by group", "% over (+) / under (-) estimate"),
            right=lambda ax: single_bars(ax, project_ids, projects["hours_var_pct"].round(2).tolist(),
                                         "Hours variance per project", "%"),
            note="Weighted = total actual hours vs total estimated hours. Simple = average of project values.",
        )

        # KPI 3: weight variance
        kpi_page(
            pdf, "KPI 3 of 6: Weight variance (%) = (actual - est) / est",
            left=lambda ax: grouped_bars(ax, labels_with_n(types),
                                         types["weight_var_pct_weighted"].tolist(),
                                         types["weight_var_pct_simple"].tolist(),
                                         "Weight variance by group", "% over (+) / under (-) estimate"),
            right=lambda ax: single_bars(ax, project_ids, projects["weight_var_pct"].round(2).tolist(),
                                         "Weight variance per project", "%"),
            note="Weighted = total actual lb vs total estimated lb. Simple = average of project values.",
        )

        # KPI 4: fabrication hours per ton (by group, scope, and project)
        kpi_page(
            pdf, "KPI 4 of 6: Fabrication hours per ton (actual hours / (actual lb / 2000))",
            left=lambda ax: grouped_bars(ax, labels_with_n(scopes),
                                         scopes["hours_per_ton_weighted"].tolist(),
                                         scopes["hours_per_ton_simple"].tolist(),
                                         "Hours per ton by scope (weighted vs simple)", "hours per ton"),
            right=lambda ax: single_bars(ax, project_ids, projects["hours_per_ton"].round(2).tolist(),
                                         "Hours per ton per project", "hours per ton"),
            note="Read the small groups with care: 'Fabrication only' has 2 projects.",
        )

        # KPI 5: NCRs (total by group, and per project)
        kpi_page(
            pdf, "KPI 5 of 6: NCRs (total by group, and per project)",
            left=lambda ax: ncr_totals_with_rate(ax, types),
            right=lambda ax: single_bars(ax, project_ids, projects["ncrs"].tolist(),
                                         "NCRs per project", "NCRs", fmt="{:.0f}"),
            note="NCRs per project by group = total NCRs / number of projects in the group (see validation.csv).",
        )

        # KPI 6: average days late (headline = late shipments only; secondary = all projects)
        late_labels = [f"{g} (n={n}, late={late})" for g, n, late in
                       zip(types["group"], types["n_projects"], types["late_shipments"])]
        kpi_page(
            pdf, "KPI 6 of 6: Average days late (days late = actual ship - promised ship)",
            left=lambda ax: grouped_bars(ax, late_labels,
                                         types["avg_days_late"].tolist(),
                                         types["avg_days_late_all_projects"].tolist(),
                                         "Average days late by group", "days",
                                         label_a="HEADLINE: late shipments only",
                                         label_b="SECONDARY: all projects (on time = 0)"),
            right=lambda ax: single_bars(ax, project_ids, projects["late_contract_usd"].tolist(),
                                         "Contract USD on late shipments, per project", "USD",
                                         colors=late_colors, fmt="{:,.0f}", rotation=60),
            note=("Headline = total days late / number of late shipments. Secondary = total days late / "
                  "all projects, so on-time projects pull it down. Always say which one a chart shows."),
        )

    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
