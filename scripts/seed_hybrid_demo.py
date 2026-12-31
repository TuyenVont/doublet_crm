"""Idempotent Hybrid Demo (B2B + B2C + Multi-Currency) seed script for QA-03.

Usage:
    bench --site doublet.localhost execute doublet_crm.scripts.seed_hybrid_demo.run
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta

import frappe
from frappe.utils import add_days, now_datetime, nowdate
from PIL import Image, ImageDraw, ImageFont

ZALO_KEEP_LEADS = {"ld9aasisjg", "j26jv05gmb"}
ZALO_KEEP_CONTACTS = {"pemnro5p9m"}
ZALO_KEEP_COMPANIES = {"398chr8feq"}
ZALO_KEEP_DEALS = {"b378ueaan9"}
WOO_KEEP_PRODUCTS = {"PRD-00003"}
PRICE_LIST_KEEP = {"Retail", "Wholesale"}


def _ensure_product_image(slug: str, title: str, badge: str, bg_rgb: tuple[int, int, int]) -> str:
    """Create a clean local PNG image under public/files/demo_products/ and return its /files/ URL."""
    rel_dir = os.path.join("public", "files", "demo_products")
    abs_dir = frappe.get_site_path(rel_dir)
    os.makedirs(abs_dir, exist_ok=True)
    filename = f"{slug}.png"
    abs_path = os.path.join(abs_dir, filename)

    width, height = 640, 480
    img = Image.new("RGB", (width, height), bg_rgb)
    draw = ImageDraw.Draw(img)

    # Outer card and accent bar
    draw.rounded_rectangle([28, 28, width - 28, height - 28], radius=24, fill=(255, 255, 255), outline=(226, 232, 240), width=2)
    accent = (max(bg_rgb[0] - 85, 25), max(bg_rgb[1] - 75, 45), max(bg_rgb[2] - 40, 90))
    draw.rounded_rectangle([52, 52, width - 52, 112], radius=14, fill=accent)

    try:
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        font_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    except OSError:
        font_lg = ImageFont.load_default()
        font_md = font_lg
        font_sm = font_lg

    draw.text((74, 72), badge.upper()[:34], fill=(255, 255, 255), font=font_sm)

    # Decorative device graphic
    cx, cy = width // 2, 245
    draw.rounded_rectangle([cx - 110, cy - 68, cx + 110, cy + 68], radius=18, fill=bg_rgb, outline=accent, width=3)
    draw.ellipse([cx - 32, cy - 32, cx + 32, cy + 32], fill=accent)

    # Product title lines
    words = title.split()
    lines = []
    cur = ""
    for w in words:
        test = f"{cur} {w}".strip()
        if len(test) <= 28:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)

    y = 345
    for line in lines[:2]:
        draw.text((64, y), line, fill=(15, 23, 42), font=font_lg)
        y += 34

    draw.text((64, height - 62), f"DoubleT Smart Office • {slug.upper()}", fill=(100, 116, 139), font=font_md)
    img.save(abs_path, format="PNG")
    return f"/files/demo_products/{filename}"


def _cleanup_junk_records() -> dict[str, int]:
    """Delete old test/smoke records while preserving live configs, PRD-00003, and Zalo mock pairs."""
    deleted = {}

    for dt in ("DoubleT Task", "DoubleT Note", "DoubleT Appointment"):
        names = [
            r.name for r in frappe.get_all(dt, fields=["name", "reference_doctype", "reference_docname"] if dt != "DoubleT Note" else ["name", "reference_doctype", "reference_name"])
        ]
        count = 0
        for name in names:
            doc = frappe.get_doc(dt, name)
            ref_dt = getattr(doc, "reference_doctype", None)
            ref_name = getattr(doc, "reference_docname", None) or getattr(doc, "reference_name", None)
            if (ref_dt == "DoubleT Lead" and ref_name in ZALO_KEEP_LEADS) or (ref_dt == "DoubleT Deal" and ref_name in ZALO_KEEP_DEALS):
                continue
            frappe.delete_doc(dt, name, force=True, ignore_permissions=True)
            count += 1
        deleted[dt] = count

    # WooCommerce smoke orders (keep connection & PRD-00003 mapping)
    woo_orders = frappe.get_all("DoubleT WooCommerce Order", pluck="name")
    for name in woo_orders:
        frappe.delete_doc("DoubleT WooCommerce Order", name, force=True, ignore_permissions=True)
    deleted["DoubleT WooCommerce Order"] = len(woo_orders)

    # Orders (reset status to Draft via SQL if needed so delete_doc succeeds cleanly)
    orders = frappe.get_all("DoubleT Order", pluck="name")
    if orders:
        frappe.db.sql("DELETE FROM `tabDoubleT Order Item`")
        frappe.db.sql("DELETE FROM `tabDoubleT Order`")
    deleted["DoubleT Order"] = len(orders)

    # Quotations
    quotes = frappe.get_all("DoubleT Quotation", pluck="name")
    if quotes:
        frappe.db.sql("UPDATE `tabDoubleT Quotation` SET revision_of = NULL")
        frappe.db.sql("DELETE FROM `tabDoubleT Quotation Item`")
        frappe.db.sql("DELETE FROM `tabDoubleT Quotation`")
    deleted["DoubleT Quotation"] = len(quotes)

    # Deals (preserve Zalo mock deal)
    deals = [n for n in frappe.get_all("DoubleT Deal", pluck="name") if n not in ZALO_KEEP_DEALS]
    for name in deals:
        frappe.delete_doc("DoubleT Deal", name, force=True, ignore_permissions=True)
    deleted["DoubleT Deal"] = len(deals)

    # Leads (preserve Zalo mock leads)
    leads = [n for n in frappe.get_all("DoubleT Lead", pluck="name") if n not in ZALO_KEEP_LEADS]
    for name in leads:
        frappe.delete_doc("DoubleT Lead", name, force=True, ignore_permissions=True)
    deleted["DoubleT Lead"] = len(leads)

    # Contacts (preserve Zalo mock contact)
    contacts = [n for n in frappe.get_all("DoubleT Contact", pluck="name") if n not in ZALO_KEEP_CONTACTS]
    for name in contacts:
        frappe.delete_doc("DoubleT Contact", name, force=True, ignore_permissions=True)
    deleted["DoubleT Contact"] = len(contacts)

    # Companies (preserve Zalo mock company)
    companies = [n for n in frappe.get_all("DoubleT Company", pluck="name") if n not in ZALO_KEEP_COMPANIES]
    for name in companies:
        frappe.delete_doc("DoubleT Company", name, force=True, ignore_permissions=True)
    deleted["DoubleT Company"] = len(companies)

    # Campaigns
    campaigns = frappe.get_all("DoubleT Campaign", pluck="name")
    for name in campaigns:
        frappe.delete_doc("DoubleT Campaign", name, force=True, ignore_permissions=True)
    deleted["DoubleT Campaign"] = len(campaigns)

    # Price Lists (keep Retail & Wholesale, clear items to re-seed)
    pls = frappe.get_all("DoubleT Price List", pluck="name")
    pl_del = 0
    for name in pls:
        if name in PRICE_LIST_KEEP:
            doc = frappe.get_doc("DoubleT Price List", name)
            doc.items = []
            doc.currency = "VND"
            doc.is_active = 1
            doc.save(ignore_permissions=True)
        else:
            frappe.delete_doc("DoubleT Price List", name, force=True, ignore_permissions=True)
            pl_del += 1
    deleted["DoubleT Price List"] = pl_del

    # Products (delete Variants first, keep PRD-00003)
    products = frappe.get_all("DoubleT Product", fields=["name", "product_kind"])
    ordered_prods = sorted(products, key=lambda r: 0 if r.product_kind == "Variant" else 1)
    prod_del = 0
    for r in ordered_prods:
        if r.name in WOO_KEEP_PRODUCTS:
            continue
        frappe.delete_doc("DoubleT Product", r.name, force=True, ignore_permissions=True)
        prod_del += 1
    deleted["DoubleT Product"] = prod_del

    # Clear category links on preserved PRD-00003 before deleting old categories
    if frappe.db.exists("DoubleT Product", "PRD-00003"):
        frappe.db.sql("UPDATE `tabDoubleT Product` SET category = NULL WHERE name = 'PRD-00003'")
        child_dt = frappe.get_meta("DoubleT Product").get_field("categories").options
        if child_dt:
            frappe.db.sql(f"DELETE FROM `tab{child_dt}` WHERE parent = 'PRD-00003'")

    # Categories (delete old junk categories)
    cats = frappe.get_all("DoubleT Product Category", pluck="name")
    cat_del = 0
    for name in cats:
        frappe.delete_doc("DoubleT Product Category", name, force=True, ignore_permissions=True)
        cat_del += 1
    deleted["DoubleT Product Category"] = cat_del

    frappe.db.commit()
    return deleted


def _seed_catalog() -> dict[str, str]:
    categories = [
        ("Thiết bị văn phòng", "Máy tính doanh nghiệp, webcam hội nghị và thiết bị làm việc."),
        ("Phụ kiện công nghệ", "Chuột công thái học, bàn phím cơ, đèn màn hình thông minh."),
        ("Giải pháp hội họp B2B", "Màn hình tương tác và bộ thiết bị họp trực tuyến cho phòng họp."),
        ("Nội thất công thái học", "Bàn nâng hạ thông minh, ghế công thái học và combo workstation."),
    ]
    for cat_name, desc in categories:
        if not frappe.db.exists("DoubleT Product Category", cat_name):
            frappe.get_doc({
                "doctype": "DoubleT Product Category",
                "category_name": cat_name,
                "description": desc,
                "is_active": 1,
            }).insert(ignore_permissions=True)

    # Colors per category
    cat_colors = {
        "Thiết bị văn phòng": (224, 242, 254),
        "Phụ kiện công nghệ": (237, 233, 254),
        "Giải pháp hội họp B2B": (220, 252, 231),
        "Nội thất công thái học": (254, 243, 199),
    }

    # Update PRD-00003 (WooCommerce mapped) cleanly without breaking SKU or mapping
    prd3_img = _ensure_product_image("prd-00003-mx-vertical", "Chuột Công Thái Học MX Vertical", "Phụ kiện công nghệ", cat_colors["Phụ kiện công nghệ"])
    prd3 = frappe.get_doc("DoubleT Product", "PRD-00003")
    prd3.product_name = "Chuột Công Thái Học Logitech MX Vertical"
    prd3.category = "Phụ kiện công nghệ"
    prd3.categories = []
    prd3.currency = "VND"
    prd3.price = 2490000
    prd3.image = prd3_img
    prd3.description = "Chuột không dây góc nghiêng 57 độ giảm áp lực cổ tay, hỗ trợ đa thiết bị Bluetooth/USB-C."
    prd3.is_active = 1
    prd3.save(ignore_permissions=True)

    sku_map = {"PRD-00003": prd3.name}

    specs = [
        ("KB-MECH-WL", "Bàn Phím Cơ Không Dây Keychron K8 Pro", "Phụ kiện công nghệ", "Standard", None, [], 2850000, "VND", "Bàn phím cơ QMK/VIA khung nhôm, switch êm cho văn phòng hiện đại."),
        ("CAM-2K-PRO", "Webcam Hội Nghị 2K Tự Động Lấy Nét", "Thiết bị văn phòng", "Standard", None, [], 1950000, "VND", "Webcam độ phân giải 2K QHD tích hợp micro khử ồn kép cho họp online."),
        ("LAMP-SCR-PRO", "Đèn Treo Màn Hình Chống Chói LED Pro", "Phụ kiện công nghệ", "Standard", None, [], 1390000, "VND", "Đèn LED CRI>95 điều chỉnh nhiệt độ màu không gây lóa màn hình."),
        ("CHAIR-ERGO-STD", "Ghế Công Thái Học Tiêu Chuẩn Flexi E1", "Nội thất công thái học", "Standard", None, [], 4650000, "VND", "Ghế lưới thoáng khí, tựa thắt lưng 2 chiều phù hợp làm việc 8h/ngày."),
        ("BOARD-4K-75", "Màn Hình Tương Tác Phòng Họp 4K 75 inch", "Giải pháp hội họp B2B", "Standard", None, [], 42500000, "VND", "Màn hình cảm ứng đa điểm 75 inch tích hợp trình chiếu không dây B2B."),
        ("CONF-AIO-X5", "Bộ Thiết Bị Họp Trực Tuyến All-in-One X5", "Giải pháp hội họp B2B", "Standard", None, [], 28900000, "VND", "Camera 4K AI Auto-Framing kèm loa hội nghị đa hướng cho phòng 12-20 người."),
        ("LAP-BIZ-PRO", "Laptop Doanh Nghiệp UltraBook 14 Pro", "Thiết bị văn phòng", "Standard", None, [], 1250, "USD", "Laptop doanh nhân vỏ hợp kim nhẹ 1.1kg, bảo mật vân tay & pin 14 giờ."),
        ("WS-COMBO-B2B", "Combo Workstation & Bàn Nâng Hạ Thông Minh", "Nội thất công thái học", "Standard", None, [], 24800000, "VND", "Trọn bộ bàn nâng hạ điện tử, ghế ergonomic và tay đỡ màn hình kép."),
        ("DESK-SMART-TPL", "Bàn Nâng Hạ Thông Minh SmartDesk Pro", "Nội thất công thái học", "Template", None, [], 0, "VND", "Bàn nâng hạ 2 động cơ nhớ 4 vị trí chiều cao (nhiều kích thước)."),
        ("DESK-SMART-120", "Bàn Nâng Hạ SmartDesk Pro 120x60cm", "Nội thất công thái học", "Variant", "DESK-SMART-TPL", [("Kích thước", "120x60cm"), ("Màu sắc", "Đen nhám")], 9900000, "VND", "Phiên bản gọn 120x60cm phù hợp góc làm việc tại nhà & văn phòng vừa."),
        ("DESK-SMART-160", "Bàn Nâng Hạ SmartDesk Pro 160x80cm", "Nội thất công thái học", "Variant", "DESK-SMART-TPL", [("Kích thước", "160x80cm"), ("Màu sắc", "Gỗ sồi")], 12500000, "VND", "Phiên bản rộng 160x80cm mặt gỗ sồi tự nhiên cho setup 2-3 màn hình."),
    ]

    for sku, name, cat, kind, tpl_sku, attrs, price, curr, desc in specs:
        img_url = _ensure_product_image(sku.lower(), name, cat, cat_colors[cat])
        doc = frappe.get_doc({
            "doctype": "DoubleT Product",
            "product_name": name,
            "sku": sku,
            "product_kind": kind,
            "category": cat,
            "variant_of": sku_map[tpl_sku] if tpl_sku else None,
            "variant_attributes": [{"attribute_name": k, "attribute_value": v} for k, v in attrs],
            "currency": curr,
            "price": price,
            "image": img_url,
            "description": desc,
            "is_active": 1,
        }).insert(ignore_permissions=True)
        sku_map[sku] = doc.name

    # Populate Retail & Wholesale Price Lists
    retail = frappe.get_doc("DoubleT Price List", "Retail")
    wholesale = frappe.get_doc("DoubleT Price List", "Wholesale")
    for sku, prod_name in sku_map.items():
        pdoc = frappe.get_doc("DoubleT Product", prod_name)
        if pdoc.product_kind == "Template":
            continue
        base_vnd = pdoc.price * 25000 if pdoc.currency == "USD" else pdoc.price
        retail.append("items", {"product": prod_name, "price": round(base_vnd)})
        wholesale.append("items", {"product": prod_name, "price": round(base_vnd * 0.9)})
    retail.save(ignore_permissions=True)
    wholesale.save(ignore_permissions=True)

    return sku_map


def run() -> dict:
    frappe.set_user("Administrator")
    deleted = _cleanup_junk_records()
    sku_map = _seed_catalog()

    today = nowdate()
    now_dt = now_datetime()

    # 1. Campaigns (4)
    camp_specs = [
        ("Ra mắt Giải pháp Văn phòng Hybrid Q4", "hybrid-office-q4", "Active", add_days(today, -60), add_days(today, 30), 45000000, "facebook", "cpc", "hybrid-office-q4"),
        ("Khuyến mãi Thiết bị Làm việc Tại nhà", "wfh-promo-2026", "Active", add_days(today, -35), add_days(today, 25), 20000000, "zalo", "oa_broadcast", "wfh-promo-2026"),
        ("Hội thảo Chuyển đổi số SME 2026", "sme-digital-2026", "Completed", add_days(today, -110), add_days(today, -15), 35000000, "email", "newsletter", "sme-digital-2026"),
        ("Ưu đãi Nâng cấp Phòng họp Thông minh", "smart-meeting-room", "Active", add_days(today, -20), add_days(today, 45), 60000000, "google", "search", "smart-meeting-room"),
    ]
    campaigns = {}
    for cname, code, status, sdate, edate, budget, usrc, umed, ucamp in camp_specs:
        doc = frappe.get_doc({
            "doctype": "DoubleT Campaign",
            "campaign_name": cname,
            "campaign_code": code,
            "status": status,
            "start_date": sdate,
            "end_date": edate,
            "currency": "VND",
            "budget": budget,
            "utm_source": usrc,
            "utm_medium": umed,
            "utm_campaign": ucamp,
            "description": f"Chiến dịch {cname} nhắm phân khúc B2B & B2C Hybrid.",
        }).insert(ignore_permissions=True)
        campaigns[code] = doc.name

    # 2. Companies (5 B2B) & Contacts (8 B2B + 7 B2C)
    owners = ["salesmanager@gmail.com", "salesuser@gmail.com"]
    company_specs = [
        ("Công ty TNHH Giải pháp Số Phương Nam", "Công nghệ thông tin", "123 Nguyễn Đình Chiểu, Quận 3, TP.HCM", "https://phuongnamdigital.vn"),
        ("Công ty CP Kiến trúc & Nội thất Minh Khang", "Kiến trúc - Xây dựng", "45 Lê Văn Lương, Thanh Xuân, Hà Nội", "https://minhkhangarch.vn"),
        ("Công ty TNHH Logistics An Phát", "Vận tải & Kho vận", "88 Điện Biên Phủ, Bình Thạnh, TP.HCM", "https://anphatlogistics.vn"),
        ("Công ty CP Công nghệ Tài chính Việt Tín", "Tài chính - Fintech", "19 Duy Tân, Cầu Giấy, Hà Nội", "https://viettinfin.vn"),
        ("Công ty TNHH Truyền thông Sáng Tạo Á Châu", "Truyền thông & Sự kiện", "210 Hai Bà Trưng, Quận 1, TP.HCM", "https://achaucreative.vn"),
    ]
    companies = []
    for idx, (name, ind, addr, web) in enumerate(company_specs):
        doc = frappe.get_doc({
            "doctype": "DoubleT Company",
            "company_name": name,
            "industry": ind,
            "address": addr,
            "website": web,
            "price_list": "Wholesale" if idx % 2 == 0 else "Retail",
            "owner": owners[idx % 2],
        }).insert(ignore_permissions=True)
        companies.append(doc)

    b2b_contact_specs = [
        (0, "Trần Minh", "Quân", "0903112233", "salesuser@gmail.com", "Giám đốc CNTT"),
        (0, "Nguyễn Thị", "Lan Anh", "0903112244", "lananh.pn@doublet.localhost", "Trưởng phòng Mua hàng"),
        (1, "Lê Hoàng", "Phúc", "0912334455", "phuc.mk@doublet.localhost", "Giám đốc Điều hành"),
        (2, "Phạm Quốc", "Bảo", "0988776655", "bao.ap@doublet.localhost", "Trưởng phòng Hành chính"),
        (2, "Võ Thị", "Thu Hà", "0988776699", "ha.ap@doublet.localhost", "Chuyên viên Thu mua"),
        (3, "Đặng Văn", "Hùng", "0977223344", "salesmanager@gmail.com", "Phó Giám đốc Vận hành"),
        (4, "Huỳnh Ngọc", "Mai", "0933445566", "mai.ac@doublet.localhost", "Quản lý Studio"),
        (4, "Bùi Tuấn", "Kiệt", "0933445577", "kiet.ac@doublet.localhost", "Trưởng nhóm Kỹ thuật"),
    ]
    b2b_contacts = []
    for idx, (c_idx, fn, ln, phone, email, _role) in enumerate(b2b_contact_specs):
        doc = frappe.get_doc({
            "doctype": "DoubleT Contact",
            "first_name": fn,
            "last_name": ln,
            "phone": phone,
            "email": email,
            "company": companies[c_idx].name,
            "contact_owner": owners[idx % 2],
        }).insert(ignore_permissions=True)
        b2b_contacts.append(doc)

    b2c_contact_specs = [
        ("Nguyễn Minh", "Tuấn", "0909100101", "salesuser@gmail.com"),       # Returning customer #1
        ("Phạm Thảo", "Vy", "0909100102", "admin@example.com"),           # Returning customer #2
        ("Lê Gia", "Huy", "0909100103", "giahuy.b2c@doublet.localhost"),
        ("Trần Ngọc", "Hân", "0909100104", "ngochan.b2c@doublet.localhost"),
        ("Đỗ Quang", "Khải", "0909100105", "quangkhai.b2c@doublet.localhost"),
        ("Hoàng Yến", "Nhi", "0909100106", "yennnhi.b2c@doublet.localhost"),
        ("Vũ Đức", "Thịnh", "0909100107", "ducthinh.b2c@doublet.localhost"),
    ]
    b2c_contacts = []
    for idx, (fn, ln, phone, email) in enumerate(b2c_contact_specs):
        doc = frappe.get_doc({
            "doctype": "DoubleT Contact",
            "first_name": fn,
            "last_name": ln,
            "phone": phone,
            "email": email,
            "contact_owner": owners[idx % 2],
        }).insert(ignore_permissions=True)
        b2c_contacts.append(doc)

    # 3. Leads (10)
    lead_specs = [
        ("Ngô Thành", "Đạt", "0918000101", "dat.ngo@doublet.localhost", "Công ty TNHH Kiến trúc Xanh", "Website", "NEW", "hybrid-office-q4"),
        ("Lý Hải", "Yến", "0918000102", "yen.ly@doublet.localhost", None, "Zalo OA", "CONTACTED", "wfh-promo-2026"),
        ("Trương Công", "Danh", "0918000103", "danh.truong@doublet.localhost", "Công ty CP Dược phẩm Tâm An", "Email", "QUALIFIED", "sme-digital-2026"),
        ("Đinh Phương", "Thảo", "0918000104", "thao.dinh@doublet.localhost", None, "Facebook", "NEW", "wfh-promo-2026"),
        ("Phan Anh", "Khoa", "0918000105", "khoa.phan@doublet.localhost", "Công ty TNHH EdTech Việt", "Website", "CONTACTED", "smart-meeting-room"),
        ("Nguyễn Bảo", "Ngọc", "0918000106", "ngoc.nguyen@doublet.localhost", None, "TikTok", "QUALIFIED", "wfh-promo-2026"),
        ("Cao Minh", "Triết", "0918000107", "triet.cao@doublet.localhost", "Công ty CP Cơ khí Tân Tiến", "Referral", "CONVERTED", "hybrid-office-q4"),
        ("Lâm Tuyết", "Mai", "0918000108", "mai.lam@doublet.localhost", None, "WooCommerce", "NEW", "wfh-promo-2026"),
        ("Hồ Nhật", "Nam", "0918000109", "nam.ho@doublet.localhost", "Công ty TNHH Bảo hiểm An Bình", "Cold Call", "CONTACTED", "smart-meeting-room"),
        ("Tạ Quỳnh", "Trang", "0918000110", "trang.ta@doublet.localhost", None, "Zalo OA", "QUALIFIED", "hybrid-office-q4"),
    ]
    from doublet_crm.doublet_crm.doctype.doublet_lead.doublet_lead import convert_lead
    leads = []
    for idx, (fn, ln, phone, email, comp_name, src, status, camp_code) in enumerate(lead_specs):
        doc = frappe.get_doc({
            "doctype": "DoubleT Lead",
            "first_name": fn,
            "last_name": ln,
            "phone": phone,
            "email": email,
            "company_name": comp_name,
            "source": src,
            "status": "QUALIFIED" if status == "CONVERTED" else status,
            "lead_owner": owners[idx % 2],
            "campaign": campaigns[camp_code],
            "utm_source": src.lower().replace(" ", "_"),
            "utm_medium": "paid" if src in ("Facebook", "TikTok") else "organic",
            "utm_campaign": camp_code,
            "notes": f"Khách quan tâm giải pháp thiết bị văn phòng qua kênh {src}.",
        }).insert(ignore_permissions=True)
        if status == "CONVERTED":
            convert_lead(doc.name, create_company=1, company_name=comp_name, create_deal=0)
            doc.reload()
        leads.append(doc)

    # 4. Deals (14 across all Kanban stages)
    # Index 0, 1, 2 will be marked stale (modified 4, 5, 6 days ago) for B13-2
    deal_specs = [
        ("Lắp đặt màn hình tương tác phòng họp Phương Nam", "COMPANY", 0, 0, "Proposal/Quotation", "VND", [("BOARD-4K-75", 1), ("CONF-AIO-X5", 1)], "smart-meeting-room", None, 10, None),
        ("Nâng cấp 12 ghế & bàn thông minh Minh Khang", "COMPANY", 1, 2, "Demo/Making", "VND", [("DESK-SMART-160", 4), ("CHAIR-ERGO-STD", 6)], "hybrid-office-q4", None, 20, None),
        ("Gói phụ kiện làm việc tại nhà cho Gia Huy", "PERSONAL", None, 2, "Negotiation", "VND", [("PRD-00003", 1), ("KB-MECH-WL", 1), ("LAMP-SCR-PRO", 1)], "wfh-promo-2026", None, 7, None),
        ("Trang bị phòng họp chi nhánh An Phát", "COMPANY", 2, 3, "Ready to Close", "VND", [("CONF-AIO-X5", 2), ("CAM-2K-PRO", 4)], "smart-meeting-room", None, 5, None),
        ("Cung cấp 5 Laptop UltraBook Pro cho Việt Tín", "COMPANY", 3, 5, "Qualification", "USD", [("LAP-BIZ-PRO", 5)], "sme-digital-2026", None, 25, None),
        ("Setup góc workstation cá nhân Quang Khải", "PERSONAL", None, 4, "Qualification", "VND", [("DESK-SMART-120", 1), ("CHAIR-ERGO-STD", 1)], "wfh-promo-2026", None, 18, None),
        ("Hệ thống phòng studio Á Châu Media", "COMPANY", 4, 6, "Demo/Making", "VND", [("BOARD-4K-75", 1), ("LAMP-SCR-PRO", 5)], "hybrid-office-q4", None, 15, None),
        ("Báo giá combo workstation cho Phương Nam", "COMPANY", 0, 1, "Proposal/Quotation", "VND", [("WS-COMBO-B2B", 3)], "hybrid-office-q4", None, 12, None),
        # Won deals spread over last 3-4 months
        ("Hợp đồng phòng họp thông minh An Phát (Q3)", "COMPANY", 2, 4, "Won", "VND", [("BOARD-4K-75", 1), ("CONF-AIO-X5", 1)], "sme-digital-2026", add_days(today, -88), 0, None),
        ("Trang bị 8 bàn SmartDesk cho Việt Tín", "COMPANY", 3, 5, "Won", "VND", [("DESK-SMART-160", 4), ("DESK-SMART-120", 4)], "hybrid-office-q4", add_days(today, -54), 0, None),
        ("Đơn hàng thiết bị B2B Á Châu Media", "COMPANY", 4, 7, "Won", "USD", [("LAP-BIZ-PRO", 3)], "smart-meeting-room", add_days(today, -24), 0, None),
        ("Gói phụ kiện công thái học Minh Tuấn", "PERSONAL", None, 0, "Won", "VND", [("CHAIR-ERGO-STD", 2), ("PRD-00003", 2)], "wfh-promo-2026", add_days(today, -5), 0, None),
        # Lost deals
        ("Dự án thay mới 20 màn hình hội họp (tạm hoãn)", "COMPANY", 1, 2, "LOST", "VND", [("BOARD-4K-75", 2)], "smart-meeting-room", None, -10, "Khách hàng lùi ngân sách sang quý sau"),
        ("Combo bàn nâng hạ cho Yến Nhi", "PERSONAL", None, 5, "LOST", "VND", [("DESK-SMART-120", 1)], "wfh-promo-2026", None, -4, "Chọn nhà cung cấp gần khu vực"),
    ]
    deals = []
    for idx, (title, dtype, comp_idx, cont_idx, stage, curr, prod_list, camp_code, won_on, exp_delta, lost_reason) in enumerate(deal_specs):
        contact = b2b_contacts[cont_idx] if dtype == "COMPANY" else b2c_contacts[cont_idx]
        company = companies[comp_idx].name if dtype == "COMPANY" else None
        doc_dict = {
            "doctype": "DoubleT Deal",
            "deal_title": title,
            "deal_type": dtype,
            "company": company,
            "contact": contact.name,
            "stage": stage,
            "currency": curr,
            "deal_owner": owners[idx % 2],
            "campaign": campaigns[camp_code],
            "expected_close_date": add_days(today, exp_delta),
            "interested_products": [{"product": sku_map[s], "quantity": q} for s, q in prod_list],
        }
        if stage == "Won" and won_on:
            doc_dict["won_on"] = won_on
        if stage == "LOST" and lost_reason:
            doc_dict["lost_reason"] = lost_reason
        doc = frappe.get_doc(doc_dict).insert(ignore_permissions=True)
        deals.append(doc)

    # Backdate creation/modified for Won deals & 3 stale open deals
    for deal_idx, days_back in ((0, 4), (1, 5), (2, 6)):
        stale_ts = (now_dt - timedelta(days=days_back)).strftime("%Y-%m-%d %H:%M:%S")
        frappe.db.sql("UPDATE `tabDoubleT Deal` SET modified = %s WHERE name = %s", (stale_ts, deals[deal_idx].name))
    for deal_idx, days_back in ((8, 92), (9, 58), (10, 28), (11, 8)):
        c_ts = (now_dt - timedelta(days=days_back)).strftime("%Y-%m-%d %H:%M:%S")
        frappe.db.sql("UPDATE `tabDoubleT Deal` SET creation = %s, won_on = %s WHERE name = %s", (c_ts, add_days(today, -days_back + 3), deals[deal_idx].name))

    # 5. Quotations (7 total: Draft, Sent expiring tomorrow & +2 days, Rejected + Revision NEW-01, Accepted VND & USD)
    def make_quote(deal_doc, status, valid_days, q_days, curr, items_spec, revision_of=None, discount_pct=0):
        if revision_of:
            from doublet_crm.doublet_crm.doctype.doublet_quotation.doublet_quotation import create_revision
            rev_res = create_revision(revision_of)
            rev_name = rev_res["name"] if isinstance(rev_res, dict) else rev_res
            q = frappe.get_doc("DoubleT Quotation", rev_name)
            q.quotation_date = add_days(today, q_days)
            q.valid_until = add_days(today, valid_days)
            q.currency = curr
            q.items = []
            for s, qty in items_spec:
                q.append("items", {"product": sku_map[s], "quantity": qty, "discount_type": "Percentage", "discount_percent": discount_pct})
            q.save(ignore_permissions=True)
        else:
            q = frappe.get_doc({
                "doctype": "DoubleT Quotation",
                "deal": deal_doc.name,
                "customer_type": deal_doc.deal_type,
                "company": deal_doc.company,
                "contact": deal_doc.contact,
                "quotation_date": add_days(today, q_days),
                "valid_until": add_days(today, valid_days),
                "currency": curr,
                "status": "Draft",
                "terms": "Bảo hành chính hãng 24 tháng. Giao hàng & lắp đặt miễn phí nội thành.",
                "items": [
                    {"product": sku_map[s], "quantity": qty, "discount_type": "Percentage", "discount_percent": discount_pct}
                    for s, qty in items_spec
                ],
            }).insert(ignore_permissions=True)
        if status != "Draft":
            if q.approval_status in ("Required", "Pending"):
                from doublet_crm.doublet_crm.doctype.doublet_quotation.doublet_quotation import (
                    approve_discount,
                    request_discount_approval,
                )
                request_discount_approval(q.name)
                frappe.set_user("salesmanager@gmail.com")
                approve_discount(q.name)
                frappe.set_user("Administrator")
                q.reload()
            if status in ("Accepted", "Rejected"):
                q.status = "Sent"
                q.save(ignore_permissions=True)
            q.status = status
            q.save(ignore_permissions=True)
        return q

    q_expiring_1 = make_quote(deals[0], "Sent", 1, -12, "VND", [("BOARD-4K-75", 1), ("CONF-AIO-X5", 1)], discount_pct=5)
    q_expiring_2 = make_quote(deals[2], "Sent", 2, -8, "VND", [("PRD-00003", 1), ("KB-MECH-WL", 1), ("LAMP-SCR-PRO", 1)], discount_pct=0)
    q_rejected_orig = make_quote(deals[3], "Rejected", 10, -15, "VND", [("CONF-AIO-X5", 2), ("CAM-2K-PRO", 4)], discount_pct=0)
    q_revision_accepted = make_quote(deals[3], "Accepted", 15, -10, "VND", [("CONF-AIO-X5", 2), ("CAM-2K-PRO", 4)], revision_of=q_rejected_orig.name, discount_pct=5)
    q_accepted_b2b_1 = make_quote(deals[8], "Accepted", -60, -90, "VND", [("BOARD-4K-75", 1), ("CONF-AIO-X5", 1)], discount_pct=5)
    q_accepted_usd = make_quote(deals[10], "Accepted", -10, -26, "USD", [("LAP-BIZ-PRO", 3)], discount_pct=0)
    q_draft = make_quote(deals[7], "Draft", 20, -1, "VND", [("WS-COMBO-B2B", 3)], discount_pct=0)
    quotations = [q_expiring_1, q_expiring_2, q_rejected_orig, q_revision_accepted, q_accepted_b2b_1, q_accepted_usd, q_draft]

    # 6. Orders (9 total: B2B from Accepted quotes + B2C WooCommerce, VND + 2 USD, 2 Returning B2C customers, 2 eligible for B13-2 > 7 days)
    woo_conn = frappe.db.get_value("DoubleT WooCommerce Connection", {}, "name")
    woo_seq = [1000]

    def make_order(contact_doc, company_name, cust_type, order_date, status, curr, source, items_spec, quote_doc=None, deal_doc=None):
        if quote_doc:
            from doublet_crm.doublet_crm.doctype.doublet_order.doublet_order import create_order_from_quotation
            res = create_order_from_quotation(quote_doc.name)
            ord_name = res["name"] if isinstance(res, dict) else res
            o = frappe.get_doc("DoubleT Order", ord_name)
            o.order_date = order_date
            o.save(ignore_permissions=True)
        else:
            from doublet_crm.currency import convert_amount
            order_items = []
            for s, qty, disc in items_spec:
                pdoc = frappe.get_doc("DoubleT Product", sku_map[s])
                unit_p, _r = convert_amount(pdoc.price or 0, pdoc.currency or "VND", curr)
                order_items.append({"product": sku_map[s], "quantity": qty, "unit_price": float(unit_p), "discount_type": "Percentage", "discount_percent": disc})
            extra = {}
            if source == "WooCommerce" and woo_conn:
                woo_seq[0] += 1
                extra["woocommerce_connection"] = woo_conn
                extra["external_order_id"] = f"DEMO-WC-{woo_seq[0]}"
            o = frappe.get_doc({
                "doctype": "DoubleT Order",
                "customer_type": cust_type,
                "company": company_name,
                "contact": contact_doc.name,
                "deal": deal_doc.name if deal_doc else None,
                "order_date": order_date,
                "currency": curr,
                "status": "Draft",
                "order_source": source,
                "billing_name": f"{contact_doc.first_name} {contact_doc.last_name or ''}".strip(),
                "billing_email": contact_doc.email,
                "billing_phone": contact_doc.phone,
                "items": order_items,
                **extra,
            }).insert(ignore_permissions=True)
        if status in ("Confirmed", "Completed"):
            o.status = "Confirmed"
            o.save(ignore_permissions=True)
            if status == "Completed":
                o.status = "Completed"
                o.save(ignore_permissions=True)
        return o

    orders = [
        # B2B orders spread across 3-4 months
        make_order(b2b_contacts[4], companies[2].name, "COMPANY", add_days(today, -86), "Completed", "VND", "Manual", [("BOARD-4K-75", 1, 5), ("CONF-AIO-X5", 1, 5)], quote_doc=q_accepted_b2b_1),
        make_order(b2b_contacts[5], companies[3].name, "COMPANY", add_days(today, -52), "Completed", "VND", "Manual", [("DESK-SMART-160", 4, 0), ("DESK-SMART-120", 4, 0)], deal_doc=deals[9]),
        make_order(b2b_contacts[7], companies[4].name, "COMPANY", add_days(today, -22), "Completed", "USD", "Manual", [("LAP-BIZ-PRO", 3, 0)], quote_doc=q_accepted_usd),
        make_order(b2b_contacts[3], companies[2].name, "COMPANY", add_days(today, -8), "Confirmed", "VND", "Manual", [("CONF-AIO-X5", 2, 5), ("CAM-2K-PRO", 4, 5)], quote_doc=q_revision_accepted),
        # B2C Returning Customer #1 (Nguyễn Minh Tuấn - email salesuser@gmail.com) -> 2 orders, 1 is 10 days old (B13-2)
        make_order(b2c_contacts[0], None, "PERSONAL", add_days(today, -40), "Completed", "VND", "WooCommerce", [("PRD-00003", 1, 0), ("LAMP-SCR-PRO", 1, 0)]),
        make_order(b2c_contacts[0], None, "PERSONAL", add_days(today, -10), "Completed", "VND", "WooCommerce", [("CHAIR-ERGO-STD", 2, 0), ("PRD-00003", 1, 0)], deal_doc=deals[11]),
        # B2C Returning Customer #2 (Phạm Thảo Vy - email admin@example.com) -> 2 orders, 1 is 9 days old (B13-2)
        make_order(b2c_contacts[1], None, "PERSONAL", add_days(today, -32), "Completed", "VND", "WooCommerce", [("KB-MECH-WL", 1, 0), ("CAM-2K-PRO", 1, 0)]),
        make_order(b2c_contacts[1], None, "PERSONAL", add_days(today, -9), "Confirmed", "VND", "WooCommerce", [("DESK-SMART-120", 1, 0)]),
        # 1 USD B2C/B2B Woo order this week
        make_order(b2c_contacts[6], None, "PERSONAL", add_days(today, -2), "Completed", "USD", "WooCommerce", [("LAP-BIZ-PRO", 1, 0)]),
    ]

    # 7. Tasks (12 total, 4 overdue open tasks on open deals for EXT-34)
    task_specs = [
        ("Gửi lại bảng thông số kỹ thuật màn hình 75 inch", "Todo", "High", -3, deals[0].name, "DoubleT Deal", owners[0]),
        ("Xác nhận lịch khảo sát phòng họp Minh Khang", "In Progress", "Urgent", -2, deals[1].name, "DoubleT Deal", owners[1]),
        ("Chốt phương án giảm giá combo cho Gia Huy", "Todo", "High", -4, deals[2].name, "DoubleT Deal", owners[0]),
        ("Kiểm tra tồn kho 5 Laptop UltraBook Pro", "Todo", "Medium", -1, deals[4].name, "DoubleT Deal", owners[1]),
        ("Chuẩn bị hợp đồng nguyên tắc An Phát", "In Progress", "High", 2, deals[3].name, "DoubleT Deal", owners[0]),
        ("Gửi catalog nội thất công thái học", "Backlog", "Low", 5, deals[5].name, "DoubleT Deal", owners[1]),
        ("Demo giải pháp ánh sáng Studio Á Châu", "Todo", "Medium", 3, deals[6].name, "DoubleT Deal", owners[0]),
        ("Tư vấn cấu hình bàn nâng hạ qua Zalo", "In Progress", "Medium", 1, leads[1].name, "DoubleT Lead", owners[1]),
        ("Gọi xác nhận nhu cầu phòng họp Tâm An", "Done", "High", -5, leads[2].name, "DoubleT Lead", owners[0]),
        ("Gửi hướng dẫn bảo quản ghế lưới E1", "Done", "Low", -3, b2c_contacts[0].name, "DoubleT Contact", owners[1]),
        ("Cập nhật đầu mối thu mua mới Phương Nam", "Backlog", "Medium", 6, companies[0].name, "DoubleT Company", owners[0]),
        ("Đối soát biên bản nghiệm thu Việt Tín", "Done", "Medium", -10, companies[3].name, "DoubleT Company", owners[1]),
    ]
    for title, status, prio, due_delta, ref_name, ref_dt, assignee in task_specs:
        due_str = (now_dt + timedelta(days=due_delta)).strftime("%Y-%m-%d 17:00:00")
        frappe.get_doc({
            "doctype": "DoubleT Task",
            "title": title,
            "description": f"Công việc chăm sóc khách hàng: {title}.",
            "status": status,
            "priority": prio,
            "due_date": due_str,
            "assigned_to": assignee,
            "reference_doctype": ref_dt,
            "reference_docname": ref_name,
        }).insert(ignore_permissions=True)

    # 8. Notes (5) & Appointments (4)
    note_specs = [
        ("Yêu cầu kỹ thuật phòng họp Phương Nam", "Khách hàng cần tích hợp trình chiếu không dây cho cả MacBook và Windows.", "DoubleT Deal", deals[0].name),
        ("Ghi chú lịch sử mua hàng Minh Tuấn", "Khách hàng quay lại lần 2, ưu tiên giao hàng buổi sáng trước 11h.", "DoubleT Contact", b2c_contacts[0].name),
        ("Thỏa thuận chiết khấu đại lý B2B", "Áp dụng bảng giá Wholesale khi đơn hàng từ 3 bộ thiết bị trở lên.", "DoubleT Company", companies[0].name),
        ("Phản hồi sau demo sản phẩm X5", "Ban giám đốc An Phát đánh giá cao chất lượng micro đa hướng.", "DoubleT Deal", deals[3].name),
        ("Lưu ý bảo hành bàn SmartDesk", "Hỗ trợ kỹ thuật lắp đặt tận nơi tại TP.HCM & Hà Nội.", "DoubleT Contact", b2c_contacts[1].name),
    ]
    for title, content, ref_dt, ref_name in note_specs:
        frappe.get_doc({
            "doctype": "DoubleT Note",
            "title": title,
            "content": f"<p>{content}</p>",
            "reference_doctype": ref_dt,
            "reference_name": ref_name,
        }).insert(ignore_permissions=True)

    appt_specs = [
        ("Demo trực tiếp Màn hình 75 inch tại Phương Nam", 2, "Scheduled", "In Person", "123 Nguyễn Đình Chiểu, Q.3, TP.HCM", "DoubleT Deal", deals[0].name, owners[0]),
        ("Họp online chốt cấu hình Studio Á Châu", 3, "Scheduled", "Video", "Google Meet", "DoubleT Deal", deals[6].name, owners[1]),
        ("Ký kết hợp đồng phòng họp An Phát", -1, "Completed", "In Person", "88 Điện Biên Phủ, Bình Thạnh, TP.HCM", "DoubleT Deal", deals[3].name, owners[0]),
        ("Tư vấn setup góc làm việc tại nhà", 1, "Scheduled", "Phone", "Điện thoại", "DoubleT Contact", b2c_contacts[0].name, owners[1]),
    ]
    for title, day_delta, status, mtype, loc, ref_dt, ref_name, assignee in appt_specs:
        start_dt = (now_dt + timedelta(days=day_delta)).replace(hour=10, minute=0, second=0, microsecond=0)
        end_dt = start_dt + timedelta(hours=1)
        frappe.get_doc({
            "doctype": "DoubleT Appointment",
            "title": title,
            "status": status,
            "meeting_type": mtype,
            "location": loc,
            "starts_on": start_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "ends_on": end_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "assigned_to": assignee,
            "reference_doctype": ref_dt,
            "reference_docname": ref_name,
        }).insert(ignore_permissions=True)

    frappe.db.commit()

    return {
        "deleted": deleted,
        "created": {
            "categories": 4,
            "products": len(sku_map),
            "campaigns": len(campaigns),
            "companies": len(companies),
            "b2b_contacts": len(b2b_contacts),
            "b2c_contacts": len(b2c_contacts),
            "leads": len(leads),
            "deals": len(deals),
            "quotations": len(quotations),
            "orders": len(orders),
            "tasks": len(task_specs),
            "notes": len(note_specs),
            "appointments": len(appt_specs),
        },
        "sample_b2b_contact": b2b_contacts[0].name,
        "sample_b2c_returning_contact": b2c_contacts[0].name,
    }


if __name__ == "__main__":
    import json
    frappe.init(site="doublet.localhost", sites_path="/home/frappe/frappe-bench/sites")
    frappe.connect()
    print(json.dumps(run(), indent=2, ensure_ascii=False))
