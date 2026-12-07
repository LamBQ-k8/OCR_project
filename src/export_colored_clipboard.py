"""
export_colored_clipboard.py
---------------------------
Export the OCR extracted categories table (aligned 1-30 with the group's template)
with color coding (Green/Yellow/Red) to an HTML file and copy it to Windows Clipboard
in ASCII-safe CF_HTML format so it can be pasted into Excel Web (Chrome) without
Vietnamese encoding issues.
"""

import html as html_lib
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_HTML = PROJECT_ROOT / "outputs" / "reports" / "extracted_categories_colored.html"
CF_FILE = PROJECT_ROOT / "outputs" / "reports" / "clipboard_cf_html.txt"

BG_HEX = {
    "H": "#D9E1F2",
    "G": "#C6EFCE",
    "Y": "#FFEB9C",
    "R": "#FFC7CE",
    "N": "#FFFFFF",
}

STYLE = {
    "H": "background-color:#D9E1F2;color:#000000;font-weight:bold;border:1px solid #8EA9DB;",
    "G": "background-color:#C6EFCE;color:#006100;border:1px solid #BFBFBF;",
    "Y": "background-color:#FFEB9C;color:#9C6500;border:1px solid #BFBFBF;",
    "R": "background-color:#FFC7CE;color:#9C0006;border:1px solid #BFBFBF;",
    "N": "background-color:#FFFFFF;color:#000000;border:1px solid #BFBFBF;",
}

HEADERS = [
    "Hình ảnh",
    "Mã Sản Phẩm",
    "Thương hiệu",
    "Nhãn hiệu",
    "Xuất xứ",
    "TCVN",
    "Thông số",
]

