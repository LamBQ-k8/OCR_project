"""
evaluate.py
-----------
Transparent scoring system (100-point scale) for OCR tools.
Reads ground_truth.csv and a predictions CSV, computes metrics,
and exports a Markdown benchmark report.

Usage:
    python src/evaluate.py
    python src/evaluate.py --pred outputs/reports/easyocr_predictions.csv
    python src/evaluate.py --detection_score 8 --deploy_score 10

Scoring breakdown (total 100 pts):
    Criterion 1 - CER       : weight 40%
    Criterion 2 - WER       : weight 20%
    Criterion 3 - Detection : weight 15% (manual input)
    Criterion 4 - Latency   : weight 15%
    Criterion 5 - Deploy    : weight 10% (manual input, default 10)
"""

import argparse
from datetime import datetime
from pathlib import Path

import pandas as pd
from jiwer import cer, wer
from tabulate import tabulate

# ═══════════════════ CONFIG ═══════════════════
PROJECT_ROOT   = Path(__file__).resolve().parent.parent
GROUND_TRUTH   = PROJECT_ROOT / "data" / "ground_truth.csv"
PRED_CSV       = PROJECT_ROOT / "outputs" / "reports" / "easyocr_predictions.csv"
REPORT_MD      = PROJECT_ROOT / "outputs" / "reports" / "benchmark_report.md"

TOOL_NAME      = "EasyOCR"

DEFAULT_DETECTION_SCORE = 8   # /10 - adjust based on visual inspection
DEFAULT_DEPLOY_SCORE    = 10  # /10 - EasyOCR: free, offline -> 10
# ══════════════════════════════════════════════


# ─────────────── SCORING TABLES ───────────────
def cer_to_score(cer_val: float) -> float:
    if cer_val <= 0.02:  return 10.0
    if cer_val <= 0.05:  return 8.0
    if cer_val <= 0.10:  return 6.0
    if cer_val <= 0.20:  return 4.0
    return 2.0


def wer_to_score(wer_val: float) -> float:
    if wer_val <= 0.05:  return 10.0
    if wer_val <= 0.12:  return 8.0
    if wer_val <= 0.25:  return 6.0
    return 4.0


def latency_to_score(lat_val: float) -> float:
    if lat_val < 0.3:   return 10.0
    if lat_val < 1.0:   return 8.0
    if lat_val < 2.5:   return 6.0
    return 4.0


def total_score(cer_s, wer_s, det_s, lat_s, dep_s) -> float:
    return (cer_s * 4.0) + (wer_s * 2.0) + (det_s * 1.5) + (lat_s * 1.5) + (dep_s * 1.0)


# ─────────────── DATA LOADING ───────────────
def load_ground_truth(gt_path: Path) -> dict:
    df = pd.read_csv(gt_path, encoding="utf-8-sig")
    df["ground_truth_text"] = df["ground_truth_text"].fillna("").astype(str)
    return dict(zip(df["image_name"], df["ground_truth_text"]))


def load_predictions(pred_path: Path) -> dict:
    df = pd.read_csv(pred_path, encoding="utf-8-sig")
    df["full_text"]  = df["full_text"].fillna("").astype(str)
    df["latency_s"]  = pd.to_numeric(df["latency_s"], errors="coerce").fillna(0.0)
    result = {}
    for name, group in df.groupby("image_name"):
        result[str(name)] = {
            "full_text" : group["full_text"].iloc[0],
            "latency_s" : group["latency_s"].iloc[0],
        }
    return result


# ─────────────── COMPUTE CER / WER ───────────────
def compute_cer_wer(gt_dict: dict, pred_dict: dict) -> tuple:
    per_image = []
    common_keys = [k for k in gt_dict if k in pred_dict and gt_dict[k].strip()]

    if not common_keys:
        return 1.0, 1.0, []

    refs, hyps = [], []
    for name in common_keys:
        ref = gt_dict[name].strip()
        hyp = pred_dict[name]["full_text"].strip()
        lat = pred_dict[name]["latency_s"]

        ref_safe = ref if ref else " "
        hyp_safe = hyp if hyp else " "

        try:
            img_cer = min(cer(ref_safe, hyp_safe), 1.0)
            img_wer = min(wer(ref_safe, hyp_safe), 1.0)
        except Exception:
            img_cer = 1.0
            img_wer = 1.0

        refs.append(ref_safe)
        hyps.append(hyp_safe)

        per_image.append({
            "image_name"    : name,
            "CER"           : img_cer,
            "WER"           : img_wer,
            "latency_s"     : lat,
            "GT (preview)"  : ref[:40],
            "Pred (preview)": hyp[:40],
        })

    all_ref = " ".join(refs)
    all_hyp = " ".join(hyps)
    try:
        mean_cer = min(cer(all_ref, all_hyp), 1.0)
        mean_wer = min(wer(all_ref, all_hyp), 1.0)
    except Exception:
        mean_cer = sum(r["CER"] for r in per_image) / len(per_image)
        mean_wer = sum(r["WER"] for r in per_image) / len(per_image)

    return mean_cer, mean_wer, per_image


