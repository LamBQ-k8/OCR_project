# 🔍 OCR Electronics Specs – Tra Cứu Thông Tin Sản Phẩm Điện Tử

> **Môn học:** Nhập môn Công nghệ Thông tin  
> **Pipeline chính thức:** Upload Ảnh → **PaddleOCR** → **GLiNER** → **Google Search API (Serper.dev)**  

Ứng dụng nhận diện thông số kỹ thuật từ ảnh chụp tem nhãn thiết bị điện tử (tủ lạnh, máy lạnh, quạt, nồi cơm điện, ấm siêu tốc, TV…), trích xuất tự động **Thương hiệu & Mã sản phẩm**, sau đó tìm kiếm và trả về đường dẫn thông tin sản phẩm trên Google thông qua giao diện **Web Local**.

---

## 📊 Kết Quả Thực Nghiệm Lựa Chọn Công Cụ

### 1. So sánh 5 công cụ OCR (trên 30 ảnh thực tế, thang 30 điểm)
| Xếp hạng | Công cụ | Điểm (/30) | Accuracy |
| :---: | :--- | :---: | :---: |
| **1** | **PaddleOCR** *(Được chọn)* | `24.375` | **81.25%** |
| 2 | EasyOCR | `9.7` | 32.33% |
| 3 | docTR OCR | `8.05` | 26.83% |
| 4 | VietOCR | `2.925` | 9.75% |
| 5 | Tesseract OCR | `0.95` | 3.17% |

### 2. So sánh 5 công cụ Keyword Extractor (trên 30 văn bản chuẩn, thang 100 điểm)
| Xếp hạng | Công cụ | Recall | Precision | Model Hit | **Tổng điểm** |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **1** | **GLiNER** *(Được chọn)* | **68.33%** | **68.61%** | **76.67%** (`23/30`) | **`68.10`** |
| 2 | spaCy + PyTextRank | 5.00% | 2.67% | 0.00% (`0/30`) | `13.11` |
| 3 | YAKE! | 2.22% | 1.33% | 0.00% (`0/30`) | `11.44` |
| 4 | RAKE | 0.00% | 0.00% | 0.00% (`0/30`) | `10.00` |
| 5 | KeyBERT | 5.00% | 2.00% | 0.00% (`0/30`) | `8.82` |

---

## 📁 Cấu Trúc Dự Án

```text
OCR_Electronics_Specs/
├── data/
│   ├── raw_images/                 # 30 ảnh tem thông số thiết bị điện tử
│   ├── raw_texts/                  # 30 file text chuẩn (Ảnh 1.txt -> Ảnh 30.txt)
│   ├── ground_truth.csv            # Ground truth cho OCR
│   └── keyword_ground_truth.csv    # Ground truth cho Keyword Extractor
├── outputs/
│   ├── annotated_images/           # Ảnh vẽ bounding box (EasyOCR)
│   ├── annotated_images_paddle/    # Ảnh vẽ bounding box (PaddleOCR)
│   └── reports/                    # Báo cáo CSV, HTML, biểu đồ PNG & ghi chú thang đo
├── src/
│   ├── convert_heic.py             # Chuyển đổi ảnh .HEIC (iPhone) sang .JPG
│   ├── prepare_data.py             # Quét ảnh & tạo ground_truth.csv mẫu
│   ├── run_easyocr.py              # Chạy thử nghiệm EasyOCR
│   ├── run_paddleocr.py            # Chạy PaddleOCR trên tập ảnh
│   ├── evaluate.py                 # Đánh giá OCR (CER, WER, Latency)
│   ├── benchmark_yake.py           # Benchmark YAKE!
│   ├── benchmark_keybert.py        # Benchmark KeyBERT
│   ├── benchmark_rake.py           # Benchmark RAKE
│   ├── benchmark_gliner.py         # Benchmark GLiNER
│   ├── benchmark_pytextrank.py     # Benchmark spaCy + PyTextRank
│   ├── plot_ocr_comparison.py      # Vẽ biểu đồ so sánh 5 OCR
│   ├── plot_keyword_comparison.py  # Vẽ biểu đồ so sánh 5 Keyword Extractor
│   └── web_app.py                  # Backend FastAPI cho Web Local
├── web/
│   └── index.html                  # Giao diện Web tối giản (upload & preview ảnh)
├── .env.example                    # Mẫu cấu hình API Key
├── .gitignore
├── HOW_TO_RUN_WEB.md               # Hướng dẫn chi tiết chạy Web Local
├── requirements.txt
└── README.md
```

---

## 🚀 Hướng Dẫn Cài Đặt & Chạy Web Local

### Bước 1: Clone repo & cài đặt môi trường (Python 3.11 khuyến nghị)
```powershell
git clone <URL_REPO_CUA_BAN>
cd OCR_Electronics_Specs

python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Bước 2: Cấu hình Google Search API Key (Serper.dev – Miễn phí)
1. Đăng ký tài khoản miễn phí (2,500 lượt tìm kiếm) tại **https://serper.dev/** và lấy API Key.
2. Tạo file `.env` từ `.env.example` và điền key vào:
   ```env
   SERPER_API_KEY=your_serper_api_key_here
   ```

### Bước 3: Khởi chạy Web App
```powershell
.venv\Scripts\python.exe -m uvicorn src.web_app:app --host 127.0.0.1 --port 8000
```
Chờ server nạp xong `PaddleOCR` và `GLiNER`, mở trình duyệt truy cập **`http://127.0.0.1:8000`**, tải ảnh lên và bấm **Tra cứu sản phẩm**.

---

## 🛠️ Chạy Lại Các Script Thực Nghiệm (Tùy Chọn)

```powershell
# Chạy PaddleOCR trên 30 ảnh
.venv\Scripts\python.exe src\run_paddleocr.py

# Chạy benchmark GLiNER trên 30 file raw text
.venv\Scripts\python.exe src\benchmark_gliner.py

# Vẽ lại biểu đồ so sánh
.venv\Scripts\python.exe src\plot_ocr_comparison.py
.venv\Scripts\python.exe src\plot_keyword_comparison.py
```
