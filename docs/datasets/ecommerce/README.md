# Bộ Dữ Liệu Mẫu 2: Ngành E-commerce (`docs/datasets/ecommerce/`)

## 1. Kịch bản nghiệp vụ
Doanh nghiệp **Thương mại điện tử Gia dụng thông minh & Phụ kiện công nghệ** bán đa kênh (Facebook Flash Sale/Retargeting, TikTok Mega Livestream, Google Shopping, Website SEO Blog) trên **DoubleT CRM**:
- **B2C Retail chủ đạo (Tốc độ chốt nhanh & Mua lặp tần suất cao):** 8 khách lẻ (`CONT-ECM-01..08`) áp bảng giá **`Retail`**, chiếm **10/12 đơn hàng (83.33% sản lượng đơn)**; thể hiện rõ hành trình khách hàng mua lần đầu (**Acquisition**), quay lại mua phụ kiện cùng nhóm (**Retention**), rồi nâng giá trị giỏ hàng / mua chéo sang nhóm thiết bị gia dụng phòng ngủ (**Development**).
- **B2B Wholesale (Shop phụ kiện & Tổng kho Cộng tác viên):** 2 đối tác nhập sỉ (`COMP-ECM-01`, `COMP-ECM-02`) áp bảng giá **`Wholesale`** với chiết khấu cộng tác viên rõ rệt (22%–25%).

Tất cả 6 file CSV đều được mã hóa chuẩn **UTF-8 BOM (`\ufeff`)** để đọc/sửa trực tiếp trên Excel không lỗi font tiếng Việt và tương thích thẳng với template **DoubleT CRM CSV Import** & **Frappe Data Import**.

---

## 2. Cấu trúc thư mục & Thứ tự nạp 6 bước

| Bước | File CSV (UTF-8 BOM) | DocType đích | Số dòng | Ghi chú kỹ thuật khi nạp |
| :---: | --- | --- | :---: | --- |
| **1** | `01_campaigns.csv` | `DoubleT Campaign` | 4 | Khởi tạo 4 chiến dịch E-commerce (`CAMP-ECM-01..04`) có đầy đủ `budget` & `actual_cost` (`VND`). |
| **2** | `02_products_pricelists.csv` | `DoubleT Product` & `DoubleT Price List` | 7 | Tạo 3 nhóm hàng (`Phụ kiện âm thanh & sạc`, `Gia dụng bàn làm việc`, `Thiết bị gia dụng nhỏ`), 7 SKU bán chạy kèm giá `Retail` và giá sỉ CTV `Wholesale`. |
| **3** | `03_companies_contacts.csv` | `DoubleT Company` & `DoubleT Contact` | 10 | Tạo 2 đối tác sỉ `DoubleT Company` (`COMP-ECM-01..02`), sau đó nạp 10 `DoubleT Contact` (8 khách lẻ `Retail` + 2 đại diện đối tác `Wholesale`). |
| **4** | `04_leads.csv` | `DoubleT Lead` | 15 | 15 Lead đổ về từ `facebook/cpc` (5), `tiktok/video_ads` (5), `website/organic` (3), `google/shopping` (2); chuyển đổi 4 Lead chốt (`LEAD-ECM-04, 05, 10, 12`) sang `CONVERTED` qua `convert_lead()`. |
| **5** | `05_deals.csv` | `DoubleT Deal` | 12 | Gồm **10 Deal Retail (`PERSONAL`)** + **2 Deal Wholesale (`COMPANY`)**; đủ trạng thái `Won` (8), `OPEN` (`Ready to Close`, `Qualification` — 2) và `LOST` (2, có `lost_reason`). |
| **6** | `06_orders.csv` | `DoubleT Order` | 12 | 12 đơn `Confirmed` / `Completed` theo chuỗi thời gian `2026-12-18` → `2026-12-25` để hệ thống tự tính chuẩn xác `Acquisition` (8), `Retention` (2), `Development` (2). |

- **File tổng hợp đối chiếu:** `dataset_ecommerce.json` (chứa toàn bộ bản ghi + `lead_conversions` + `expected_metrics`).

---

## 3. Bảng số liệu kỳ vọng trên Báo cáo Marketing ROI & Hành trình KH
*(Kỳ báo cáo: `start_date = 2026-12-18`, `end_date = 2026-12-31`, Tiền tệ cơ sở: `VND`)*

