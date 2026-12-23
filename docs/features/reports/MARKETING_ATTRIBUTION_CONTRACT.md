# Marketing Attribution & Customer Journey — API Contract cho UI Reports

- **Batch:** `GVHD-2312` (Backend Owner: Tuyền · Frontend Reports Consumer: Thư)
- **Module Backend:** `doublet_crm/api/marketing.py` *(tách hoàn toàn khỏi `doublet_crm/reports.py`)*
- **Trạng thái:** `CONTRACT READY FOR REVIEW` (dự kiến Thư nối UI Reports sáng 24/12)
- **Định dạng chung:**
  - Toàn bộ số tiền quy đổi về `base_currency` (`DoubleT Pricing Settings.base_currency`, hiện mặc định `VND`).
  - Doanh thu (`revenue`) tính từ `DoubleT Order` có `status IN ("Confirmed", "Completed")` (`BOOKED_ORDER_STATUSES`), lọc theo `order_date BETWEEN start_date AND end_date`.
  - Giới hạn khoảng ngày: tối đa `366` ngày (`start_date <= end_date`).
  - Quyền dữ liệu: toàn bộ endpoint dùng `frappe.get_list` (tôn trọng DocPerm + Team/Region Scope `EXT-27`), chặn `Guest` bằng `HTTP 403`.
  - Phép chia cho 0 (`effective_cost == 0`, `lead_count == 0`, `order_count == 0`) luôn trả về `null` (không trả `0` giả).

---

## 1. `doublet_crm.api.marketing.get_campaign_roi_report`

Trả về hiệu quả từng chiến dịch (`DoubleT Campaign`): chi phí, số Lead/Deal/Order, doanh thu, ROI (%) và ROAS (x).

- **Method:** `GET` / `POST`
- **Parameters:**
  | Param | Type | Required | Mô tả |
  | --- | --- | --- | --- |
  | `start_date` | `string (YYYY-MM-DD)` | Có | Ngày bắt đầu kỳ báo cáo |
  | `end_date` | `string (YYYY-MM-DD)` | Có | Ngày kết thúc kỳ báo cáo |
  | `campaign` | `string` | Không | Lọc 1 Campaign ID cụ thể |
  | `status` | `string` | Không | `Draft` \| `Active` \| `Paused` \| `Completed` |
  | `utm_source` | `string` | Không | Lọc theo `utm_source` (chữ thường) |
  | `utm_medium` | `string` | Không | Lọc theo `utm_medium` (chữ thường) |
  | `team` | `string` | Không | Lọc Team (`EXT-27`, chỉ Manager/Team Manager) |
  | `region` | `string` | Không | Lọc Region (`EXT-27`, chỉ Manager/Team Manager) |

- **Response Schema:**
```json
{
  "filters": {
    "start_date": "2026-12-01",
    "end_date": "2026-12-31",
    "campaign": null,
    "status": null,
    "utm_source": null,
    "utm_medium": null,
    "team": null,
    "region": null
  },
  "currency": "VND",
  "team_filter": { "supported": true, "reason": "" },
  "summary": {
    "campaign_count": 3,
    "total_budget": 30000000.0,
    "total_actual_cost": 25000000.0,
    "total_effective_cost": 25000000.0,
    "total_leads": 120,
    "total_deals": 45,
    "total_orders": 18,
    "total_revenue": 112500000.0,
    "overall_roas": 4.5,
    "overall_roi_percent": 350.0,
    "overall_cpl": 208333.33,
    "overall_cac": 1388888.89
  },
  "rows": [
    {
      "campaign": "camp_hash_01",
      "campaign_name": "Tet Promo 2027",
      "campaign_code": "tet-promo-2027",
      "status": "Active",
      "start_date": "2026-12-01",
      "end_date": "2026-12-31",
      "budget": 15000000.0,
      "actual_cost": 12000000.0,
      "effective_cost": 12000000.0,
      "cost_source": "actual_cost",
      "lead_count": 60,
      "deal_count": 22,
      "won_deal_count": 10,
      "order_count": 10,
      "revenue": 60000000.0,
      "roas": 5.0,
      "roi_percent": 400.0,
      "cpl": 200000.0,
      "cac": 1200000.0
    }
  ]
}
```
- **Lưu ý hiển thị UI:** `cost_source` nhận `"actual_cost"` (khi `base_actual_cost > 0`), `"budget"` (fallback khi `actual_cost == 0` và `budget > 0`), hoặc `"none"` (cả 2 bằng 0 → `roas = null`, `roi_percent = null`, hiển thị `"—"`).

---

## 2. `doublet_crm.api.marketing.get_utm_attribution_report`

Thống kê phễu chuyển đổi & doanh thu theo kênh `utm_source` / `utm_medium`.

