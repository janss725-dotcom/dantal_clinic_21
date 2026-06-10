# modules/treatment_plan.py
# =====================================================
# Treatment Plan Page
# Dental Chart + Tooth Management + Billing + A5 Print
# Connected with EMR Finance Tab through patient_tooth_invoices
# =====================================================

import streamlit as st
import pandas as pd
import streamlit.components.v1 as components
from datetime import date

try:
    from modules.database import get_connection
except Exception:
    try:
        from .database import get_connection
    except Exception:
        from database import get_connection


# =====================================================
# CONFIG
# =====================================================

UPPER_TEETH = list(range(1, 17))
LOWER_TEETH = list(range(32, 16, -1))

PRIMARY_UPPER_TEETH = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J"]
PRIMARY_LOWER_TEETH = ["T", "S", "R", "Q", "P", "O", "N", "M", "L", "K"]

ALL_PERMANENT_TEETH = [str(i) for i in range(1, 33)]
ALL_PRIMARY_TEETH = [
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J",
    "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T"
]

TOOTH_STATUS_OPTIONS = [
    "سالم",
    "خرابی دندان",
    "دندان گم‌شده",
    "عصب‌کشی",
    "روکش",
    "پرکاری",
    "ایمپلنت",
    "ضرورت کشیدن",
    "در جریان تداوی",
]

STATUS_COLOR_MAP = {
    "سالم": "#52B45A",
    "خرابی دندان": "#E74C3C",
    "دندان گم‌شده": "#95A5A6",
    "عصب‌کشی": "#F1C40F",
    "روکش": "#8E44AD",
    "پرکاری": "#3498DB",
    "ایمپلنت": "#16A085",
    "ضرورت کشیدن": "#C0392B",
    "در جریان تداوی": "#E67E22",
}

STANDARD_DENTAL_PROBLEMS = [
    "سالم",
    "کرم‌خوردگی / خرابی",
    "سوراخ دندان",
    "درد دندان",
    "حساسیت",
    "شکستگی / ترک",
    "دندان گم‌شده",
    "دندان نهفته",
    "عقب‌نشینی بیره",
    "مشکل بیره",
    "آبسه / عفونت",
    "التهاب عصب دندان",
    "ضرورت عصب‌کشی",
    "مشکل پرکاری قبلی",
    "مشکل روکش",
    "ضرورت ایمپلنت",
    "ضرورت کشیدن دندان",
    "لقی دندان",
    "ساییدگی دندان",
    "تغییر رنگ دندان",
]

STANDARD_TREATMENT_PLANS = [
    "فقط معاینه و پیگیری",
    "فلوراید تراپی",
    "پرکاری دندان",
    "ترمیم کامپوزیت",
    "جرم‌گیری و پاک‌کاری",
    "پاک‌کاری عمیق بیره",
    "عصب‌کشی",
    "پست و کور",
    "گذاشتن روکش",
    "بریج دندان",
    "ایمپلنت",
    "کشیدن دندان",
    "کشیدن جراحی",
    "تخلیه آبسه",
    "تداوی با آنتی‌بیوتیک",
    "کنترول درد",
    "ترمیم موقت",
    "ارجاع به متخصص",
    "قرار ملاقات بعدی",
]

PROBLEM_SEVERITY_OPTIONS = ["خفیف", "متوسط", "شدید", "عاجل"]
TREATMENT_PRIORITY_OPTIONS = ["عادی", "به‌زودی", "فوری", "عاجل"]
TREATMENT_STATUS_OPTIONS = ["پلان‌شده", "در جریان", "تکمیل‌شده", "متوقف", "لغو‌شده"]
PAYMENT_METHOD_OPTIONS = ["نقدی", "کارت", "حواله بانکی", "بیمه", "پرداخت آنلاین", "ترکیبی"]
PAYMENT_STATUS_OPTIONS = ["خودکار", "پرداخت‌نشده", "قسمتی پرداخت‌شده", "پرداخت‌شده", "برگشت داده‌شده", "لغو‌شده"]


# =====================================================
# UI STYLE - NO VISUAL CHART CHANGE
# فقط ظاهر کادرها، دکمه‌ها، فرم‌ها، متریک‌ها و جدول‌ها را بهتر می‌کند.
# تابع render_dental_chart و شکل تصویری چارت دندان تغییر داده نشده است.
# =====================================================

def inject_treatment_ui_styles():
    st.markdown("""
    <style>
        /* ===============================
           GLOBAL LAYOUT
        =============================== */
        .block-container {
            padding-top: 1rem !important;
            padding-bottom: 2rem !important;
            max-width: 1480px !important;
        }

        html, body, [class*="css"] {
            font-family: Tahoma, Arial, sans-serif !important;
        }

        /* ===============================
           HEADER / SECTION CARDS
        =============================== */
        .tp-header-card {
            direction: rtl;
            text-align: center;
            background: linear-gradient(135deg, #0A0F1F, #0E1629);
            border: 2px solid #00C8FF;
            border-radius: 24px;
            padding: 20px 24px;
            margin-bottom: 20px;
            box-shadow: 0 10px 26px rgba(0, 200, 255, 0.16);
        }

        .tp-header-card h2 {
            color: #FFFFFF;
            margin: 0;
            font-size: 24px !important;
            font-weight: 800 !important;
            line-height: 1.35 !important;
            text-shadow: 0 0 10px rgba(0, 200, 255, 0.60);
        }

        .tp-header-card p {
            color: #A7C7FF;
            margin: 8px 0 0 0;
            font-size: 12px !important;
            font-weight: 500 !important;
            line-height: 1.6 !important;
        }

        .tp-section-card {
            direction: rtl;
            text-align: center;
            background: linear-gradient(135deg, #101A30, #0E1629);
            border: 1.5px solid rgba(0, 200, 255, 0.70);
            border-radius: 20px;
            padding: 14px 18px;
            margin: 16px 0 14px 0;
            box-shadow: 0 7px 22px rgba(0, 200, 255, 0.11);
        }

        .tp-section-card h3 {
            color: #FFFFFF;
            margin: 0;
            font-size: 18px !important;
            font-weight: 800 !important;
            line-height: 1.35 !important;
        }

        .tp-section-card p {
            color: #BFD7FF;
            margin: 6px 0 0 0;
            font-size: 12px !important;
            font-weight: 500 !important;
            line-height: 1.5 !important;
        }

        .tp-patient-card {
            direction: rtl;
            text-align: right;
            background: linear-gradient(135deg, #141E36, #0E1629);
            border: 1.5px solid rgba(0, 200, 255, 0.42);
            border-radius: 18px;
            padding: 14px 18px;
            margin: 14px 0 18px 0;
            box-shadow: 0 7px 20px rgba(0,0,0,0.20);
        }

        .tp-patient-title {
            color: #FFFFFF;
            font-size: 17px !important;
            font-weight: 800 !important;
            margin-bottom: 8px;
            line-height: 1.4 !important;
        }

        .tp-patient-meta {
            display: flex;
            gap: 14px;
            flex-wrap: wrap;
            color: #D4E6F1;
            font-size: 12px !important;
            line-height: 1.6 !important;
        }

        .tp-patient-meta strong {
            color: #00C8FF;
            font-weight: 700 !important;
        }

        .tp-selected-tooth {
            direction: rtl;
            text-align: center;
            background: linear-gradient(135deg, #0066FF, #00C8FF);
            color: #07101F;
            border-radius: 16px;
            padding: 11px 15px;
            font-size: 14px !important;
            font-weight: 800 !important;
            margin: 14px 0;
            box-shadow: 0 0 16px rgba(0,200,255,0.30);
        }

        .tp-soft-box {
            direction: rtl;
            text-align: right;
            background: #0F172A;
            border: 1px solid rgba(0, 200, 255, 0.25);
            border-radius: 16px;
            padding: 14px;
            margin-bottom: 14px;
            box-shadow: 0 5px 16px rgba(0,0,0,0.18);
            font-size: 12px !important;
        }

        .tp-mini-pill {
            display: inline-block;
            padding: 5px 9px;
            border-radius: 999px;
            background: rgba(0,200,255,0.12);
            border: 1px solid rgba(0,200,255,0.32);
            color: #DDF3FF;
            font-size: 11px !important;
            font-weight: 700 !important;
            margin: 3px;
        }

        /* ===============================
           STREAMLIT BUTTONS
        =============================== */
        div.stButton > button {
            min-height: 38px !important;
            border-radius: 11px !important;
            border: 1px solid rgba(0, 200, 255, 0.52) !important;
            background: linear-gradient(135deg, #14213D, #0E1629) !important;
            color: #DDF3FF !important;
            font-weight: 700 !important;
            font-size: 12px !important;
            transition: all 0.18s ease !important;
            box-shadow: 0 4px 12px rgba(0,0,0,0.20) !important;
        }

        div.stButton > button:hover {
            transform: translateY(-1px) !important;
            background: linear-gradient(135deg, #0066FF, #00C8FF) !important;
            color: #07101F !important;
            border-color: #FFFFFF !important;
            box-shadow: 0 0 16px rgba(0,200,255,0.42) !important;
        }

        div.stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #00C8FF, #0066FF) !important;
            color: #07101F !important;
            border: none !important;
            font-weight: 800 !important;
        }

        /* ===============================
           INPUTS / SELECTS / LABELS
        =============================== */
        div[data-testid="stTextInput"] input,
        div[data-testid="stNumberInput"] input,
        div[data-testid="stTextArea"] textarea {
            background: #0F172A !important;
            color: #FFFFFF !important;
            border: 1px solid rgba(0, 200, 255, 0.35) !important;
            border-radius: 11px !important;
            font-size: 12px !important;
        }

        div[data-testid="stTextArea"] textarea {
            min-height: 84px !important;
        }

        div[data-baseweb="select"] > div {
            background: #0F172A !important;
            border: 1px solid rgba(0, 200, 255, 0.35) !important;
            border-radius: 11px !important;
            color: #FFFFFF !important;
            font-size: 12px !important;
            min-height: 40px !important;
        }

        label, .stMarkdown, .stCaption {
            color: #D4E6F1 !important;
            font-size: 12px !important;
        }

        /* ===============================
           METRIC CARDS - SMALLER NUMBERS
        =============================== */
        [data-testid="stMetric"] {
            background: linear-gradient(135deg, #141E36, #0E1629);
            border: 1.5px solid rgba(0, 200, 255, 0.35);
            padding: 12px 14px !important;
            border-radius: 16px;
            box-shadow: 0 6px 16px rgba(0,0,0,0.20);
            min-height: 92px !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            overflow: hidden !important;
        }

        [data-testid="stMetricLabel"] {
            color: #7FBAFF !important;
            font-weight: 700 !important;
            font-size: 11px !important;
            line-height: 1.3 !important;
            margin-bottom: 6px !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
        }

        [data-testid="stMetricLabel"] div {
            font-size: 11px !important;
            line-height: 1.3 !important;
        }

        [data-testid="stMetricValue"] {
            color: #FFFFFF !important;
            font-weight: 800 !important;
            font-size: 1.20rem !important;
            line-height: 1.15 !important;
            text-shadow: 0 0 8px rgba(0, 200, 255, 0.30);
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            max-width: 100% !important;
        }

        [data-testid="stMetricValue"] div {
            color: #FFFFFF !important;
            font-weight: 800 !important;
            font-size: 1.20rem !important;
            line-height: 1.15 !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            max-width: 100% !important;
        }

        [data-testid="stMetricDelta"] {
            font-size: 10px !important;
        }

        /* ===============================
           DATAFRAME / ALERTS / RADIO / HR
        =============================== */
        [data-testid="stDataFrame"] {
            border: 1px solid rgba(0, 200, 255, 0.25);
            border-radius: 14px;
            overflow: hidden;
            box-shadow: 0 7px 20px rgba(0,0,0,0.18);
            font-size: 12px !important;
        }

        div[data-testid="stAlert"] {
            border-radius: 13px !important;
            border: 1px solid rgba(255,255,255,0.16) !important;
            font-size: 12px !important;
        }

        div[role="radiogroup"] {
            background: #0F172A;
            border: 1px solid rgba(0, 200, 255, 0.25);
            border-radius: 13px;
            padding: 8px 10px;
            font-size: 12px !important;
        }

        hr {
            border: none !important;
            height: 1px !important;
            background: linear-gradient(90deg, transparent, rgba(0,200,255,0.55), transparent) !important;
            margin: 22px 0 !important;
        }

        @media (max-width: 900px) {
            [data-testid="stMetricValue"],
            [data-testid="stMetricValue"] div {
                font-size: 1.05rem !important;
            }

            .tp-header-card h2 {
                font-size: 20px !important;
            }

            .tp-section-card h3 {
                font-size: 16px !important;
            }
        }
    </style>
    """, unsafe_allow_html=True)


