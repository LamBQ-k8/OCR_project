# 📘 Ghi Chú: Thang Đo & Cách Tính Điểm Đánh Giá Keyword Extractor (Thang 100 Điểm)

> **Mục tiêu:** Đánh giá khách quan hiệu quả của 5 công cụ trích xuất từ khóa (**Keyword Extractor**) trên bộ dữ liệu 30 văn bản thông số kỹ thuật (`data/raw_texts/`), nhằm chọn ra công cụ tối ưu nhất để tạo truy vấn cho **Google Search API**.

---

## 1. Quy Ước Dữ Liệu & Ký Hiệu Chung

Với mỗi văn bản thứ $i$ (trong tổng số $N = 30$ ảnh/văn bản):

- **$G_i$ (Ground Truth Set):** Tập các **từ khóa chuẩn** cần trích xuất của ảnh $i$, gồm:
  - **Brand / Nhãn hiệu** (VD: `TOSHIBA`, `DAIKIN`, `SUNHOUSE`)
  - **Model / Mã sản phẩm** (VD: `GR-RT395WE-PMV`, `FTKS35GVMV`)
  - **Loại sản phẩm** *(nếu xuất hiện trong văn bản)* (VD: `NỒI CƠM ĐIỆN`, `QUẠT TREO`)
- **$P_i$ (Predicted Set):** Tập tối đa **$K = 5$** từ khóa/cụm từ khóa có điểm cao nhất mà công cụ xuất ra cho ảnh $i$.
- **Quy tắc chuẩn hóa trước khi so sánh:** Chuyển toàn bộ về chữ thường (`lowercase`), loại bỏ khoảng trắng thừa ở đầu/cuối.
- **Các đại lượng đếm cơ bản cho ảnh $i$:**
  - **$TP_i$ (True Positive – Trích đúng):** Số lượng từ khóa thuộc $G_i$ được công cụ trích trúng trong $P_i$:
    $$TP_i = |G_i \cap P_i|$$
  - **$FP_i$ (False Positive – Trích thừa / nhiễu):** Số lượng từ khóa công cụ xuất ra nhưng **không nằm trong** $G_i$ (VD: *NHÃN NĂNG LƯỢNG, BỘ CÔNG THƯƠNG, VNEEP*):
    $$FP_i = |P_i \setminus G_i|$$
  - **$FN_i$ (False Negative – Trích thiếu / bỏ sót):** Số lượng từ khóa chuẩn có trong $G_i$ nhưng công cụ **không trích được**:
    $$FN_i = |G_i \setminus P_i|$$
  - **$|G_i| = TP_i + FN_i$:** Tổng số từ khóa chuẩn của ảnh $i$.
  - **$|P_i| = TP_i + FP_i$:** Tổng số từ khóa mà công cụ xuất ra cho ảnh $i$ ($|P_i| \le K = 5$).

---

## 2. Công Thức Tính 5 Tiêu Chí Thành Phần

### Tiêu chí 1: Recall ($R$) – Độ đầy đủ (Trọng số: 35%)
Đo lường xem công cụ có trích **ĐỦ** các từ khóa chuẩn hay không.

$$R = \frac{1}{N} \sum_{i=1}^{N} \frac{TP_i}{|G_i|} = \frac{1}{N} \sum_{i=1}^{N} \frac{TP_i}{TP_i + FN_i}$$

- **Ý nghĩa:** $R \in [0, 1]$ (hoặc $0\% - 100\%$). $R = 1.0$ nghĩa là công cụ trích không sót bất kỳ từ khóa chuẩn nào.

---

### Tiêu chí 2: Precision ($P$) – Độ tinh gọn / Ít dư thừa (Trọng số: 25%)
Đo lường xem các từ khóa công cụ xuất ra có **ĐÚNG** và **ÍT NHIỄU** hay không.

$$P = \frac{1}{N} \sum_{i=1}^{N} \frac{TP_i}{|P_i|} = \frac{1}{N} \sum_{i=1}^{N} \frac{TP_i}{TP_i + FP_i}$$

*(Nếu công cụ không xuất ra từ khóa nào, $|P_i| = 0 \Rightarrow P_i = 0$).*

- **Ý nghĩa:** $P \in [0, 1]$. $P$ càng cao nghĩa là càng ít từ rác, câu query gửi lên Google Search API càng sạch và chính xác.

---

### Tiêu chí 3: F1-Score ($F_1$) – Cân bằng giữa Đúng và Đủ (Trọng số: 20%)
Trung bình điều hòa giữa Precision và Recall, tránh trường hợp một công cụ xuất thật nhiều từ để kéo $R$ lên hoặc xuất quá ít từ để kéo $P$ lên.

$$F_1 = \frac{1}{N} \sum_{i=1}^{N} \frac{2 \cdot P_i \cdot R_i}{P_i + R_i}$$

*(Nếu $P_i + R_i = 0 \Rightarrow F_{1,i} = 0$).*

