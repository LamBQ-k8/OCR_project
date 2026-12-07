"""
benchmark_gliner.py
-------------------
Run GLiNER (zero-shot NER) on 30 raw text files in data/raw_texts/,
evaluate against data/keyword_ground_truth.csv using the 100-point rubric,
save CSV & plain-white HTML table, and copy CF_HTML to Windows Clipboard.
"""

import csv
import html as html_lib
import subprocess
import time
from pathlib import Path

from gliner import GLiNER

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_TEXT_DIR = PROJECT_ROOT / "data" / "raw_texts"
GT_CSV = PROJECT_ROOT / "data" / "keyword_ground_truth.csv"
OUT_CSV = PROJECT_ROOT / "outputs" / "reports" / "gliner_results.csv"
OUT_HTML = PROJECT_ROOT / "outputs" / "reports" / "gliner_results_table.html"
CF_FILE = PROJECT_ROOT / "outputs" / "reports" / "gliner_cf_html.txt"

MODEL_NAME = "urchade/gliner_multi-v2.1"
LABELS = ["brand", "product model", "product type"]

HEADER_STYLE = "background-color:#FFFFFF;color:#000000;font-weight:bold;border:1px solid #BFBFBF;"
CELL_STYLE = "background-color:#FFFFFF;color:#000000;border:1px solid #BFBFBF;"


def speed_to_score(avg_ms: float) -> float:
    if avg_ms < 50.0:
        return 10.0
    if avg_ms < 200.0:
        return 8.0
    if avg_ms < 500.0:
        return 6.0
    return 4.0


def to_ascii_html(text: str) -> str:
    escaped = html_lib.escape(str(text or ""))
    return escaped.encode("ascii", "xmlcharrefreplace").decode("ascii")