def section_card(title, subtitle=""):
    st.markdown(f"""
    <div class="tp-section-card">
        <h3>{title}</h3>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


def afg(value):
    try:
        return f"{float(value or 0):,.2f}"
    except Exception:
        return "0.00"


# =====================================================
# HELPERS
# =====================================================

def get_tooth_type_from_code(tooth_code):
    tooth_code = str(tooth_code).strip().upper()
    return "دایمی" if tooth_code.isdigit() else "شیری"


def safe_status(value):
    if value in TOOTH_STATUS_OPTIONS:
        return value
    return "سالم"


def safe_option(value, options, default_value):
    if value in options:
        return value
    return default_value


def safe_html_text(value):
    value = "" if value is None else str(value)
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#039;")
    )


def get_existing_multiselect_values(text_value, options):
    if not text_value:
        return []
    items = [item.strip() for item in str(text_value).split(",") if item.strip()]
    return [item for item in items if item in options]


def rerun_app():
    try:
        st.rerun()
    except Exception:
        st.experimental_rerun()


def calculate_invoice_amounts(
    treatment_cost=0,
    material_cost=0,
    lab_cost=0,
    discount=0,
    tax=0,
    paid_amount=0,
):
    treatment_cost = float(treatment_cost or 0)
    material_cost = float(material_cost or 0)
    lab_cost = float(lab_cost or 0)
    discount = float(discount or 0)
    tax = float(tax or 0)
    paid_amount = float(paid_amount or 0)

    subtotal = treatment_cost + material_cost + lab_cost
    total_amount = max(subtotal - discount + tax, 0)
    balance = max(total_amount - paid_amount, 0)

    if paid_amount <= 0:
        payment_status = "پرداخت‌نشده"
    elif paid_amount < total_amount:
        payment_status = "قسمتی پرداخت‌شده"
    else:
        payment_status = "پرداخت‌شده"

    return {
        "subtotal": subtotal,
        "total_amount": total_amount,
        "paid_amount": paid_amount,
        "balance": balance,
        "payment_status": payment_status,
    }



def parse_tooth_codes_for_treatment_plan(tooth_text):
    """
    شماره‌های دندان را از متن می‌گیرد.
    قابل قبول:
    14
    14, 26
    14 26 31
    A, B, K
    """
    if not tooth_text:
        return []

    raw = str(tooth_text).upper()
    for ch in ["،", "/", "|", "-", "_", "\n", "\t", ";"]:
        raw = raw.replace(ch, ",")

    parts = []
    for block in raw.split(","):
        for item in block.split():
            item = item.strip().upper()
            if item:
                parts.append(item)

    valid_codes = []
    seen = set()
    primary_codes = set(list("ABCDEFGHIJKLMNOPQRST"))

    for item in parts:
        cleaned = "".join([c for c in item if c.isalnum()]).upper()
        if not cleaned:
            continue

        if cleaned.isdigit():
            number = int(cleaned)
            if 1 <= number <= 32:
                cleaned = str(number)
            else:
                continue
        elif cleaned not in primary_codes:
            continue

        if cleaned not in seen:
            valid_codes.append(cleaned)
            seen.add(cleaned)

    return valid_codes


def get_patient_field_from_dict(row_dict, keys, default=""):
    for key in keys:
        if key in row_dict and row_dict.get(key) not in [None, "", "None"]:
            return row_dict.get(key)
    return default


def sync_patient_record_to_treatment_plan(patient_id):
    """
    اطمینان می‌دهد اگر مریض از بخش ثبت بیمار جدید با شماره دندان، خدمت و هزینه ثبت شده باشد،
    رکورد ابتدایی آن در Treatment Plan وجود داشته باشد.

    نکته مهم:
    - این تابع رکوردهای موجود را خراب نمی‌کند.
    - فقط برای دندان‌هایی که هنوز در جدول چارت وجود ندارند، رکورد ابتدایی می‌سازد.
    - اگر فایل patients.py قبلاً انتقال را انجام داده باشد، این تابع چیزی را دوباره چند برابر نمی‌کند.
    """
    ensure_tooth_management_tables()

    try:
        with get_connection() as conn:
            df = pd.read_sql_query(
                "SELECT * FROM patients WHERE id = ? LIMIT 1",
                conn,
                params=(int(patient_id),),
            )
    except Exception:
        return {"created": 0, "teeth": []}

    if df.empty:
        return {"created": 0, "teeth": []}

    row = df.iloc[0].to_dict()

    tooth_text = get_patient_field_from_dict(
        row,
        ["tooth_number", "tooth_no", "tooth", "teeth", "tooth_code"],
        "",
    )
    tooth_codes = parse_tooth_codes_for_treatment_plan(tooth_text)
    if not tooth_codes:
        return {"created": 0, "teeth": []}

    service_name = str(get_patient_field_from_dict(row, ["service_type", "service", "treatment"], "پلان تداوی")).strip() or "پلان تداوی"
    doctor_notes = str(get_patient_field_from_dict(row, ["doctor_notes", "notes", "medical_notes"], "")).strip()
    appointment_date = str(get_patient_field_from_dict(row, ["appointment_date", "next_visit_date", "visit_date"], "")).strip()

    total_cost = float(get_patient_field_from_dict(row, ["cost", "total_fee", "total_cost", "fee"], 0) or 0)
    paid_amount = float(get_patient_field_from_dict(row, ["paid_amount", "paid", "payment"], 0) or 0)
    discount = float(get_patient_field_from_dict(row, ["discount"], 0) or 0)

    count = len(tooth_codes)
    per_tooth_cost = round(total_cost / count, 2) if count else 0
    per_tooth_paid = round(paid_amount / count, 2) if count else 0
    per_tooth_discount = round(discount / count, 2) if count else 0

    created = 0
    created_teeth = []

    with get_connection() as conn:
        cursor = conn.cursor()

        for tooth_code in tooth_codes:
            existing = cursor.execute(
                """
                SELECT id
                FROM patient_dental_chart_items
                WHERE patient_id = ? AND tooth_code = ?
                LIMIT 1
                """,
                (int(patient_id), str(tooth_code)),
            ).fetchone()

            if existing:
                continue

            tooth_type = get_tooth_type_from_code(tooth_code)
            amounts = calculate_invoice_amounts(
                treatment_cost=per_tooth_cost,
                material_cost=0,
                lab_cost=0,
                discount=per_tooth_discount,
                tax=0,
                paid_amount=per_tooth_paid,
            )

            cursor.execute(
                """
                INSERT INTO patient_dental_chart_items (
                    patient_id, tooth_code, tooth_type, status, notes, updated_at
                )
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    int(patient_id),
                    str(tooth_code),
                    tooth_type,
                    "در جریان تداوی",
                    doctor_notes,
                ),
            )

            cursor.execute(
                """
                INSERT INTO patient_tooth_details (
                    patient_id, tooth_code, tooth_type, dental_problems,
                    problem_severity, diagnosis_notes, proposed_treatment,
                    treatment_priority, treatment_status, appointment_date,
                    clinical_notes, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(patient_id, tooth_code)
                DO UPDATE SET
                    tooth_type = excluded.tooth_type,
                    dental_problems = excluded.dental_problems,
                    diagnosis_notes = excluded.diagnosis_notes,
                    proposed_treatment = excluded.proposed_treatment,
                    appointment_date = excluded.appointment_date,
                    clinical_notes = excluded.clinical_notes,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    int(patient_id),
                    str(tooth_code),
                    tooth_type,
                    service_name,
                    "متوسط",
                    doctor_notes,
                    service_name,
                    "عادی",
                    "پلان‌شده",
                    appointment_date,
                    doctor_notes,
                ),
            )

            cursor.execute(
                """
                INSERT INTO patient_tooth_invoices (
                    patient_id, tooth_code, tooth_type, invoice_title,
                    treatment_cost, material_cost, lab_cost, discount, tax,
                    total_amount, paid_amount, balance, payment_method,
                    payment_status, payment_notes, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(patient_id, tooth_code)
                DO UPDATE SET
                    tooth_type = excluded.tooth_type,
                    invoice_title = excluded.invoice_title,
                    treatment_cost = excluded.treatment_cost,
                    discount = excluded.discount,
                    total_amount = excluded.total_amount,
                    paid_amount = excluded.paid_amount,
                    balance = excluded.balance,
                    payment_status = excluded.payment_status,
                    payment_notes = excluded.payment_notes,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    int(patient_id),
                    str(tooth_code),
                    tooth_type,
                    f"بل {service_name}",
                    per_tooth_cost,
                    0,
                    0,
                    per_tooth_discount,
                    0,
                    amounts["total_amount"],
                    amounts["paid_amount"],
                    amounts["balance"],
                    "نقدی",
                    amounts["payment_status"],
                    "ثبت خودکار از بخش ثبت بیمار جدید",
                ),
            )

            created += 1
            created_teeth.append(str(tooth_code))

        conn.commit()

    return {"created": created, "teeth": created_teeth}



# =====================================================
# DATABASE TABLES
# =====================================================

