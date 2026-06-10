# modules/dashboard.py
# =====================================================
# DASHBOARD - CONNECTED WITH EMR TAB 5 + TREATMENT PLAN
# Reads:
# - patient_invoices.unit_price
# - patient_payments.amount
# - patient_tooth_invoices.total_amount / paid_amount / balance
# NOTE: patients.cost / paid_amount / discount are intentionally excluded
# to prevent double counting when registration data is transferred to Treatment Plan.
# =====================================================

import streamlit as st
import pandas as pd
from datetime import datetime
import time

try:
    from modules.database import get_connection
except Exception:
    from database import get_connection





# =====================================================
# HELPERS
# =====================================================

def safe_float(value):
    try:
        return float(value or 0)
    except Exception:
        return 0.0


def safe_int(value):
    try:
        return int(value or 0)
    except Exception:
        return 0


def money(value):
    try:
        return f"{float(value or 0):,.0f}"
    except Exception:
        return "0"


def table_exists(conn, table_name):
    try:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,)
        ).fetchone()
        return row is not None
    except Exception:
        return False


def get_columns(conn, table_name):
    try:
        df = pd.read_sql_query(f"PRAGMA table_info({table_name})", conn)
        return df["name"].tolist()
    except Exception:
        return []


def ensure_column(conn, table_name, column_name, column_type):
    if not table_exists(conn, table_name):
        return

    columns = get_columns(conn, table_name)

    if column_name not in columns:
        conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}")
        conn.commit()


def ensure_dashboard_tables():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS patient_invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                invoice_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                service_name TEXT NOT NULL,
                unit_price REAL DEFAULT 0
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS patient_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                amount REAL DEFAULT 0,
                payment_method TEXT
            )
        """)

        conn.execute("""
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

        if table_exists(conn, "patients"):
            ensure_column(conn, "patients", "cost", "REAL DEFAULT 0")
            ensure_column(conn, "patients", "paid_amount", "REAL DEFAULT 0")
            ensure_column(conn, "patients", "discount", "REAL DEFAULT 0")
            ensure_column(conn, "patients", "status", "TEXT DEFAULT 'ACTIVE'")
            ensure_column(conn, "patients", "appointment_date", "TEXT")
            ensure_column(conn, "patients", "next_visit_date", "TEXT")
            ensure_column(conn, "patients", "next_visit_time", "TEXT")
            ensure_column(conn, "patients", "phone", "TEXT")
            ensure_column(conn, "patients", "service_type", "TEXT")

        conn.execute("CREATE INDEX IF NOT EXISTS idx_dash_patient_invoices_patient ON patient_invoices(patient_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_dash_patient_payments_patient ON patient_payments(patient_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_dash_tooth_invoices_patient ON patient_tooth_invoices(patient_id)")
        conn.commit()


def get_patient_name(row):
    first = str(row.get("first_name", "") or "")
    last = str(row.get("last_name", "") or "")
    full = f"{first} {last}".strip()

    if full:
        return full

    for col in ["name", "full_name", "patient_name"]:
        if col in row and row.get(col):
            return str(row.get(col))

    return f"Patient {row.get('id', '')}"


def rerun_app():
    try:
        st.rerun()
    except Exception:
        st.experimental_rerun()


# =====================================================
# MAIN DASHBOARD
# =====================================================

