# Bộ Dữ Liệu Mẫu 1: Ngành F&B (`docs/datasets/fnb/`)

## 1. Kịch bản nghiệp vụ
Doanh nghiệp **Phân phối Cà phê rang xay & Nguyên liệu pha chế** vận hành song song 2 mô hình bán hàng trên **DoubleT CRM**:
- **B2B Wholesale (Chuỗi quán & Đại lý tỉnh):** 4 doanh nghiệp (`COMP-FNB-01..04`) áp bảng giá sỉ **`Wholesale`** (chiết khấu 20%–26% so với giá lẻ), giá trị đơn lớn, có chu kỳ nhập lặp định kỳ (**Retention**) và mở rộng danh mục/quy mô đơn hàng ≥ +20% (**Development**).
- **B2C Retail (Home Barista & Khách lẻ):** 6 khách hàng cá nhân (`CONT-FNB-05..10`) áp bảng giá lẻ **`Retail`**, đến từ clip pha chế TikTok và bài viết SEO cẩm nang mở quán trên Website.
- **Kiểm chứng edge-case Marketing ROI chia 0:** Chiến dịch `CAMP-FNB-04` (*Website SEO Cẩm Nang Mở Quán*) có `budget = 0`, `actual_cost = 0` nhưng mang về `14,500,000 VND` doanh thu thực tế → hệ thống trả `roas = None`, `roi_percent = None` (xuất báo cáo CSV hiển thị **`N/A`**, tuyệt đối không sinh `NaN` hay `Infinity`).

Tất cả 6 file CSV đều được mã hóa chuẩn **UTF-8 BOM (`\ufeff`)** để mở trực tiếp trên Microsoft Excel không lỗi dấu tiếng Việt và khớp tên cột (`fieldname` / child-table `table.fieldname`) của **DoubleT CRM CSV Import** & **Frappe Data Import**.

---

## 2. Cấu trúc thư mục & Thứ tự nạp 6 bước

| Bước | File CSV (UTF-8 BOM) | DocType đích | Số dòng | Ghi chú kỹ thuật khi nạp |
| :---: | --- | --- | :---: | --- |
| **1** | `01_campaigns.csv` | `DoubleT Campaign` | 4 | Khởi tạo 4 chiến dịch (`CAMP-FNB-01..04`) kèm `budget` và `actual_cost` (`VND`). |
| **2** | `02_products_pricelists.csv` | `DoubleT Product` & `DoubleT Price List` | 7 | Tạo danh mục `Cà phê hạt rang xay`, `Nguyên liệu pha chế`, `Thiết bị pha chế`; nạp 7 SKU và cập nhật đơn giá vào 2 bảng giá `Retail` / `Wholesale`. |
| **3** | `03_companies_contacts.csv` | `DoubleT Company` & `DoubleT Contact` | 10 | Tạo trước 4 `DoubleT Company` (`COMP-FNB-01..04`, `Wholesale`), sau đó nạp 10 `DoubleT Contact` (4 đại diện chuỗi/đại lý `Wholesale` + 6 khách lẻ `Retail`). Tương thích trực tiếp với `DataImportModal` (`DoubleT Contact`). |
| **4** | `04_leads.csv` | `DoubleT Lead` | 14 | Đủ `utm_source`, `utm_medium`, `utm_campaign`, `source`, `campaign`. Nạp trực tiếp với các trạng thái hợp lệ (`NEW`, `CONTACTED`, `NURTURE`, `QUALIFIED`), sau đó gọi `convert_lead()` cho 4 Lead chốt (`LEAD-FNB-04, 08, 11, 14`) để chuyển sang `CONVERTED` đúng chuẩn `DoubleTLead.validate()`. |
| **5** | `05_deals.csv` | `DoubleT Deal` | 9 | Gồm 4 Deal `COMPANY` (Wholesale) + 5 Deal `PERSONAL` (Retail); đủ trạng thái `Won` (6), `OPEN` (`Negotiation`, `Proposal/Quotation` — 2) và `LOST` (1, có `lost_reason`). |
| **6** | `06_orders.csv` | `DoubleT Order` | 9 | Nạp theo thứ tự ngày `2026-12-18` → `2026-12-24`: tạo `Draft` rồi chuyển `Confirmed` / `Completed` để `DoubleTOrder.on_update()` tự động khóa snapshot UTM/phân khúc và tính `journey_stage` (`Acquisition` / `Retention` / `Development`). |