def ensure_tooth_management_tables():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patient_dental_chart_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                tooth_code TEXT NOT NULL,
                tooth_type TEXT NOT NULL DEFAULT 'دایمی',
                status TEXT NOT NULL DEFAULT 'سالم',
                notes TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(patient_id, tooth_code)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patient_tooth_details (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                tooth_code TEXT NOT NULL,
                tooth_type TEXT NOT NULL,
                dental_problems TEXT,
                problem_severity TEXT DEFAULT 'خفیف',
                diagnosis_notes TEXT,
                proposed_treatment TEXT,
                treatment_priority TEXT DEFAULT 'عادی',
                treatment_status TEXT DEFAULT 'پلان‌شده',
                appointment_date TEXT,
                clinical_notes TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(patient_id, tooth_code)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patient_tooth_invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                tooth_code TEXT NOT NULL,
                tooth_type TEXT NOT NULL,
                invoice_title TEXT DEFAULT 'بل تداوی دندان',
                treatment_cost REAL DEFAULT 0,
                material_cost REAL DEFAULT 0,
                lab_cost REAL DEFAULT 0,
                discount REAL DEFAULT 0,
                tax REAL DEFAULT 0,
                total_amount REAL DEFAULT 0,
                paid_amount REAL DEFAULT 0,
                balance REAL DEFAULT 0,
                payment_method TEXT DEFAULT 'نقدی',
                payment_status TEXT DEFAULT 'پرداخت‌نشده',
                payment_notes TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(patient_id, tooth_code)
            )
        """)

        conn.commit()


# =====================================================
# PATIENTS
# =====================================================

def load_patients_for_selector():
    try:
        with get_connection() as conn:
            df = pd.read_sql_query("SELECT * FROM patients ORDER BY id DESC", conn)
        return df
    except Exception:
        return pd.DataFrame()


def get_patient_display_name(row):
    first_name = str(row.get("first_name", "") or "").strip() if "first_name" in row.index else ""
    last_name = str(row.get("last_name", "") or "").strip() if "last_name" in row.index else ""
    full_from_parts = f"{first_name} {last_name}".strip()

    if full_from_parts:
        return full_from_parts

    for col in ["name", "full_name", "patient_name"]:
        if col in row.index:
            value = row.get(col)
            if value not in [None, ""]:
                return str(value)

    return f"Patient {row.get('id', '')}"


def load_patient_basic_info(patient_id):
    try:
        with get_connection() as conn:
            columns_df = pd.read_sql_query("PRAGMA table_info(patients)", conn)
            available_columns = columns_df["name"].tolist()

            df = pd.read_sql_query(
                "SELECT * FROM patients WHERE id = ? LIMIT 1",
                conn,
                params=(int(patient_id),),
            )

        if df.empty:
            return {
                "name": "",
                "phone": "",
                "age": "",
                "gender": "",
            }

        row = df.iloc[0].to_dict()

        def pick(keys):
            for key in keys:
                if key in available_columns and row.get(key) not in [None, ""]:
                    return row.get(key)
            return ""

        full_name = pick(["name", "full_name", "patient_name"])
        if not full_name:
            first_name = pick(["first_name"])
            last_name = pick(["last_name"])
            full_name = f"{first_name} {last_name}".strip()

        return {
            "name": full_name,
            "phone": pick(["phone", "phone_number", "mobile", "contact"]),
            "age": pick(["age"]),
            "gender": pick(["gender", "sex"]),
        }

    except Exception:
        return {
            "name": "",
            "phone": "",
            "age": "",
            "gender": "",
        }


# =====================================================
# LOAD RECORDS
# =====================================================

def load_all_chart_records(patient_id):
    with get_connection() as conn:
        df = pd.read_sql_query("""
            SELECT
                tooth_code,
                tooth_type,
                status,
                COALESCE(notes, '') AS notes,
                updated_at
            FROM patient_dental_chart_items
            WHERE patient_id = ?
        """, conn, params=(int(patient_id),))

    records = {}

    if not df.empty:
        for _, row in df.iterrows():
            code = str(row["tooth_code"])
            records[code] = {
                "tooth_code": code,
                "tooth_type": row["tooth_type"],
                "status": safe_status(row["status"]),
                "notes": row["notes"],
                "updated_at": row["updated_at"],
            }

    return records


def load_chart_record(patient_id, tooth_code):
    with get_connection() as conn:
        df = pd.read_sql_query("""
            SELECT *
            FROM patient_dental_chart_items
            WHERE patient_id = ? AND tooth_code = ?
            LIMIT 1
        """, conn, params=(int(patient_id), str(tooth_code)))

    if df.empty:
        return {}

    return df.iloc[0].to_dict()


def load_tooth_detail_record(patient_id, tooth_code):
    with get_connection() as conn:
        df = pd.read_sql_query("""
            SELECT *
            FROM patient_tooth_details
            WHERE patient_id = ? AND tooth_code = ?
            LIMIT 1
        """, conn, params=(int(patient_id), str(tooth_code)))

    if df.empty:
        return {}

    return df.iloc[0].to_dict()


def load_tooth_invoice_record(patient_id, tooth_code):
    with get_connection() as conn:
        df = pd.read_sql_query("""
            SELECT *
            FROM patient_tooth_invoices
            WHERE patient_id = ? AND tooth_code = ?
            LIMIT 1
        """, conn, params=(int(patient_id), str(tooth_code)))

    if df.empty:
        return {}

    return df.iloc[0].to_dict()


def load_patient_finance_summary(patient_id):
    ensure_tooth_management_tables()

    with get_connection() as conn:
        df = pd.read_sql_query("""
            SELECT
                tooth_code,
                tooth_type,
                invoice_title,
                treatment_cost,
                material_cost,
                lab_cost,
                discount,
                tax,
                total_amount,
                paid_amount,
                balance,
                payment_method,
                payment_status,
                payment_notes,
                updated_at
            FROM patient_tooth_invoices
            WHERE patient_id = ?
            ORDER BY
                CASE
                    WHEN tooth_code GLOB '[0-9]*' THEN CAST(tooth_code AS INTEGER)
                    ELSE 100
                END,
                tooth_code
        """, conn, params=(int(patient_id),))

    if df.empty:
        return df, {
            "total_amount": 0,
            "paid_amount": 0,
            "balance": 0,
            "invoice_count": 0,
            "paid_count": 0,
            "unpaid_count": 0,
            "partial_count": 0,
        }

    total_amount = float(df["total_amount"].fillna(0).sum())
    paid_amount = float(df["paid_amount"].fillna(0).sum())
    balance = float(df["balance"].fillna(0).sum())

    summary = {
        "total_amount": total_amount,
        "paid_amount": paid_amount,
        "balance": balance,
        "invoice_count": int(len(df)),
        "paid_count": int((df["payment_status"] == "پرداخت‌شده").sum()),
        "unpaid_count": int((df["payment_status"] == "پرداخت‌نشده").sum()),
        "partial_count": int((df["payment_status"] == "قسمتی پرداخت‌شده").sum()),
    }

    return df, summary


# =====================================================
# SAVE RECORDS
# =====================================================

def save_chart_record(patient_id, tooth_code, tooth_status, notes):
    tooth_type = get_tooth_type_from_code(tooth_code)

    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO patient_dental_chart_items (
                patient_id,
                tooth_code,
                tooth_type,
                status,
                notes,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(patient_id, tooth_code)
            DO UPDATE SET
                tooth_type = excluded.tooth_type,
                status = excluded.status,
                notes = excluded.notes,
                updated_at = CURRENT_TIMESTAMP
        """, (
            int(patient_id),
            str(tooth_code),
            tooth_type,
            str(tooth_status),
            str(notes),
        ))

        conn.commit()


def save_tooth_detail_record(
    patient_id,
    tooth_code,
    dental_problems,
    problem_severity,
    diagnosis_notes,
    proposed_treatment,
    treatment_priority,
    treatment_status,
    appointment_date,
    clinical_notes,
):
    tooth_type = get_tooth_type_from_code(tooth_code)

    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO patient_tooth_details (
                patient_id,
                tooth_code,
                tooth_type,
                dental_problems,
                problem_severity,
                diagnosis_notes,
                proposed_treatment,
                treatment_priority,
                treatment_status,
                appointment_date,
                clinical_notes,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(patient_id, tooth_code)
            DO UPDATE SET
                tooth_type = excluded.tooth_type,
                dental_problems = excluded.dental_problems,
                problem_severity = excluded.problem_severity,
                diagnosis_notes = excluded.diagnosis_notes,
                proposed_treatment = excluded.proposed_treatment,
                treatment_priority = excluded.treatment_priority,
                treatment_status = excluded.treatment_status,
                appointment_date = excluded.appointment_date,
                clinical_notes = excluded.clinical_notes,
                updated_at = CURRENT_TIMESTAMP
        """, (
            int(patient_id),
            str(tooth_code),
            tooth_type,
            str(dental_problems),
            str(problem_severity),
            str(diagnosis_notes),
            str(proposed_treatment),
            str(treatment_priority),
            str(treatment_status),
            str(appointment_date) if appointment_date else "",
            str(clinical_notes),
        ))

        conn.commit()


def save_tooth_invoice_record(
    patient_id,
    tooth_code,
    invoice_title,
    treatment_cost,
    material_cost,
    lab_cost,
    discount,
    tax,
    paid_amount,
    payment_method,
    payment_status,
    payment_notes,
):
    tooth_type = get_tooth_type_from_code(tooth_code)

    amounts = calculate_invoice_amounts(
        treatment_cost=treatment_cost,
        material_cost=material_cost,
        lab_cost=lab_cost,
        discount=discount,
        tax=tax,
        paid_amount=paid_amount,
    )

    treatment_cost = float(treatment_cost or 0)
    material_cost = float(material_cost or 0)
    lab_cost = float(lab_cost or 0)
    discount = float(discount or 0)
    tax = float(tax or 0)
    paid_amount = float(paid_amount or 0)

    final_payment_status = amounts["payment_status"] if payment_status == "خودکار" else payment_status

    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO patient_tooth_invoices (
                patient_id,
                tooth_code,
                tooth_type,
                invoice_title,
                treatment_cost,
                material_cost,
                lab_cost,
                discount,
                tax,
                total_amount,
                paid_amount,
                balance,
                payment_method,
                payment_status,
                payment_notes,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(patient_id, tooth_code)
            DO UPDATE SET
                tooth_type = excluded.tooth_type,
                invoice_title = excluded.invoice_title,
                treatment_cost = excluded.treatment_cost,
                material_cost = excluded.material_cost,
                lab_cost = excluded.lab_cost,
                discount = excluded.discount,
                tax = excluded.tax,
                total_amount = excluded.total_amount,
                paid_amount = excluded.paid_amount,
                balance = excluded.balance,
                payment_method = excluded.payment_method,
                payment_status = excluded.payment_status,
                payment_notes = excluded.payment_notes,
                updated_at = CURRENT_TIMESTAMP
        """, (
            int(patient_id),
            str(tooth_code),
            tooth_type,
            str(invoice_title),
            treatment_cost,
            material_cost,
            lab_cost,
            discount,
            tax,
            amounts["total_amount"],
            amounts["paid_amount"],
            amounts["balance"],
            str(payment_method),
            str(final_payment_status),
            str(payment_notes),
        ))

        conn.commit()

    return {
        "subtotal": amounts["subtotal"],
        "total_amount": amounts["total_amount"],
        "paid_amount": amounts["paid_amount"],
        "balance": amounts["balance"],
        "payment_status": final_payment_status,
    }


# =====================================================
# DELETE
# =====================================================

def delete_single_tooth_record(patient_id, tooth_code):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM patient_tooth_invoices
            WHERE patient_id = ? AND tooth_code = ?
        """, (int(patient_id), str(tooth_code)))

        cursor.execute("""
            DELETE FROM patient_tooth_details
            WHERE patient_id = ? AND tooth_code = ?
        """, (int(patient_id), str(tooth_code)))

        cursor.execute("""
            DELETE FROM patient_dental_chart_items
            WHERE patient_id = ? AND tooth_code = ?
        """, (int(patient_id), str(tooth_code)))

        conn.commit()


def delete_all_tooth_records(patient_id):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM patient_tooth_invoices
            WHERE patient_id = ?
        """, (int(patient_id),))

        cursor.execute("""
            DELETE FROM patient_tooth_details
            WHERE patient_id = ?
        """, (int(patient_id),))

        cursor.execute("""
            DELETE FROM patient_dental_chart_items
            WHERE patient_id = ?
        """, (int(patient_id),))

        conn.commit()


# =====================================================
# A5 BILL HTML
# =====================================================

