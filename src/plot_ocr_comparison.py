"""
plot_ocr_comparison.py
----------------------
Read total scores (out of 30) for 5 OCR tools from data/ocr_scores.xlsx,
compute Accuracy = Total / 30, and plot a clean bar chart saved to
outputs/reports/ocr_accuracy_comparison.png.
"""

from pathlib import Path
import openpyxl
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
XLSX_PATH = PROJECT_ROOT / "data" / "ocr_scores.xlsx"
OUT_PNG = PROJECT_ROOT / "outputs" / "reports" / "ocr_accuracy_comparison.png"


def load_scores(xlsx_path: Path) -> list[tuple[str, float, float]]:
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    ws = wb["Trang tính1"]

    # Exact total cells from Trang tính1 (Row 66 & Row 100)
    raw = [
        ("PaddleOCR", float(ws.cell(66, 34).value)),
        ("EasyOCR", float(ws.cell(66, 23).value)),
        ("docTR OCR", float(ws.cell(100, 23).value)),
        ("VietOCR", float(ws.cell(100, 12).value)),
        ("Tesseract OCR", float(ws.cell(66, 12).value)),
    ]
    # Sort descending by score
    raw.sort(key=lambda x: x[1], reverse=True)
    return [(name, score, (score / 30.0) * 100.0) for name, score in raw]


def plot_chart(records: list[tuple[str, float, float]], out_png: Path) -> None:
    names = [r[0] for r in records]
    accs = [r[2] for r in records]
    totals = [r[1] for r in records]

    colors = ["#2E7D32", "#1976D2", "#5C6BC0", "#FB8C00", "#E53935"]

    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Segoe UI"]
    fig, ax = plt.subplots(figsize=(9, 5.5), dpi=300)

    bars = ax.bar(names, accs, color=colors, width=0.55, edgecolor="#333333", linewidth=0.6, zorder=3)

    ax.set_ylim(0, 100)
    ax.set_ylabel("Accuracy (%)", fontsize=12, fontweight="bold", labelpad=10)
    ax.set_title(
        "So sánh độ chính xác (Accuracy) giữa 5 công cụ OCR\n(Accuracy = Tổng điểm / 30)",
        fontsize=14,
        fontweight="bold",
        pad=15,
    )
    ax.grid(axis="y", linestyle="--", alpha=0.45, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="x", labelsize=11)
    ax.tick_params(axis="y", labelsize=10)

    # Value labels on top of each bar
    for bar, acc, tot in zip(bars, accs, totals):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 2.0,
            f"{acc:.2f}%\n({tot:g}/30)",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color="#222222",
        )

    plt.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_png, dpi=300)
    plt.close(fig)
    print(f"[OK] Saved bar chart: {out_png}")


def main():
    records = load_scores(XLSX_PATH)
    for name, score, acc in records:
        print(f"  {name:<15}: {score:>6g} / 30  ->  {acc:.2f}%")
    plot_chart(records, OUT_PNG)


if __name__ == "__main__":
    main()