- **File tổng hợp đối chiếu:** `dataset_fnb.json` (chứa toàn bộ bản ghi + `lead_conversions` + `expected_metrics`).

---

## 3. Bảng số liệu kỳ vọng trên Báo cáo Marketing ROI & Hành trình KH
*(Kỳ báo cáo: `start_date = 2026-12-18`, `end_date = 2026-12-31`, Tiền tệ cơ sở: `VND`)*

### 3.1 Tổng quan & Hiệu quả theo Chiến dịch (`campaign_roi`)

| Mã CD | Chiến dịch | Kênh UTM chính | Ngân sách (`budget`) | Chi phí thực (`actual_cost`) | Leads | Deals (Won) | Orders | Doanh thu (`VND`) | ROAS | ROI (%) |
| --- | --- | --- | ---: | ---: | :---: | :---: | :---: | ---: | :---: | :---: |
| `CAMP-FNB-01` | F&B Facebook Ads Nguồn Sỉ Hạt Rang Q4 | `facebook / cpc` | 15,000,000 | 12,000,000 | 4 | 2 (2) | 4 | 77,500,000 | **6.46x** | **+545.83%** |
| `CAMP-FNB-02` | F&B TikTok Pha Chế Tại Nhà & Quán Nhỏ | `tiktok / paid_social` | 10,000,000 | 8,000,000 | 4 | 3 (2) | 3 | 3,460,000 | **0.43x** | **-56.75%** |
| `CAMP-FNB-03` | F&B Google Search Máy Pha & Nguyên Liệu | `google / cpc` | 12,000,000 | 10,000,000 | 3 | 2 (1) | 1 | 23,600,000 | **2.36x** | **+136.00%** |
| `CAMP-FNB-04` | F&B Website SEO Cẩm Nang Mở Quán (0đ) | `website / organic` | 0 | 0 | 3 | 2 (1) | 1 | 14,500,000 | **`N/A` (`None`)** | **`N/A` (`None`)** |
| **TỔNG (4 CD)** | — | **4 cặp UTM** | **37,000,000** | **30,000,000** | **14** | **9 (6)** | **9** | **119,060,000** | **3.97x** | **+296.87%** |

### 3.2 Tỷ trọng Phân khúc `Wholesale` vs `Retail` (`customer_journey.by_segment`)

| Phân khúc (`customer_segment`) | Bảng giá áp dụng | Số đơn | Doanh thu (`VND`) | Tỷ trọng Doanh thu | Acquisition | Retention | Development |
| --- | :---: | :---: | ---: | :---: | :---: | :---: | :---: |
| **Wholesale (Khách sỉ / Đại lý)** | `Wholesale` | 5 | 101,100,000 | **84.92%** | 3 | 1 | 1 |
| **Retail (Khách lẻ)** | `Retail` | 4 | 17,960,000 | **15.08%** | 3 | 1 | 0 |
| **TỔNG CỘNG** | — | **9** | **119,060,000** | **100.00%** | **6** | **2** | **1** |

### 3.3 Phân nhóm Hành trình Khách hàng (`Acquisition` / `Retention` / `Development`)

| Giai đoạn (`journey_stage`) | Số đơn | Tỷ trọng Đơn | Số KH duy nhất | Doanh thu (`VND`) | Minh chứng kịch bản trong bộ dữ liệu |
| --- | :---: | :---: | :---: | ---: | --- |
| **Acquisition** (Mua lần đầu) | 6 | 66.67% | 6 | 75,020,000 | Đơn đầu tiên của 3 đại lý (`COMP-FNB-01..03`) và 3 khách lẻ (`CONT-FNB-05..07`). |
| **Retention** (Mua lặp duy trì) | 2 | 22.22% | 2 | 17,040,000 | `COMP-FNB-01` tái đặt 50kg Arabica (`16,000,000`); `CONT-FNB-05` mua lặp 4kg Robusta cùng nhóm hạt (`1,040,000`). |
| **Development** (Mở rộng / Nâng giá trị) | 1 | 11.11% | 1 | 27,000,000 | `COMP-FNB-03` nâng giá trị đơn từ `18,500,000` lên `27,000,000` (+45.95% ≥ ngưỡng +20%). |

- **Tỷ lệ đơn hàng mua lặp (`repeat_order_rate`):** `(2 + 1) / 9` = **`33.33%`**.
