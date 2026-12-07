"""
plot_keyword_comparison.py
--------------------------
Read the 5 keyword extractor benchmark CSVs in outputs/reports/,
compute the 100-point rubric score for each tool, and plot a clean,
well-annotated bar chart saved to outputs/reports/keyword_extractor_comparison.png.
"""

import csv
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"
OUT_PNG = REPORTS_DIR / "keyword_extractor_comparison.png"

TOOLS = [
    ("GLiNER", REPORTS_DIR / "gliner_results.csv"),
    ("spaCy + PyTextRank", REPORTS_DIR / "pytextrank_results.csv"),
    ("YAKE!", REPORTS_DIR / "yake_results.csv"),
    ("RAKE", REPORTS_DIR / "rake_results.csv"),
    ("KeyBERT", REPORTS_DIR / "keybert_results.csv"),
]


def speed_to_score(avg_ms: float) -> float:
    if avg_ms < 50.0:
        return 10.0
    if avg_ms < 200.0:
        return 8.0
    if avg_ms < 500.0:
        return 6.0
    return 4.0


def load_tool_metrics(csv_path: Path) -> dict:
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    n = len(rows)
    avg_r = sum(float(r["recall"]) for r in rows) / n
    avg_p = sum(float(r["precision"]) for r in rows) / n
    avg_f1 = sum(float(r["f1"]) for r in rows) / n
    avg_m = sum(int(r["model_hit"]) for r in rows) / n
    avg_ms = sum(float(r["latency_ms"]) for r in rows) / n
    s_t = speed_to_score(avg_ms)
    total = (avg_r * 35.0) + (avg_p * 25.0) + (avg_f1 * 20.0) + (avg_m * 10.0) + (s_t * 1.0)
    return {
        "total": total,
        "recall": avg_r * 100.0,
        "precision": avg_p * 100.0,
        "model_hit": avg_m * 100.0,
        "avg_ms": avg_ms,
    }


def main():
    records = []
    for name, path in TOOLS:
        m = load_tool_metrics(path)
        records.append((name, m))

    # Sort descending by total score
    records.sort(key=lambda x: x[1]["total"], reverse=True)

    names = [r[0] for r in records]
    totals = [r[1]["total"] for r in records]
    colors = ["#2E7D32" if name == "GLiNER" else "#607D8B" for name in names]

    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Segoe UI"]
    fig, ax = plt.subplots(figsize=(9.5, 5.8), dpi=300)

    bars = ax.bar(names, totals, color=colors, width=0.52, edgecolor="#222222", linewidth=0.7, zorder=3)

    ax.set_ylim(0, 100)
    ax.set_ylabel("Tổng điểm (Thang 100)", fontsize=12, fontweight="bold", labelpad=10)
    ax.set_title(
        "So sánh hiệu quả 5 công cụ Keyword Extractor trên 30 nhãn thông số điện tử\n"
        "(Thang 100 điểm: Recall 35% | Precision 25% | F1 20% | Model Hit 10% | Tốc độ 10%)",
        fontsize=12.5,
        fontweight="bold",
        pad=15,
    )
    ax.grid(axis="y", linestyle="--", alpha=0.45, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="x", labelsize=10.5)
    ax.tick_params(axis="y", labelsize=10)

    # Value + Model Hit annotation on top of each bar
    for bar, (name, m) in zip(bars, records):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 2.0,
            f"{m['total']:.2f} đ\n(Model Hit: {m['model_hit']:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#1B5E20" if name == "GLiNER" else "#333333",
        )

    # Clear legend
    legend_handles = [
        mpatches.Patch(color="#2E7D32", label="GLiNER – Công cụ đề xuất (Bắt đúng 23/30 mã Model)"),
        mpatches.Patch(color="#607D8B", label="Các công cụ còn lại (Không bắt được mã Model: 0/30)"),
    ]
    ax.legend(handles=legend_handles, loc="upper right", frameon=True, fontsize=9.5)

    plt.tight_layout()
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUT_PNG, dpi=300)
    plt.close(fig)
    print(f"[OK] Saved chart: {OUT_PNG}")


if __name__ == "__main__":
    main()