# Color legend: G = Green, Y = Yellow, R = Red, N = Neutral (field absent in template)
DATA = [
    [("Ảnh 1", "N"), ("MsanPhna 30s 1Cvy7ij0 (lỗi)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R")],
    [("Ảnh 2", "N"), ("DCN1807", "G"), ("SENKO", "G"), ("SENKO", "G"), ("VIeT Nam", "Y"), ("TCVA 7877 (lỗi)", "R"), ("75 V (lỗi)", "R")],
    [("Ảnh 3", "N"), ("R-Fwg9opgvz", "Y"), ("Hitachi", "G"), ("Hitachi", "G"), ("Thailan", "Y"), ("Tcvn7828*2016, TCVN7829 2016", "Y"), ("S4ou (lỗi)", "R")],
    [("Ảnh 4", "N"), ("KDL 43W750E", "G"), ("SONY", "G"), ("SONY", "G"), ("-", "N"), ("-", "N"), ("-", "N")],
    [("Ảnh 5", "N"), ("LTSIO6A", "Y"), ("SENKO", "G"), ("SENKO", "G"), ("VIỆT NAM", "G"), ("TCVN 7827 : 2015", "G"), ("47 W", "G")],
    [("Ảnh 6", "N"), ("Aqs-FcossoiR(W)-VN", "R"), ("-", "N"), ("-", "N"), ("-", "N"), ("-", "N"), ("Sow (lỗi)", "R")],
    [("Ảnh 7", "N"), ("841 ; T43", "G"), ("AKiFan", "G"), ("AKiFan", "G"), ("Viet NaM", "Y"), ("TCVN 7826.2015 và TCVN 7827,2015 ; TCVN: 5699 - 2 - 00; 2007", "Y"), ("A7 W (lỗi)", "R")],
    [("Ảnh 8", "N"), ("SH-86", "G"), ("SFIRAP (lỗi)", "Y"), ("SFIRAP (lỗi)", "Y"), ("-", "N"), ("-", "N"), ("3.2L", "G")],
    [("Ảnh 9", "N"), ("86 (mờ)", "Y"), ("SHRAP", "G"), ("SHRAP", "G"), ("-", "N"), ("-", "N"), ("(không đọc được)", "R")],
    [("Ảnh 10", "N"), ("(không đọc được)", "R"), ("Besuio", "G"), ("Besuio", "G"), ("-", "N"), ("TCVM 82522015", "Y"), ("1.8L", "G")],
    [("Ảnh 11", "N"), ("I2O/BC GC1430", "Y"), ("PHILIPS", "G"), ("PHILIPS", "G"), ("MADE IN CHINA", "G"), ("-", "N"), ("1400 17oo7 (lỗi)", "R")],
    [("Ảnh 12", "N"), ("(nhiễu, không đọc được)", "R"), ("-", "N"), ("-", "N"), ("-", "N"), ("-", "N"), ("(không đọc được)", "R")],
    [("Ảnh 13", "N"), ("GR-Rt395We-! PMV", "G"), ("ToshiBa", "G"), ("ToshiBa", "G"), ("TRUNG QUỐC", "G"), ("TCVN 7828.2016", "G"), ("311L", "G")],
    [("Ảnh 14", "N"), ("Wdizdozoojau (lỗi)", "R"), ("Gamsuna (lỗi)", "Y"), ("Gamsuna (lỗi)", "Y"), ("Viitnam", "Y"), ("CVN 082012013 (lỗi)", "R"), ("12,0 K0 (lỗi)", "R")],
    [("Ảnh 15", "N"), ("TH-TICI2INVFA TH-TIHI2InVFa", "Y"), ("AKINO", "G"), ("AKINO", "G"), ("THÁl LAN", "Y"), ("TCVN 7830.2015", "G"), ("12.000 BTu/H", "G")],
    [("Ảnh 16", "N"), ("(chỉ ra số rời, không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R")],
    [("Ảnh 17", "N"), ("(không đọc được)", "R"), ("{NASONic (lỗi)", "R"), ("{NASONic (lỗi)", "R"), ("Vieinam", "Y"), ("TCVN7828.2013 TCVN7829.2013", "Y"), ("85W", "G")],
    [("Ảnh 18", "N"), ("Thticizinvfa ] Th-tihizinvfa", "R"), ("Akino", "G"), ("Akino", "G"), ("ThÁI LaN", "G"), ("TcVW 7890-2015", "Y"), ("12 0oo BTuim (lỗi)", "R")],
    [("Ảnh 19", "N"), ("FTKVSOWVMVIAKVSOH (lỗi)", "R"), ("Daiok (lỗi)", "Y"), ("Daiok (lỗi)", "Y"), ("THAnAN (lỗi)", "Y"), ("7C7E50-2012 (lỗi)", "R"), ("5 20W717,700 Btah)", "R")],
    [("Ảnh 20", "N"), ("Gr-Tgaivpdz", "Y"), ("Toshiba", "G"), ("Toshiba", "G"), ("THAILAN", "Y"), ("TCVM 78282018", "Y"), ("359 Ui (lỗi)", "R")],
    [("Ảnh 21", "N"), ("(nhiễu, không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R")],
    [("Ảnh 22", "N"), ("NR-BA229", "G"), ("PANASONIC", "G"), ("PANASONIC", "G"), ("VIỆT NAM", "G"), ("TCVN 7828.2016 TCVN 7829.2016", "Y"), ("188L", "G")],
    [("Ảnh 23", "N"), ("SHD1351W", "G"), ("CONG TY TNHH SẢN XUKT ĐÒ GIA DUNG SUNHOUSE", "R"), ("SUNHOUSE", "G"), ("Việt Nam/ Vietnam", "G"), ("-", "N"), ("1.8 L", "G")],
    [("Ảnh 24", "N"), ("ST 0 O9N", "Y"), ("Qiais (lỗi)", "R"), ("Qiais (lỗi)", "R"), ("VlotNam", "Y"), ("5699-2-1882012 (lỗi)", "R"), ("2.0L", "G")],
    [("Ảnh 25", "N"), ("AQR-T239FA", "G"), ("CÔNGTY TNHH ĐIỆN MÁY AQUA VIỆT NAM", "G"), ("AQUA", "G"), ("VIÊT NAM", "Y"), ("TCVN 7828:2016 TCVN 7829: 2016", "G"), ("212L", "G")],
    [("Ảnh 26", "N"), ("Fss2cy (lỗi)", "R"), ("Toshiba", "G"), ("Toshiba", "G"), ("Tqung GUoc (lỗi)", "R"), ("TCv78767015 (lỗi)", "R"), ("6ow (lỗi)", "R")],
    [("Ảnh 27", "N"), ("ATKF3SXVMV/ARXF3SXVMV", "Y"), ("Oaixin (lỗi)", "Y"), ("Oaixin (lỗi)", "Y"), ("VlÊt NAM", "Y"), ("TCVN7830.2015", "G"), ("2.6OkW{12,3008cu/h)", "R")],
    [("Ảnh 28", "N"), ("TW-Bl9saav", "Y"), ("Wuxilittle Swan Electric Co Lrd", "Y"), ("Toshiba", "G"), ("TRUNG QUỐC", "G"), ("TCvn 8526.2013", "G"), ("1950w", "G")],
    [("Ảnh 29", "N"), ("(ảnh ngược, đọc ngược chữ)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("-", "N"), ("(không đọc được)", "R")],
    [("Ảnh 30", "N"), ("(nhiễu, không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("(không đọc được)", "R"), ("-", "N"), ("(không đọc được)", "R")],
]


def to_ascii_html(text: str) -> str:
    """Escape HTML and convert non-ASCII Vietnamese chars to numeric HTML entities."""
    escaped = html_lib.escape(text)
    return escaped.encode("ascii", "xmlcharrefreplace").decode("ascii")


def main():
    trs = [
        "<tr>"
        + "".join(
            f'<th bgcolor="{BG_HEX["H"]}" style="{STYLE["H"]}">{to_ascii_html(h)}</th>'
            for h in HEADERS
        )
        + "</tr>"
    ]
    for row in DATA:
        tds = [
            f'<td bgcolor="{BG_HEX[col]}" style="{STYLE[col]}">{to_ascii_html(txt)}</td>'
            for txt, col in row
        ]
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

    # Build CF_HTML header (100% ASCII so byte offsets match char offsets identically)
    prefix = (
        "Version:0.9\r\n"
        "StartHTML:{:08d}\r\n"
        "EndHTML:{:08d}\r\n"
        "StartFragment:{:08d}\r\n"
        "EndFragment:{:08d}\r\n"
    )
    start_html = len(prefix.format(0, 0, 0, 0))
    frag_start_marker = "<!--StartFragment-->"
    frag_end_marker = "<!--EndFragment-->"
    start_frag = start_html + full_doc.index(frag_start_marker) + len(frag_start_marker)
    end_frag = start_html + full_doc.index(frag_end_marker)
    end_html = start_html + len(full_doc)
    cf_html = prefix.format(start_html, end_html, start_frag, end_frag) + full_doc
    CF_FILE.write_text(cf_html, encoding="ascii")

    # Copy HTML format into Windows Clipboard
    ps_cmd = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        f"$cf = [System.IO.File]::ReadAllText('{CF_FILE}', [System.Text.Encoding]::ASCII); "
        "[System.Windows.Forms.Clipboard]::SetText($cf, [System.Windows.Forms.TextDataFormat]::Html)"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], check=True)
    print(f"[OK] Saved HTML: {OUT_HTML}")
    print("[OK] Copied ASCII-safe colored table (CF_HTML) to Windows Clipboard!")


if __name__ == "__main__":
    main()
