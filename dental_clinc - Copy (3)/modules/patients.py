import streamlit as st
import pandas as pd
import io
from datetime import datetime
from modules.database import get_connection

# =========================================================================
# دیکشنری ترجمه برای بخش Add Patient
# =========================================================================
translations_patient = {
    "dr": {
        "page_title": "ثبت بیمار جدید",
        "page_subtitle": "فرم زیر را برای ثبت بیمار جدید در سیستم کلینیک دندان تکمیل کنید",
        "required_note": "تمام فیلدهای دارای <span style='color: #00C8FF;'>*</span> اجباری هستند",
        "personal_info": "اطلاعات شخصی",
        "first_name": "نام *",
        "last_name": "نام خانوادگی",
        "national_id": "کد ملی / شماره پاسپورت *",
        "phone": "شماره تماس",
        "age": "سن",
        "gender": "جنسیت",
        "male": "مرد",
        "female": "زن",
        "child": "کودک",
        "treatment_info": "اطلاعات درمانی",
        "service_type": "نوع خدمت دندانپزشکی",
        "tooth_number": "شماره دندان / موقعیت",
        "doctor_notes": "یادداشت‌ها و مشاهدات پزشک",
        "next_appointment": "نوبت بعدی",
        "next_visit_date": "تاریخ ویزیت بعدی",
        "next_visit_time": "ساعت ویزیت بعدی",
        "financial_info": "اطلاعات مالی",
        "total_fee": "هزینه کل درمان (AFN)",
        "paid_amount": "مبلغ پرداختی فعلی (AFN)",
        "discount": "تخفیف (AFN)",
        "payment_summary": "خلاصه پرداخت",
        "remaining_balance": "مانده باقیمانده",
        "fully_paid": "تسویه کامل ✓",
        "balance": "مانده حساب",
        "review_submit": "مرور و ثبت",
        "review_info": "لطفاً قبل از ثبت، تمام اطلاعات را مرور کنید",
        "personal_info_review": "اطلاعات شخصی",
        "treatment_info_review": "اطلاعات درمانی",
        "financial_summary": "خلاصه مالی",
        "save_patient": " ثبت بیمار",
        "required_error": "❌ نام و کد ملی اجباری هستند",
        "success_msg": "✅ بیمار '{name}' با موفقیت ثبت شد!",
        "patient_id": "شناسه بیمار",
        "service": "خدمت",
        "total_fee_label": "هزینه کل",
        "balance_label": "مانده حساب",
        "what_next": "🔄 بعد از ثبت، چه کاری انجام دهید؟",
        "go_to_list": "📋 رفتن به لیست بیماران",
        "register_another": "➕ ثبت بیمار دیگر",
        "redirect_msg": "⏳ در غیر این صورت، بعد از 3 ثانیه به لیست بیماران بازمی‌گردید...",
        "duplicate_error": "❌ این کد ملی قبلاً در سیستم ثبت شده است",
        "database_error": "❌ خطای دیتابیس",
        "add_new_service": "➕ افزودن سرویس جدید",
        "service_name": "نام سرویس",
        "service_price": "قیمت پیش‌فرض (AFN)",
        "save_service": "💾 ذخیره سرویس",
        "delete_service": "🗑️ حذف سرویس",
        "service_exists": "⚠️ این سرویس قبلاً وجود دارد",
        "service_added": "✅ سرویس جدید با موفقیت اضافه شد",
        "service_deleted": "✅ سرویس با موفقیت حذف شد",
        "manage_services": "➕ مدیریت خدمات دندانپزشکی",
        "service_list_title": "📋 لیست خدمات موجود"
    },
    "en": {
        "page_title": "Register New Patient",
        "page_subtitle": "Complete the form below to register a new patient in the dental clinic system",
        "required_note": "All fields marked with <span style='color: #00C8FF;'>*</span> are required",
        "personal_info": "Personal Information",
        "first_name": "First Name *",
        "last_name": "Last Name",
        "national_id": "National ID / Passport No. *",
        "phone": "Phone Number",
        "age": "Age",
        "gender": "Gender",
        "male": "Male",
        "female": "Female",
        "child": "Child",
        "treatment_info": "Treatment Information",
        "service_type": "Type of Dental Service",
        "tooth_number": "Tooth Number / Location",
        "doctor_notes": "Doctor's Notes & Observations",
        "next_appointment": "Next Appointment",
        "next_visit_date": "Next Visit Date",
        "next_visit_time": "Next Visit Time",
        "financial_info": "Financial Information",
        "total_fee": "Total Treatment Fee (AFN)",
        "paid_amount": "Current Paid Amount (AFN)",
        "discount": "Discount (AFN)",
        "payment_summary": "Payment Summary",
        "remaining_balance": "Remaining Balance",
        "fully_paid": "Fully Paid ✓",
        "balance": "Balance",
        "review_submit": "Review & Submit",
        "review_info": "Please review all information before submitting",
        "personal_info_review": "Personal Information",
        "treatment_info_review": "Treatment Information",
        "financial_summary": "Financial Summary",
        "save_patient": "✅ Save Patient Record",
        "required_error": "❌ First Name and National ID are mandatory",
        "success_msg": "✅ Patient '{name}' successfully registered!",
        "patient_id": "Patient ID",
        "service": "Service",
        "total_fee_label": "Total Fee",
        "balance_label": "Balance",
        "what_next": "🔄 What would you like to do next?",
        "go_to_list": "📋 Go to Patient List",
        "register_another": "➕ Register Another",
        "redirect_msg": "⏳ If no selection, redirecting to Patient List in 3 seconds...",
        "duplicate_error": "❌ This National ID is already registered in the system",
        "database_error": "❌ Database Error",
        "add_new_service": "➕ Add New Service",
        "service_name": "Service Name",
        "service_price": "Default Price (AFN)",
        "save_service": "💾 Save Service",
        "delete_service": "🗑️ Delete Service",
        "service_exists": "⚠️ This service already exists",
        "service_added": "✅ New service added successfully",
        "service_deleted": "✅ Service deleted successfully",
        "manage_services": "➕ Manage Dental Services",
        "service_list_title": "📋 Service List"
    }
}