- **Method:** `GET` / `POST`
- **Parameters:**
  | Param | Type | Required | Mô tả |
  | --- | --- | --- | --- |
  | `start_date` | `string (YYYY-MM-DD)` | Có | Ngày bắt đầu |
  | `end_date` | `string (YYYY-MM-DD)` | Có | Ngày kết thúc |
  | `group_by` | `string` | Không | `"source_medium"` (mặc định) \| `"utm_source"` \| `"utm_medium"` \| `"source"` |
  | `campaign` | `string` | Không | Lọc theo Campaign ID |
  | `team` | `string` | Không | Lọc Team (`EXT-27`) |
  | `region` | `string` | Không | Lọc Region (`EXT-27`) |

- **Response Schema:**
```json
{
  "filters": {
    "start_date": "2026-12-01",
    "end_date": "2026-12-31",
    "group_by": "source_medium",
    "campaign": null,
    "team": null,
    "region": null
  },
  "currency": "VND",
  "team_filter": { "supported": true, "reason": "" },
  "summary": {
    "total_leads": 120,
    "total_deals": 45,
    "total_orders": 18,
    "total_revenue": 112500000.0,
    "lead_to_order_rate": 15.0
  },
  "rows": [
    {
      "key": "facebook / cpc",
      "utm_source": "facebook",
      "utm_medium": "cpc",
      "lead_count": 50,
      "deal_count": 20,
      "order_count": 9,
      "revenue": 54000000.0,
      "revenue_share_percent": 48.0,
      "lead_to_deal_rate": 40.0,
      "deal_to_order_rate": 45.0,
      "avg_order_value": 6000000.0
    }
  ]
}
```

---

## 3. `doublet_crm.api.marketing.get_customer_journey_report`

Phân tích cơ cấu đơn hàng & doanh thu theo 3 giai đoạn hành trình (`Acquisition`, `Retention`, `Development`) và phân khúc (`Retail`, `Wholesale`).

- **Method:** `GET` / `POST`
- **Parameters:**
  | Param | Type | Required | Mô tả |
  | --- | --- | --- | --- |
  | `start_date` | `string (YYYY-MM-DD)` | Có | Ngày bắt đầu |
  | `end_date` | `string (YYYY-MM-DD)` | Có | Ngày kết thúc |
  | `journey_stage` | `string` | Không | `Acquisition` \| `Retention` \| `Development` |
  | `customer_segment` | `string` | Không | `Retail` \| `Wholesale` |
  | `utm_source` | `string` | Không | Lọc theo `utm_source` |
  | `campaign` | `string` | Không | Lọc theo Campaign ID |
  | `team` | `string` | Không | Lọc Team (`EXT-27`) |
  | `region` | `string` | Không | Lọc Region (`EXT-27`) |

- **Response Schema:**
```json
{
  "filters": {
    "start_date": "2026-12-01",
    "end_date": "2026-12-31",
    "journey_stage": null,
    "customer_segment": null,
    "utm_source": null,
    "campaign": null,
    "team": null,
    "region": null
  },
  "currency": "VND",
  "team_filter": { "supported": true, "reason": "" },
  "summary": {
    "total_orders": 18,
    "total_revenue": 112500000.0,
    "unique_customers": 14,
    "acquisition_orders": 8,
    "retention_orders": 6,
    "development_orders": 4,
    "repeat_order_rate": 55.56
  },
  "stages": [
    {
      "journey_stage": "Acquisition",
      "order_count": 8,
      "unique_customers": 8,
      "revenue": 32000000.0,
      "order_share_percent": 44.44,
      "revenue_share_percent": 28.44,
      "avg_order_value": 4000000.0
    },
    {
      "journey_stage": "Retention",
      "order_count": 6,
      "unique_customers": 5,
      "revenue": 36000000.0,
      "order_share_percent": 33.33,
      "revenue_share_percent": 32.0,
      "avg_order_value": 6000000.0
    },
    {
      "journey_stage": "Development",
      "order_count": 4,
      "unique_customers": 4,
      "revenue": 44500000.0,
      "order_share_percent": 22.22,
      "revenue_share_percent": 39.56,
      "avg_order_value": 11125000.0
    }
  ],
  "by_segment": [
    {
      "customer_segment": "Retail",
      "order_count": 12,
      "revenue": 48000000.0,
      "acquisition_orders": 7,
      "retention_orders": 4,
      "development_orders": 1
    },
    {
      "customer_segment": "Wholesale",
      "order_count": 6,
      "revenue": 64500000.0,
      "acquisition_orders": 1,
      "retention_orders": 2,
      "development_orders": 3
    }
  ],
  "recent_orders": [
    {
      "name": "ORD-00042",
      "order_date": "2026-12-20",
      "customer_type": "COMPANY",
      "company": "comp_01",
      "contact": "cont_01",
      "customer_label": "Cong ty ABC",
      "customer_segment": "Wholesale",
      "journey_stage": "Development",
      "utm_source": "facebook",
      "utm_medium": "cpc",
      "campaign": "camp_hash_01",
      "base_total": 18000000.0
    }
  ]
}
```
*(Ghi chú: `recent_orders` giới hạn tối đa `20` bản ghi mới nhất; `customer_label` chỉ trả tên bản ghi mà caller có quyền đọc, không lộ dữ liệu ngoài quyền.)*
