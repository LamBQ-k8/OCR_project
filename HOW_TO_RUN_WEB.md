# 🚀 Hướng Dẫn Chạy Web Tra Cứu Thông Tin Sản Phẩm Điện Tử

> **Pipeline:** Upload Ảnh → Chuẩn hóa JPG → **PaddleOCR** (đọc chữ) → **GLiNER** (trích xuất từ khóa) → **Serper.dev Google Search API** (trả về link sản phẩm)

---

## 1. Yêu Cầu Trước Khi Chạy

1. **Môi trường Python:** Đã cài đặt đầy đủ thư viện trong `.venv` (theo `requirements.txt`).
   - Nếu mới clone từ GitHub về máy khác, chạy lệnh cài lại môi trường:
     ```powershell
     python -m venv .venv
     .venv\Scripts\python.exe -m pip install -r requirements.txt
     ```
2. **Cấu hình API Key tìm kiếm Google (Serper.dev):**
   - Đăng ký miễn phí (2,500 lượt tìm kiếm) tại: **https://serper.dev/**
   - Tạo file `.env` tại thư mục gốc dự án (`OCR_Electronics_Specs/.env`) với nội dung:
     ```env
     SERPER_API_KEY=your_serper_api_key_here
     ```
   - *(Hoặc có thể nhập trực tiếp key vào mục **⚙️ Cấu hình Google Search API** trên giao diện web).*

---

## 2. Lệnh Khởi Chạy Web Server (Local)

Mở PowerShell và chạy 2 lệnh sau:

```powershell
cd D:\2026_HK_1\NMCNTT\OCR_Electronics_Specs
.venv\Scripts\python.exe -m uvicorn src.web_app:app --host 127.0.0.1 --port 8000
```

- Chờ khoảng **10–15 giây** để hệ thống nạp 2 model `PaddleOCR` và `GLiNER` vào RAM cho đến khi thấy dòng:
  `[STARTUP] GLiNER ready. Web server is listening!`
- Mở trình duyệt (Chrome / Edge) và truy cập:
  **`http://127.0.0.1:8000`**
- Để tắt server: quay lại PowerShell và nhấn **`Ctrl + C`**.

---

## 3. Nơi Lưu Trữ Kết Quả Mỗi Lần Tra Cứu

Mỗi lượt upload ảnh sẽ được lưu thành 1 thư mục riêng tại:
`outputs/web_runs/<YYYYMMDD_HHMMSS>_<id>/`

Bên trong gồm đầy đủ các file để kiểm tra lại:
- `raw.*`: Ảnh gốc người dùng tải lên.
- `processed.jpg`: Ảnh đã chuẩn hóa RGB & xoay đúng chiều EXIF.
- `annotated.jpg`: Ảnh đã vẽ khung bounding box chữ của PaddleOCR.
- `ocr_text.txt`: Toàn bộ văn bản thuần (Plain Text) do PaddleOCR đọc được.
- `keywords.json`: Các thực thể `brand`, `product model`, `product type` từ GLiNER và `search_query`.
- `search_results.json`: Kết quả link sản phẩm trả về từ Google Search API.

---

## 4. Định Dạng Ảnh Hỗ Trợ
- `.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, `.tiff`, `.tif`, `.heic`, `.heif` (ảnh iPhone `.HEIC` sẽ tự động được chuyển sang `.jpg` chuẩn khi xử lý).