def build_a5_invoice_html(
    patient_id,
    patient_info,
    tooth_code,
    tooth_type,
    detail_data,
    invoice_data,
):
    invoice_title = invoice_data.get("invoice_title", "بل تداوی دندان")
    treatment_name = detail_data.get("proposed_treatment", "")
    dental_problems = detail_data.get("dental_problems", "")
    payment_status = invoice_data.get("payment_status", "")
    payment_method = invoice_data.get("payment_method", "")
    payment_notes = invoice_data.get("payment_notes", "")

    treatment_cost = float(invoice_data.get("treatment_cost", 0) or 0)
    material_cost = float(invoice_data.get("material_cost", 0) or 0)
    lab_cost = float(invoice_data.get("lab_cost", 0) or 0)
    discount = float(invoice_data.get("discount", 0) or 0)
    tax = float(invoice_data.get("tax", 0) or 0)
    total_amount = float(invoice_data.get("total_amount", 0) or 0)
    paid_amount = float(invoice_data.get("paid_amount", 0) or 0)
    balance = float(invoice_data.get("balance", 0) or 0)

    patient_name = safe_html_text(patient_info.get("name", ""))
    patient_phone = safe_html_text(patient_info.get("phone", ""))
    patient_age = safe_html_text(patient_info.get("age", ""))
    patient_gender = safe_html_text(patient_info.get("gender", ""))

    invoice_title = safe_html_text(invoice_title)
    treatment_name = safe_html_text(treatment_name)
    dental_problems = safe_html_text(dental_problems)
    payment_status = safe_html_text(payment_status)
    payment_method = safe_html_text(payment_method)
    payment_notes = safe_html_text(payment_notes)

    tooth_code = safe_html_text(tooth_code)
    tooth_type = safe_html_text(tooth_type)

    html = f"""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl">
    <head>
        <meta charset="UTF-8">

        <style>
            * {{
                box-sizing: border-box;
            }}

            body {{
                margin: 0;
                padding: 0;
                background: #e5e7eb;
                font-family: Tahoma, Arial, sans-serif;
                direction: rtl;
                color: #111827;
            }}

            .page {{
                width: 138mm;
                min-height: 198mm;
                margin: 0 auto;
                background: #ffffff;
                padding: 8mm;
                border: 1px solid #d1d5db;
            }}

            .print-btn {{
                width: 100%;
                margin-bottom: 10px;
                padding: 8px;
                background: #0ea5e9;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 13px;
                font-weight: 900;
                cursor: pointer;
            }}

            .header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                border-bottom: 2px solid #111827;
                padding-bottom: 8px;
                margin-bottom: 10px;
            }}

            .clinic-name {{
                font-size: 19px;
                font-weight: 900;
                margin-bottom: 3px;
            }}

            .clinic-sub {{
                font-size: 11px;
                color: #4b5563;
            }}

            .invoice-box {{
                text-align: left;
            }}

            .invoice-title {{
                font-size: 17px;
                font-weight: 900;
                color: #0f172a;
            }}

            .invoice-meta {{
                font-size: 10px;
                color: #4b5563;
                margin-top: 4px;
            }}

            .section {{
                margin-top: 9px;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                overflow: hidden;
            }}

            .section-title {{
                background: #0f172a;
                color: #ffffff;
                padding: 6px 8px;
                font-size: 12px;
                font-weight: 900;
            }}

            .grid {{
                display: grid;
                grid-template-columns: 1fr 1fr;
            }}

            .row {{
                display: flex;
                justify-content: space-between;
                gap: 8px;
                padding: 6px 8px;
                border-bottom: 1px solid #f1f5f9;
                font-size: 11px;
            }}

            .row span {{
                color: #4b5563;
            }}

            .row strong {{
                color: #111827;
                font-weight: 900;
                text-align: left;
            }}

            .full {{
                grid-column: span 2;
            }}

            .amount-table {{
                width: 100%;
                border-collapse: collapse;
                font-size: 11px;
            }}

            .amount-table th {{
                background: #f3f4f6;
                padding: 6px;
                text-align: right;
                border-bottom: 1px solid #e5e7eb;
            }}

            .amount-table td {{
                padding: 6px;
                border-bottom: 1px solid #f1f5f9;
            }}

            .amount-table td:last-child {{
                text-align: left;
                font-weight: 900;
            }}

            .total-row td {{
                background: #ecfeff;
                font-size: 13px;
                font-weight: 900;
                border-top: 2px solid #0891b2;
            }}

            .paid-row td:last-child {{
                color: #047857;
            }}

            .balance-row td:last-child {{
                color: #dc2626;
                font-size: 13px;
            }}

            .note-box {{
                min-height: 35px;
                padding: 8px;
                font-size: 11px;
                color: #374151;
                line-height: 1.6;
            }}

            .signature-area {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 18px;
                margin-top: 20px;
                font-size: 11px;
            }}

            .signature-box {{
                border-top: 1px dashed #6b7280;
                padding-top: 6px;
                text-align: center;
                color: #374151;
            }}

            .footer {{
                margin-top: 14px;
                padding-top: 8px;
                border-top: 1px dashed #9ca3af;
                text-align: center;
                font-size: 10px;
                color: #4b5563;
                line-height: 1.6;
            }}

            @media print {{
                body {{
                    background: #ffffff;
                    margin: 0;
                    padding: 0;
                }}

                .print-btn {{
                    display: none;
                }}

                .page {{
                    width: 138mm;
                    min-height: 198mm;
                    margin: 0 auto;
                    border: none;
                    box-shadow: none;
                    padding: 8mm;
                }}

                @page {{
                    size: A5 portrait;
                    margin: 5mm;
                }}
            }}
        </style>
    </head>

    <body>
        <div class="page">
            <button class="print-btn" onclick="window.print()">🖨️ پرینت بل در کاغذ A5</button>

            <div class="header">
                <div>
                    <div class="clinic-name">کلینیک دندان</div>
                    <div class="clinic-sub">رسید / بل تداوی دندان</div>
                </div>

                <div class="invoice-box">
                    <div class="invoice-title">{invoice_title}</div>
                    <div class="invoice-meta">آی‌دی مریض: {patient_id}</div>
                </div>
            </div>

            <div class="section">
                <div class="section-title">معلومات مریض</div>

                <div class="grid">
                    <div class="row">
                        <span>نام مریض:</span>
                        <strong>{patient_name}</strong>
                    </div>

                    <div class="row">
                        <span>شماره تماس:</span>
                        <strong>{patient_phone}</strong>
                    </div>

                    <div class="row">
                        <span>سن:</span>
                        <strong>{patient_age}</strong>
                    </div>

                    <div class="row">
                        <span>جنسیت:</span>
                        <strong>{patient_gender}</strong>
                    </div>
                </div>
            </div>

            <div class="section">
                <div class="section-title">معلومات دندان و تداوی</div>

                <div class="grid">
                    <div class="row">
                        <span>شماره دندان:</span>
                        <strong>{tooth_code}</strong>
                    </div>

                    <div class="row">
                        <span>نوع دندان:</span>
                        <strong>{tooth_type}</strong>
                    </div>

                    <div class="row full">
                        <span>مشکل دندان:</span>
                        <strong>{dental_problems}</strong>
                    </div>

                    <div class="row full">
                        <span>نوع تداوی:</span>
                        <strong>{treatment_name}</strong>
                    </div>
                </div>
            </div>

            <div class="section">
                <div class="section-title">جزئیات مالی</div>

                <table class="amount-table">
                    <tr>
                        <th>شرح</th>
                        <th>مبلغ</th>
                    </tr>

                    <tr>
                        <td>هزینه تداوی</td>
                        <td>{treatment_cost:,.2f} افغانی</td>
                    </tr>

                    <tr>
                        <td>هزینه مواد</td>
                        <td>{material_cost:,.2f} افغانی</td>
                    </tr>

                    <tr>
                        <td>هزینه لابراتوار</td>
                        <td>{lab_cost:,.2f} افغانی</td>
                    </tr>

                    <tr>
                        <td>تخفیف</td>
                        <td>{discount:,.2f} افغانی</td>
                    </tr>

                    <tr>
                        <td>مالیه</td>
                        <td>{tax:,.2f} افغانی</td>
                    </tr>

                    <tr class="total-row">
                        <td>مجموع</td>
                        <td>{total_amount:,.2f} افغانی</td>
                    </tr>

                    <tr class="paid-row">
                        <td>پرداخت‌شده</td>
                        <td>{paid_amount:,.2f} افغانی</td>
                    </tr>

                    <tr class="balance-row">
                        <td>باقی‌مانده</td>
                        <td>{balance:,.2f} افغانی</td>
                    </tr>
                </table>
            </div>

            <div class="section">
                <div class="section-title">پرداخت</div>

                <div class="grid">
                    <div class="row">
                        <span>روش پرداخت:</span>
                        <strong>{payment_method}</strong>
                    </div>

                    <div class="row">
                        <span>وضعیت پرداخت:</span>
                        <strong>{payment_status}</strong>
                    </div>

                    <div class="full note-box">
                        <strong>یادداشت:</strong><br>
                        {payment_notes}
                    </div>
                </div>
            </div>

            <div class="signature-area">
                <div class="signature-box">امضای مسئول کلینیک</div>
                <div class="signature-box">امضای مریض</div>
            </div>

            <div class="footer">
                تشکر از مراجعه شما<br>
                لطفاً این بل را با خود نگهدارید.
            </div>
        </div>
    </body>
    </html>
    """

    return html


# =====================================================
# DENTAL CHART GRAPHIC
# =====================================================

def get_tooth_position(tooth_number):
    upper_positions = {
        1:  (266, 390, -42),
        2:  (287, 330, -34),
        3:  (318, 276, -27),
        4:  (354, 230, -20),
        5:  (395, 193, -13),
        6:  (438, 165, -7),
        7:  (482, 149, -3),
        8:  (522, 146, 0),
        9:  (562, 146, 0),
        10: (602, 149, 3),
        11: (646, 165, 7),
        12: (689, 193, 13),
        13: (730, 230, 20),
        14: (766, 276, 27),
        15: (797, 330, 34),
        16: (818, 390, 42),
    }

    lower_positions = {
        32: (266, 604, 42),
        31: (287, 664, 34),
        30: (318, 718, 27),
        29: (354, 764, 20),
        28: (395, 801, 13),
        27: (438, 829, 7),
        26: (482, 845, 3),
        25: (522, 848, 0),
        24: (562, 848, 0),
        23: (602, 845, -3),
        22: (646, 829, -7),
        21: (689, 801, -13),
        20: (730, 764, -20),
        19: (766, 718, -27),
        18: (797, 664, -34),
        17: (818, 604, -42),
    }

    if tooth_number in upper_positions:
        return upper_positions[tooth_number]

    return lower_positions[tooth_number]


def get_primary_tooth_position(tooth_label):
    primary_positions = {
        "A": (335, 430, -30),
        "B": (374, 390, -22),
        "C": (417, 362, -14),
        "D": (464, 344, -6),
        "E": (512, 338, 0),
        "F": (572, 338, 0),
        "G": (620, 344, 6),
        "H": (667, 362, 14),
        "I": (710, 390, 22),
        "J": (749, 430, 30),
        "T": (335, 564, 30),
        "S": (374, 604, 22),
        "R": (417, 632, 14),
        "Q": (464, 650, 6),
        "P": (512, 656, 0),
        "O": (572, 656, 0),
        "N": (620, 650, -6),
        "M": (667, 632, -14),
        "L": (710, 604, -22),
        "K": (749, 564, -30),
    }

    return primary_positions[tooth_label]


def tooth_category(tooth_number):
    if tooth_number in [1, 2, 3, 14, 15, 16, 17, 18, 19, 30, 31, 32]:
        return "molar"

    if tooth_number in [4, 5, 12, 13, 20, 21, 28, 29]:
        return "premolar"

    if tooth_number in [6, 11, 22, 27]:
        return "canine"

    return "incisor"


def tooth_dimensions(tooth_number):
    kind = tooth_category(tooth_number)

    if kind == "molar":
        return 66, 72

    if kind == "premolar":
        return 54, 62

    if kind == "canine":
        return 48, 68

    return 44, 60