# ─────────────── BUILD MARKDOWN REPORT ───────────────
def build_markdown_report(
    tool_name, mean_cer, mean_wer, mean_lat,
    cer_s, wer_s, det_s, lat_s, dep_s, final, per_image
) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = []

    lines.append(f"# OCR Benchmark Report - {tool_name}")
    lines.append(f"\n> **Generated:** {now}\n")

    lines.append("## 1. Summary\n")
    overview = [
        ["Criterion", "Raw Value", "Score /10", "Weight", "Weighted Score"],
        ["CER (Character Error Rate)", f"{mean_cer*100:.2f}%", f"{cer_s:.1f}", "x4.0", f"{cer_s*4.0:.1f}"],
        ["WER (Word Error Rate)",      f"{mean_wer*100:.2f}%", f"{wer_s:.1f}", "x2.0", f"{wer_s*2.0:.1f}"],
        ["Detection Recall (manual)", "manual",               f"{det_s:.1f}", "x1.5", f"{det_s*1.5:.1f}"],
        ["Latency (s/image)",          f"{mean_lat:.4f}s",    f"{lat_s:.1f}", "x1.5", f"{lat_s*1.5:.1f}"],
        ["Deploy & Cost (manual)",     "manual",               f"{dep_s:.1f}", "x1.0", f"{dep_s*1.0:.1f}"],
    ]
    lines.append(tabulate(overview, headers="firstrow", tablefmt="github"))
    lines.append("")

    lines.append("## 2. Final Score\n")
    lines.append("```")
    lines.append(f"Formula: Total = (CER x4.0) + (WER x2.0) + (Det x1.5) + (Lat x1.5) + (Deploy x1.0)")
    lines.append(f"       = ({cer_s:.1f}x4.0) + ({wer_s:.1f}x2.0) + ({det_s:.1f}x1.5) + ({lat_s:.1f}x1.5) + ({dep_s:.1f}x1.0)")
    lines.append(f"       = {cer_s*4.0:.1f} + {wer_s*2.0:.1f} + {det_s*1.5:.1f} + {lat_s*1.5:.1f} + {dep_s*1.0:.1f}")
    lines.append(f"       = {final:.2f} / 100 points")
    lines.append("```\n")

    if final >= 90:   rank = "Excellent (>=90)"
    elif final >= 75: rank = "Good (75-89)"
    elif final >= 60: rank = "Average (60-74)"
    else:             rank = "Needs Improvement (<60)"
    lines.append(f"**Grade: {rank}**\n")

    lines.append("## 3. Scoring Scale\n")
    lines.append("**CER thresholds:**")
    lines.append(tabulate([
        ["CER Range", "Score /10"],
        ["<= 2%",     "10"],
        ["2% - 5%",   "8"],
        ["5% - 10%",  "6"],
        ["10% - 20%", "4"],
        ["> 20%",     "2"],
    ], headers="firstrow", tablefmt="github"))
    lines.append("\n**WER thresholds:**")
    lines.append(tabulate([
        ["WER Range",  "Score /10"],
        ["<= 5%",      "10"],
        ["5% - 12%",   "8"],
        ["12% - 25%",  "6"],
        ["> 25%",      "4"],
    ], headers="firstrow", tablefmt="github"))
    lines.append("\n**Latency thresholds:**")
    lines.append(tabulate([
        ["Latency",     "Score /10"],
        ["< 0.3 s",     "10"],
        ["0.3 - 1.0 s", "8"],
        ["1.0 - 2.5 s", "6"],
        ["> 2.5 s",     "4"],
    ], headers="firstrow", tablefmt="github"))
    lines.append("")

    if per_image:
        lines.append("## 4. Per-Image Details\n")
        detail = [["#", "Image", "CER(%)", "WER(%)", "Latency(s)", "GT (preview)", "Pred (preview)"]]
        for i, row in enumerate(per_image, 1):
            detail.append([
                i, row["image_name"],
                f"{row['CER']*100:.2f}", f"{row['WER']*100:.2f}",
                f"{row['latency_s']:.4f}",
                row["GT (preview)"], row["Pred (preview)"],
            ])
        lines.append(tabulate(detail, headers="firstrow", tablefmt="github"))
        lines.append("")

    lines.append("## 5. Conclusion\n")
    lines.append(f"- **Tool:** {tool_name}")
    lines.append(f"- **Mean CER:** {mean_cer*100:.2f}% -> {cer_s:.0f}/10")
    lines.append(f"- **Mean WER:** {mean_wer*100:.2f}% -> {wer_s:.0f}/10")
    lines.append(f"- **Mean Latency:** {mean_lat:.4f} s/image -> {lat_s:.0f}/10")
    lines.append(f"- **Final Score: {final:.2f} / 100**\n")
    lines.append("> *Report auto-generated by `src/evaluate.py`*")

    return "\n".join(lines)