- **Ý nghĩa:** $F_1 \in [0, 1]$. Chỉ đạt giá trị cao khi cả $P$ và $R$ đều cao.

---

### Tiêu chí 4: Model Hit Rate ($H_m$) – Tỷ lệ bắt đúng Mã Sản Phẩm (Trọng số: 10%)
Đo khả năng bắt chính xác **mã Model** (từ khóa quan trọng nhất để Google trả về đúng 1 sản phẩm cụ thể).

$$H_m = \frac{1}{N} \sum_{i=1}^{N} M_i$$

Trong đó:
- $M_i = 1$ nếu **mã Model chuẩn** của ảnh $i$ xuất hiện đúng trong $P_i$.
- $M_i = 0$ nếu công cụ bỏ sót hoặc cắt cụt/sai mã Model.

---

### Tiêu chí 5: Speed Score ($S_t$) – Điểm Tốc Độ Xử Lý (Trọng số: 10%)
Đo thời gian xử lý trung bình $t_{\text{avg}}$ (tính bằng **ms/văn bản**) trên CPU, quy đổi về thang điểm **0 – 10**:

$$t_{\text{avg}} = \frac{1}{N} \sum_{i=1}^{N} t_i \quad (\text{ms})$$

| Mức thời gian trung bình ($t_{\text{avg}}$) | Điểm tốc độ ($S_t$) |
| :--- | :---: |
| $t_{\text{avg}} < 50\text{ ms}$ | **10 điểm** |
| $50\text{ ms} \le t_{\text{avg}} < 200\text{ ms}$ | **8 điểm** |
| $200\text{ ms} \le t_{\text{avg}} < 500\text{ ms}$ | **6 điểm** |
| $t_{\text{avg}} \ge 500\text{ ms}$ | **4 điểm** |

---

## 3. Công Thức Tổng Điểm (Thang 100)

$$\text{Tổng điểm} = (R \times 35) + (P \times 25) + (F_1 \times 20) + (H_m \times 10) + (S_t \times 1.0)$$

- **Tổng điểm tối đa:** $(1.0 \times 35) + (1.0 \times 25) + (1.0 \times 20) + (1.0 \times 10) + (10 \times 1.0) = \mathbf{100\text{ điểm}}$.
- **Bảng tổng hợp trọng số:**

| Ký hiệu | Tên chỉ số | Miền giá trị | Hệ số nhân | Điểm tối đa |
| :---: | :--- | :---: | :---: | :---: |
| $R$ | Recall | $0.0 - 1.0$ | $\times 35$ | $35$ |
| $P$ | Precision | $0.0 - 1.0$ | $\times 25$ | $25$ |
| $F_1$ | F1-Score | $0.0 - 1.0$ | $\times 20$ | $20$ |
| $H_m$ | Model Hit Rate | $0.0 - 1.0$ | $\times 10$ | $10$ |
| $S_t$ | Speed Score | $0 - 10$ | $\times 1.0$ | $10$ |
| **Total** | **Tổng điểm** | **$0 - 100$** | - | **$100$** |

---

## 4. Ví Dụ Minh Họa Cách Tính (Trên 1 Văn Bản Mẫu – `Ảnh 13.txt`)

- **Tập từ khóa chuẩn ($G_{13}$):** `{"toshiba", "gr-rt395we-pmv"}` $\Rightarrow |G_{13}| = 2$.
- **Giả sử Tool A xuất ra Top-5 ($P_{13}$):** `{"toshiba", "gr-rt395we-pmv", "nhãn năng lượng", "bộ công thương", "trung quốc"}` $\Rightarrow |P_{13}| = 5$.

**Tính toán cho ảnh 13:**
1. **Đếm thành phần:**
   - Trích đúng ($TP_{13}$): `toshiba`, `gr-rt395we-pmv` $\Rightarrow TP_{13} = 2$.
   - Trích thừa ($FP_{13}$): `nhãn năng lượng`, `bộ công thương`, `trung quốc` $\Rightarrow FP_{13} = 3$.
   - Trích thiếu ($FN_{13}$): $0$.
2. **Tính các chỉ số:**
   - $R_{13} = \frac{2}{2} = 1.0$ (100% — trích đủ).
   - $P_{13} = \frac{2}{5} = 0.4$ (40% — có 3 từ thừa).
   - $F_{1,13} = \frac{2 \times 0.4 \times 1.0}{0.4 + 1.0} = \frac{0.8}{1.4} \approx 0.5714$.
   - $M_{13} = 1$ (bắt đúng mã `gr-rt395we-pmv`).
3. **Giả sử trung bình cả 30 ảnh đạt $R=1.0, P=0.4, F_1=0.5714, H_m=1.0$ và $t_{\text{avg}} = 20\text{ ms}$ ($S_t = 10$):**
   $$\text{Tổng điểm} = (1.0 \times 35) + (0.4 \times 25) + (0.5714 \times 20) + (1.0 \times 10) + (10 \times 1.0) = 35 + 10 + 11.43 + 10 + 10 = \mathbf{76.43\text{ điểm}}$$
