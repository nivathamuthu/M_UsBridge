"""make_diagram.py - draws the proposed SharePoint structure and the AI-search read path.

Output: part3_sharepoint/structure_diagram.png (embedded in SharePoint_Proposal.docx).
Only boxes and arrows from the proposal are drawn here. Run: python part3_sharepoint/make_diagram.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")                       # draw to a file, no window needed
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent / "structure_diagram.png"

# Colours (one meaning each)
BLUE = "#d9e6f5"      # SharePoint sites
GREEN = "#e2f0d9"     # libraries / content inside a site
GREY = "#eeeeee"      # people and groups
ORANGE = "#fde9d0"    # automation and tools
RED = "#c0392b"       # restricted / blocked


def box(ax, x, y, w, h, text, fill, edge="#333333", size=7.5, bold=False, dashed=False, align="center"):
    """Draw a rounded box with text. (x, y) is the lower-left corner."""
    patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                           facecolor=fill, edgecolor=edge, linewidth=1.1,
                           linestyle="--" if dashed else "-")
    ax.add_patch(patch)
    ha_x = x + w / 2 if align == "center" else x + 0.1
    ax.text(ha_x, y + h / 2, text, ha=align, va="center", fontsize=size,
            fontweight="bold" if bold else "normal", linespacing=1.25)


def arrow(ax, start, end, text="", colour="#333333", dashed=False, text_xy=None):
    ax.annotate("", xy=end, xytext=start,
                arrowprops=dict(arrowstyle="-|>", color=colour, lw=1.2,
                                linestyle="--" if dashed else "-"))
    if text:
        tx, ty = text_xy if text_xy else ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        ax.text(tx, ty, text, fontsize=6.5, color=colour, ha="center", va="center",
                bbox=dict(facecolor="white", edgecolor="none", pad=1))


def main():
    fig, ax = plt.subplots(figsize=(7.4, 4.9))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.6)
    ax.axis("off")

    # Row 1: hub
    box(ax, 1.6, 6.0, 6.8, 0.5, "Hub site: Document Hub\nshared navigation and search scope; does not change permissions",
        BLUE, size=7)

    # Row 2: three sites
    box(ax, 0.1, 3.05, 3.9, 2.6, "", BLUE)
    ax.text(2.05, 5.45, "Project Documents site", ha="center", fontsize=8, fontweight="bold")
    box(ax, 0.3, 4.25, 3.5, 0.9, "One library: Project Documents\nFolders by project number (e.g. P-2505)", GREEN, size=7)
    box(ax, 0.3, 3.2, 3.5, 0.9, "Subfolders by document type\n(Drawings, Calculations, Submittals,\nInspection records ... [list to confirm])", GREEN, size=7)

    box(ax, 4.2, 3.05, 3.1, 2.6, "", BLUE)
    ax.text(5.75, 5.45, "Company Documents site", ha="center", fontsize=8, fontweight="bold")
    for i, name in enumerate(["Quality library", "AISC Certification library",
                              "Engineering Standards library", "Safety library"]):
        box(ax, 4.4, 4.85 - i * 0.53, 2.7, 0.43, name, GREEN, size=7)

    box(ax, 7.5, 3.05, 2.4, 2.6, "HR site\n(separate, restricted\nto the HR group;\nnot in hub navigation;\nnot in AI index unless\nHR and Legal agree)",
        "#f9e0de", edge=RED, size=7, dashed=True)

    # hub to sites
    arrow(ax, (3.0, 6.0), (2.05, 5.67))
    arrow(ax, (6.0, 6.0), (5.75, 5.67))

    # Row 3 left: Power Automate flow under the project library
    box(ax, 0.1, 1.55, 3.9, 0.95,
        "Power Automate flow:\nwhen a file becomes Approved, set earlier\nrevisions to Superseded (Archive view)",
        ORANGE, size=6.8)
    arrow(ax, (2.05, 2.5), (2.05, 3.05))

    # Row 3 right: AI search tool under the company site and HR site
    box(ax, 4.2, 1.55, 5.7, 0.95,
        "Part 1 AI search tool (read-only), Microsoft Graph, Sites.Selected:\n"
        "initial crawl, then delta queries + change notifications;\n"
        "index = text + metadata; default filter Approved + current.\n"
        "At query time: check the user's own access, drop what they\n"
        "cannot open, write an audit log.",
        ORANGE, size=6.3)
    arrow(ax, (5.75, 2.5), (5.75, 3.05), "reads", text_xy=(6.1, 2.78))
    arrow(ax, (4.35, 2.5), (3.8, 3.08), "reads", text_xy=(3.55, 2.78))
    arrow(ax, (8.7, 2.5), (8.7, 3.05), colour=RED, dashed=True)
    ax.text(9.3, 2.78, "blocked by default", fontsize=6.3, color=RED, ha="center", va="center",
            bbox=dict(facecolor="white", edgecolor="none", pad=1))

    # Row 4: Entra groups (the foundation for every permission)
    box(ax, 0.1, 0.25, 9.8, 0.85,
        "Microsoft Entra ID groups: permissions are given to groups, never to individuals\n"
        "Engineering | Shop | Quality | Project Management | Sales | External (guests, per project) | HR",
        GREY, size=7)
    ax.text(5.0, 1.32, "access to all sites above is granted through these groups", fontsize=6.3,
            color="#333333", ha="center", va="center")

    ax.text(9.9, 0.05, "Proposal only. Names marked [confirm] are for U.S. Bridge to decide.",
            fontsize=6, ha="right", color="#555555")
    fig.savefig(OUT, dpi=200, bbox_inches="tight", facecolor="white")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