### 3.1 Tổng quan & Hiệu quả theo Chiến dịch (`campaign_roi`)

| Mã CD | Chiến dịch | Kênh UTM chính | Ngân sách (`budget`) | Chi phí thực (`actual_cost`) | Leads | Deals (Won) | Orders | Doanh thu (`VND`) | ROAS | ROI (%) |
| --- | --- | --- | ---: | ---: | :---: | :---: | :---: | ---: | :---: | :---: |
| `CAMP-ECM-01` | Ecom Flash Sale Cuối Năm Facebook Retargeting | `facebook / cpc` | 12,000,000 | 10,000,000 | 5 | 4 (3) | 4 | 20,440,000 | **2.04x** | **+104.40%** |
| `CAMP-ECM-02` | Ecom Mega Livestream TikTok Phụ Kiện & Gia Dụng | `tiktok / video_ads` | 15,000,000 | 12,000,000 | 5 | 4 (2) | 4 | 4,410,000 | **0.37x** | **-63.25%** |
| `CAMP-ECM-03` | Ecom Google Shopping Combo Góc Làm Việc | `google / shopping` | 8,000,000 | 6,000,000 | 2 | 2 (2) | 2 | 27,350,000 | **4.56x** | **+355.83%** |
| `CAMP-ECM-04` | Ecom Website SEO Blog Review Đồ Gia Dụng | `website / organic` | 3,000,000 | 2,000,000 | 3 | 2 (1) | 2 | 2,630,000 | **1.31x** | **+31.50%** |
| **TỔNG (4 CD)** | — | **4 cặp UTM** | **38,000,000** | **30,000,000** | **15** | **12 (8)** | **12** | **54,830,000** | **1.83x** | **+82.77%** |

### 3.2 Tỷ trọng Phân khúc `Retail` vs `Wholesale` (`customer_journey.by_segment`)

| Phân khúc (`customer_segment`) | Bảng giá áp dụng | Số đơn | Tỷ trọng Đơn | Doanh thu (`VND`) | Tỷ trọng Doanh thu | Acquisition | Retention | Development |
| --- | :---: | :---: | :---: | ---: | :---: | :---: | :---: | :---: |
| **Retail (Khách lẻ TMĐT)** | `Retail` | 10 | **83.33%** | 12,630,000 | **23.03%** | 6 | 2 | 2 |
| **Wholesale (Đối tác sỉ / CTV)** | `Wholesale` | 2 | **16.67%** | 42,200,000 | **76.97%** | 2 | 0 | 0 |
| **TỔNG CỘNG** | — | **12** | **100.00%** | **54,830,000** | **100.00%** | **8** | **2** | **2** |

### 3.3 Phân nhóm Hành trình Khách hàng (`Acquisition` / `Retention` / `Development`)

| Giai đoạn (`journey_stage`) | Số đơn | Tỷ trọng Đơn | Số KH duy nhất | Doanh thu (`VND`) | Minh chứng kịch bản trong bộ dữ liệu |
| --- | :---: | :---: | :---: | ---: | --- |
| **Acquisition** (Mua lần đầu) | 8 | 66.67% | 8 | 49,650,000 | Đơn mở đầu của 6 khách lẻ (`CONT-ECM-01..06`) và 2 đối tác sỉ (`COMP-ECM-01..02`). |
| **Retention** (Mua lặp duy trì) | 2 | 16.67% | 2 | 1,580,000 | `CONT-ECM-01` mua đơn 2 Pin Magsafe (`690,000`); `CONT-ECM-02` mua đơn 2 Tai nghe ANC (`890,000`) cùng nhóm phụ kiện. |
| **Development** (Mở rộng / Mua chéo) | 2 | 16.67% | 2 | 3,600,000 | `CONT-ECM-03` nâng đơn từ `480,000` lên Combo Phòng Ngủ `2,150,000`; `CONT-ECM-01` mua đơn 3 sang nhóm mới Máy lọc khí HEPA (`1,450,000`). |

- **Tỷ lệ đơn hàng mua lặp (`repeat_order_rate`):** `(2 + 2) / 12` = **`33.33%`**.