def anatomical_tooth_path(tooth_number, upper=True):
    kind = tooth_category(tooth_number)
    width, height = tooth_dimensions(tooth_number)

    x = width / 2
    y = height / 2

    if kind == "molar":
        return (
            f"M {-x*0.92} {-y*0.52} "
            f"C {-x*1.12} {-y*0.12}, {-x*1.03} {y*0.45}, {-x*0.60} {y*0.82} "
            f"C {-x*0.28} {y*1.08}, {x*0.28} {y*1.08}, {x*0.60} {y*0.82} "
            f"C {x*1.03} {y*0.45}, {x*1.12} {-y*0.12}, {x*0.92} {-y*0.52} "
            f"C {x*0.62} {-y*1.02}, {-x*0.62} {-y*1.02}, {-x*0.92} {-y*0.52} Z"
        )

    if kind == "premolar":
        return (
            f"M 0 {-y*1.05} "
            f"C {x*0.88} {-y*0.90}, {x*1.02} {-y*0.08}, {x*0.72} {y*0.63} "
            f"C {x*0.36} {y*1.05}, {-x*0.36} {y*1.05}, {-x*0.72} {y*0.63} "
            f"C {-x*1.02} {-y*0.08}, {-x*0.88} {-y*0.90}, 0 {-y*1.05} Z"
        )

    if kind == "canine":
        if upper:
            return (
                f"M {-x*0.66} {-y*0.62} "
                f"C {-x*0.98} {-y*0.04}, {-x*0.50} {y*0.48}, 0 {y*1.16} "
                f"C {x*0.50} {y*0.48}, {x*0.98} {-y*0.04}, {x*0.66} {-y*0.62} "
                f"C {x*0.32} {-y*1.04}, {-x*0.32} {-y*1.04}, {-x*0.66} {-y*0.62} Z"
            )

        return (
            f"M {-x*0.66} {y*0.62} "
            f"C {-x*0.98} {y*0.04}, {-x*0.50} {-y*0.48}, 0 {-y*1.16} "
            f"C {x*0.50} {-y*0.48}, {x*0.98} {y*0.04}, {x*0.66} {y*0.62} "
            f"C {x*0.32} {y*1.04}, {-x*0.32} {y*1.04}, {-x*0.66} {y*0.62} Z"
        )

    return (
        f"M {-x*0.78} {-y*0.70} "
        f"C {-x*0.58} {-y*1.05}, {x*0.58} {-y*1.05}, {x*0.78} {-y*0.70} "
        f"L {x*0.65} {y*0.76} "
        f"C {x*0.34} {y*1.08}, {-x*0.34} {y*1.08}, {-x*0.65} {y*0.76} Z"
    )


def anatomical_details(tooth_number):
    kind = tooth_category(tooth_number)
    width, height = tooth_dimensions(tooth_number)

    x = width / 2
    y = height / 2

    if kind == "molar":
        return f"""
            <path class="enamel-groove" d="M {-x*0.55} {-y*0.10} C {-x*0.20} {y*0.06}, {x*0.20} {y*0.06}, {x*0.55} {-y*0.10}" />
            <path class="enamel-groove" d="M 0 {-y*0.62} C {-x*0.10} {-y*0.20}, {-x*0.10} {y*0.34}, 0 {y*0.65}" />
            <path class="enamel-groove" d="M {-x*0.42} {y*0.36} C {-x*0.12} {y*0.22}, {x*0.12} {y*0.22}, {x*0.42} {y*0.36}" />
            <circle class="cusp-dot" cx="{-x*0.35}" cy="{-y*0.34}" r="2.8" />
            <circle class="cusp-dot" cx="{x*0.35}" cy="{-y*0.34}" r="2.8" />
            <circle class="cusp-dot" cx="{-x*0.30}" cy="{y*0.32}" r="2.5" />
            <circle class="cusp-dot" cx="{x*0.30}" cy="{y*0.32}" r="2.5" />
        """

    if kind == "premolar":
        return f"""
            <path class="enamel-groove" d="M {-x*0.45} 0 C {-x*0.10} {y*0.17}, {x*0.10} {y*0.17}, {x*0.45} 0" />
            <path class="enamel-groove" d="M 0 {-y*0.50} C {-x*0.05} {-y*0.08}, {-x*0.05} {y*0.32}, 0 {y*0.58}" />
            <circle class="cusp-dot" cx="{-x*0.22}" cy="{-y*0.18}" r="2.3" />
            <circle class="cusp-dot" cx="{x*0.22}" cy="{-y*0.18}" r="2.3" />
        """

    if kind == "canine":
        return f"""
            <path class="enamel-groove" d="M 0 {-y*0.62} C {-x*0.08} {-y*0.10}, {-x*0.06} {y*0.34}, 0 {y*0.74}" />
        """

    return f"""
        <path class="enamel-groove" d="M {-x*0.42} {-y*0.08} C {-x*0.12} {y*0.10}, {x*0.12} {y*0.10}, {x*0.42} {-y*0.08}" />
    """


def primary_tooth_path():
    return (
        "M -15 -19 "
        "C -23 -11, -21 12, -10 20 "
        "C -4 25, 4 25, 10 20 "
        "C 21 12, 23 -11, 15 -19 "
        "C 8 -26, -8 -26, -15 -19 Z"
    )


def get_gradient_for_status(status):
    gradient_map = {
        "سالم": "toothGradHealthy",
        "خرابی دندان": "toothGradDecay",
        "دندان گم‌شده": "toothGradMissing",
        "عصب‌کشی": "toothGradEndo",
        "روکش": "toothGradCrown",
        "پرکاری": "toothGradFilling",
        "ایمپلنت": "toothGradImplant",
        "ضرورت کشیدن": "toothGradExtraction",
        "در جریان تداوی": "toothGradTreatment",
    }

    return gradient_map.get(status, "toothGradHealthy")


