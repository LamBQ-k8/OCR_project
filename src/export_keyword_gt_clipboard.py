"""
export_keyword_gt_clipboard.py
------------------------------
Read data/keyword_ground_truth.csv and copy a clean, plain-white (no fill colors),
Vietnamese-safe CF_HTML table to Windows Clipboard for pasting into Google Sheets / Excel Web.
"""

import csv
import html as html_lib
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GT_CSV = PROJECT_ROOT / "data" / "keyword_ground_truth.csv"
OUT_HTML = PROJECT_ROOT / "outputs" / "reports" / "keyword_ground_truth_table.html"
CF_FILE = PROJECT_ROOT / "outputs" / "reports" / "keyword_gt_cf_html.txt"

HEADER_STYLE = "background-color:#FFFFFF;color:#000000;font-weight:bold;border:1px solid #BFBFBF;"
CELL_STYLE = "background-color:#FFFFFF;color:#000000;border:1px solid #BFBFBF;"


def to_ascii_html(text: str) -> str:
    escaped = html_lib.escape(text or "")
    return escaped.encode("ascii", "xmlcharrefreplace").decode("ascii")


def main():
    with open(GT_CSV, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    headers = ["Tên file", "Brand", "Model", "Product Type", "Target Keywords (Chuẩn)"]
    trs = [
        "<tr>"
        + "".join(f'<th bgcolor="#FFFFFF" style="{HEADER_STYLE}">{to_ascii_html(h)}</th>' for h in headers)
        + "</tr>"
    ]

    for r in rows:
        vals = [
            r.get("file_name", ""),
            r.get("brand", ""),
            r.get("model", ""),
            r.get("product_type", ""),
            r.get("target_keywords", ""),
        ]
        tds = [f'<td bgcolor="#FFFFFF" style="{CELL_STYLE}">{to_ascii_html(v)}</td>' for v in vals]
        trs.append("<tr>" + "".join(tds) + "</tr>")

    table_html = (
        '<table style="border-collapse:collapse;font-family:Calibri,Arial,sans-serif;font-size:11pt;">'
        + "".join(trs)
        + "</table>"
    )
    full_doc = (
        '<!DOCTYPE html><html><head><meta charset="utf-8"></head>'
        f"<body><!--StartFragment-->{table_html}<!--EndFragment--></body></html>"
    )

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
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
    print(f"[OK] Exported {len(rows)} rows to: {OUT_HTML}")
    print("[OK] Copied Ground Truth Keywords table to Windows Clipboard!")


if __name__ == "__main__":
    main()
