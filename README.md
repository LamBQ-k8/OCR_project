# OCR Electronics Specs – Đồ Án Thử Nghiệm & Đánh Giá EasyOCR

> **Môn học:** Nhập môn Công nghệ Thông tin  
> **Trọng tâm:** Nhận diện chữ trên ảnh thông số kỹ thuật thiết bị điện tử bằng EasyOCR  

---

## 📁 Cấu Trúc Dự Án

```
OCR_Electronics_Specs/
├── data/
│   ├── raw_images/          ← Chép 30 ảnh thông số kỹ thuật vào đây
│   └── ground_truth.csv     ← Đáp án chuẩn (tự sinh + điền tay)
├── outputs/
│   ├── annotated_images/    ← Ảnh đã vẽ bounding box kết quả OCR
│   └── reports/
│       ├── easyocr_predictions.csv   ← Kết quả nhận diện từng ảnh
│       └── benchmark_report.md       ← Báo cáo chấm điểm tổng hợp
├── src/
│   ├── prepare_data.py      ← Quét ảnh, sinh file ground_truth mẫu
│   ├── run_easyocr.py       ← Chạy EasyOCR, vẽ bbox, xuất CSV
│   └── evaluate.py          ← Chấm điểm theo thang 100 và xuất báo cáo .md
├── requirements.txt
└── README.md
```

---

## ⚡ Hướng Dẫn Chạy Nhanh

### Bước 0 – Chuẩn bị môi trường (chạy 1 lần duy nhất)

```powershell
cd D:\2026_HK_1\NMCNTT\OCR_Electronics_Specs

# Tạo môi trường ảo (Python từ MSYS2 / python.org đều được)
C:\msys64\ucrt64\bin\python.exe -m venv .venv
# HOẶC nếu bạn cài Python từ python.org và có trong PATH:
# python -m venv .venv

# Kích hoạt môi trường ảo (PowerShell)
.venv\bin\Activate.ps1
# HOẶC nếu dùng python.org (Scripts thay vì bin):
# .venv\Scripts\Activate.ps1

# Cài thư viện
pip install -r requirements.txt
# HOẶC gọi trực tiếp:
# .venv\bin\pip.exe install -r requirements.txt
```

> **Lưu ý:** Lần đầu chạy EasyOCR sẽ tự tải model (~500 MB). Cần có kết nối internet.

---

### Bước 1 – Chép ảnh & sinh file ground truth mẫu

1. Chép 30 ảnh thông số kỹ thuật (`.jpg`, `.png`, `.jpeg`, `.webp`) vào:  
   `data/raw_images/`

2. Chạy script sinh file mẫu:

```powershell
python src/prepare_data.py
```

3. Mở file `data/ground_truth.csv` và điền:
   - Cột `category`: loại thiết bị (CPU, GPU, RAM, SSD, Monitor…)
   - Cột `ground_truth_text`: toàn bộ văn bản chuẩn trong ảnh

---

### Bước 2 – Chạy nhận diện EasyOCR

```powershell
python src/run_easyocr.py
```

**Tham số tuỳ chọn:**
```powershell
# Chỉ định thư mục ảnh khác
python src/run_easyocr.py --image_dir path/to/images

# Chỉ nhận diện tiếng Anh
python src/run_easyocr.py --lang en
```

**Đầu ra:**
- Ảnh chú thích: `outputs/annotated_images/annotated_<tên_ảnh>`
- Kết quả CSV: `outputs/reports/easyocr_predictions.csv`

---

### Bước 3 – Chấm điểm & xuất báo cáo

```powershell
python src/evaluate.py
```

**Tham số tuỳ chọn:**
```powershell
# Điều chỉnh điểm Detection Recall (đánh giá thủ công, 0–10)
python src/evaluate.py --detection_score 9

# Điều chỉnh điểm Deploy & Chi phí (0–10)
python src/evaluate.py --deploy_score 10

# Dùng file dự đoán của công cụ OCR khác
python src/evaluate.py --pred outputs/reports/other_tool_predictions.csv --tool "Tesseract"
```

**Đầu ra:** `outputs/reports/benchmark_report.md`

---

## 📊 Thang Chấm Điểm (100 Điểm)

| # | Tiêu chí | Trọng số | Điểm /10 | Điểm thành phần |
|---|----------|----------|----------|----------------|
| 1 | CER – Character Error Rate | 40% | ≤2%→10 / ≤5%→8 / ≤10%→6 / ≤20%→4 / >20%→2 | ×4.0 |
| 2 | WER – Word Error Rate | 20% | ≤5%→10 / ≤12%→8 / ≤25%→6 / >25%→4 | ×2.0 |
| 3 | Detection Recall (thủ công) | 15% | 0–10 (nhập tay) | ×1.5 |
| 4 | Latency (s/ảnh) | 15% | <0.3s→10 / <1.0s→8 / <2.5s→6 / >2.5s→4 | ×1.5 |
| 5 | Deploy & Chi phí (thủ công) | 10% | EasyOCR miễn phí, offline → 10 | ×1.0 |

**Công thức:** `Tổng = (CER×4.0) + (WER×2.0) + (Det×1.5) + (Lat×1.5) + (Deploy×1.0)`

---

## 📋 Format File CSV Dự Đoán (để so sánh nhiều công cụ)

Nếu muốn chấm điểm công cụ OCR khác (Tesseract, PaddleOCR…), chuẩn bị file CSV theo format:

```
image_name, region_text, confidence, latency_s, full_text
img001.jpg, "Intel Core i9", 0.9823, 1.2345, "Intel Core i9-13900K 3.0GHz..."
...
```

Chạy:
```powershell
python src/evaluate.py --pred outputs/reports/other_predictions.csv --tool "TênCôngCụ"
```

---

## 🛠️ Yêu Cầu Hệ Thống

- Python ≥ 3.9
- RAM ≥ 4 GB (8 GB khuyến nghị)
- GPU CUDA (tuỳ chọn, tăng tốc ~5–10×)
- Kết nối internet (lần đầu tải model EasyOCR)

---

## 📦 Thư Viện Sử Dụng

| Thư viện | Mục đích |
|----------|----------|
| `easyocr` | Nhận diện chữ chính |
| `opencv-python` | Đọc ảnh, vẽ bounding box |
| `matplotlib` | Hiển thị ảnh (nếu cần) |
| `jiwer` | Tính CER và WER |
| `pandas` | Xử lý dữ liệu CSV |
| `tabulate` | Định dạng bảng Markdown |