def render_dental_chart(patient_id, selected_tooth_for_chart, tooth_records):
    def get_status_for_tooth(code):
        record = tooth_records.get(str(code), {})
        return safe_status(record.get("status", "سالم"))

    def build_tooth_svg(tooth_number):
        x, y, rotation = get_tooth_position(tooth_number)
        d = anatomical_tooth_path(tooth_number, upper=tooth_number <= 16)
        details = anatomical_details(tooth_number)

        code = str(tooth_number)
        status = get_status_for_tooth(code)
        grad = get_gradient_for_status(status)
        selected_class = " selected-tooth-svg" if str(selected_tooth_for_chart) == code else ""

        return f"""
            <g id="tooth-{code}"
               class="tooth-node{selected_class}"
               transform="translate({x:.2f} {y:.2f}) rotate({rotation:.2f})">
                <path class="tooth-root-shadow" d="{d}" transform="translate(5, 9)" />
                <path class="tooth-side" d="{d}" transform="translate(3.5, 6)" />
                <path class="tooth-body" style="fill:url(#{grad});" d="{d}" />
                <path class="tooth-highlight" d="{d}" transform="translate(-6,-8) scale(0.56)" />
                {details}
                <text class="tooth-label" x="0" y="5" text-anchor="middle">{code}</text>
            </g>
        """

    def build_primary_tooth_svg(tooth_label):
        x, y, rotation = get_primary_tooth_position(tooth_label)
        d = primary_tooth_path()

        code = str(tooth_label)
        status = get_status_for_tooth(code)
        grad = get_gradient_for_status(status)
        selected_class = " selected-tooth-svg" if str(selected_tooth_for_chart) == code else ""

        return f"""
            <g id="primary-tooth-{code}"
               class="primary-tooth-node{selected_class}"
               transform="translate({x:.2f} {y:.2f}) rotate({rotation:.2f})">
                <path class="primary-tooth-side" d="{d}" transform="translate(3, 5)" />
                <path class="primary-tooth-body" style="fill:url(#{grad});" d="{d}" />
                <path class="primary-tooth-highlight" d="{d}" transform="translate(-3,-5) scale(0.62)" />
                <text class="primary-tooth-label" x="0" y="5" text-anchor="middle">{code}</text>
            </g>
        """

    upper_svg = "".join(build_tooth_svg(tooth) for tooth in UPPER_TEETH)
    lower_svg = "".join(build_tooth_svg(tooth) for tooth in LOWER_TEETH)

    primary_svg = ""
    for tooth in PRIMARY_UPPER_TEETH:
        primary_svg += build_primary_tooth_svg(tooth)

    for tooth in PRIMARY_LOWER_TEETH:
        primary_svg += build_primary_tooth_svg(tooth)

    legend_html = ""
    for status, color in STATUS_COLOR_MAP.items():
        legend_html += f"""
            <div class="legend-item">
                <span class="legend-dot" style="background:{color};"></span>
                <span>{status}</span>
            </div>
        """

    chart_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">

        <style>
            body {{
                margin: 0;
                padding: 0;
                background: #08111f;
                font-family: Arial, sans-serif;
                overflow: hidden;
            }}

            .dental-chart-wrapper {{
                width: 100%;
                height: 1080px;
                background: #08111f;
                border-radius: 20px;
                overflow: hidden;
                border: 1px solid rgba(255,255,255,0.12);
                box-shadow: 0 18px 44px rgba(0,0,0,0.48);
            }}

            .dental-browser-top {{
                height: 48px;
                background: #111820;
                display: flex;
                align-items: center;
                gap: 10px;
                padding: 0 18px;
                color: #dfe6ee;
                font-weight: 700;
                border-bottom: 1px solid rgba(255,255,255,0.08);
            }}

            .dental-browser-dot {{
                width: 12px;
                height: 12px;
                border-radius: 50%;
                background: #2ECC71;
                box-shadow: 20px 0 #F1C40F, 40px 0 #E74C3C;
                margin-right: 48px;
            }}

            .dental-svg-shell {{
                position: relative;
                width: 100%;
                height: 1032px;
                overflow: hidden;
                background:
                    radial-gradient(circle at 50% 45%, rgba(255,255,255,0.16), transparent 22%),
                    radial-gradient(circle at center, #1E73BE 0%, #0f3d68 56%, #071a2f 100%);
            }}

            .dental-legend {{
                position: absolute;
                top: 14px;
                left: 50%;
                transform: translateX(-50%);
                z-index: 10;
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
                justify-content: center;
                padding: 10px 14px;
                border-radius: 16px;
                background: rgba(0,0,0,0.38);
                border: 1px solid rgba(255,255,255,0.25);
                max-width: 790px;
            }}

            .legend-item {{
                display: flex;
                align-items: center;
                gap: 6px;
                color: #fff;
                font-size: 11px;
                font-weight: 800;
                padding: 5px 8px;
                border-radius: 12px;
                background: rgba(255,255,255,0.09);
            }}

            .legend-dot {{
                width: 12px;
                height: 12px;
                border-radius: 50%;
                border: 2px solid rgba(255,255,255,0.78);
                display: inline-block;
            }}

            .selected-status-strip {{
                position: absolute;
                left: 50%;
                top: 496px;
                transform: translate(-50%, -50%);
                z-index: 9;
                color: #fff;
                background: rgba(0,0,0,0.34);
                border: 1px solid rgba(255,255,255,0.25);
                border-radius: 999px;
                padding: 8px 18px;
                font-size: 14px;
                font-weight: 900;
                pointer-events: none;
            }}

            .quadrant-label {{
                position: absolute;
                z-index: 8;
                color: #d9ebff;
                background: rgba(5,25,50,0.46);
                border: 1px solid rgba(130,190,255,0.36);
                border-radius: 12px;
                padding: 9px 13px;
                text-align: center;
                font-size: 13px;
                font-weight: 900;
                line-height: 1.32;
            }}

            .q-ur {{ left: 100px; top: 220px; }}
            .q-ul {{ right: 100px; top: 220px; }}
            .q-lr {{ left: 100px; bottom: 255px; }}
            .q-ll {{ right: 100px; bottom: 255px; }}

            svg {{
                width: 100%;
                height: 1032px;
                display: block;
            }}

            .tooth-node,
            .primary-tooth-node {{
                cursor: pointer;
                transition: filter 0.16s ease, transform 0.16s ease;
            }}

            .tooth-node:hover,
            .primary-tooth-node:hover {{
                filter: drop-shadow(0 0 15px rgba(255,255,255,0.95));
            }}

            .tooth-root-shadow {{
                fill: rgba(0,0,0,0.20);
                stroke: none;
                filter: blur(0.4px);
            }}

            .tooth-side {{
                fill: rgba(19,110,45,0.70);
                stroke: rgba(0,0,0,0.18);
                stroke-width: 1.2;
                filter: url(#toothSideShadow);
            }}

            .tooth-body {{
                stroke: rgba(255,255,255,0.94);
                stroke-width: 2.4;
                filter: url(#tooth3dShadow);
            }}

            .tooth-highlight {{
                fill: rgba(255,255,255,0.36);
                pointer-events: none;
                opacity: 0.88;
            }}

            .selected-tooth-svg .tooth-body,
            .selected-tooth-svg .primary-tooth-body {{
                stroke: #ffffff !important;
                stroke-width: 7 !important;
                filter: url(#selectedGlow) !important;
            }}

            .tooth-label,
            .primary-tooth-label {{
                font-size: 12px;
                font-weight: 950;
                fill: #111;
                paint-order: stroke;
                stroke: rgba(255,255,255,0.88);
                stroke-width: 2.7;
                pointer-events: none;
                user-select: none;
            }}

            .primary-tooth-label {{
                font-size: 11px;
            }}

            .primary-tooth-side {{
                fill: rgba(150,100,40,0.30);
                stroke: rgba(0,0,0,0.15);
                stroke-width: 0.9;
                filter: url(#toothSideShadow);
            }}

            .primary-tooth-body {{
                stroke: rgba(255,255,255,0.90);
                stroke-width: 1.7;
                filter: url(#primaryToothShadow);
            }}

            .primary-tooth-highlight {{
                fill: rgba(255,255,255,0.40);
                pointer-events: none;
                opacity: 0.92;
            }}

            .enamel-groove {{
                fill: none;
                stroke: rgba(12,55,25,0.44);
                stroke-width: 1.45;
                stroke-linecap: round;
                stroke-linejoin: round;
                pointer-events: none;
            }}

            .cusp-dot {{
                fill: rgba(255,255,255,0.68);
                stroke: rgba(20,20,20,0.12);
                stroke-width: 0.5;
                pointer-events: none;
            }}

            .quadrant-line {{
                stroke: rgba(255,255,255,0.48);
                stroke-width: 2;
                stroke-dasharray: 8 10;
            }}

            .arch-guide {{
                fill: none;
                stroke: rgba(255,255,255,0.30);
                stroke-width: 2;
                stroke-linecap: round;
                stroke-dasharray: 7 9;
            }}

            .primary-title {{
                font-size: 13px;
                font-weight: 900;
                fill: rgba(255,255,255,0.92);
                paint-order: stroke;
                stroke: rgba(0,0,0,0.36);
                stroke-width: 3;
            }}

            .gum-detail {{
                fill: none;
                stroke: rgba(255,255,255,0.22);
                stroke-width: 3;
                stroke-linecap: round;
            }}

            .gum-shadow-line {{
                fill: none;
                stroke: rgba(120,20,45,0.18);
                stroke-width: 8;
                stroke-linecap: round;
            }}

            .click-hint {{
                position: absolute;
                left: 50%;
                bottom: 18px;
                transform: translateX(-50%);
                z-index: 10;
                color: #fff;
                background: rgba(0,0,0,0.38);
                border: 1px solid rgba(255,255,255,0.18);
                border-radius: 18px;
                padding: 8px 14px;
                font-size: 13px;
                font-weight: 800;
            }}
        </style>
    </head>

    <body>
        <div class="dental-chart-wrapper">
            <div class="dental-browser-top">
                <div class="dental-browser-dot"></div>
                <span>Odontogram</span>
            </div>

            <div class="dental-svg-shell">
                <div class="dental-legend">
                    {legend_html}
                </div>

                <div class="quadrant-label q-ur">Upper Right<br>Quadrant<br>1-8</div>
                <div class="quadrant-label q-ul">Upper Left<br>Quadrant<br>9-16</div>
                <div class="quadrant-label q-lr">Lower Right<br>Quadrant<br>25-32</div>
                <div class="quadrant-label q-ll">Lower Left<br>Quadrant<br>17-24</div>

                <div class="selected-status-strip">
                    دندان انتخاب‌شده {selected_tooth_for_chart}
                </div>

                <svg viewBox="0 0 1080 1032" xmlns="http://www.w3.org/2000/svg">
                    <defs>
                        <linearGradient id="gumGradient" x1="0%" y1="0%" x2="0%" y2="100%">
                            <stop offset="0%" stop-color="#ffdce5"/>
                            <stop offset="45%" stop-color="#ff9fb8"/>
                            <stop offset="100%" stop-color="#d96d8a"/>
                        </linearGradient>

                        <radialGradient id="mouthCavity" cx="50%" cy="50%" r="65%">
                            <stop offset="0%" stop-color="#ffd9e3" stop-opacity="0.72"/>
                            <stop offset="55%" stop-color="#f7a8bd" stop-opacity="0.38"/>
                            <stop offset="100%" stop-color="#d76e8a" stop-opacity="0.16"/>
                        </radialGradient>

                        <filter id="gumShadow" x="-50%" y="-50%" width="200%" height="200%">
                            <feDropShadow dx="0" dy="8" stdDeviation="9" flood-color="#000000" flood-opacity="0.35"/>
                            <feDropShadow dx="0" dy="-4" stdDeviation="5" flood-color="#ffffff" flood-opacity="0.18"/>
                        </filter>

                        <filter id="tooth3dShadow" x="-60%" y="-60%" width="220%" height="220%">
                            <feDropShadow dx="0" dy="5" stdDeviation="4" flood-color="#000000" flood-opacity="0.38"/>
                            <feDropShadow dx="-2" dy="-2" stdDeviation="2" flood-color="#ffffff" flood-opacity="0.25"/>
                        </filter>

                        <filter id="toothSideShadow" x="-50%" y="-50%" width="200%" height="200%">
                            <feDropShadow dx="0" dy="5" stdDeviation="3" flood-color="#000000" flood-opacity="0.32"/>
                        </filter>

                        <filter id="selectedGlow" x="-90%" y="-90%" width="280%" height="280%">
                            <feDropShadow dx="0" dy="0" stdDeviation="7" flood-color="#ffffff" flood-opacity="1"/>
                            <feDropShadow dx="0" dy="0" stdDeviation="15" flood-color="#ffffff" flood-opacity="0.78"/>
                            <feDropShadow dx="0" dy="5" stdDeviation="5" flood-color="#000000" flood-opacity="0.38"/>
                        </filter>

                        <filter id="primaryToothShadow" x="-60%" y="-60%" width="220%" height="220%">
                            <feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#000000" flood-opacity="0.30"/>
                            <feDropShadow dx="-1" dy="-1" stdDeviation="1.5" flood-color="#ffffff" flood-opacity="0.35"/>
                        </filter>

                        <radialGradient id="toothGradHealthy" cx="35%" cy="24%" r="78%">
                            <stop offset="0%" stop-color="#c8ffc4"/>
                            <stop offset="35%" stop-color="#76de73"/>
                            <stop offset="72%" stop-color="#38aa4b"/>
                            <stop offset="100%" stop-color="#1e7c34"/>
                        </radialGradient>

                        <radialGradient id="toothGradDecay" cx="35%" cy="24%" r="78%">
                            <stop offset="0%" stop-color="#ffc1b8"/>
                            <stop offset="35%" stop-color="#f36e61"/>
                            <stop offset="72%" stop-color="#d64235"/>
                            <stop offset="100%" stop-color="#9f241c"/>
                        </radialGradient>

                        <radialGradient id="toothGradMissing" cx="35%" cy="24%" r="78%">
                            <stop offset="0%" stop-color="#e5e8e8"/>
                            <stop offset="40%" stop-color="#bfc9ca"/>
                            <stop offset="80%" stop-color="#839192"/>
                            <stop offset="100%" stop-color="#566573"/>
                        </radialGradient>

                        <radialGradient id="toothGradEndo" cx="35%" cy="24%" r="78%">
                            <stop offset="0%" stop-color="#fff8b8"/>
                            <stop offset="40%" stop-color="#f7dc6f"/>
                            <stop offset="80%" stop-color="#d4ac0d"/>
                            <stop offset="100%" stop-color="#9a7d0a"/>
                        </radialGradient>

                        <radialGradient id="toothGradCrown" cx="35%" cy="24%" r="78%">
                            <stop offset="0%" stop-color="#e8d3ef"/>
                            <stop offset="40%" stop-color="#b378c6"/>
                            <stop offset="80%" stop-color="#8546a0"/>
                            <stop offset="100%" stop-color="#512e5f"/>
                        </radialGradient>

                        <radialGradient id="toothGradFilling" cx="35%" cy="24%" r="78%">
                            <stop offset="0%" stop-color="#d6eaff"/>
                            <stop offset="40%" stop-color="#5dade2"/>
                            <stop offset="80%" stop-color="#2e86c1"/>
                            <stop offset="100%" stop-color="#1b4f72"/>
                        </radialGradient>

                        <radialGradient id="toothGradImplant" cx="35%" cy="24%" r="78%">
                            <stop offset="0%" stop-color="#c1fff4"/>
                            <stop offset="40%" stop-color="#48c9b0"/>
                            <stop offset="80%" stop-color="#16a085"/>
                            <stop offset="100%" stop-color="#0e6251"/>
                        </radialGradient>

                        <radialGradient id="toothGradExtraction" cx="35%" cy="24%" r="78%">
                            <stop offset="0%" stop-color="#ffb3b3"/>
                            <stop offset="40%" stop-color="#e74c3c"/>
                            <stop offset="80%" stop-color="#c0392b"/>
                            <stop offset="100%" stop-color="#7b241c"/>
                        </radialGradient>

                        <radialGradient id="toothGradTreatment" cx="35%" cy="24%" r="78%">
                            <stop offset="0%" stop-color="#ffd8a8"/>
                            <stop offset="40%" stop-color="#f5b041"/>
                            <stop offset="80%" stop-color="#e67e22"/>
                            <stop offset="100%" stop-color="#935116"/>
                        </radialGradient>
                    </defs>

                    <path style="filter:url(#gumShadow)"
                        d="M 228 435
                           C 218 230, 340 92, 542 74
                           C 744 92, 864 230, 854 435
                           C 735 386, 632 368, 542 374
                           C 452 368, 347 386, 228 435 Z"
                        fill="url(#gumGradient)" />

                    <path style="filter:url(#gumShadow)"
                        d="M 228 557
                           C 218 762, 340 900, 542 918
                           C 744 900, 864 762, 854 557
                           C 735 606, 632 624, 542 618
                           C 452 624, 347 606, 228 557 Z"
                        fill="url(#gumGradient)" />

                    <path d="M 365 395
                           C 402 346, 468 320, 542 318
                           C 616 320, 682 346, 719 395
                           C 704 592, 616 648, 542 650
                           C 468 648, 380 592, 365 395 Z"
                        fill="url(#mouthCavity)" />

                    <path class="gum-detail" d="M 300 410 C 370 338, 440 305, 542 302 C 644 305, 714 338, 784 410" />
                    <path class="gum-detail" d="M 300 582 C 370 654, 440 687, 542 690 C 644 687, 714 654, 784 582" />

                    <path class="gum-shadow-line" d="M 315 430 C 400 385, 480 375, 542 378 C 604 375, 684 385, 769 430" />
                    <path class="gum-shadow-line" d="M 315 562 C 400 607, 480 617, 542 614 C 604 617, 684 607, 769 562" />

                    <line class="quadrant-line" x1="542" y1="76" x2="542" y2="920" />
                    <line class="quadrant-line" x1="215" y1="496" x2="870" y2="496" />

                    <path class="arch-guide" d="M 270 410 C 335 255, 430 155, 542 132 C 654 155, 749 255, 814 410" />
                    <path class="arch-guide" d="M 270 582 C 335 737, 430 837, 542 860 C 654 837, 749 737, 814 582" />

                    <text class="primary-title" x="542" y="304" text-anchor="middle">Primary Teeth</text>

                    {primary_svg}
                    {upper_svg}
                    {lower_svg}
                </svg>

                <div class="click-hint">برای مدیریت دقیق، از بخش پایین شماره دندان را انتخاب کنید</div>
            </div>
        </div>
    </body>
    </html>
    """

    components.html(chart_html, height=1100, scrolling=False)


# =====================================================
# MAIN PAGE
# =====================================================

def render_treatment_plan_section():
    ensure_tooth_management_tables()
    inject_treatment_ui_styles()

    st.markdown("""
    <div class="tp-header-card">
        <h2>🦷 پلان تداوی دندان</h2>
        <p>چارت تصویری دندان بدون تغییر + تنظیم بهتر کادرها، دکمه‌ها، فرم‌ها، بل، پرداخت و پرینت A5</p>
    </div>
    """, unsafe_allow_html=True)

    patients_df = load_patients_for_selector()

    if patients_df.empty:
        st.warning("⚠️ هیچ مریض ثبت نشده است. اول مریض را در بخش Patients ثبت کنید.")
        return

    patient_options = {}

    for _, row in patients_df.iterrows():
        patient_id = int(row["id"])
        patient_name = get_patient_display_name(row)
        patient_options[f"{patient_id} - {patient_name}"] = patient_id

    selected_patient_label = st.selectbox(
        "انتخاب مریض",
        list(patient_options.keys()),
        key="treatment_plan_patient_selector"
    )

    p_id = patient_options[selected_patient_label]

    # Sync اولیه از بخش ثبت بیمار جدید، بدون خراب کردن رکوردهای موجود.
    sync_result = sync_patient_record_to_treatment_plan(p_id)
    if sync_result.get("created", 0) > 0:
        st.success(
            f"{sync_result['created']} دندان از معلومات ثبت بیمار جدید به پلان تداوی اضافه شد: "
            f"{', '.join(sync_result.get('teeth', []))}"
        )

    manual_selected_key = f"manual_selected_tooth_{p_id}"

    tooth_records = load_all_chart_records(p_id)
    first_existing_tooth = next(iter(tooth_records.keys()), "1")

    if manual_selected_key not in st.session_state:
        st.session_state[manual_selected_key] = first_existing_tooth

    selected_tooth_for_chart = st.session_state[manual_selected_key]

    render_dental_chart(
        patient_id=p_id,
        selected_tooth_for_chart=selected_tooth_for_chart,
        tooth_records=tooth_records,
    )

    st.markdown("---")

    finance_df, finance_summary = load_patient_finance_summary(p_id)

    section_card(
        "💰 خلاصه مالی مریض",
        "جمع کل بل‌ها، پرداخت‌شده، باقی‌مانده و تعداد بل‌های ثبت‌شده"
    )

    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)

    with metric_col1:
        st.metric("مجموع هزینه", f"{afg(finance_summary['total_amount'])} افغانی")

    with metric_col2:
        st.metric("پرداخت‌شده", f"{afg(finance_summary['paid_amount'])} افغانی")

    with metric_col3:
        st.metric("باقی‌مانده", f"{afg(finance_summary['balance'])} افغانی")

    with metric_col4:
        st.metric("تعداد بل‌ها", finance_summary["invoice_count"])

    st.markdown("---")

    section_card(
        "🦷 بخش مدیریت دندان",
        "شماره دندان را انتخاب کنید و معلومات کلینیکی، پلان تداوی، بل، هزینه و پرداخت را ثبت نمایید."
    )

    selector_col1, selector_col2, selector_col3 = st.columns([1, 1, 1])

    with selector_col1:
        tooth_group = st.radio(
            "گروه دندان",
            ["دندان‌های دایمی", "دندان‌های شیری"],
            horizontal=True,
            key=f"tooth_group_{p_id}",
        )

    with selector_col2:
        selectable_teeth = ALL_PERMANENT_TEETH if tooth_group == "دندان‌های دایمی" else ALL_PRIMARY_TEETH

        selected_tooth_code = st.selectbox(
            "انتخاب شماره دندان",
            selectable_teeth,
            index=selectable_teeth.index(st.session_state[manual_selected_key])
            if st.session_state[manual_selected_key] in selectable_teeth else 0,
            key=f"manual_tooth_select_{p_id}",
        )

    with selector_col3:
        st.markdown("<div style='height: 29px;'></div>", unsafe_allow_html=True)

        open_tooth_btn = st.button(
            "🔍 باز کردن مدیریت دندان",
            use_container_width=True,
            type="primary",
            key=f"open_tooth_management_{p_id}",
        )

    if open_tooth_btn:
        st.session_state[manual_selected_key] = selected_tooth_code

        save_chart_record(
            patient_id=p_id,
            tooth_code=selected_tooth_code,
            tooth_status="سالم",
            notes="از بخش پلان تداوی باز شد",
        )

        rerun_app()

    selected_tooth = st.session_state[manual_selected_key]
    selected_tooth_type = get_tooth_type_from_code(selected_tooth)

    chart_record = load_chart_record(p_id, selected_tooth)
    detail_record = load_tooth_detail_record(p_id, selected_tooth)
    invoice_record = load_tooth_invoice_record(p_id, selected_tooth)

    current_status = safe_status(chart_record.get("status", "سالم"))

    existing_problems = get_existing_multiselect_values(
        detail_record.get("dental_problems", ""),
        STANDARD_DENTAL_PROBLEMS,
    )

    existing_treatment = safe_option(
        detail_record.get("proposed_treatment", "فقط معاینه و پیگیری"),
        STANDARD_TREATMENT_PLANS,
        "فقط معاینه و پیگیری",
    )

    existing_problem_severity = safe_option(
        detail_record.get("problem_severity", "خفیف"),
        PROBLEM_SEVERITY_OPTIONS,
        "خفیف",
    )

    existing_treatment_priority = safe_option(
        detail_record.get("treatment_priority", "عادی"),
        TREATMENT_PRIORITY_OPTIONS,
        "عادی",
    )

    existing_treatment_status = safe_option(
        detail_record.get("treatment_status", "پلان‌شده"),
        TREATMENT_STATUS_OPTIONS,
        "پلان‌شده",
    )

    st.markdown(f"""
    <div class="tp-selected-tooth">
        ✅ دندان انتخاب‌شده: {selected_tooth} | نوع دندان: {selected_tooth_type} | حالت فعلی: {current_status}
    </div>
    """, unsafe_allow_html=True)

    summary_df = pd.DataFrame([{
        "آی‌دی مریض": p_id,
        "دندان انتخاب‌شده": selected_tooth,
        "نوع دندان": selected_tooth_type,
        "حالت فعلی": current_status,
    }])

    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    left_col, right_col = st.columns([1.2, 0.8])

    with left_col:
        section_card("🩺 معلومات کلینیکی و پلان تداوی", "مشکل دندان، شدت مشکل، تشخیص، اولویت و وضعیت تداوی")

        with st.form(key=f"clinical_management_form_{p_id}_{selected_tooth}"):
            c1, c2 = st.columns(2)

            with c1:
                tooth_status = st.selectbox(
                    "حالت دندان",
                    TOOTH_STATUS_OPTIONS,
                    index=TOOTH_STATUS_OPTIONS.index(current_status),
                    key=f"tooth_status_{p_id}_{selected_tooth}",
                )

                dental_problems = st.multiselect(
                    "مشکلات معمول دندان",
                    STANDARD_DENTAL_PROBLEMS,
                    default=existing_problems,
                    key=f"dental_problems_{p_id}_{selected_tooth}",
                )

                problem_severity = st.selectbox(
                    "شدت مشکل",
                    PROBLEM_SEVERITY_OPTIONS,
                    index=PROBLEM_SEVERITY_OPTIONS.index(existing_problem_severity),
                    key=f"problem_severity_{p_id}_{selected_tooth}",
                )

            with c2:
                proposed_treatment = st.selectbox(
                    "پلان پیشنهادی تداوی",
                    STANDARD_TREATMENT_PLANS,
                    index=STANDARD_TREATMENT_PLANS.index(existing_treatment),
                    key=f"proposed_treatment_{p_id}_{selected_tooth}",
                )

                treatment_priority = st.selectbox(
                    "اولویت تداوی",
                    TREATMENT_PRIORITY_OPTIONS,
                    index=TREATMENT_PRIORITY_OPTIONS.index(existing_treatment_priority),
                    key=f"treatment_priority_{p_id}_{selected_tooth}",
                )

                treatment_status = st.selectbox(
                    "وضعیت تداوی",
                    TREATMENT_STATUS_OPTIONS,
                    index=TREATMENT_STATUS_OPTIONS.index(existing_treatment_status),
                    key=f"treatment_status_{p_id}_{selected_tooth}",
                )

            appointment_date = st.date_input(
                "تاریخ قرار ملاقات / پیگیری",
                value=date.today(),
                key=f"appointment_date_{p_id}_{selected_tooth}",
            )

            diagnosis_notes = st.text_area(
                "یادداشت تشخیص",
                value=detail_record.get("diagnosis_notes", ""),
                height=90,
                placeholder="علایم، تشخیص، نتیجه ایکسری، یافته‌های کلینیکی...",
                key=f"diagnosis_notes_{p_id}_{selected_tooth}",
            )

            clinical_notes = st.text_area(
                "یادداشت داکتر",
                value=detail_record.get("clinical_notes", ""),
                height=90,
                placeholder="یادداشت تداوی، توصیه، خطرات، پیگیری...",
                key=f"clinical_notes_{p_id}_{selected_tooth}",
            )

            save_clinical_btn = st.form_submit_button(
                "💾 ثبت معلومات کلینیکی و تداوی",
                use_container_width=True,
                type="primary",
            )

            if save_clinical_btn:
                save_chart_record(
                    patient_id=p_id,
                    tooth_code=selected_tooth,
                    tooth_status=tooth_status,
                    notes=clinical_notes,
                )

                save_tooth_detail_record(
                    patient_id=p_id,
                    tooth_code=selected_tooth,
                    dental_problems=", ".join(dental_problems),
                    problem_severity=problem_severity,
                    diagnosis_notes=diagnosis_notes,
                    proposed_treatment=proposed_treatment,
                    treatment_priority=treatment_priority,
                    treatment_status=treatment_status,
                    appointment_date=appointment_date,
                    clinical_notes=clinical_notes,
                )

                st.success(f"✅ معلومات کلینیکی و تداوی برای دندان {selected_tooth} ثبت شد.")
                rerun_app()

    with right_col:
        section_card("💳 بل، هزینه و پرداخت", "محاسبه خودکار مجموع، پرداخت‌شده و باقی‌مانده")

        existing_treatment_cost = float(invoice_record.get("treatment_cost", 0) or 0)
        existing_material_cost = float(invoice_record.get("material_cost", 0) or 0)
        existing_lab_cost = float(invoice_record.get("lab_cost", 0) or 0)
        existing_discount = float(invoice_record.get("discount", 0) or 0)
        existing_tax = float(invoice_record.get("tax", 0) or 0)
        existing_paid_amount = float(invoice_record.get("paid_amount", 0) or 0)

        amounts_preview = calculate_invoice_amounts(
            treatment_cost=existing_treatment_cost,
            material_cost=existing_material_cost,
            lab_cost=existing_lab_cost,
            discount=existing_discount,
            tax=existing_tax,
            paid_amount=existing_paid_amount,
        )

        st.markdown(f"""
        <div style="
            direction: rtl;
            text-align: right;
            background:#0F172A;
            border:1px solid rgba(255,255,255,0.14);
            border-radius:16px;
            padding:14px;
            margin-bottom:12px;
        ">
            <div style="display:flex; justify-content:space-between; color:white;">
                <span>مجموع</span>
                <strong>{amounts_preview['total_amount']:,.2f} افغانی</strong>
            </div>
            <div style="display:flex; justify-content:space-between; color:#D4E6F1; margin-top:6px;">
                <span>پرداخت‌شده</span>
                <strong>{amounts_preview['paid_amount']:,.2f} افغانی</strong>
            </div>
            <div style="display:flex; justify-content:space-between; color:#F8D7DA; margin-top:6px;">
                <span>باقی‌مانده</span>
                <strong>{amounts_preview['balance']:,.2f} افغانی</strong>
            </div>
        </div>
        """, unsafe_allow_html=True)

        with st.form(key=f"invoice_management_form_{p_id}_{selected_tooth}"):
            invoice_title = st.text_input(
                "عنوان بل",
                value=invoice_record.get("invoice_title", "بل تداوی دندان"),
                key=f"invoice_title_{p_id}_{selected_tooth}",
            )

            treatment_cost = st.number_input(
                "هزینه تداوی",
                min_value=0.0,
                value=existing_treatment_cost,
                step=10.0,
                key=f"treatment_cost_{p_id}_{selected_tooth}",
            )

            material_cost = st.number_input(
                "هزینه مواد",
                min_value=0.0,
                value=existing_material_cost,
                step=10.0,
                key=f"material_cost_{p_id}_{selected_tooth}",
            )

            lab_cost = st.number_input(
                "هزینه لابراتوار",
                min_value=0.0,
                value=existing_lab_cost,
                step=10.0,
                key=f"lab_cost_{p_id}_{selected_tooth}",
            )

            discount = st.number_input(
                "تخفیف",
                min_value=0.0,
                value=existing_discount,
                step=5.0,
                key=f"discount_{p_id}_{selected_tooth}",
            )

            tax = st.number_input(
                "مالیه",
                min_value=0.0,
                value=existing_tax,
                step=5.0,
                key=f"tax_{p_id}_{selected_tooth}",
            )

            paid_amount = st.number_input(
                "مقدار پرداخت‌شده",
                min_value=0.0,
                value=existing_paid_amount,
                step=10.0,
                key=f"paid_amount_{p_id}_{selected_tooth}",
            )

            existing_payment_method = safe_option(
                invoice_record.get("payment_method", "نقدی"),
                PAYMENT_METHOD_OPTIONS,
                "نقدی",
            )

            payment_method = st.selectbox(
                "روش پرداخت",
                PAYMENT_METHOD_OPTIONS,
                index=PAYMENT_METHOD_OPTIONS.index(existing_payment_method),
                key=f"payment_method_{p_id}_{selected_tooth}",
            )

            existing_payment_status = safe_option(
                invoice_record.get("payment_status", "خودکار"),
                PAYMENT_STATUS_OPTIONS,
                "خودکار",
            )

            payment_status = st.selectbox(
                "وضعیت پرداخت",
                PAYMENT_STATUS_OPTIONS,
                index=PAYMENT_STATUS_OPTIONS.index(existing_payment_status),
                key=f"payment_status_{p_id}_{selected_tooth}",
            )

            payment_notes = st.text_area(
                "یادداشت پرداخت",
                value=invoice_record.get("payment_notes", ""),
                height=90,
                placeholder="بیمه، قسط، باقی‌مانده، توضیحات پرداخت...",
                key=f"payment_notes_{p_id}_{selected_tooth}",
            )

            save_invoice_btn = st.form_submit_button(
                "💾 ثبت بل و پرداخت",
                use_container_width=True,
                type="primary",
            )

            if save_invoice_btn:
                result = save_tooth_invoice_record(
                    patient_id=p_id,
                    tooth_code=selected_tooth,
                    invoice_title=invoice_title,
                    treatment_cost=treatment_cost,
                    material_cost=material_cost,
                    lab_cost=lab_cost,
                    discount=discount,
                    tax=tax,
                    paid_amount=paid_amount,
                    payment_method=payment_method,
                    payment_status=payment_status,
                    payment_notes=payment_notes,
                )

                st.success(
                    f"✅ بل ثبت شد | مجموع: {result['total_amount']:,.2f} افغانی | "
                    f"پرداخت‌شده: {result['paid_amount']:,.2f} افغانی | "
                    f"باقی‌مانده: {result['balance']:,.2f} افغانی | "
                    f"وضعیت: {result['payment_status']}"
                )
                rerun_app()

    st.markdown("---")
    section_card("🧾 پرینت بل A5 برای مریض", "برای پرینت دقیق، بل را باز کنید و در تنظیمات پرینتر Actual Size انتخاب شود.")

    print_col1, print_col2 = st.columns([1, 1])

    with print_col1:
        show_print_preview = st.button(
            "🧾 نمایش بل A5 برای پرینت",
            use_container_width=True,
            key=f"show_a5_invoice_print_{p_id}_{selected_tooth}",
        )

    with print_col2:
        refresh_invoice_btn = st.button(
            "🔄 تازه‌سازی معلومات بل",
            use_container_width=True,
            key=f"refresh_a5_invoice_{p_id}_{selected_tooth}",
        )

    if refresh_invoice_btn:
        rerun_app()

    if show_print_preview:
        patient_info_for_print = load_patient_basic_info(p_id)
        invoice_data_for_print = load_tooth_invoice_record(p_id, selected_tooth)
        detail_data_for_print = load_tooth_detail_record(p_id, selected_tooth)

        if not invoice_data_for_print:
            st.warning("⚠️ برای این دندان هنوز بل ثبت نشده است. اول بل و پرداخت را ثبت کنید.")
        else:
            a5_invoice_html = build_a5_invoice_html(
                patient_id=p_id,
                patient_info=patient_info_for_print,
                tooth_code=selected_tooth,
                tooth_type=selected_tooth_type,
                detail_data=detail_data_for_print,
                invoice_data=invoice_data_for_print,
            )

            components.html(
                a5_invoice_html,
                height=900,
                scrolling=True,
            )

            st.download_button(
                label="⬇️ دانلود بل A5 به شکل HTML",
                data=a5_invoice_html,
                file_name=f"a5_bill_patient_{p_id}_tooth_{selected_tooth}.html",
                mime="text/html",
                use_container_width=True,
                key=f"download_a5_invoice_{p_id}_{selected_tooth}",
            )

    st.markdown("---")
    section_card("📋 تمام سوابق مدیریت دندان‌ها", "نمایش تمام دندان‌های ثبت‌شده، وضعیت کلینیکی، بل، پرداخت و باقی‌مانده")

    with get_connection() as conn:
        records_df = pd.read_sql_query("""
            SELECT
                c.tooth_code AS 'دندان',
                c.tooth_type AS 'نوع',
                c.status AS 'حالت',
                COALESCE(d.dental_problems, '') AS 'مشکلات',
                COALESCE(d.problem_severity, '') AS 'شدت',
                COALESCE(d.proposed_treatment, '') AS 'تداوی',
                COALESCE(d.treatment_priority, '') AS 'اولویت',
                COALESCE(d.treatment_status, '') AS 'وضعیت تداوی',
                COALESCE(i.total_amount, 0) AS 'مجموع',
                COALESCE(i.paid_amount, 0) AS 'پرداخت‌شده',
                COALESCE(i.balance, 0) AS 'باقی‌مانده',
                COALESCE(i.payment_status, '') AS 'وضعیت پرداخت',
                c.updated_at AS 'آخرین تغییر'
            FROM patient_dental_chart_items c
            LEFT JOIN patient_tooth_details d
                ON c.patient_id = d.patient_id
                AND c.tooth_code = d.tooth_code
            LEFT JOIN patient_tooth_invoices i
                ON c.patient_id = i.patient_id
                AND c.tooth_code = i.tooth_code
            WHERE c.patient_id = ?
            ORDER BY
                CASE
                    WHEN c.tooth_code GLOB '[0-9]*' THEN CAST(c.tooth_code AS INTEGER)
                    ELSE 100
                END,
                c.tooth_code
        """, conn, params=(int(p_id),))

    if records_df.empty:
        st.info("تا هنوز هیچ سابقه‌ای برای دندان‌ها ثبت نشده است.")
    else:
        st.dataframe(records_df, use_container_width=True, hide_index=True)

        section_card("🗑️ حذف سوابق دندان", "حذف یک دندان یا حذف تمام سوابق دندان‌های همین مریض")

        delete_col1, delete_col2, delete_col3 = st.columns([1, 1, 1])

        with delete_col1:
            tooth_delete_options = records_df["دندان"].astype(str).tolist()

            tooth_to_delete = st.selectbox(
                "انتخاب دندان برای حذف",
                tooth_delete_options,
                key=f"delete_tooth_select_{p_id}",
            )

        with delete_col2:
            st.markdown("<div style='height: 29px;'></div>", unsafe_allow_html=True)

            delete_single_btn = st.button(
                "🗑️ حذف همین دندان",
                use_container_width=True,
                key=f"delete_single_tooth_btn_{p_id}",
            )

        with delete_col3:
            st.markdown("<div style='height: 29px;'></div>", unsafe_allow_html=True)

            delete_all_btn = st.button(
                "🔥 حذف تمام سوابق",
                use_container_width=True,
                key=f"delete_all_teeth_btn_{p_id}",
            )

        if delete_single_btn:
            st.session_state[f"confirm_delete_single_{p_id}"] = True
            st.session_state[f"tooth_to_delete_{p_id}"] = tooth_to_delete

        if st.session_state.get(f"confirm_delete_single_{p_id}", False):
            selected_delete_tooth = st.session_state.get(f"tooth_to_delete_{p_id}", tooth_to_delete)

            st.warning(f"⚠️ آیا مطمئن هستید که سابقه دندان {selected_delete_tooth} حذف شود؟")

            confirm_col1, confirm_col2 = st.columns(2)

            with confirm_col1:
                if st.button(
                    "✅ بلی، حذف شود",
                    use_container_width=True,
                    key=f"confirm_single_delete_yes_{p_id}",
                ):
                    delete_single_tooth_record(
                        patient_id=p_id,
                        tooth_code=selected_delete_tooth,
                    )

                    st.session_state[f"confirm_delete_single_{p_id}"] = False

                    if manual_selected_key in st.session_state:
                        if st.session_state[manual_selected_key] == selected_delete_tooth:
                            st.session_state[manual_selected_key] = "1"

                    st.success(f"✅ سابقه دندان {selected_delete_tooth} حذف شد.")
                    rerun_app()

            with confirm_col2:
                if st.button(
                    "❌ لغو",
                    use_container_width=True,
                    key=f"confirm_single_delete_no_{p_id}",
                ):
                    st.session_state[f"confirm_delete_single_{p_id}"] = False
                    rerun_app()

        if delete_all_btn:
            st.session_state[f"confirm_delete_all_{p_id}"] = True

        if st.session_state.get(f"confirm_delete_all_{p_id}", False):
            st.error("⚠️ هشدار: با تایید این گزینه، تمام سوابق دندان‌های این مریض حذف می‌شود.")

            confirm_all_col1, confirm_all_col2 = st.columns(2)

            with confirm_all_col1:
                if st.button(
                    "✅ بلی، همه حذف شود",
                    use_container_width=True,
                    key=f"confirm_all_delete_yes_{p_id}",
                ):
                    delete_all_tooth_records(patient_id=p_id)

                    st.session_state[f"confirm_delete_all_{p_id}"] = False

                    if manual_selected_key in st.session_state:
                        st.session_state[manual_selected_key] = "1"

                    st.success("✅ تمام سوابق دندان‌های این مریض حذف شد.")
                    rerun_app()

            with confirm_all_col2:
                if st.button(
                    "❌ لغو",
                    use_container_width=True,
                    key=f"confirm_all_delete_no_{p_id}",
                ):
                    st.session_state[f"confirm_delete_all_{p_id}"] = False
                    rerun_app()


# =====================================================
# COMPATIBILITY FUNCTIONS FOR app.py IMPORTS
# =====================================================

def render_treatment_plan_selector():
    return render_treatment_plan_section()


def render_treatment_plan():
    return render_treatment_plan_section()


def render_treatment_plan_page():
    return render_treatment_plan_section()