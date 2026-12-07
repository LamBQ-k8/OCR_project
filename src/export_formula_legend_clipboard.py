"""
export_formula_legend_clipboard.py
----------------------------------
Export a concise summary table of scoring formulas and symbol definitions
to HTML (plain white, Vietnamese-safe CF_HTML) and copy to Windows Clipboard
for pasting next to the comparison chart in Excel / Google Sheets.
"""

import html as html_lib
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_HTML = PROJECT_ROOT / "outputs" / "reports" / "formula_legend_table.html"
CF_FILE = PROJECT_ROOT / "outputs" / "reports" / "formula_legend_cf_html.txt"

HEADER_STYLE = "background-color:#FFFFFF;color:#000000;font-weight:bold;border:1px solid #BFBFBF;"
CELL_STYLE = "background-color:#FFFFFF;color:#000000;border:1px solid #BFBFBF;"

HEADERS = ["Ký hiệu / Công thức", "Tên gọi", "Ý nghĩa / Cách tính"]

ROWS = [
    ("G_i", "Tập từ khóa chuẩn", "Tập từ khóa mục tiêu của ảnh i (Brand, Model, Loại SP)"),
    ("P_i", "Tập từ khóa dự đoán", "Tối đa Top-5 từ khóa có điểm cao nhất mà tool xuất ra"),
    ("TP_i = |G_i ∩ P_i|", "True Positive (Trích đúng)", "Số từ khóa chuẩn được tool trích trúng"),
    ("FP_i = |P_i \\ G_i|", "False Positive (Trích thừa)", "Số từ khóa nhiễu/rác tool trích dư ngoài chuẩn"),
    ("FN_i = |G_i \\ P_i|", "False Negative (Trích thiếu)", "Số từ khóa chuẩn bị tool bỏ sót"),
    ("R = TP / |G|", "Recall (Trọng số 35%)", "Độ đầy đủ: tỷ lệ từ khóa chuẩn tìm được"),
    ("P = TP / |P|", "Precision (Trọng số 25%)", "Độ tinh gọn: tỷ lệ từ khóa đúng trên tổng số từ xuất ra"),
    ("F1 = 2×P×R / (P+R)", "F1-Score (Trọng số 20%)", "Cân bằng giữa Precision (Đúng) và Recall (Đủ)"),
    ("H_m = Số ảnh đúng Model / 30", "Model Hit Rate (Trọng số 10%)", "Tỷ lệ ảnh bắt chính xác nguyên vẹn mã Model"),
    ("S_t (0 - 10 điểm)", "Điểm tốc độ (Trọng số 10%)", "<50ms: 10đ | 50-200ms: 8đ | 200-500ms: 6đ | >=500ms: 4đ"),
    ("Tổng = R×35 + P×25 + F1×20 + H_m×10 + S_t", "Tổng điểm (Thang 100)", "Điểm tổng hợp khách quan để xếp hạng 5 công cụ"),
]


def to_ascii_html(text: str) -> str:
    escaped = html_lib.escape(str(text or ""))
    return escaped.encode("ascii", "xmlcharrefreplace").decode("ascii")


def main():
    trs = [
        "<tr>"
        + "".join(f'<th bgcolor="#FFFFFF" style="{HEADER_STYLE}">{to_ascii_html(h)}</th>' for h in HEADERS)
        + "</tr>"
    ]
    for r in ROWS:
        tds = [f'<td bgcolor="#FFFFFF" style="{CELL_STYLE}">{to_ascii_html(v)}</td>' for v in r]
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
    print(f"[OK] Saved HTML: {OUT_HTML}")
    print("[OK] Copied formula legend table to Windows Clipboard!")


if __name__ == "__main__":
    main()