def t_patient(key):
    lang = st.session_state.get("dashboard_language", "dr")
    return translations_patient[lang].get(key, key)

# =========================================================================
# توابع مدیریت خدمات دندانپزشکی
# =========================================================================

def get_dental_services():
    """دریافت لیست خدمات از دیتابیس"""
    try:
        with get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS dental_services (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service_name TEXT UNIQUE,
                    default_price REAL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor = conn.execute("SELECT COUNT(*) FROM dental_services")
            if cursor.fetchone()[0] == 0:
                default_services = [
                    ("General Checkup", 500.0),
                    ("Filling", 1500.0),
                    ("RCT (Root Canal)", 3500.0),
                    ("Extraction", 1200.0),
                    ("Implant", 25000.0),
                    ("Orthodontics", 30000.0),
                    ("Teeth Cleaning", 1000.0),
                    ("Whitening", 7000.0),
                    ("Crown", 10000.0),
                    ("Bridge", 15000.0)
                ]
                conn.executemany("INSERT INTO dental_services (service_name, default_price) VALUES (?, ?)", default_services)
                conn.commit()
            
            services = conn.execute("SELECT service_name, default_price FROM dental_services ORDER BY service_name").fetchall()
            return [{"name": s[0], "price": float(s[1])} for s in services]
    except Exception as e:
        return [{"name": "General Checkup", "price": 500.0}]

def add_dental_service(service_name, service_price):
    """افزودن سرویس جدید به دیتابیس"""
    try:
        with get_connection() as conn:
            conn.execute("INSERT INTO dental_services (service_name, default_price) VALUES (?, ?)", (service_name, service_price))
            conn.commit()
            return True, None
    except Exception as e:
        if "UNIQUE" in str(e):
            return False, "duplicate"
        return False, str(e)

def delete_dental_service(service_name):
    """حذف سرویس از دیتابیس"""
    try:
        with get_connection() as conn:
            conn.execute("DELETE FROM dental_services WHERE service_name = ?", (service_name,))
            conn.commit()
            return True
    except Exception as e:
        return False

# =========================================================================
# اتصال ثبت بیمار جدید با Treatment Plan
# =========================================================================

def ensure_treatment_plan_tables_for_patient_auto():
    """جدول‌های لازم برای انتقال خودکار معلومات دندان به Treatment Plan."""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patient_dental_chart_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                tooth_code TEXT NOT NULL,
                tooth_type TEXT NOT NULL DEFAULT 'دایمی',
                status TEXT NOT NULL DEFAULT 'در جریان تداوی',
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
                problem_severity TEXT DEFAULT 'متوسط',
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

def parse_tooth_codes_for_treatment_plan(tooth_text):
    """شماره‌های دندان را از متن می‌گیرد."""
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

        is_valid = False
        if cleaned.isdigit():
            number = int(cleaned)
            is_valid = 1 <= number <= 32
            cleaned = str(number)
        elif cleaned in primary_codes:
            is_valid = True

        if is_valid and cleaned not in seen:
            valid_codes.append(cleaned)
            seen.add(cleaned)

    return valid_codes

def get_tooth_type_for_patient_auto(tooth_code):
    return "دایمی" if str(tooth_code).strip().isdigit() else "شیری"

def calculate_tp_payment_status(total_amount, paid_amount):
    total_amount = float(total_amount or 0)
    paid_amount = float(paid_amount or 0)

    if paid_amount <= 0:
        return "پرداخت‌نشده"
    if paid_amount < total_amount:
        return "قسمتی پرداخت‌شده"
    return "پرداخت‌شده"

def create_treatment_plan_from_new_patient(
    patient_id,
    tooth_text,
    service_name,
    doctor_notes,
    total_cost,
    paid_amount,
    discount,
    next_date=None,
):
    """بعد از ثبت مریض، معلومات دندان را به Treatment Plan منتقل می‌کند."""
    tooth_codes = parse_tooth_codes_for_treatment_plan(tooth_text)
    if not tooth_codes:
        return {
            "created": 0,
            "teeth": [],
            "message": "شماره دندان معتبر وارد نشده بود؛ چیزی به Treatment Plan انتقال نشد."
        }

    ensure_treatment_plan_tables_for_patient_auto()

    count = len(tooth_codes)
    total_cost = float(total_cost or 0)
    paid_amount = float(paid_amount or 0)
    discount = float(discount or 0)

    per_tooth_cost = round(total_cost / count, 2) if count else 0
    per_tooth_paid = round(paid_amount / count, 2) if count else 0
    per_tooth_discount = round(discount / count, 2) if count else 0

    created_count = 0
    with get_connection() as conn:
        cursor = conn.cursor()

        for tooth_code in tooth_codes:
            tooth_type = get_tooth_type_for_patient_auto(tooth_code)
            total_amount = max(per_tooth_cost - per_tooth_discount, 0)
            balance = max(total_amount - per_tooth_paid, 0)
            payment_status = calculate_tp_payment_status(total_amount, per_tooth_paid)
            appointment_date = str(next_date) if next_date else ""
            service_text = str(service_name or "").strip() or "پلان تداوی"
            notes_text = str(doctor_notes or "").strip()

            cursor.execute("""
                INSERT INTO patient_dental_chart_items (
                    patient_id, tooth_code, tooth_type, status, notes, updated_at
                )
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(patient_id, tooth_code)
                DO UPDATE SET
                    tooth_type = excluded.tooth_type,
                    status = excluded.status,
                    notes = excluded.notes,
                    updated_at = CURRENT_TIMESTAMP
            """, (
                int(patient_id), str(tooth_code), tooth_type,
                "در جریان تداوی", notes_text,
            ))

            cursor.execute("""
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
                    problem_severity = excluded.problem_severity,
                    diagnosis_notes = excluded.diagnosis_notes,
                    proposed_treatment = excluded.proposed_treatment,
                    treatment_priority = excluded.treatment_priority,
                    treatment_status = excluded.treatment_status,
                    appointment_date = excluded.appointment_date,
                    clinical_notes = excluded.clinical_notes,
                    updated_at = CURRENT_TIMESTAMP
            """, (
                int(patient_id), str(tooth_code), tooth_type,
                service_text, "متوسط", notes_text, service_text,
                "عادی", "پلان‌شده", appointment_date, notes_text,
            ))

            cursor.execute("""
                INSERT INTO patient_tooth_invoices (
                    patient_id, tooth_code, tooth_type, invoice_title,
                    treatment_cost, material_cost, lab_cost, discount,
                    tax, total_amount, paid_amount, balance,
                    payment_method, payment_status, payment_notes, updated_at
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
                int(patient_id), str(tooth_code), tooth_type,
                f"بل {service_text}",
                per_tooth_cost, 0, 0, per_tooth_discount, 0,
                total_amount, per_tooth_paid, balance,
                "نقدی", payment_status, "ثبت خودکار از بخش ثبت بیمار جدید",
            ))

            created_count += 1

        conn.commit()

    return {
        "created": created_count,
        "teeth": tooth_codes,
        "message": f"{created_count} دندان به Treatment Plan انتقال شد."
    }

# =========================================================================
# بخش لیست بیماران (بدون نسخه‌نویسی)
# =========================================================================

def render_patient_list():
    st.header("🏥 لیست جامع بیماران و گزارشات مالی")
    
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM patients ORDER BY id DESC", conn)

    if df.empty:
        st.info("📝 هیچ بیماری در سیستم ثبت نشده است.")
        return

    st.subheader("🔍 جستجو و فیلتر")
    search_query = st.text_input(
        "جستجو در تمام فیلدها (نام، کد ملی، خدمات، شماره دندان، یادداشت‌ها و ...):",
        placeholder="مثال: احمد، 26، عصب کشی، بدهکار..."
    )
    
    if search_query:
        df = df[df.apply(lambda row: row.astype(str).str.contains(search_query, case=False, na=False).any(), axis=1)]

    st.write(f"📊 تعداد کل نتایج: **{len(df)}** رکورد")

    display_df = df.copy()
    display_df['cost'] = display_df['cost'].apply(lambda x: f"{x:,.0f} AFN")
    
    rename_columns = {
        'id': 'شناسه',
        'first_name': 'نام',
        'last_name': 'نام خانوادگی',
        'national_id': 'کد ملی',
        'age': 'سن',
        'gender': 'جنسیت',
        'service_type': 'خدمات و جزئیات درمان',
        'cost': 'هزینه کل (AFN)',
        'appointment_date': 'تاریخ ویزیت',
        'phone': 'شماره تماس',
        'status': 'وضعیت'
    }

    st.dataframe(
        display_df.rename(columns=rename_columns),
        use_container_width=True, 
        hide_index=True
    )

    st.divider()
    
    # ===== بخش حذف رکورد =====
    with st.expander("🗑️ مدیریت و حذف دائمی رکوردها"):
        col_del1, col_del2 = st.columns([1, 2])
        with col_del1:
            id_to_delete = st.number_input("شناسه رکورد برای حذف:", min_value=1, step=1)
        with col_del2:
            st.write(" ")
            st.write(" ")
            if st.button("تأیید و حذف از سیستم"):
                with get_connection() as conn:
                    check = conn.execute("SELECT first_name, last_name FROM patients WHERE id=?", (id_to_delete,)).fetchone()
                    if check:
                        conn.execute("DELETE FROM patients WHERE id=?", (id_to_delete,))
                        conn.commit()
                        st.error(f"❗ رکورد '{check[0]} {check[1]}' به طور دائمی حذف شد.")
                        st.rerun()
                    else:
                        st.warning("شناسه مورد نظر در دیتابیس یافت نشد.")

    # ===== بخش خروجی =====
    st.sidebar.divider()
    st.sidebar.subheader("📥 خروجی گزارشات")
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Clinic_Report')
        
    excel_data = output.getvalue()
    st.sidebar.download_button(
        label="📥 دریافت لیست به صورت Excel",
        data=excel_data,
        file_name=f"Clinic_Report_{datetime.now().strftime('%Y-%m-%d')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# =========================================================================
# بخش ثبت بیمار
# =========================================================================

def render_add_patient():
    # مدیریت وضعیت زبان
    if 'dashboard_language' not in st.session_state:
        st.session_state.dashboard_language = "dr"
    
    # استایل کامل
    st.markdown("""
    <style>
    div.stButton > button:first-child {
        background: rgba(255, 255, 255, 0.05) !important;
        color: #00C8FF !important;
        border: 1px solid #00C8FF !important;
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
        box-shadow: 0 0 15px rgba(0, 200, 255, 0.4) !important;
        border-color: transparent !important;
    }
    
    .stSelectbox [data-baseweb="select"] > div {
        background-color: #141E36 !important;
        border: 2px solid #00C8FF !important;
        border-radius: 40px !important;
        min-height: 42px !important;
    }
    
    .stSelectbox [data-baseweb="select"] div[role="button"] {
        color: white !important;
        font-size: 14px !important;
    }
    
    .add-patient-header {
        background: linear-gradient(135deg, #0A0F1F, #0E1629);
        padding: 30px 25px;
        border-radius: 25px;
        margin-bottom: 30px;
        border: 2px solid #00C8FF;
        text-align: center;
    }
    .add-patient-header h1 {
        color: white;
        font-size: 36px;
        font-weight: 700;
        margin: 0;
    }
    .add-patient-header p {
        color: #7FBAFF;
        font-size: 16px;
        margin: 10px 0 0 0;
    }
    .section-header {
        color: #00C8FF !important;
        border-bottom: 3px solid #0066FF;
        padding-bottom: 15px;
        margin: 30px 0 20px 0;
        font-weight: 700;
        font-size: 24px;
    }
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stNumberInput > div > div > input {
        background: #141E36 !important;
        border: 2px solid #00C8FF !important;
        border-radius: 40px !important;
        color: white !important;
        padding: 10px 20px !important;
    }
    .info-card {
        background: linear-gradient(135deg, #141E36, #0E1629);
        padding: 20px;
        border-radius: 20px;
        border: 2px solid #4D9EFF;
        margin: 20px 0;
    }
    .payment-summary {
        background: linear-gradient(135deg, #141E36, #0E1629);
        padding: 20px;
        border-radius: 20px;
        border: 2px solid #00C8FF;
        margin-top: 20px;
    }
    .review-card {
        background: linear-gradient(135deg, #141E36, #0E1629);
        padding: 20px;
        border-radius: 20px;
        border: 2px solid #00C8FF;
        margin-bottom: 20px;
    }
    .metric-card {
        background: linear-gradient(135deg, #141E36, #0E1629);
        padding: 20px;
        border-radius: 20px;
        border: 2px solid #00C8FF;
        text-align: center;
    }
    .metric-value {
        color: white;
        font-size: 24px;
        font-weight: 700;
    }
    .divider {
        height: 2px;
        background: linear-gradient(90deg, transparent, #00C8FF, #0066FF, #4D9EFF, #7FBAFF, transparent);
        margin: 30px 0;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 15px;
        background: #0E1629;
        padding: 15px 20px;
        border-radius: 40px;
        border: 2px solid #00C8FF;
        margin-bottom: 30px;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        border-radius: 30px;
        padding: 12px 32px;
        color: #7FBAFF !important;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #00C8FF 0%, #0066FF 100%) !important;
        color: #0A0F1F !important;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # دکمه تغییر زبان
    current_lang = st.session_state.dashboard_language
    label = "Switch to English 🇬🇧" if current_lang == "dr" else "تغییر به دری 🇦🇫"
    
    if st.button(label):
        st.session_state.dashboard_language = "en" if current_lang == "dr" else "dr"
        st.rerun()
    
    # Header فرم
    st.markdown(f"""
        <div class="add-patient-header">
            <h1>👨‍⚕️ {t_patient('page_title')}</h1>
            <p>{t_patient('page_subtitle')}</p>
        </div>
    """, unsafe_allow_html=True)
    
    st.markdown(f"""
        <div style="color: #7FBAFF; margin-bottom: 30px; font-size: 16px; text-align: center;">
            {t_patient('required_note')}
        </div>
    """, unsafe_allow_html=True)
    
    # تب‌ها
    tab1, tab2, tab3, tab4 = st.tabs([
        f"👤 {t_patient('personal_info')}", 
        f"🦷 {t_patient('treatment_info')}", 
        f"💰 {t_patient('financial_info')}", 
        f"📋 {t_patient('review_submit')}"
    ])
    
    with tab1:
        st.markdown(f'<div class="section-header">{t_patient("personal_info")}</div>', unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            f_name = st.text_input(f"**{t_patient('first_name')}**", placeholder="نام را وارد کنید")
            l_name = st.text_input(f"**{t_patient('last_name')}**", placeholder="نام خانوادگی را وارد کنید")
        
        with col2:
            n_id = st.text_input(f"**{t_patient('national_id')}**", placeholder="مثال: 123456789")
            phone = st.text_input(f"**{t_patient('phone')}**", placeholder="+93 70 123 4567")
        
        with col3:
            age = st.number_input(f"**{t_patient('age')}**", min_value=1, max_value=120, value=25)
            gender = st.selectbox(
                f"**{t_patient('gender')}**", 
                [t_patient('male'), t_patient('female'), t_patient('child')],
                index=0
            )
        
        st.markdown(f"""
            <div class="info-card">
                <p><span style="color: #00C8FF;">ⓘ</span> <strong>نکته:</strong> {t_patient('first_name')} و {t_patient('national_id')} فیلدهای اجباری هستند.</p>
            </div>
        """, unsafe_allow_html=True)
    
    with tab2:
        st.markdown(f'<div class="section-header">{t_patient("treatment_info")}</div>', unsafe_allow_html=True)
        
        services = get_dental_services()
        service_names = [s["name"] for s in services]
        
        # بخش مدیریت خدمات
        with st.expander(t_patient('manage_services'), expanded=False):
            st.markdown(f"### {t_patient('add_new_service')}")
            
            col_add1, col_add2, col_add3 = st.columns([2, 1, 1])
            
            with col_add1:
                new_service_name = st.text_input(t_patient('service_name'), placeholder="مثلاً: لمینت دندان", key="new_service_name")
            
            with col_add2:
                new_service_price = st.number_input(t_patient('service_price'), min_value=0.0, step=100.0, value=0.0, key="new_service_price")
            
            with col_add3:
                st.write("")
                st.write("")
                if st.button(t_patient('save_service'), key="save_service_btn", use_container_width=True):
                    if new_service_name.strip():
                        success, error = add_dental_service(new_service_name.strip(), float(new_service_price))
                        if success:
                            st.success(t_patient('service_added'))
                            st.rerun()
                        elif error == "duplicate":
                            st.error(t_patient('service_exists'))
                        else:
                            st.error(f"{t_patient('database_error')}: {error}")
                    else:
                        st.warning("لطفاً نام سرویس را وارد کنید")
            
            st.markdown("---")
            
            st.markdown(f"### {t_patient('service_list_title')}")
            
            default_services = ["General Checkup", "Filling", "RCT (Root Canal)", "Extraction", "Implant", "Orthodontics", "Teeth Cleaning", "Whitening", "Crown", "Bridge"]
            custom_services = [s for s in services if s["name"] not in default_services]
            
            if custom_services:
                for s in custom_services:
                    col_del1, col_del2 = st.columns([3, 1])
                    with col_del1:
                        st.write(f"**{s['name']}** - {s['price']:,.0f} AFN")
                    with col_del2:
                        if st.button(t_patient('delete_service'), key=f"del_{s['name']}", use_container_width=True):
                            if delete_dental_service(s['name']):
                                st.success(t_patient('service_deleted'))
                                st.rerun()
            else:
                st.info("برای افزودن سرویس جدید از فرم بالا استفاده کنید")
        
        selected_service = st.selectbox(
            f"**{t_patient('service_type')}**",
            options=service_names,
            index=0
        )
        
        selected_service_price = next((float(s["price"]) for s in services if s["name"] == selected_service), 0.0)
        st.caption(f"💰 قیمت پیش‌فرض: {selected_service_price:,.0f} AFN")
        
        tooth_number = st.text_input(f"**{t_patient('tooth_number')}**", placeholder="مثال: 14, 26 یا فک بالا")
        doctor_notes = st.text_area(f"**{t_patient('doctor_notes')}**", 
                                   placeholder="یادداشت‌های تشخیص و درمان را وارد کنید",
                                   height=150)
        
        st.markdown(f"""
            <div class="next-appointment-section">
                <h4>🗓 {t_patient('next_appointment')}</h4>
            </div>
        """, unsafe_allow_html=True)
        
        col_next1, col_next2 = st.columns(2)
        with col_next1:
            next_date = st.date_input(f"**{t_patient('next_visit_date')}**", value=None)
        with col_next2:
            next_time = st.time_input(f"**{t_patient('next_visit_time')}**", value=None)
    
    with tab3:
        st.markdown(f'<div class="section-header">{t_patient("financial_info")}</div>', unsafe_allow_html=True)
        
        st.markdown(f"""
            <div class="info-card">
                <p><span style="color: #00C8FF;">ⓘ</span> <strong>نکته:</strong> تمام مبالغ به افغانی (AFN) می‌باشد</p>
            </div>
        """, unsafe_allow_html=True)
        
        col6, col7, col8 = st.columns(3)
        with col6:
            total_cost = st.number_input(f"**{t_patient('total_fee')}**", min_value=0.0, step=100.0, value=float(selected_service_price))
        with col7:
            paid_amount = st.number_input(f"**{t_patient('paid_amount')}**", min_value=0.0, step=100.0, value=0.0)
        with col8:
            discount = st.number_input(f"**{t_patient('discount')}**", min_value=0.0, step=50.0, value=0.0)
        
        balance = total_cost - (paid_amount + discount)
        
        st.markdown(f"""
            <div class="payment-summary">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <h4>{t_patient('payment_summary')}</h4>
                        <p>محاسبه لحظه‌ای مانده حساب</p>
                    </div>
                    <div style="text-align: right;">
        """, unsafe_allow_html=True)
        
        if balance > 0:
            st.markdown(f"""
                        <span style="font-size: 28px; font-weight: bold; color: #FF6B6B;">{balance:,.0f} AFN</span>
                        <div style="color: #FF6B6B; font-size: 14px;">{t_patient('remaining_balance')}</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        elif balance == 0 and total_cost > 0:
            st.markdown(f"""
                        <span style="font-size: 28px; font-weight: bold; color: #00C8FF;">{balance:,.0f} AFN</span>
                        <div style="color: #00C8FF; font-size: 14px;">{t_patient('fully_paid')}</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
                        <span style="font-size: 28px; font-weight: bold; color: #7FBAFF;">{balance:,.0f} AFN</span>
                        <div style="color: #7FBAFF; font-size: 14px;">{t_patient('balance')}</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    with tab4:
        st.markdown(f'<div class="section-header">{t_patient("review_submit")}</div>', unsafe_allow_html=True)
        
        st.markdown(f"""
            <div class="info-card">
                <h4>📋 {t_patient('review_info')}</h4>
            </div>
        """, unsafe_allow_html=True)
        
        col_sum1, col_sum2 = st.columns(2)
        
        with col_sum1:
            st.markdown(f"""
                <div class="review-card">
                    <strong>{t_patient('personal_info_review')}</strong><br><br>
            """, unsafe_allow_html=True)
            st.markdown(f"<strong>{t_patient('first_name')}:</strong> <span>{f_name if f_name else 'وارد نشده'} {l_name if l_name else ''}</span><br>", unsafe_allow_html=True)
            st.markdown(f"<strong>{t_patient('national_id')}:</strong> <span>{n_id if n_id else 'وارد نشده'}</span><br>", unsafe_allow_html=True)
            st.markdown(f"<strong>{t_patient('age')}:</strong> <span>{age}</span> | <strong>{t_patient('gender')}:</strong> <span>{gender}</span><br>", unsafe_allow_html=True)
            st.markdown(f"<strong>{t_patient('phone')}:</strong> <span>{phone if phone else 'وارد نشده'}</span>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
        
        with col_sum2:
            st.markdown(f"""
                <div class="review-card">
                    <strong>{t_patient('treatment_info_review')}</strong><br><br>
            """, unsafe_allow_html=True)
            st.markdown(f"<strong>{t_patient('service_type')}:</strong> <span>{selected_service if selected_service else 'انتخاب نشده'}</span><br>", unsafe_allow_html=True)
            st.markdown(f"<strong>{t_patient('tooth_number')}:</strong> <span>{tooth_number if tooth_number else 'مشخص نشده'}</span><br>", unsafe_allow_html=True)
            st.markdown(f"<strong>{t_patient('next_visit_date')}:</strong> <span>{next_date if next_date else 'تنظیم نشده'}</span>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown(f"""
            <div class="review-card">
                <strong>{t_patient('financial_summary')}</strong><br><br>
        """, unsafe_allow_html=True)
        
        col_fin1, col_fin2, col_fin3 = st.columns(3)
        with col_fin1:
            st.markdown(f"""
                <div class="metric-card">
                    <label>{t_patient('total_fee')}</label>
                    <div class="metric-value">{total_cost:,.0f} AFN</div>
                </div>
            """, unsafe_allow_html=True)
        with col_fin2:
            st.markdown(f"""
                <div class="metric-card">
                    <label>{t_patient('paid_amount')}</label>
                    <div class="metric-value">{paid_amount:,.0f} AFN</div>
                </div>
            """, unsafe_allow_html=True)
        with col_fin3:
            st.markdown(f"""
                <div class="metric-card">
                    <label>{t_patient('balance')}</label>
                    <div class="metric-value" style="color: {'#FF6B6B' if balance > 0 else '#00C8FF'}">{balance:,.0f} AFN</div>
                </div>
            """, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)
    
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    
    col_submit1, col_submit2, col_submit3 = st.columns([1, 2, 1])
    with col_submit2:
        submit_btn = st.button(f"✅ {t_patient('save_patient')}", use_container_width=True, type="primary")
    
    if submit_btn:
        if not f_name.strip() or not n_id.strip():
            st.error(f"❌ {t_patient('required_error')}")
        else:
            try:
                import time
                with get_connection() as conn:
                    cursor = conn.cursor()
                    service_details = f"{selected_service} (دندان: {tooth_number})" if tooth_number else selected_service
                    
                    gender_db = "Male" if gender == t_patient('male') else ("Female" if gender == t_patient('female') else "Child")
                    
                    sql = """
                        INSERT INTO patients 
                        (first_name, last_name, national_id, age, gender, service_type, 
                        cost, paid_amount, discount, appointment_date, 
                        next_visit_date, next_visit_time, phone, status) 
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                    cursor.execute(sql, (
                        f_name, l_name, n_id, age, gender_db, service_details, 
                        float(total_cost), float(paid_amount), float(discount), 
                        datetime.now().strftime('%Y-%m-%d'), 
                        str(next_date) if next_date else None,
                        next_time.strftime('%H:%M') if next_time else None,
                        phone, "ACTIVE"
                    ))
                    new_patient_id = cursor.lastrowid
                    conn.commit()
                
                tp_result = create_treatment_plan_from_new_patient(
                    patient_id=new_patient_id,
                    tooth_text=tooth_number,
                    service_name=selected_service,
                    doctor_notes=doctor_notes,
                    total_cost=total_cost,
                    paid_amount=paid_amount,
                    discount=discount,
                    next_date=next_date,
                )

                st.success(f"""
                ✅ **{t_patient('success_msg').format(name=f_name + ' ' + l_name)}**
                
                **جزئیات:**
                - {t_patient('patient_id')}: {new_patient_id}
                - {t_patient('service')}: {service_details}
                - {t_patient('total_fee_label')}: {total_cost:,.0f} AFN
                - {t_patient('balance_label')}: {balance:,.0f} AFN
                """)
                
                if tp_result.get("created", 0) > 0:
                    st.info(f"🦷 پلان درمان: {tp_result.get('message')} دندان‌ها: {', '.join(tp_result.get('teeth', []))}")
                else:
                    st.warning(f"🦷 پلان درمان: {tp_result.get('message')}")

                st.balloons()
                
                st.markdown("---")
                st.markdown(f"### 🔄 {t_patient('what_next')}")
                
                col_after1, col_after2, col_after3 = st.columns(3)
                
                with col_after2:
                    if st.button(f"📋 {t_patient('go_to_list')}", use_container_width=True):
                        st.rerun()
                
                with col_after3:
                    if st.button(f"➕ {t_patient('register_another')}", use_container_width=True):
                        st.rerun()
                
                st.info(f"⏳ {t_patient('redirect_msg')}")
                time.sleep(3)
                st.rerun()
                
            except Exception as e:
                if "UNIQUE" in str(e):
                    st.error(f"❌ {t_patient('duplicate_error')}")
                else:
                    st.error(f"❌ {t_patient('database_error')}: {str(e)}")

# =========================================================================
# تابع اصلی
# =========================================================================

def main():
    if 'show_patient_list' not in st.session_state:
        st.session_state.show_patient_list = False
    
    st.title("🦷 سیستم مدیریت بیماران کلینیک دندانپزشکی")
    st.markdown("---")
    
    # منوی کناری
    with st.sidebar:
        st.markdown("# 📋 منو")
        
        if st.button("➕ ثبت بیمار جدید", use_container_width=True):
            st.session_state.show_patient_list = False
            st.rerun()
        
        if st.button("📋 لیست بیماران", use_container_width=True):
            st.session_state.show_patient_list = True
            st.rerun()
        
        st.markdown("---")
        st.caption("نسخه 2.0")
    
    # نمایش صفحه مناسب
    if st.session_state.show_patient_list:
        render_patient_list()
    else:
        render_add_patient()

if __name__ == "__main__":
    main()