# ─────────────── MAIN ───────────────
def main():
    parser = argparse.ArgumentParser(description="Evaluate OCR results on a 100-point scale.")
    parser.add_argument("--gt",               type=str,   default=str(GROUND_TRUTH))
    parser.add_argument("--pred",             type=str,   default=str(PRED_CSV))
    parser.add_argument("--tool",             type=str,   default=TOOL_NAME)
    parser.add_argument("--detection_score",  type=float, default=DEFAULT_DETECTION_SCORE,
                        help="Detection Recall score (0-10, default: 8)")
    parser.add_argument("--deploy_score",     type=float, default=DEFAULT_DEPLOY_SCORE,
                        help="Deploy & Cost score (0-10, default: 10)")
    parser.add_argument("--output",           type=str,   default=str(REPORT_MD))
    args = parser.parse_args()

    gt_path   = Path(args.gt)
    pred_path = Path(args.pred)
    out_path  = Path(args.output)

    if not gt_path.exists():
        print(f"[ERR] Ground truth file not found: {gt_path}")
        print("      Run 'python src/prepare_data.py' and fill in the CSV first.")
        return
    if not pred_path.exists():
        print(f"[ERR] Predictions file not found: {pred_path}")
        print("      Run 'python src/run_easyocr.py' first.")
        return

    print(f"[INFO] Ground truth : {gt_path}")
    print(f"[INFO] Predictions  : {pred_path}")
    print(f"[INFO] Tool         : {args.tool}\n")

    gt_dict   = load_ground_truth(gt_path)
    pred_dict = load_predictions(pred_path)

    mean_cer, mean_wer, per_image = compute_cer_wer(gt_dict, pred_dict)

    if pred_dict:
        mean_lat = sum(v["latency_s"] for v in pred_dict.values()) / len(pred_dict)
    else:
        mean_lat = 999.0

    cer_s = cer_to_score(mean_cer)
    wer_s = wer_to_score(mean_wer)
    det_s = max(0.0, min(10.0, args.detection_score))
    lat_s = latency_to_score(mean_lat)
    dep_s = max(0.0, min(10.0, args.deploy_score))
    final = total_score(cer_s, wer_s, det_s, lat_s, dep_s)

    print("=" * 55)
    print(f"  EVALUATION RESULTS - {args.tool}")
    print("=" * 55)
    print(f"  Mean CER        : {mean_cer*100:.2f}%        -> {cer_s:.0f}/10")
    print(f"  Mean WER        : {mean_wer*100:.2f}%        -> {wer_s:.0f}/10")
    print(f"  Detection Recall: (manual)       -> {det_s:.0f}/10")
    print(f"  Mean Latency    : {mean_lat:.4f} s/img  -> {lat_s:.0f}/10")
    print(f"  Deploy & Cost   : (manual)       -> {dep_s:.0f}/10")
    print("-" * 55)
    print(f"  FINAL SCORE     : {final:.2f} / 100")
    print("=" * 55)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    md_content = build_markdown_report(
        args.tool, mean_cer, mean_wer, mean_lat,
        cer_s, wer_s, det_s, lat_s, dep_s, final, per_image
    )
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    print(f"\n[DONE] Markdown report saved to: {out_path}")


if __name__ == "__main__":
    main()