def render_dashboard():
    ensure_dashboard_tables()

    # =====================================================
    # LANGUAGE
    # =====================================================
    if "dashboard_language" not in st.session_state:
        st.session_state.dashboard_language = "dr"

    translations = {
        "dr": {
            "dashboard_title": "داشبورد مدیریت کلینیک",
            "dashboard_subtitle": "نمایش لحظه‌ای آمار، مالی، بیماران و پلان تداوی",
            "switch": "Switch to English 🇬🇧",
            "kpi_title": "📈 شاخص‌های کلیدی عملکرد",
            "total_patients": "تعداد بیماران",
            "total_revenue": "درآمد کل (AFN)",
            "total_paid": "پرداختی کل (AFN)",
            "balance": "مانده حساب (AFN)",
            "settled": "تسویه شده ✓",
            "outstanding": "مانده حساب",
            "analytics_title": "📊 آمار مالی و بیماران",
            "select_year": "📅 انتخاب سال",
            "chart_type": "📊 نوع نمودار",
            "line_chart": "نمودار خطی",
            "bar_chart": "نمودار ستونی",
            "area_chart": "نمودار منطقه‌ای",
            "period": "📆 بازه زمانی",
            "monthly": "ماهانه",
            "quarterly": "فصلی",
            "total_revenue_label": "💰 درآمد کل (AFN)",
            "revenue_note": "شامل: فاکتور مالی + Treatment Plan؛ هزینه ثبت بیمار حساب نمی‌شود",
            "patient_count_label": "👥 تعداد بیماران",
            "patient_note": "بر اساس نوبت بیماران",
            "revenue_details": "💰 جزئیات درآمد",
            "year": "سال",
            "total_revenue_year": "کل درآمد",
            "total_patients_year": "تعداد بیماران",
            "avg_per_patient": "میانگین به ازای هر بیمار",
            "monthly_avg": "میانگین ماهانه (AFN)",
            "monthly_revenue": "📆 درآمد ماهانه",
            "select_month": "انتخاب ماه",
            "patients_count": "تعداد بیماران",
            "average": "میانگین",
            "daily_revenue": "📅 درآمد روزانه",
            "select_date": "انتخاب تاریخ",
            "patient_list": "لیست بیماران در تاریخ",
            "patient": "بیمار",
            "top_services": "🔝 خدمات پرطرفدار",
            "total_services": "مجموع خدمات ثبت شده",
            "no_service_data": "ℹ️ اطلاعات خدمات در دسترس نیست",
            "no_data": "ℹ️ اطلاعاتی برای نمایش وجود ندارد",
            "today_appointments": "🗓 نوبت‌های امروز",
            "no_appointment": "📭 امروز هیچ نوبتی ثبت نشده است",
            "waiting": "در انتظار",
            "attendance_title": "🕒 ثبت ورود و خروج پرسنل",
            "check_in": "✅ ثبت ورود",
            "check_out": "🔚 ثبت خروج",
            "already_checked_in": "⚠️ شما قبلاً امروز ورود خود را ثبت کرده‌اید",
            "already_checked_out": "⚠️ شما قبلاً امروز خروج خود را ثبت کرده‌اید",
            "first_check_in": "⚠️ ابتدا باید ورود خود را ثبت کنید",
            "checkout_time_limit": "⏰ ثبت خروج فقط از ساعت {time} به بعد امکان‌پذیر است",
            "checkout_time_reached": "زمان خروج فرا رسیده است",
            "time_remaining": "زمان باقی‌مانده",
            "status_today": "وضعیت امروز",
            "completed": "ورود و خروج کامل شد",
            "checkin_done": "ورود ثبت شده - می‌توانید خروج ثبت کنید",
            "checkin_done_wait": "ورود ثبت شده - خروج از ساعت {time} فعال می‌شود",
            "not_registered": "ثبت نشده",
            "login_required": "⚠️ لطفاً ابتدا وارد سیستم شوید",
            "staff_not_found": "⚠️ کاربر '{username}' در لیست پرسنل ثبت نشده است",
            "contact_admin": "💡 لطفاً با مدیر سیستم تماس بگیرید",
            "admin_settings": "⚙️ تنظیمات پیشرفته",
            "work_hours": "⏰ تنظیمات ساعت کاری",
            "check_in_time": "ساعت ورود",
            "check_out_time": "ساعت خروج",
            "save_settings": "💾 ذخیره تنظیمات",
            "reset_attendance": "🗑️ بازنشانی حضور و غیاب",
            "reset_all": "🗑️ بازنشانی همه کارمندان",
            "reset_staff": "🔄 بازنشانی {name}",
            "reset_warning": "⚠️ تمام ورود و خروج‌های امروز پاک می‌شود.",
            "treatment_finance": "🦷 مالی Treatment Plan",
            "normal_finance": "💳 مالی عمومی",
            "general_finance": "معلومات ثبت بیمار؛ در مالی حساب نمی‌شود",
            "months": {
                1: "جنوری", 2: "فبروری", 3: "مارچ", 4: "اپریل",
                5: "می", 6: "جون", 7: "جولای", 8: "آگست",
                9: "سپتمبر", 10: "اکتوبر", 11: "نومبر", 12: "دسمبر"
            },
            "quarters": {
                1: "سه ماهه اول", 2: "سه ماهه دوم",
                3: "سه ماهه سوم", 4: "سه ماهه چهارم"
            }
        },
        "en": {
            "dashboard_title": "Clinic Management Dashboard",
            "dashboard_subtitle": "Live analytics, finance, patients and treatment plan overview",
            "switch": "تغییر به دری 🇦🇫",
            "kpi_title": "📈 Key Performance Indicators",
            "total_patients": "Total Patients",
            "total_revenue": "Total Revenue (AFN)",
            "total_paid": "Total Paid (AFN)",
            "balance": "Balance (AFN)",
            "settled": "Settled ✓",
            "outstanding": "Outstanding",
            "analytics_title": "📊 Revenue & Patient Analytics",
            "select_year": "📅 Select Year",
            "chart_type": "📊 Chart Type",
            "line_chart": "Line Chart",
            "bar_chart": "Bar Chart",
            "area_chart": "Area Chart",
            "period": "📆 Period",
            "monthly": "Monthly",
            "quarterly": "Quarterly",
            "total_revenue_label": "💰 Total Revenue (AFN)",
            "revenue_note": "Includes: Financial invoices + Treatment Plan; registration cost is excluded",
            "patient_count_label": "👥 Patient Count",
            "patient_note": "Based on patient appointments",
            "revenue_details": "💰 Revenue Details",
            "year": "Year",
            "total_revenue_year": "Total Revenue",
            "total_patients_year": "Total Patients",
            "avg_per_patient": "Average per Patient",
            "monthly_avg": "Monthly Average (AFN)",
            "monthly_revenue": "📆 Monthly Revenue",
            "select_month": "Select Month",
            "patients_count": "Patients",
            "average": "Average",
            "daily_revenue": "📅 Daily Revenue",
            "select_date": "Select Date",
            "patient_list": "Patient List on",
            "patient": "Patient",
            "top_services": "🔝 Top Services",
            "total_services": "Total Services",
            "no_service_data": "ℹ️ No service data available",
            "no_data": "ℹ️ No data to display",
            "today_appointments": "🗓 Today's Appointments",
            "no_appointment": "📭 No appointments for today",
            "waiting": "Waiting",
            "attendance_title": "🕒 Staff Attendance",
            "check_in": "✅ Check In",
            "check_out": "🔚 Check Out",
            "already_checked_in": "⚠️ You already checked in today",
            "already_checked_out": "⚠️ You already checked out today",
            "first_check_in": "⚠️ Check in first",
            "checkout_time_limit": "⏰ Check out is available after {time}",
            "checkout_time_reached": "Checkout time reached",
            "time_remaining": "Time remaining",
            "status_today": "Today's Status",
            "completed": "Check in and check out completed",
            "checkin_done": "Check in recorded - You can check out",
            "checkin_done_wait": "Check in recorded - Check out available after {time}",
            "not_registered": "Not registered",
            "login_required": "⚠️ Please login first",
            "staff_not_found": "⚠️ User '{username}' is not registered as staff",
            "contact_admin": "💡 Please contact administrator",
            "admin_settings": "⚙️ Advanced Settings",
            "work_hours": "⏰ Work Hours Settings",
            "check_in_time": "Check In Time",
            "check_out_time": "Check Out Time",
            "save_settings": "💾 Save Settings",
            "reset_attendance": "🗑️ Reset Attendance",
            "reset_all": "🗑️ Reset All Staff",
            "reset_staff": "🔄 Reset {name}",
            "reset_warning": "⚠️ Today attendance records will be deleted.",
            "treatment_finance": "🦷 Treatment Plan Finance",
            "normal_finance": "💳 Normal Finance",
            "general_finance": "Registration info; excluded from finance",
            "months": {
                1: "January", 2: "February", 3: "March", 4: "April",
                5: "May", 6: "June", 7: "July", 8: "August",
                9: "September", 10: "October", 11: "November", 12: "December"
            },
            "quarters": {
                1: "Q1", 2: "Q2", 3: "Q3", 4: "Q4"
            }
        }
    }

    def t(key):
        lang = st.session_state.get("dashboard_language", "dr")
        value = translations[lang]
        for part in key.split("."):
            value = value.get(part, {})
        return value if value else key

    # =====================================================
    # STYLES
    # =====================================================
    st.markdown("""
        <style>
        div.stButton > button:first-child {
            background: rgba(255,255,255,0.05) !important;
            color: #00C8FF !important;
            border: 2px solid #00C8FF !important;
            border-radius: 8px !important;
            padding: 4px 15px !important;
            font-weight: 500 !important;
            font-size: 12px !important;
            transition: all 0.3s ease !important;
            float: right !important;
        }

        div.stButton > button:first-child:hover {
            background: #00C8FF !important;
            color: #0A0F1F !important;
            box-shadow: 0 0 15px rgba(0,200,255,0.4) !important;
            border-color: transparent !important;
        }

        .dashboard-header {
            background: linear-gradient(135deg, #0A0F1F, #0E1629);
            padding: 20px 25px;
            border-radius: 25px;
            margin-bottom: 30px;
            border: 2px solid #00C8FF;
            box-shadow: 0 10px 25px -10px rgba(0,200,255,0.3);
            text-align: center;
            position: relative;
            overflow: hidden;
        }

        .dashboard-header h1 {
            color: white;
            font-size: 36px;
            font-weight: 700;
            margin: 10px 0 0 0;
            text-shadow: 0 0 15px #00C8FF;
        }

        .dashboard-header p {
            color: #7FBAFF;
            font-size: 16px;
            margin: 10px 0 0 0;
        }

        .animated-icon {
            font-size: 48px;
            display: inline-block;
            animation: pulse 2s ease-in-out infinite, float 3s ease-in-out infinite;
            margin-bottom: 10px;
            filter: drop-shadow(0 0 15px #00C8FF);
        }

        @keyframes pulse {
            0%,100% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.1); opacity: 0.9; }
        }

        @keyframes float {
            0%,100% { transform: translateY(0px); }
            50% { transform: translateY(-10px); }
        }

        .section-header {
            color: #00C8FF !important;
            border-bottom: 3px solid #0066FF;
            padding-bottom: 15px;
            margin: 30px 0 20px 0;
            font-weight: 700;
            font-size: 24px;
            text-shadow: 0 0 10px #00C8FF;
        }

        .chart-title {
            color: #00C8FF;
            font-size: 20px;
            font-weight: 600;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #0066FF;
            text-shadow: 0 0 10px #00C8FF;
        }

        .metric-card {
            background: linear-gradient(135deg, #141E36, #0E1629);
            padding: 25px;
            border-radius: 20px;
            border: 2px solid #00C8FF;
            box-shadow: 0 5px 15px -5px rgba(0,200,255,0.2);
            text-align: center;
            transition: all 0.3s ease;
            height: 100%;
        }

        .metric-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 25px -5px rgba(0,200,255,0.3);
        }

        .metric-value {
            color: white;
            font-size: 32px;
            font-weight: 700;
            margin: 10px 0 5px 0;
            text-shadow: 0 0 15px #00C8FF;
        }

        .metric-label {
            color: #7FBAFF;
            font-size: 14px;
            font-weight: 500;
        }

        .finance-breakdown {
            color: #7FBAFF;
            font-size: 11px;
            margin-top: 8px;
            line-height: 1.6;
        }

        .appointment-card {
            background: linear-gradient(135deg, #141E36, #0E1629);
            border-radius: 15px;
            padding: 15px;
            margin-bottom: 12px;
            border-right: 4px solid #00C8FF;
            transition: all 0.2s ease;
        }

        .appointment-card:hover {
            transform: translateX(-5px);
            box-shadow: 0 0 15px rgba(0,200,255,0.2);
        }

        .appointment-name {
            color: white;
            font-size: 16px;
            font-weight: 600;
        }

        .appointment-time {
            color: #00C8FF;
            font-size: 13px;
            font-weight: 500;
        }

        .appointment-service {
            color: #7FBAFF;
            font-size: 12px;
        }

        .appointment-phone {
            color: #4D9EFF;
            font-size: 11px;
            direction: ltr;
        }

        .no-appointment {
            background: #0E1629;
            border: 1px dashed #00C8FF;
            border-radius: 15px;
            padding: 30px;
            text-align: center;
        }

        .no-appointment span {
            color: #7FBAFF;
            font-size: 14px;
        }

        .stat-badge {
            background: #00C8FF;
            color: #0A0F1F;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
            display: inline-block;
        }

        .attendance-info {
            background: #0A0F1F;
            border: 1px solid #00C8FF;
            border-radius: 8px;
            padding: 10px;
            margin-bottom: 15px;
        }

        .attendance-info span {
            color: #7FBAFF;
            font-size: 13px;
        }

        .attendance-info strong {
            color: #00C8FF;
        }

        .time-warning {
            background: #1a1a2e;
            border-right: 3px solid #F39C12;
            padding: 8px;
            border-radius: 6px;
            margin: 10px 0;
        }

        .time-success {
            background: #1a1a2e;
            border-right: 3px solid #2ECC71;
            padding: 8px;
            border-radius: 6px;
            margin: 10px 0;
        }

        .admin-title {
            color: #00C8FF;
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 12px;
            border-bottom: 1px solid #00C8FF;
            padding-bottom: 5px;
        }

        .admin-warning {
            background: #1a1a2e;
            border-right: 3px solid #E74C3C;
            padding: 8px 12px;
            border-radius: 6px;
            margin: 10px 0;
            font-size: 12px;
            color: #E74C3C;
        }

        .hdr-status-box {
            background: #0A0F1F;
            border: 1px solid #00C8FF;
            border-radius: 8px;
            padding: 10px;
            margin-top: 15px;
            text-align: center;
        }

        .hdr-status-text {
            color: #7FBAFF;
            font-size: 13px;
        }
        </style>
    """, unsafe_allow_html=True)

    # =====================================================
    # LANGUAGE BUTTON
    # =====================================================
    current_lang = st.session_state.dashboard_language
    if st.button(t("switch")):
        st.session_state.dashboard_language = "en" if current_lang == "dr" else "dr"
        rerun_app()

    # =====================================================
    # LOAD DATA
    # =====================================================
    try:
        with get_connection() as conn:
            df = pd.read_sql_query("SELECT * FROM patients", conn)
            invoices_df = pd.read_sql_query("SELECT * FROM patient_invoices", conn)
            payments_df = pd.read_sql_query("SELECT * FROM patient_payments", conn)
            treatment_df = pd.read_sql_query("SELECT * FROM patient_tooth_invoices", conn)
    except Exception as e:
        st.error(f"❌ Database Error: {e}")
        return

    if df.empty:
        st.warning("⚠️ No patient data found in the database.")
        return

    # =====================================================
    # NORMALIZE FINANCIAL DATA
    # =====================================================
    if "cost" not in df.columns:
        df["cost"] = 0
    if "paid_amount" not in df.columns:
        df["paid_amount"] = 0
    if "discount" not in df.columns:
        df["discount"] = 0
    if "appointment_date" not in df.columns:
        df["appointment_date"] = None
    if "service_type" not in df.columns:
        df["service_type"] = ""

    if invoices_df.empty:
        invoices_df = pd.DataFrame(columns=["patient_id", "invoice_date", "service_name", "unit_price"])

    if payments_df.empty:
        payments_df = pd.DataFrame(columns=["patient_id", "payment_date", "amount", "payment_method"])

    if treatment_df.empty:
        treatment_df = pd.DataFrame(columns=[
            "patient_id", "tooth_code", "tooth_type", "invoice_title",
            "total_amount", "paid_amount", "balance", "payment_status", "updated_at"
        ])

    for col in ["cost", "paid_amount", "discount"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    if "unit_price" in invoices_df.columns:
        invoices_df["unit_price"] = pd.to_numeric(invoices_df["unit_price"], errors="coerce").fillna(0)
    else:
        invoices_df["unit_price"] = 0

    if "amount" in payments_df.columns:
        payments_df["amount"] = pd.to_numeric(payments_df["amount"], errors="coerce").fillna(0)
    else:
        payments_df["amount"] = 0

    for col in ["total_amount", "paid_amount", "balance"]:
        if col not in treatment_df.columns:
            treatment_df[col] = 0
        treatment_df[col] = pd.to_numeric(treatment_df[col], errors="coerce").fillna(0)

    # =====================================================
    # FINANCIAL CALCULATION
    # =====================================================
    # مهم:
    # هزینه‌های ثبت بیمار از داشبورد مالی قطع شده‌اند.
    # دلیل: همان هزینه‌ها بعد از انتقال به Treatment Plan داخل patient_tooth_invoices می‌آیند.
    # اگر patients.cost / paid_amount / discount اینجا جمع شود، درآمد دو برابر دیده می‌شود.
    total_revenue_from_patients = 0
    total_paid_from_patients = 0
    total_discount = 0

    total_revenue_from_invoices = invoices_df["unit_price"].sum()
    total_revenue_from_treatment = treatment_df["total_amount"].sum()

    total_revenue = total_revenue_from_invoices + total_revenue_from_treatment

    total_paid_from_payments = payments_df["amount"].sum()
    total_paid_from_treatment = treatment_df["paid_amount"].sum()

    total_paid = total_paid_from_payments + total_paid_from_treatment

    remaining_balance = total_revenue - total_paid
    if remaining_balance < 0:
        remaining_balance = 0

    total_patients = len(df)

    # =====================================================
    # HEADER
    # =====================================================
    st.markdown(f"""
        <div class="dashboard-header">
            <div class="animated-icon">📊</div>
            <h1>{t('dashboard_title')}</h1>
            <p>{t('dashboard_subtitle')}</p>
        </div>
    """, unsafe_allow_html=True)

    # =====================================================
    # KPI CARDS
    # =====================================================
    st.markdown(f'<div class="section-header">{t("kpi_title")}</div>', unsafe_allow_html=True)

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:32px; margin-bottom:10px; color:#00C8FF;">👥</div>
                <div class="metric-value">{total_patients:,}</div>
                <div class="metric-label">{t('total_patients')}</div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:32px; margin-bottom:10px; color:#00C8FF;">💰</div>
                <div class="metric-value">{money(total_revenue)}</div>
                <div class="metric-label">{t('total_revenue')}</div>
                <div class="finance-breakdown">
                    {t('normal_finance')}: {money(total_revenue_from_invoices)}<br>
                    {t('treatment_finance')}: {money(total_revenue_from_treatment)}<br>
                    {t('general_finance')}
                </div>
            </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:32px; margin-bottom:10px; color:#4D9EFF;">💳</div>
                <div class="metric-value">{money(total_paid)}</div>
                <div class="metric-label">{t('total_paid')}</div>
                <div class="finance-breakdown">
                    {t('normal_finance')}: {money(total_paid_from_payments)}<br>
                    {t('treatment_finance')}: {money(total_paid_from_treatment)}<br>
                    {t('general_finance')}
                </div>
            </div>
        """, unsafe_allow_html=True)

    with col4:
        balance_color = "#00C8FF" if remaining_balance <= 0 else "#FF6B6B"
        balance_text = t("settled") if remaining_balance <= 0 else t("outstanding")

        st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:32px; margin-bottom:10px; color:#00C8FF;">⚖️</div>
                <div class="metric-value" style="color:{balance_color};">{money(remaining_balance)}</div>
                <div class="metric-label">{t('balance')}</div>
                <div style="margin-top:10px; font-size:11px; color:{balance_color};">{balance_text}</div>
                <div class="finance-breakdown">
                    Treatment Balance: {money(treatment_df["balance"].sum())}
                </div>
            </div>
        """, unsafe_allow_html=True)

    st.markdown('<div style="margin:20px 0;"></div>', unsafe_allow_html=True)

    # =====================================================
    # DATE PREP
    # =====================================================
    df["appointment_date"] = pd.to_datetime(df["appointment_date"], errors="coerce")
    invoices_df["invoice_date"] = pd.to_datetime(invoices_df.get("invoice_date"), errors="coerce")
    treatment_df["updated_at"] = pd.to_datetime(treatment_df.get("updated_at"), errors="coerce")

    df_dates = df.dropna(subset=["appointment_date"]).copy()
    invoice_dates = invoices_df.dropna(subset=["invoice_date"]).copy()
    treatment_dates = treatment_df.dropna(subset=["updated_at"]).copy()

    years = set()

    if not df_dates.empty:
        years.update(df_dates["appointment_date"].dt.year.dropna().astype(int).tolist())

    if not invoice_dates.empty:
        years.update(invoice_dates["invoice_date"].dt.year.dropna().astype(int).tolist())

    if not treatment_dates.empty:
        years.update(treatment_dates["updated_at"].dt.year.dropna().astype(int).tolist())

    available_years = sorted(years)

    # =====================================================
    # CHARTS
    # =====================================================
    if available_years:
        st.markdown(f'<div class="chart-title">{t("analytics_title")}</div>', unsafe_allow_html=True)

        col_year, col_chart_type, col_period = st.columns(3)

        with col_year:
            selected_year = st.selectbox(
                t("select_year"),
                available_years,
                index=len(available_years) - 1,
                key="dashboard_year"
            )

        with col_chart_type:
            chart_type_display = st.selectbox(
                t("chart_type"),
                [t("line_chart"), t("bar_chart"), t("area_chart")],
                index=0,
                key="dashboard_chart_type"
            )

        with col_period:
            period_type = st.selectbox(
                t("period"),
                [t("monthly"), t("quarterly")],
                index=0,
                key="dashboard_period_type"
            )

        def get_revenue_by_period(data_type="monthly"):
            if data_type == "monthly":
                revenue_dict = {m: 0 for m in range(1, 13)}
                patient_count_dict = {m: 0 for m in range(1, 13)}
            else:
                revenue_dict = {q: 0 for q in range(1, 5)}
                patient_count_dict = {q: 0 for q in range(1, 5)}

            if not df_dates.empty:
                patients_year = df_dates[df_dates["appointment_date"].dt.year == selected_year].copy()

                if data_type == "monthly":
                    for month in range(1, 13):
                        month_data = patients_year[patients_year["appointment_date"].dt.month == month]
                        # Registration cost is excluded from finance to avoid double counting.
                        patient_count_dict[month] += len(month_data)
                else:
                    patients_year["quarter"] = patients_year["appointment_date"].dt.quarter
                    for q in range(1, 5):
                        quarter_data = patients_year[patients_year["quarter"] == q]
                        # Registration cost is excluded from finance to avoid double counting.
                        patient_count_dict[q] += len(quarter_data)

            if not invoice_dates.empty:
                invoices_year = invoice_dates[invoice_dates["invoice_date"].dt.year == selected_year].copy()

                if data_type == "monthly":
                    for month in range(1, 13):
                        month_data = invoices_year[invoices_year["invoice_date"].dt.month == month]
                        revenue_dict[month] += month_data["unit_price"].sum()
                else:
                    invoices_year["quarter"] = invoices_year["invoice_date"].dt.quarter
                    for q in range(1, 5):
                        quarter_data = invoices_year[invoices_year["quarter"] == q]
                        revenue_dict[q] += quarter_data["unit_price"].sum()

            if not treatment_dates.empty:
                treatment_year = treatment_dates[treatment_dates["updated_at"].dt.year == selected_year].copy()

                if data_type == "monthly":
                    for month in range(1, 13):
                        month_data = treatment_year[treatment_year["updated_at"].dt.month == month]
                        revenue_dict[month] += month_data["total_amount"].sum()
                else:
                    treatment_year["quarter"] = treatment_year["updated_at"].dt.quarter
                    for q in range(1, 5):
                        quarter_data = treatment_year[treatment_year["quarter"] == q]
                        revenue_dict[q] += quarter_data["total_amount"].sum()

            return revenue_dict, patient_count_dict

        period_key = "monthly" if period_type == t("monthly") else "quarterly"
        revenue_data, patient_data = get_revenue_by_period(period_key)

        months_local = t("months")
        quarters_local = t("quarters")

        if period_key == "monthly":
            revenue_chart_df = pd.DataFrame({
                "period": list(revenue_data.keys()),
                "revenue": list(revenue_data.values())
            })
            revenue_chart_df["period_name"] = revenue_chart_df["period"].map(months_local)
            revenue_chart_df = revenue_chart_df.set_index("period_name")

            patients_chart_df = pd.DataFrame({
                "period": list(patient_data.keys()),
                "patient_count": list(patient_data.values())
            })
            patients_chart_df["period_name"] = patients_chart_df["period"].map(months_local)
            patients_chart_df = patients_chart_df.set_index("period_name")
            chart_height = 350
        else:
            revenue_chart_df = pd.DataFrame({
                "period": list(revenue_data.keys()),
                "revenue": list(revenue_data.values())
            })
            revenue_chart_df["period_name"] = revenue_chart_df["period"].map(quarters_local)
            revenue_chart_df = revenue_chart_df.set_index("period_name")

            patients_chart_df = pd.DataFrame({
                "period": list(patient_data.keys()),
                "patient_count": list(patient_data.values())
            })
            patients_chart_df["period_name"] = patients_chart_df["period"].map(quarters_local)
            patients_chart_df = patients_chart_df.set_index("period_name")
            chart_height = 300

        col_rev, col_pat = st.columns(2)

        with col_rev:
            st.markdown(
                f'<p style="color:#00C8FF; font-size:14px; margin-bottom:10px;">{t("total_revenue_label")}</p>',
                unsafe_allow_html=True
            )
            st.caption(t("revenue_note"))

            if chart_type_display == t("line_chart"):
                st.line_chart(revenue_chart_df["revenue"], height=chart_height)
            elif chart_type_display == t("bar_chart"):
                st.bar_chart(revenue_chart_df["revenue"], height=chart_height)
            else:
                st.area_chart(revenue_chart_df["revenue"], height=chart_height)

        with col_pat:
            st.markdown(
                f'<p style="color:#00C8FF; font-size:14px; margin-bottom:10px;">{t("patient_count_label")}</p>',
                unsafe_allow_html=True
            )
            st.caption(t("patient_note"))

            if chart_type_display == t("line_chart"):
                st.line_chart(patients_chart_df["patient_count"], height=chart_height)
            elif chart_type_display == t("bar_chart"):
                st.bar_chart(patients_chart_df["patient_count"], height=chart_height)
            else:
                st.area_chart(patients_chart_df["patient_count"], height=chart_height)

        st.markdown('<div style="margin:30px 0;"></div>', unsafe_allow_html=True)

        # =====================================================
        # YEAR DETAILS
        # =====================================================
        st.markdown(f'<div class="chart-title">{t("revenue_details")}</div>', unsafe_allow_html=True)

        total_year_revenue = sum(revenue_data.values())
        total_year_patients = sum(patient_data.values())
        avg_per_patient = total_year_revenue / total_year_patients if total_year_patients > 0 else 0

        col_yr1, col_yr2, col_yr3 = st.columns(3)

        with col_yr1:
            st.markdown(f"""
            <div class="metric-card" style="padding:15px;">
                <div style="font-size:24px;">📅</div>
                <div class="metric-value" style="font-size:22px;">{selected_year}</div>
                <div class="metric-label">{t('year')}</div>
                <div style="margin-top:10px; font-size:13px; color:#00C8FF;">{t('total_revenue_year')}</div>
                <div style="font-size:20px; font-weight:700;">{money(total_year_revenue)} AFN</div>
            </div>
            """, unsafe_allow_html=True)

        with col_yr2:
            st.markdown(f"""
            <div class="metric-card" style="padding:15px;">
                <div style="font-size:24px;">👥</div>
                <div class="metric-value" style="font-size:22px;">{total_year_patients}</div>
                <div class="metric-label">{t('total_patients_year')}</div>
                <div style="margin-top:10px; font-size:13px; color:#4D9EFF;">{t('avg_per_patient')}</div>
                <div style="font-size:18px; font-weight:700;">{money(avg_per_patient)} AFN</div>
            </div>
            """, unsafe_allow_html=True)

        with col_yr3:
            monthly_avg = total_year_revenue / 12
            st.markdown(f"""
            <div class="metric-card" style="padding:15px;">
                <div style="font-size:24px;">📈</div>
                <div class="metric-value" style="font-size:22px;">{money(monthly_avg)}</div>
                <div class="metric-label">{t('monthly_avg')}</div>
            </div>
            """, unsafe_allow_html=True)

        # =====================================================
        # MONTHLY DETAILS
        # =====================================================
        st.markdown('<div style="margin:20px 0;"></div>', unsafe_allow_html=True)
        st.markdown(
            f'<h4 style="color:#00C8FF; margin-bottom:15px;">{t("monthly_revenue")}</h4>',
            unsafe_allow_html=True
        )

        col_month_select, col_month_revenue = st.columns([1, 2])

        with col_month_select:
            selected_month_num = st.selectbox(
                t("select_month"),
                options=list(range(1, 13)),
                format_func=lambda x: months_local[x],
                index=datetime.now().month - 1 if selected_year == datetime.now().year else 0,
                key="dashboard_month_select"
            )

        month_revenue = revenue_data.get(selected_month_num, 0)
        month_patients = patient_data.get(selected_month_num, 0)
        month_avg = month_revenue / month_patients if month_patients > 0 else 0

        with col_month_revenue:
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#141E36,#0E1629); border-radius:15px; padding:15px; border:1px solid #00C8FF;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                    <div>
                        <span style="color:#7FBAFF; font-size:13px;">{months_local[selected_month_num]} {selected_year}</span>
                        <div style="font-size:28px; font-weight:700; color:#00C8FF;">{money(month_revenue)} AFN</div>
                    </div>
                    <div style="text-align:right;">
                        <div><span style="color:#7FBAFF;">{t('patients_count')}:</span> <span style="color:white; font-weight:600;">{month_patients}</span></div>
                        <div><span style="color:#7FBAFF;">{t('average')}:</span> <span style="color:#4D9EFF;">{money(month_avg)} AFN</span></div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        # =====================================================
        # DAILY DETAILS
        # =====================================================
        st.markdown('<div style="margin:30px 0;"></div>', unsafe_allow_html=True)
        st.markdown(
            f'<h4 style="color:#00C8FF; margin-bottom:15px;">{t("daily_revenue")}</h4>',
            unsafe_allow_html=True
        )

        all_dates = []

        if not df_dates.empty:
            all_dates.extend(df_dates["appointment_date"].dt.date.dropna().unique())

        if not invoice_dates.empty:
            all_dates.extend(invoice_dates["invoice_date"].dt.date.dropna().unique())

        if not treatment_dates.empty:
            all_dates.extend(treatment_dates["updated_at"].dt.date.dropna().unique())

        available_dates = sorted(set(all_dates))

        if available_dates:
            col_date_select, col_date_revenue = st.columns([1, 2])

            with col_date_select:
                selected_date = st.date_input(
                    t("select_date"),
                    value=available_dates[-1],
                    min_value=min(available_dates),
                    max_value=max(available_dates),
                    key="dashboard_date_select"
                )

            daily_revenue = 0
            daily_patients = 0

            if not df_dates.empty:
                day_patients = df_dates[df_dates["appointment_date"].dt.date == selected_date]
                # Registration cost is excluded from revenue; this keeps patient count only.
                daily_patients += len(day_patients)
            else:
                day_patients = pd.DataFrame()

            if not invoice_dates.empty:
                day_invoices = invoice_dates[invoice_dates["invoice_date"].dt.date == selected_date]
                daily_revenue += day_invoices["unit_price"].sum()

            if not treatment_dates.empty:
                day_treatment = treatment_dates[treatment_dates["updated_at"].dt.date == selected_date]
                daily_revenue += day_treatment["total_amount"].sum()

            daily_avg = daily_revenue / daily_patients if daily_patients > 0 else 0

            with col_date_revenue:
                st.markdown(f"""
                <div style="background:linear-gradient(135deg,#141E36,#0E1629); border-radius:15px; padding:15px; border:1px solid #00C8FF;">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                        <div>
                            <span style="color:#7FBAFF; font-size:13px;">{selected_date.strftime('%d %B %Y')}</span>
                            <div style="font-size:28px; font-weight:700; color:#00C8FF;">{money(daily_revenue)} AFN</div>
                        </div>
                        <div style="text-align:right;">
                            <div><span style="color:#7FBAFF;">{t('patients_count')}:</span> <span style="color:white; font-weight:600;">{daily_patients}</span></div>
                            <div><span style="color:#7FBAFF;">{t('average')}:</span> <span style="color:#4D9EFF;">{money(daily_avg)} AFN</span></div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            if daily_patients > 0 and not day_patients.empty:
                with st.expander(f"{t('patient_list')} {selected_date.strftime('%d %B %Y')} ({daily_patients} {t('patient')})"):
                    for _, row in day_patients.iterrows():
                        service_type = str(row.get("service_type", "---") or "---")
                        patient_name = get_patient_name(row)
                        st.markdown(f"""
                        <div style="background:#0E1629; border-radius:8px; padding:8px 12px; margin-bottom:5px; border-right:3px solid #00C8FF;">
                            <div style="display:flex; justify-content:space-between;">
                                <span style="color:white;">👤 {patient_name}</span>
                                <span style="color:#00C8FF;">ثبت بیمار</span>
                            </div>
                            <div style="font-size:12px; color:#7FBAFF;">🦷 {service_type[:40]}</div>
                        </div>
                        """, unsafe_allow_html=True)
        else:
            st.info(t("no_data"))

        # =====================================================
        # TOP SERVICES
        # =====================================================
        st.markdown('<div style="margin:30px 0;"></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="chart-title">{t("top_services")}</div>', unsafe_allow_html=True)

        service_frames = []

        if "service_type" in df_dates.columns and not df_dates.empty:
            df_year = df_dates[df_dates["appointment_date"].dt.year == selected_year].copy()
            df_year["service_clean"] = df_year["service_type"].astype(str).str.split("(").str[0].str.strip()
            service_frames.append(df_year["service_clean"])

        if "service_name" in invoice_dates.columns and not invoice_dates.empty:
            inv_year = invoice_dates[invoice_dates["invoice_date"].dt.year == selected_year].copy()
            service_frames.append(inv_year["service_name"].astype(str))

        if "invoice_title" in treatment_dates.columns and not treatment_dates.empty:
            treat_year = treatment_dates[treatment_dates["updated_at"].dt.year == selected_year].copy()
            service_frames.append(("دندان " + treat_year["tooth_code"].astype(str) + " - " + treat_year["invoice_title"].astype(str)))

        if service_frames:
            service_series = pd.concat(service_frames, ignore_index=True)
            service_series = service_series[service_series.astype(str).str.strip() != ""]
            service_counts = service_series.value_counts().head(6)

            if not service_counts.empty:
                max_count = service_counts.max()
                total_count = service_counts.sum()
                service_cols = st.columns(2)

                for idx, (service, count) in enumerate(service_counts.items()):
                    percent = (count / max_count) * 100
                    percent_of_total = (count / total_count) * 100

                    with service_cols[idx % 2]:
                        st.markdown(f"""
                        <div style="margin-bottom:15px;">
                            <div style="display:flex; justify-content:space-between; margin-bottom:5px;">
                                <span style="color:white; font-weight:500; font-size:13px;">{str(service)[:35]}</span>
                                <span style="color:#00C8FF; font-weight:600; font-size:12px;">{count} ({percent_of_total:.0f}%)</span>
                            </div>
                            <div style="background:#1A2745; height:8px; border-radius:4px; overflow:hidden;">
                                <div style="background:linear-gradient(90deg,#00C8FF,#0066FF); width:{percent}%; height:100%; border-radius:4px;"></div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                st.markdown(f"""
                <div style="background:#0E1629; border-radius:10px; padding:10px; margin-top:10px; text-align:center;">
                    <span style="color:#7FBAFF; font-size:12px;">📊 {t('total_services')}: {total_count}</span>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info(t("no_service_data"))
        else:
            st.info(t("no_service_data"))

    else:
        st.info(t("no_data"))

    # =====================================================
    # TREATMENT PLAN FINANCE TABLE
    # =====================================================
    st.markdown('<div style="margin:30px 0;"></div>', unsafe_allow_html=True)
    st.markdown('<div class="chart-title">🦷 Treatment Plan Finance Live</div>', unsafe_allow_html=True)

    if treatment_df.empty:
        st.info("هنوز هیچ هزینه‌ای از Treatment Plan ثبت نشده است.")
    else:
        treatment_show = treatment_df.copy()

        show_cols = [
            "patient_id", "tooth_code", "tooth_type", "invoice_title",
            "total_amount", "paid_amount", "balance", "payment_status", "updated_at"
        ]

        for col in show_cols:
            if col not in treatment_show.columns:
                treatment_show[col] = ""

        treatment_show = treatment_show[show_cols].rename(columns={
            "patient_id": "آی‌دی مریض",
            "tooth_code": "دندان",
            "tooth_type": "نوع دندان",
            "invoice_title": "عنوان بل",
            "total_amount": "مجموع",
            "paid_amount": "پرداخت‌شده",
            "balance": "باقی‌مانده",
            "payment_status": "وضعیت پرداخت",
            "updated_at": "آخرین تغییر",
        })

        st.dataframe(treatment_show, use_container_width=True, hide_index=True)

    # =====================================================
    # TODAY APPOINTMENTS
    # =====================================================
    st.markdown('<div style="margin:30px 0;"></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="chart-title">{t("today_appointments")}</div>', unsafe_allow_html=True)

    try:
        with get_connection() as conn:
            all_patients = pd.read_sql_query("""
                SELECT id, first_name, last_name, phone, service_type, next_visit_date, next_visit_time
                FROM patients
                WHERE COALESCE(status, 'ACTIVE') IN ('ACTIVE', 'active', 'Active')
                ORDER BY next_visit_time
            """, conn)
    except Exception:
        all_patients = pd.DataFrame()

    today_str = datetime.now().strftime("%Y-%m-%d")

    if not all_patients.empty and "next_visit_date" in all_patients.columns:
        all_patients["next_visit_date_clean"] = pd.to_datetime(all_patients["next_visit_date"], errors="coerce")
        today_appointments = all_patients[
            all_patients["next_visit_date_clean"] == pd.to_datetime(today_str)
        ].copy()

        if "next_visit_time" in today_appointments.columns:
            today_appointments = today_appointments.sort_values("next_visit_time")

        if not today_appointments.empty:
            st.markdown(f"""
            <div style="background:#0E1629; border:1px solid #00C8FF; border-radius:10px; padding:10px 15px; margin-bottom:15px;">
                <span style="color:#00C8FF;">📋 {t('today_appointments')}: <strong>{len(today_appointments)}</strong></span>
            </div>
            """, unsafe_allow_html=True)

            for _, row in today_appointments.iterrows():
                time_display = row["next_visit_time"] if pd.notna(row["next_visit_time"]) else "---"
                phone_display = row["phone"] if pd.notna(row["phone"]) else "---"
                service_raw = str(row["service_type"] or "---")
                service_display = service_raw[:30] + "..." if len(service_raw) > 30 else service_raw
                patient_name = f"{row.get('first_name', '')} {row.get('last_name', '')}".strip()

                st.markdown(f"""
                <div class="appointment-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                        <div>
                            <div class="appointment-name">👤 {patient_name}</div>
                            <div class="appointment-service">🦷 {service_display}</div>
                            <div class="appointment-phone">📞 {phone_display}</div>
                        </div>
                        <div style="text-align:left;">
                            <div class="appointment-time">⏰ {time_display}</div>
                            <span class="stat-badge">{t('waiting')}</span>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="no-appointment">
                <span>{t('no_appointment')}</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info(t("no_data"))

    # =====================================================
    # STAFF ATTENDANCE
    # =====================================================
    st.markdown('<div style="margin:30px 0;"></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="chart-title" style="text-align:center;">{t("attendance_title")}</div>', unsafe_allow_html=True)

    current_username = None

    if "user_info" in st.session_state and st.session_state.user_info:
        current_username = st.session_state.user_info.get("username")

    if not current_username:
        current_username = st.session_state.get("username")

    if not current_username:
        st.warning(t("login_required"))
        return

    today_date = datetime.now().strftime("%Y-%m-%d")
    now_time = datetime.now().strftime("%H:%M:%S")
    now_hour = datetime.now().hour
    now_minute = datetime.now().minute

    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staff_attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER,
                staff_username TEXT,
                date TEXT,
                check_in TEXT,
                check_out TEXT,
                status TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                default_check_in TEXT DEFAULT '08:00',
                default_check_out TEXT DEFAULT '16:00',
                updated_by TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("SELECT COUNT(*) FROM attendance_settings")

        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT INTO attendance_settings (
                    default_check_in,
                    default_check_out,
                    updated_by
                )
                VALUES ('08:00', '16:00', 'system')
            """)

        conn.commit()

    with get_connection() as conn:
        settings = conn.execute("""
            SELECT default_check_in, default_check_out
            FROM attendance_settings
            LIMIT 1
        """).fetchone()

    default_check_in = settings[0] if settings else "08:00"
    default_check_out = settings[1] if settings else "16:00"

    check_out_hour = int(default_check_out.split(":")[0])
    check_out_minute = int(default_check_out.split(":")[1])

    try:
        with get_connection() as conn:
            staff_info = conn.execute("""
                SELECT
                    s.id,
                    s.first_name,
                    s.last_name,
                    s.position,
                    s.username,
                    COALESCE(u.role, 'staff') AS role
                FROM staff s
                LEFT JOIN users u ON u.username = s.username
                WHERE s.username = ?
                LIMIT 1
            """, (current_username,)).fetchone()
    except Exception:
        staff_info = None

    if not staff_info:
        st.warning(t("staff_not_found").format(username=current_username))
        st.info(t("contact_admin"))
        return

    staff_id = staff_info[0]
    staff_first = staff_info[1]
    staff_last = staff_info[2]
    staff_position = staff_info[3]
    staff_username = staff_info[4]
    user_role = staff_info[5] if len(staff_info) > 5 else "staff"
    staff_fullname = f"{staff_first} {staff_last}"

    st.markdown(f"""
    <div class="attendance-info">
        <div style="display:flex; justify-content:space-between; flex-wrap:wrap;">
            <span>👤 <strong>{staff_fullname}</strong> - {staff_position}</span>
            <span>📅 <strong>{today_date}</strong></span>
            <span>⏰ {t('check_in_time')}: <strong>{default_check_in}</strong></span>
            <span>⏰ {t('check_out_time')}: <strong>{default_check_out}</strong></span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    current_total_minutes = now_hour * 60 + now_minute
    check_out_total_minutes = check_out_hour * 60 + check_out_minute

    if current_total_minutes >= check_out_total_minutes:
        can_checkout = True
        time_remaining = t("checkout_time_reached")
        time_class = "time-success"
        time_icon = "✅"
    else:
        can_checkout = False
        remaining_hours = (check_out_total_minutes - current_total_minutes) // 60
        remaining_minutes = (check_out_total_minutes - current_total_minutes) % 60
        time_remaining = f"{remaining_hours} ساعت و {remaining_minutes} دقیقه"
        time_class = "time-warning"
        time_icon = "⏳"

    st.markdown(f"""
    <div class="{time_class}">
        <span style="color:#7FBAFF;">{time_icon} {t('checkout_time_limit').format(time=default_check_out)}</span>
        <span style="color:#00C8FF; margin-left:10px;">{t('time_remaining')}: {time_remaining}</span>
    </div>
    """, unsafe_allow_html=True)

    if user_role == "admin":
        with st.expander(t("admin_settings"), expanded=False):
            st.markdown(f'<div class="admin-title">{t("work_hours")}</div>', unsafe_allow_html=True)

            col_set1, col_set2, col_set3 = st.columns(3)

            with col_set1:
                new_check_in = st.time_input(
                    t("check_in_time"),
                    value=datetime.strptime(default_check_in, "%H:%M").time()
                )

            with col_set2:
                new_check_out = st.time_input(
                    t("check_out_time"),
                    value=datetime.strptime(default_check_out, "%H:%M").time()
                )

            with col_set3:
                st.write("")
                st.write("")

                if st.button(t("save_settings"), use_container_width=True):
                    try:
                        with get_connection() as conn:
                            conn.execute("""
                                UPDATE attendance_settings
                                SET default_check_in = ?,
                                    default_check_out = ?,
                                    updated_by = ?,
                                    updated_at = CURRENT_TIMESTAMP
                            """, (
                                new_check_in.strftime("%H:%M"),
                                new_check_out.strftime("%H:%M"),
                                current_username
                            ))
                            conn.commit()

                        st.success("✅ " + t("save_settings"))
                        st.balloons()
                        time.sleep(1)
                        rerun_app()

                    except Exception as e:
                        st.error(f"❌ Error: {e}")

            st.markdown("---")
            st.markdown(f'<div class="admin-title">{t("reset_attendance")}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="admin-warning">{t("reset_warning")}</div>', unsafe_allow_html=True)

            col_reset1, col_reset2 = st.columns(2)

            with col_reset1:
                if st.button(t("reset_all"), use_container_width=True):
                    try:
                        with get_connection() as conn:
                            conn.execute("DELETE FROM staff_attendance WHERE date = ?", (today_date,))
                            conn.commit()

                        st.success("✅ " + t("reset_all"))
                        rerun_app()

                    except Exception as e:
                        st.error(f"❌ Error: {e}")

            with col_reset2:
                with get_connection() as conn:
                    all_staff = conn.execute("""
                        SELECT id, first_name, last_name
                        FROM staff
                        WHERE COALESCE(status, 'active') IN ('active', 'ACTIVE', 'Active')
                        ORDER BY first_name
                    """).fetchall()

                if all_staff:
                    staff_reset_names = [f"{s[1]} {s[2]}" for s in all_staff]

                    staff_reset_idx = st.selectbox(
                        "انتخاب کارمند",
                        range(len(staff_reset_names)),
                        format_func=lambda x: staff_reset_names[x],
                        key="reset_staff_select"
                    )

                    staff_reset_id = all_staff[staff_reset_idx][0]

                    if st.button(
                        t("reset_staff").format(name=staff_reset_names[staff_reset_idx]),
                        use_container_width=True
                    ):
                        try:
                            with get_connection() as conn:
                                conn.execute("""
                                    DELETE FROM staff_attendance
                                    WHERE staff_id = ? AND date = ?
                                """, (staff_reset_id, today_date))
                                conn.commit()

                            st.success(f"✅ {t('reset_staff').format(name=staff_reset_names[staff_reset_idx])}")
                            rerun_app()

                        except Exception as e:
                            st.error(f"❌ Error: {e}")

    with get_connection() as conn:
        today_record = conn.execute("""
            SELECT id, check_in, check_out
            FROM staff_attendance
            WHERE (staff_id = ? OR staff_username = ?)
            AND date = ?
            LIMIT 1
        """, (staff_id, staff_username, today_date)).fetchone()

    col_in, col_out = st.columns(2)

    with col_in:
        if st.button(t("check_in"), use_container_width=True):
            if today_record and today_record[1]:
                st.warning(t("already_checked_in"))
            else:
                try:
                    with get_connection() as conn:
                        if today_record:
                            conn.execute("""
                                UPDATE staff_attendance
                                SET check_in = ?
                                WHERE id = ?
                            """, (now_time, today_record[0]))
                        else:
                            conn.execute("""
                                INSERT INTO staff_attendance (
                                    staff_id,
                                    staff_username,
                                    date,
                                    check_in
                                )
                                VALUES (?, ?, ?, ?)
                            """, (staff_id, staff_username, today_date, now_time))

                        conn.commit()

                    st.success(f"⏱️ {t('check_in')} {now_time}")
                    st.balloons()
                    time.sleep(1)
                    rerun_app()

                except Exception as e:
                    st.error(f"❌ Error: {e}")

    with col_out:
        checkout_disabled = False
        checkout_message = ""

        if not today_record or not today_record[1]:
            checkout_disabled = True
            checkout_message = t("first_check_in")
        elif today_record[2]:
            checkout_disabled = True
            checkout_message = t("already_checked_out")
        elif not can_checkout:
            checkout_disabled = True
            checkout_message = t("checkout_time_limit").format(time=default_check_out)

        if checkout_disabled:
            st.button(
                t("check_out"),
                disabled=True,
                use_container_width=True,
                help=checkout_message
            )
        else:
            if st.button(t("check_out"), use_container_width=True):
                try:
                    with get_connection() as conn:
                        conn.execute("""
                            UPDATE staff_attendance
                            SET check_out = ?
                            WHERE id = ?
                        """, (now_time, today_record[0]))
                        conn.commit()

                    st.success(f"🚪 {t('check_out')} {now_time}")
                    st.balloons()
                    time.sleep(1)
                    rerun_app()

                except Exception as e:
                    st.error(f"❌ Error: {e}")

    with get_connection() as conn:
        record = conn.execute("""
            SELECT check_in, check_out
            FROM staff_attendance
            WHERE (staff_id = ? OR staff_username = ?)
            AND date = ?
            LIMIT 1
        """, (staff_id, staff_username, today_date)).fetchone()

    if record:
        if record[0] and record[1]:
            status_text = t("completed")
            status_icon = "🔵"
        elif record[0] and not record[1]:
            if can_checkout:
                status_text = t("checkin_done")
            else:
                status_text = t("checkin_done_wait").format(time=default_check_out)
            status_icon = "🟡"
        else:
            status_text = t("not_registered")
            status_icon = "⚪"
    else:
        status_text = t("not_registered")
        status_icon = "⚪"

    st.markdown(
        f'<div class="hdr-status-box"><span class="hdr-status-text">{status_icon} {t("status_today")}: {status_text}</span></div>',
        unsafe_allow_html=True
    )


# =====================================================
# COMPATIBILITY
# =====================================================

def render_dashboard_section():
    return render_dashboard()


def show_dashboard():
    return render_dashboard()


def dashboard():
    return render_dashboard()


def render_dashboard_page():
    return render_dashboard()


if __name__ == "__main__":
    render_dashboard()