def main():
    with open(GT_CSV, "r", encoding="utf-8") as f:
        gt_rows = list(csv.DictReader(f))

    print(f"[INIT] Loading GLiNER model: {MODEL_NAME} ...")
    model = GLiNER.from_pretrained(MODEL_NAME)
    print("[INIT] GLiNER ready.\n")

    results = []
    sum_r = sum_p = sum_f1 = sum_m = sum_ms = 0.0

    for row in gt_rows:
        fname = row["file_name"]
        text_path = RAW_TEXT_DIR / fname
        text = text_path.read_text(encoding="utf-8")

        target_list = [k.strip() for k in row["target_keywords"].split("|") if k.strip()]
        gt_set = {k.lower() for k in target_list}

        t0 = time.perf_counter()
        entities = model.predict_entities(text, LABELS, threshold=0.35)
        t_ms = (time.perf_counter() - t0) * 1000.0

        # Sort by confidence descending, deduplicate preserving order, keep top 5
        entities_sorted = sorted(entities, key=lambda e: e.get("score", 0.0), reverse=True)
        seen = set()
        pred_list = []
        for ent in entities_sorted:
            val = ent.get("text", "").strip()
            key = val.lower()
            if val and key not in seen:
                seen.add(key)
                pred_list.append(val)
            if len(pred_list) >= 5:
                break

        pred_set = {k.lower() for k in pred_list}

        tp_set = gt_set & pred_set
        fp_set = pred_set - gt_set
        fn_set = gt_set - pred_set

        tp = len(tp_set)
        fp = len(fp_set)
        fn = len(fn_set)

        r_val = tp / len(gt_set) if gt_set else 0.0
        p_val = tp / len(pred_set) if pred_set else 0.0
        f1_val = (2 * p_val * r_val / (p_val + r_val)) if (p_val + r_val) > 0 else 0.0

        model_raw = (row.get("model") or "").strip().lower()
        model_candidates = (
            [m.strip() for m in model_raw.split("/") if m.strip()]
            if "/" in model_raw and " / " in model_raw
            else ([model_raw] if model_raw else [])
        )
        m_hit = 1 if any(mc in pred_set for mc in model_candidates) else 0

        sum_r += r_val
        sum_p += p_val
        sum_f1 += f1_val
        sum_m += m_hit
        sum_ms += t_ms

        results.append({
            "file_name": fname,
            "target_keywords": " | ".join(target_list),
            "gliner_output": " | ".join(pred_list),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "recall": f"{r_val:.4f}",
            "precision": f"{p_val:.4f}",
            "f1": f"{f1_val:.4f}",
            "model_hit": m_hit,
            "latency_ms": f"{t_ms:.2f}",
        })

    n = len(results)
    avg_r = sum_r / n
    avg_p = sum_p / n
    avg_f1 = sum_f1 / n
    avg_m = sum_m / n
    avg_ms = sum_ms / n
    s_t = speed_to_score(avg_ms)
    total = (avg_r * 35.0) + (avg_p * 25.0) + (avg_f1 * 20.0) + (avg_m * 10.0) + (s_t * 1.0)

    # Save CSV
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "file_name", "target_keywords", "gliner_output",
        "tp", "fp", "fn", "recall", "precision", "f1", "model_hit", "latency_ms",
    ]
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Build plain-white HTML table for Google Sheets / Excel Web
    headers = [
        "Tên file", "Target Keywords (Chuẩn)", "GLiNER Top-5 Output",
        "Trích đúng (TP)", "Trích thừa (FP)", "Trích thiếu (FN)",
        "Recall", "Precision", "F1-Score", "Model Hit", "Latency (ms)",
    ]
    trs = [
        "<tr>"
        + "".join(f'<th bgcolor="#FFFFFF" style="{HEADER_STYLE}">{to_ascii_html(h)}</th>' for h in headers)
        + "</tr>"
    ]
    for res in results:
        vals = [
            res["file_name"], res["target_keywords"], res["gliner_output"],
            res["tp"], res["fp"], res["fn"],
            res["recall"], res["precision"], res["f1"],
            res["model_hit"], res["latency_ms"],
        ]
        tds = [f'<td bgcolor="#FFFFFF" style="{CELL_STYLE}">{to_ascii_html(v)}</td>' for v in vals]
        trs.append("<tr>" + "".join(tds) + "</tr>")

    summary_vals = [
        "TRUNG BÌNH / TỔNG",
        f"N={n}",
        f"Tổng điểm: {total:.2f} / 100",
        sum(r["tp"] for r in results),
        sum(r["fp"] for r in results),
        sum(r["fn"] for r in results),
        f"{avg_r:.4f}",
        f"{avg_p:.4f}",
        f"{avg_f1:.4f}",
        f"{avg_m:.4f} ({int(sum_m)}/{n})",
        f"{avg_ms:.2f} (S_t={s_t:.0f})",
    ]
    trs.append(
        "<tr>"
        + "".join(f'<td bgcolor="#FFFFFF" style="{HEADER_STYLE}">{to_ascii_html(v)}</td>' for v in summary_vals)
        + "</tr>"
    )

    table_html = (
        '<table style="border-collapse:collapse;font-family:Calibri,Arial,sans-serif;font-size:11pt;">'
        + "".join(trs)
        + "</table>"
    )
    full_doc = (
        '<!DOCTYPE html><html><head><meta charset="utf-8"></head>'
        f"<body><!--StartFragment-->{table_html}<!--EndFragment--></body></html>"
    )
    OUT_HTML.write_text(full_doc, encoding="utf-8")

    prefix = (
        "Version:0.9\r\n"
        "StartHTML:{:08d}\r\n"
        "EndHTML:{:08d}\r\n"
        "StartFragment:{:08d}\r\n"
        "EndFragment:{:08d}\r\n"
    )
    start_html = len(prefix.format(0, 0, 0, 0))
    start_frag = start_html + full_doc.index("<!--StartFragment-->") + len("<!--StartFragment-->")
    end_frag = start_html + full_doc.index("<!--EndFragment-->")
    end_html = start_html + len(full_doc)
    cf_html = prefix.format(start_html, end_html, start_frag, end_frag) + full_doc
    CF_FILE.write_text(cf_html, encoding="ascii")

    ps_cmd = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        f"$cf = [System.IO.File]::ReadAllText('{CF_FILE}', [System.Text.Encoding]::ASCII); "
        "[System.Windows.Forms.Clipboard]::SetText($cf, [System.Windows.Forms.TextDataFormat]::Html)"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], check=True)

    print("=" * 60)
    print("  BENCHMARK TOOL #4: GLiNER")
    print("=" * 60)
    print(f"  Recall (R)        : {avg_r*100:.2f}%  (x35 = {avg_r*35:.2f})")
    print(f"  Precision (P)     : {avg_p*100:.2f}%  (x25 = {avg_p*25:.2f})")
    print(f"  F1-Score (F1)     : {avg_f1*100:.2f}%  (x20 = {avg_f1*20:.2f})")
    print(f"  Model Hit Rate    : {avg_m*100:.2f}% ({int(sum_m)}/{n})  (x10 = {avg_m*10:.2f})")
    print(f"  Avg Latency       : {avg_ms:.2f} ms -> {s_t:.0f}/10 (x1.0 = {s_t:.2f})")
    print("-" * 60)
    print(f"  TONG DIEM         : {total:.2f} / 100")
    print("=" * 60)
    print(f"[OK] CSV saved  : {OUT_CSV}")
    print(f"[OK] HTML saved : {OUT_HTML}")
    print("[OK] Copied GLiNER results table to Windows Clipboard!")


if __name__ == "__main__":
    main()
