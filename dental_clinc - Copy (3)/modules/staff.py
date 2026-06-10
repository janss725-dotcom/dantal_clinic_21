import streamlit as st
import pandas as pd
import hashlib
import sqlite3
import time
import json
import os
from datetime import datetime, date
import calendar
from decimal import Decimal, ROUND_DOWN
from modules.database import get_connection

# ========== تنظیمات فایل دسترسی‌ها ==========
PERMISSIONS_FILE = "user_permissions.json"

def hash_password(password):
    """تبدیل رمز عبور به هش"""
    return hashlib.sha256(password.encode()).hexdigest()

def load_all_permissions():
    """بارگذاری تمام دسترسی‌ها از فایل JSON"""
    if os.path.exists(PERMISSIONS_FILE):
        try:
            with open(PERMISSIONS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError:
            return {}
    return {}

def save_all_permissions(permissions):
    """ذخیره تمام دسترسی‌ها در فایل JSON"""
    with open(PERMISSIONS_FILE, 'w', encoding='utf-8') as f:
        json.dump(permissions, f, indent=2, ensure_ascii=False)

def add_column_if_missing(cursor, table_name, column_name, column_definition):
    """اضافه‌کردن ستون فقط اگر موجود نباشد؛ برای جلوگیری از تکرار ALTER TABLE."""
    cursor.execute(f"PRAGMA table_info({table_name})")
    existing_columns = [col[1] for col in cursor.fetchall()]
    if column_name not in existing_columns:
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}")


def render_staff_management():
    """مدیریت جامع پرسنل کلینیک دندان‌پزشکی"""
    
    # بررسی دسترسی کاربر برای مشاهده این بخش (فقط ادمین)
    user_role = st.session_state.user_info.get('role', 'staff')
    if user_role != 'admin':
        st.error("× شما دسترسی لازم برای مشاهده این بخش را ندارید.")
        st.info("این بخش فقط برای مدیران سیستم قابل دسترسی است.")
        return
    
    # ===== استایل مدرن =====
    st.markdown("""
        <style>
        .staff-header {
            background: linear-gradient(135deg, #0A0F1F, #0E1629);
            padding: 30px 25px;
            border-radius: 25px;
            margin-bottom: 30px;
            border: 2px solid #00C8FF;
            text-align: center;
            box-shadow: 0 10px 25px -10px rgba(0, 200, 255, 0.3);
        }
        .staff-header h1 {
            color: white;
            font-size: 36px;
            margin: 0;
            text-shadow: 0 0 15px #00C8FF;
        }
        .staff-header p {
            color: #7FBAFF;
            margin: 10px 0 0 0;
        }
        .staff-card {
            background: linear-gradient(135deg, #141E36, #0E1629);
            border-radius: 20px;
            padding: 25px;
            border: 2px solid #00C8FF;
            margin-bottom: 20px;
            transition: all 0.3s;
        }
        .staff-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 0 25px rgba(0, 200, 255, 0.2);
        }
        .payroll-dossier-card {
            direction: rtl;
            text-align: right;
            unicode-bidi: plaintext;
            background: linear-gradient(135deg, #141E36, #0E1629);
            border-radius: 20px;
            padding: 24px 28px;
            border: 2px solid #00C8FF;
            margin-bottom: 20px;
            box-shadow: 0 0 18px rgba(0, 200, 255, 0.12);
        }
        .payroll-dossier-card h4 {
            direction: rtl;
            text-align: right;
            color: #00C8FF;
            margin: 0 0 18px 0;
            font-size: 20px;
            font-weight: 900;
            line-height: 1.7;
        }
        .payroll-dossier-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(250px, 1fr));
            gap: 10px 26px;
        }
        .payroll-dossier-row {
            direction: rtl;
            text-align: right;
            display: flex;
            justify-content: flex-start;
            align-items: center;
            gap: 8px;
            min-height: 32px;
            color: #FFFFFF;
            font-size: 14px;
            line-height: 1.8;
        }
        .payroll-dossier-label {
            color: #7FBAFF;
            font-weight: 800;
            white-space: nowrap;
        }
        .payroll-dossier-value {
            direction: ltr;
            unicode-bidi: embed;
            text-align: left;
            color: #FFFFFF;
            font-weight: 800;
            word-break: break-word;
        }
        @media (max-width: 900px) {
            .payroll-dossier-grid {
                grid-template-columns: 1fr;
            }
        }
        .stat-card-staff {
            background: rgba(20, 30, 54, 0.6);
            backdrop-filter: blur(10px);
            border: 1px solid #00C8FF;
            border-radius: 15px;
            padding: 20px;
            text-align: center;
            transition: all 0.3s;
        }
        .stat-card-staff:hover {
            transform: translateY(-3px);
            border-color: #7FBAFF;
            box-shadow: 0 0 20px rgba(0, 200, 255, 0.2);
        }
        .stat-value-staff {
            font-size: 32px;
            font-weight: 700;
            color: white;
            text-shadow: 0 0 15px #00C8FF;
        }
        .stat-label-staff {
            color: #7FBAFF;
            font-size: 13px;
            margin-top: 5px;
        }
        .staff-stat-icon {
            width: 44px;
            height: 44px;
            margin: 0 auto 10px auto;
            border-radius: 14px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 16px;
            font-weight: 900;
            color: #0A0F1F;
            background: linear-gradient(135deg, #00C8FF, #0066FF);
            box-shadow: 0 0 16px rgba(0, 200, 255, 0.35);
        }
        .staff-stat-icon.danger {
            background: linear-gradient(135deg, #FF6B6B, #C0392B);
            color: #FFFFFF;
        }
        .staff-stat-icon.money {
            background: linear-gradient(135deg, #2ECC71, #16A085);
            color: #FFFFFF;
        }
        .staff-stat-icon.ok {
            background: linear-gradient(135deg, #00C8FF, #2ECC71);
            color: #07101F;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 12px;
            background: #0E1629;
            padding: 12px 18px;
            border-radius: 50px;
            border: 1px solid rgba(0, 200, 255, 0.2);
            margin-bottom: 30px;
        }
        .stTabs [data-baseweb="tab"] {
            background: transparent;
            border-radius: 40px;
            padding: 10px 28px;
            color: #7FBAFF !important;
            font-weight: 500;
            transition: all 0.3s;
        }
        .stTabs [data-baseweb="tab"]:hover {
            background: rgba(0, 200, 255, 0.1);
            color: #00C8FF !important;
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #00C8FF, #0066FF) !important;
            color: white !important;
            box-shadow: 0 0 20px #00C8FF !important;
        }
        .stButton > button {
            background: linear-gradient(135deg, #00C8FF, #0066FF);
            color: white;
            border: none;
            border-radius: 40px;
            padding: 10px 20px;
            font-weight: 600;
            transition: all 0.3s;
        }
        .stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 0 25px #00C8FF;
        }
        
        /* Payroll cards: prevent huge broken metric numbers */
        div[data-testid="stMetric"] {
            overflow: hidden !important;
            min-height: 92px !important;
        }
        div[data-testid="stMetricValue"] div,
        div[data-testid="stMetricValue"] {
            font-size: 22px !important;
            line-height: 1.2 !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
        }
</style>
    """, unsafe_allow_html=True)

    # ===== هدر اصلی =====
    st.markdown("""
        <div class="staff-header">
            <h1>پرسنل مدیریت پیشرفته پرسنل</h1>
            <p>سیستم جامع مدیریت کاربران، دسترسی‌ها، وام و کسورات</p>
        </div>
    """, unsafe_allow_html=True)

    # ===== ایجاد جداول (در صورت عدم وجود) =====
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # جدول staff
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staff (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                national_id TEXT UNIQUE NOT NULL,
                phone TEXT,
                address TEXT,
                position TEXT NOT NULL,
                specialization TEXT,
                license_number TEXT,
                hire_date DATE NOT NULL,
                salary REAL DEFAULT 0,
                status TEXT DEFAULT 'active',
                username TEXT UNIQUE,
                password_hash TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # جدول وام‌های پرسنل
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staff_loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL,
                loan_date DATE NOT NULL,
                amount REAL NOT NULL,
                remaining_amount REAL NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (staff_id) REFERENCES staff (id) ON DELETE CASCADE
            )
        """)
        
        # جدول اقساط و بازپرداخت وام
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS loan_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                loan_id INTEGER NOT NULL,
                payment_date DATE NOT NULL,
                amount REAL NOT NULL,
                payment_method TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (loan_id) REFERENCES staff_loans (id) ON DELETE CASCADE
            )
        """)
        
        # جدول حضور و غیاب
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staff_attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL,
                date DATE NOT NULL,
                check_in TIME,
                check_out TIME,
                hours_worked REAL,
                patients_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'present',
                absence_type TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (staff_id) REFERENCES staff (id) ON DELETE CASCADE,
                UNIQUE(staff_id, date)
            )
        """)
        

        # سازگاری جدول حضور و غیاب با نسخه‌های قبلی
        add_column_if_missing(cursor, "staff_attendance", "staff_username", "TEXT")

        # جدول حقوق و دستمزد
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staff_payroll (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL,
                year INTEGER NOT NULL,
                month INTEGER NOT NULL,
                base_salary REAL DEFAULT 0,
                overtime_hours REAL DEFAULT 0,
                overtime_pay REAL DEFAULT 0,
                bonus REAL DEFAULT 0,
                absence_deduction REAL DEFAULT 0,
                loan_deduction REAL DEFAULT 0,
                other_deductions REAL DEFAULT 0,
                total_deductions REAL DEFAULT 0,
                total_salary REAL DEFAULT 0,
                net_salary REAL DEFAULT 0,
                paid_amount REAL DEFAULT 0,
                payment_date DATE,
                payment_status TEXT DEFAULT 'pending',
                notes TEXT,
                FOREIGN KEY (staff_id) REFERENCES staff (id) ON DELETE CASCADE,
                UNIQUE(staff_id, year, month)
            )
        """)
        
        # سازگاری جدول معاش با نسخه‌های قبلی
        add_column_if_missing(cursor, "staff_payroll", "paid_amount", "REAL DEFAULT 0")

        # اصلاح داده‌های قبلی: اگر قبلاً پرداخت شده ولی مبلغ پرداخت‌شده صفر است، مبلغ پرداخت را از net_salary بگیر
        cursor.execute("""
            UPDATE staff_payroll
            SET paid_amount = COALESCE(net_salary, 0)
            WHERE COALESCE(payment_status, 'pending') = 'paid'
            AND COALESCE(paid_amount, 0) = 0
        """)

        # ایجاد ایندکس‌ها
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_staff_status ON staff(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_attendance_date ON staff_attendance(date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_loans_staff ON staff_loans(staff_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_payroll_staff_period ON staff_payroll(staff_id, year, month)")
        
        conn.commit()

    # ===== دریافت آمار کلی =====
    try:
        with get_connection() as conn:
            total_staff = conn.execute("SELECT COUNT(*) FROM staff").fetchone()[0]
            active_staff_count = conn.execute("""
                SELECT COUNT(*)
                FROM staff
                WHERE COALESCE(status, 'active') IN ('active', 'ACTIVE', 'Active')
            """).fetchone()[0]
            total_loans = conn.execute("SELECT COALESCE(SUM(remaining_amount), 0) FROM staff_loans WHERE status = 'active'").fetchone()[0]
            
            today = datetime.now().strftime('%Y-%m-%d')

            present_today = conn.execute("""
                SELECT COUNT(DISTINCT s.id)
                FROM staff s
                JOIN staff_attendance a ON a.staff_id = s.id
                WHERE COALESCE(s.status, 'active') IN ('active', 'ACTIVE', 'Active')
                AND a.date = ?
                AND a.check_in IS NOT NULL
                AND TRIM(COALESCE(a.check_in, '')) != ''
            """, (today,)).fetchone()[0]

            absent_today = max(active_staff_count - present_today, 0)
    except:
        total_staff = active_staff_count = total_loans = absent_today = 0

    # ===== نمایش آمار =====
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
            <div class="stat-card-staff">
                <div class="staff-stat-icon">US</div>
                <div class="stat-value-staff">{total_staff}</div>
                <div class="stat-label-staff">کل پرسنل</div>
            </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
            <div class="stat-card-staff">
                <div class="staff-stat-icon ok">✓</div>
                <div class="stat-value-staff">{active_staff_count}</div>
                <div class="stat-label-staff">فعال</div>
            </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
            <div class="stat-card-staff">
                <div class="staff-stat-icon money">AFN</div>
                <div class="stat-value-staff">{total_loans:,.0f}</div>
                <div class="stat-label-staff">وام‌های فعال</div>
            </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
            <div class="stat-card-staff">
                <div class="staff-stat-icon danger">×</div>
                <div class="stat-value-staff">{absent_today}</div>
                <div class="stat-label-staff">غیبت امروز</div>
            </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # ===== تب‌های اصلی =====
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "لیست پرسنل",
        "ثبت پرسنل جدید",
        "مدیریت دسترسی‌ها",
        "وام و کسورات",
        "حضور و غیاب",
        "پرداخت معاشات"
    ])

    # ===== Tab 1: لیست پرسنل =====
    with tab1:
        st.subheader("لیست پرسنل")
        
        try:
            with get_connection() as conn:
                staff_df = pd.read_sql_query("""
                    SELECT s.*, 
                           COALESCE((SELECT SUM(remaining_amount) FROM staff_loans WHERE staff_id = s.id AND status = 'active'), 0) as total_debt
                    FROM staff s
                    ORDER BY s.id DESC
                """, conn)
        except:
            staff_df = pd.DataFrame()

        if not staff_df.empty:
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                status_filter = st.selectbox("فیلتر وضعیت", ["همه", "active", "inactive", "leave"])
            with col_f2:
                position_filter = st.selectbox("فیلتر پوزیشن", ["همه"] + list(staff_df['position'].unique()))

            filtered_df = staff_df.copy()
            if status_filter != "همه":
                filtered_df = filtered_df[filtered_df['status'] == status_filter]
            if position_filter != "همه":
                filtered_df = filtered_df[filtered_df['position'] == position_filter]

            display_cols = ['first_name', 'last_name', 'position', 'specialization', 'phone', 'status', 'total_debt']
            display_df = filtered_df[display_cols].copy()
            display_df.columns = ['نام', 'نام خانوادگی', 'پوزیشن', 'تخصص', 'تلفن', 'وضعیت', 'بدهی']

            st.dataframe(display_df, width="stretch", hide_index=True)

            # جزئیات پرسنل
            st.subheader("جزئیات پرسنل")
            if not filtered_df.empty:
                selected_staff = st.selectbox(
                    "انتخاب پرسنل",
                    options=filtered_df.apply(lambda x: f"{x['first_name']} {x['last_name']} - {x['position']}", axis=1)
                )

                if selected_staff:
                    staff_id = filtered_df.iloc[filtered_df.apply(lambda x: f"{x['first_name']} {x['last_name']} - {x['position']}", axis=1).tolist().index(selected_staff)]['id']
                    staff_info = filtered_df[filtered_df['id'] == staff_id].iloc[0]

                    col_d1, col_d2 = st.columns(2)
                    
                    with col_d1:
                        st.markdown(f"""
                            <div class="staff-card">
                                <h4 style="color: #00C8FF;">اطلاعات پایه</h4>
                                <p><span style="color: #7FBAFF;">نام:</span> {staff_info['first_name']} {staff_info['last_name']}</p>
                                <p><span style="color: #7FBAFF;">کد ملی:</span> {staff_info['national_id']}</p>
                                <p><span style="color: #7FBAFF;">تلفن:</span> {staff_info['phone'] or '---'}</p>
                                <p><span style="color: #7FBAFF;">تاریخ استخدام:</span> {staff_info['hire_date']}</p>
                            </div>
                        """, unsafe_allow_html=True)

                    with col_d2:
                        st.markdown(f"""
                            <div class="staff-card">
                                <h4 style="color: #00C8FF;">اطلاعات شغلی</h4>
                                <p><span style="color: #7FBAFF;">پوزیشن:</span> {staff_info['position']}</p>
                                <p><span style="color: #7FBAFF;">تخصص:</span> {staff_info['specialization'] or '---'}</p>
                                <p><span style="color: #7FBAFF;">حقوق پایه:</span> {staff_info['salary']:,.0f} AFN</p>
                                <p><span style="color: #7FBAFF;">وضعیت:</span> {staff_info['status']}</p>
                            </div>
                        """, unsafe_allow_html=True)
        else:
            st.info("هیچ پرسنلی ثبت نشده است.")

    # ===== Tab 2: ثبت پرسنل جدید =====
    with tab2:
        st.subheader("ثبت پرسنل جدید")

        with st.form("new_staff_form"):
            col1, col2 = st.columns(2)

            with col1:
                new_first_name = st.text_input("نام *")
                new_last_name = st.text_input("نام خانوادگی *")
                new_national_id = st.text_input("کد ملی *")
                new_phone = st.text_input("تلفن")

            with col2:
                new_position = st.selectbox(
                    "پوزیشن *",
                    ["دندانپزشک", "دستیار", "منشی", "تکنسین", "مدیر", "نظافتچی", "تکنسین لابراتوار"]
                )
                new_specialization = st.text_input("تخصص")
                new_hire_date = st.date_input("تاریخ استخدام *", value=datetime.now().date())
                new_salary = st.number_input("حقوق پایه (AFN)", min_value=0, step=1000, value=0)

            new_address = st.text_area("آدرس")

            st.markdown("### اطلاعات کاربری")
            col_u1, col_u2 = st.columns(2)
            with col_u1:
                new_username = st.text_input("نام کاربری *")
            with col_u2:
                new_password = st.text_input("رمز عبور *", type="password")

            submitted = st.form_submit_button("✓ ثبت پرسنل", width="stretch", type="primary")

            if submitted:
                if not all([new_first_name, new_last_name, new_national_id, new_position, new_username, new_password]):
                    st.error("فیلدهای الزامی را پر کنید")
                else:
                    try:
                        with get_connection() as conn:
                            password_hash = hash_password(new_password)
                            
                            cursor = conn.execute("""
                                INSERT INTO staff (
                                    first_name, last_name, national_id, phone, address,
                                    position, specialization, hire_date, salary,
                                    username, password_hash, status
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (
                                new_first_name, new_last_name, new_national_id,
                                new_phone, new_address, new_position, new_specialization,
                                new_hire_date.strftime('%Y-%m-%d'), new_salary,
                                new_username, password_hash, 'active'
                            ))
                            
                            staff_id = cursor.lastrowid

                            full_name = f"{new_first_name} {new_last_name}"
                            conn.execute("""
                                INSERT INTO users (username, password_hash, full_name, role)
                                VALUES (?, ?, ?, ?)
                            """, (new_username, password_hash, full_name, 'staff'))

                            conn.commit()

                        st.success("پرسنل با موفقیت ثبت شد!")
                        st.balloons()
                        time.sleep(2)
                        st.rerun()

                    except sqlite3.IntegrityError as e:
                        if "national_id" in str(e):
                            st.error("این کد ملی قبلاً ثبت شده است")
                        elif "username" in str(e):
                            st.error("این نام کاربری قبلاً ثبت شده است")
                        else:
                            st.error(f"خطا: {e}")

    # ===== Tab 3: مدیریت دسترسی‌ها و حذف کارمند =====
    with tab3:
        st.subheader("مدیریت دسترسی‌ها و حذف کارمند")

        st.markdown("""
        <style>
        .perm-panel {
            direction: rtl;
            background: linear-gradient(135deg, #141E36, #0E1629);
            border: 1px solid rgba(0,200,255,.35);
            border-radius: 18px;
            padding: 16px 18px;
            margin-bottom: 14px;
            box-shadow: 0 6px 18px rgba(0,0,0,.22);
        }
        .perm-title {
            color: #00C8FF;
            font-size: 17px;
            font-weight: 900;
            margin-bottom: 6px;
        }
        .perm-sub {
            color: #BFD7FF;
            font-size: 12px;
            margin-bottom: 10px;
        }
        .perm-chip {
            display: inline-block;
            padding: 5px 10px;
            border-radius: 999px;
            background: rgba(0,200,255,.12);
            border: 1px solid rgba(0,200,255,.28);
            color: #D4E6F1;
            font-size: 11px;
            font-weight: 700;
            margin: 3px 4px;
        }
        .danger-panel {
            direction: rtl;
            background: linear-gradient(135deg, rgba(192,57,43,.18), #0E1629);
            border: 1px solid rgba(255,107,107,.55);
            border-radius: 18px;
            padding: 16px 18px;
            margin-top: 12px;
            color: #D4E6F1;
        }
        .staff-mini-table td {
            padding: 5px 8px;
            border-bottom: 1px solid rgba(255,255,255,.08);
            color: #D4E6F1;
            font-size: 13px;
        }
        .staff-mini-table td:first-child {
            color: #7FBAFF;
            font-weight: 700;
            width: 140px;
        }
        </style>
        """, unsafe_allow_html=True)

        def table_exists(conn, table_name):
            row = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                (table_name,)
            ).fetchone()
            return row is not None

        def delete_username_from_permissions(username_value):
            perms = load_all_permissions()
            if username_value in perms:
                del perms[username_value]
                save_all_permissions(perms)

        def deactivate_staff_member(staff_id_value, username_value):
            with get_connection() as conn:
                conn.execute(
                    "UPDATE staff SET status = 'inactive' WHERE id = ?",
                    (int(staff_id_value),)
                )
                conn.commit()

            if username_value:
                delete_username_from_permissions(username_value)

        def delete_staff_member_completely(staff_id_value, username_value):
            """
            حذف کامل کارمند و سوابق وابسته.
            این حذف فقط برای کارمندان غیر ادمین استفاده شود.
            """
            with get_connection() as conn:
                cursor = conn.cursor()

                # حذف پرداخت‌های وام مربوط به وام‌های همین کارمند
                if table_exists(conn, "loan_payments") and table_exists(conn, "staff_loans"):
                    cursor.execute("""
                        DELETE FROM loan_payments
                        WHERE loan_id IN (
                            SELECT id FROM staff_loans WHERE staff_id = ?
                        )
                    """, (int(staff_id_value),))

                # حذف سوابق وابسته
                dependent_tables = [
                    "staff_attendance",
                    "staff_payroll",
                    "staff_loans",
                ]

                for table_name in dependent_tables:
                    if table_exists(conn, table_name):
                        cursor.execute(
                            f"DELETE FROM {table_name} WHERE staff_id = ?",
                            (int(staff_id_value),)
                        )

                # حذف حساب کاربری وصل‌شده
                if username_value and table_exists(conn, "users"):
                    cursor.execute(
                        "DELETE FROM users WHERE username = ? AND COALESCE(role, 'staff') != 'admin'",
                        (str(username_value),)
                    )

                # حذف خود کارمند
                cursor.execute(
                    "DELETE FROM staff WHERE id = ?",
                    (int(staff_id_value),)
                )

                conn.commit()

            if username_value:
                delete_username_from_permissions(username_value)

        # دریافت اطلاعات کاربران و پرسنل
        try:
            with get_connection() as conn:
                users_df = pd.read_sql_query(
                    "SELECT id, username, full_name, role FROM users ORDER BY id",
                    conn
                )

                staff_access_df = pd.read_sql_query("""
                    SELECT
                        s.id,
                        s.first_name,
                        s.last_name,
                        s.username,
                        s.position,
                        s.phone,
                        s.national_id,
                        s.hire_date,
                        COALESCE(s.salary, 0) AS salary,
                        COALESCE(s.status, 'active') AS status,
                        COALESCE(u.id, 0) AS user_id,
                        COALESCE(u.role, 'staff') AS user_role,
                        COALESCE(u.full_name, s.first_name || ' ' || s.last_name) AS user_full_name
                    FROM staff s
                    LEFT JOIN users u ON u.username = s.username
                    ORDER BY s.id DESC
                """, conn)
        except Exception as e:
            st.error(f"خطا در خواندن کاربران و پرسنل: {e}")
            users_df = pd.DataFrame()
            staff_access_df = pd.DataFrame()

        access_tab, delete_tab = st.tabs([
            "تنظیم دسترسی‌ها",
            "حذف / غیرفعال‌سازی کارمند"
        ])

        # -------------------------------------------------
        # Access Management
        # -------------------------------------------------
        with access_tab:
            st.markdown("""
            <div class="perm-panel">
                <div class="perm-title">تنظیم دسترسی کاربران</div>
                <div class="perm-sub">دسترسی هر کاربر را از اینجا فعال یا غیرفعال کنید. ادمین‌ها در این لیست نمایش داده نمی‌شوند.</div>
            </div>
            """, unsafe_allow_html=True)

            if users_df.empty:
                st.info("هیچ کاربری در سیستم یافت نشد.")
            else:
                non_admin_users = users_df[users_df["role"].fillna("staff") != "admin"].copy()

                if non_admin_users.empty:
                    st.info("هیچ کاربر غیر ادمینی یافت نشد. ابتدا یک کاربر ایجاد کنید.")
                else:
                    all_permissions = load_all_permissions()

                    search_text = st.text_input(
                        "جستجوی کاربر",
                        placeholder="نام، نام کاربری یا نقش را بنویسید...",
                        key="permission_user_search"
                    )

                    filtered_users = non_admin_users.copy()
                    if search_text.strip():
                        s_text = search_text.strip().lower()
                        filtered_users = filtered_users[
                            filtered_users["username"].fillna("").str.lower().str.contains(s_text)
                            | filtered_users["full_name"].fillna("").str.lower().str.contains(s_text)
                            | filtered_users["role"].fillna("").str.lower().str.contains(s_text)
                        ]

                    c1, c2, c3 = st.columns(3)
                    with c1:
                        st.metric("کاربران قابل تنظیم", len(non_admin_users))
                    with c2:
                        st.metric("نمایش فعلی", len(filtered_users))
                    with c3:
                        st.metric("دسترسی‌های ذخیره‌شده", len(all_permissions))

                    if filtered_users.empty:
                        st.info("نتیجه‌ای برای جستجو پیدا نشد.")
                    else:
                        for _, user in filtered_users.iterrows():
                            username = str(user.get("username", "") or "").strip()
                            full_name = str(user.get("full_name", "") or username).strip()
                            role_name = str(user.get("role", "staff") or "staff")

                            if not username:
                                continue

                            user_perms = all_permissions.get(username, {
                                "patients_add": False,
                                "patients_view": False,
                                "emr_view": False,
                                "settings_access": False,
                                "treatment_plan_view": False,
                            })

                            with st.expander(f"{full_name} | {username} | {role_name}"):
                                st.markdown(f"""
                                <div class="perm-panel">
                                    <div class="perm-title">{full_name}</div>
                                    <div class="perm-sub">
                                        <span class="perm-chip">Username: {username}</span>
                                        <span class="perm-chip">Role: {role_name}</span>
                                    </div>
                                </div>
                                """, unsafe_allow_html=True)

                                col_p1, col_p2, col_p3 = st.columns(3)

                                with col_p1:
                                    st.markdown("**مدیریت بیماران**")
                                    p_add = st.checkbox(
                                        "ثبت بیمار جدید",
                                        value=bool(user_perms.get("patients_add", False)),
                                        key=f"perm_add_patient_{username}"
                                    )
                                    p_view = st.checkbox(
                                        "مشاهده لیست بیماران",
                                        value=bool(user_perms.get("patients_view", False)),
                                        key=f"perm_view_patient_{username}"
                                    )

                                with col_p2:
                                    st.markdown("**پرونده و تداوی**")
                                    emr_v = st.checkbox(
                                        "مشاهده پرونده الکترونیک",
                                        value=bool(user_perms.get("emr_view", False)),
                                        key=f"perm_emr_{username}"
                                    )
                                    treat_v = st.checkbox(
                                        "مشاهده طرح درمان",
                                        value=bool(user_perms.get("treatment_plan_view", False)),
                                        key=f"perm_treatment_{username}"
                                    )

                                with col_p3:
                                    st.markdown("**سیستم**")
                                    sett_a = st.checkbox(
                                        "دسترسی به تنظیمات",
                                        value=bool(user_perms.get("settings_access", False)),
                                        key=f"perm_settings_{username}"
                                    )

                                    quick_full_access = st.checkbox(
                                        "دسترسی کامل کارمند",
                                        value=False,
                                        key=f"perm_full_{username}"
                                    )

                                if quick_full_access:
                                    p_add = True
                                    p_view = True
                                    emr_v = True
                                    treat_v = True
                                    sett_a = True
                                    st.info("برای اعمال دسترسی کامل، دکمه ذخیره را بزنید.")

                                new_perm_data = {
                                    "patients_add": bool(p_add),
                                    "patients_view": bool(p_view),
                                    "emr_view": bool(emr_v),
                                    "settings_access": bool(sett_a),
                                    "treatment_plan_view": bool(treat_v),
                                }

                                if st.button(
                                    "ذخیره دسترسی‌های این کاربر",
                                    key=f"save_permissions_{username}",
                                    use_container_width=True,
                                    type="primary"
                                ):
                                    all_permissions[username] = new_perm_data
                                    save_all_permissions(all_permissions)

                                    if st.session_state.user_info.get("username") == username:
                                        st.session_state.user_info["permissions"] = new_perm_data

                                    st.success(f"دسترسی‌های کاربر {username} ذخیره شد.")
                                    st.info("کاربر باید از سیستم خارج و دوباره وارد شود تا دسترسی‌ها اعمال شوند.")

            st.info("نکته: ادمین‌ها به صورت پیش‌فرض دسترسی کامل دارند و در این بخش قابل محدودسازی نیستند.")

        # -------------------------------------------------
        # Delete / Deactivate Staff
        # -------------------------------------------------
        with delete_tab:
            st.markdown("""
            <div class="danger-panel">
                <div style="color:#FF6B6B; font-size:17px; font-weight:900; margin-bottom:6px;">حذف یا غیرفعال‌سازی کارمند</div>
                <div style="font-size:12px; color:#D4E6F1;">
                    پیشنهاد امن: اول کارمند را غیرفعال کنید. حذف کامل، حساب کاربری و سوابق وابسته همان کارمند را پاک می‌کند.
                </div>
            </div>
            """, unsafe_allow_html=True)

            if staff_access_df.empty:
                st.info("هیچ کارمندی برای مدیریت حذف یافت نشد.")
            else:
                staff_filter_col1, staff_filter_col2 = st.columns(2)

                with staff_filter_col1:
                    delete_search = st.text_input(
                        "جستجوی کارمند برای حذف",
                        placeholder="نام، یوزرنیم، کد ملی یا تلفن...",
                        key="delete_staff_search"
                    )

                with staff_filter_col2:
                    delete_status_filter = st.selectbox(
                        "فیلتر وضعیت",
                        ["همه", "active", "inactive", "leave"],
                        key="delete_staff_status_filter"
                    )

                delete_df = staff_access_df.copy()

                if delete_status_filter != "همه":
                    delete_df = delete_df[delete_df["status"].fillna("active") == delete_status_filter]

                if delete_search.strip():
                    d_text = delete_search.strip().lower()
                    delete_df = delete_df[
                        delete_df["first_name"].fillna("").str.lower().str.contains(d_text)
                        | delete_df["last_name"].fillna("").str.lower().str.contains(d_text)
                        | delete_df["username"].fillna("").str.lower().str.contains(d_text)
                        | delete_df["national_id"].fillna("").str.lower().str.contains(d_text)
                        | delete_df["phone"].fillna("").str.lower().str.contains(d_text)
                    ]

                if delete_df.empty:
                    st.info("کارمندی مطابق فیلتر پیدا نشد.")
                else:
                    staff_options = {}
                    for _, row in delete_df.iterrows():
                        label = (
                            f"{row['first_name']} {row['last_name']} | "
                            f"{row.get('position', '---')} | "
                            f"{row.get('username', '---')} | "
                            f"{row.get('status', '---')}"
                        )
                        staff_options[label] = int(row["id"])

                    selected_delete_label = st.selectbox(
                        "انتخاب کارمند",
                        list(staff_options.keys()),
                        key="selected_staff_for_delete"
                    )

                    selected_delete_id = staff_options[selected_delete_label]
                    staff_row = delete_df[delete_df["id"] == selected_delete_id].iloc[0]
                    staff_username_value = str(staff_row.get("username", "") or "").strip()
                    staff_role_value = str(staff_row.get("user_role", "staff") or "staff")
                    staff_full_name = f"{staff_row.get('first_name', '')} {staff_row.get('last_name', '')}".strip()

                    with get_connection() as conn:
                        attendance_count = conn.execute(
                            "SELECT COUNT(*) FROM staff_attendance WHERE staff_id = ?",
                            (int(selected_delete_id),)
                        ).fetchone()[0] if table_exists(conn, "staff_attendance") else 0

                        payroll_count = conn.execute(
                            "SELECT COUNT(*) FROM staff_payroll WHERE staff_id = ?",
                            (int(selected_delete_id),)
                        ).fetchone()[0] if table_exists(conn, "staff_payroll") else 0

                        loan_count = conn.execute(
                            "SELECT COUNT(*) FROM staff_loans WHERE staff_id = ?",
                            (int(selected_delete_id),)
                        ).fetchone()[0] if table_exists(conn, "staff_loans") else 0

                        active_loan_sum = conn.execute(
                            "SELECT COALESCE(SUM(remaining_amount), 0) FROM staff_loans WHERE staff_id = ? AND status = 'active'",
                            (int(selected_delete_id),)
                        ).fetchone()[0] if table_exists(conn, "staff_loans") else 0

                    st.markdown(f"""
                    <div class="staff-card" style="direction:rtl;">
                        <h4 style="color:#00C8FF; margin-top:0;">دوسیه حذف / غیرفعال‌سازی</h4>
                        <table class="staff-mini-table" style="width:100%; border-collapse:collapse;">
                            <tr><td>نام</td><td>{staff_full_name}</td></tr>
                            <tr><td>نام کاربری</td><td style="direction:ltr; text-align:right;">{staff_username_value or '---'}</td></tr>
                            <tr><td>نقش کاربری</td><td>{staff_role_value}</td></tr>
                            <tr><td>پوزیشن</td><td>{staff_row.get('position', '---')}</td></tr>
                            <tr><td>کد ملی</td><td>{staff_row.get('national_id', '---')}</td></tr>
                            <tr><td>تلفن</td><td>{staff_row.get('phone', '---')}</td></tr>
                            <tr><td>وضعیت</td><td>{staff_row.get('status', '---')}</td></tr>
                            <tr><td>معاش</td><td>{float(staff_row.get('salary', 0) or 0):,.0f} AFN</td></tr>
                        </table>
                    </div>
                    """, unsafe_allow_html=True)

                    dc1, dc2, dc3, dc4 = st.columns(4)
                    with dc1:
                        st.metric("حاضری‌ها", attendance_count)
                    with dc2:
                        st.metric("معاشات", payroll_count)
                    with dc3:
                        st.metric("وام‌ها", loan_count)
                    with dc4:
                        st.metric("وام فعال", f"{float(active_loan_sum or 0):,.0f} AFN")

                    if staff_role_value == "admin":
                        st.error("کاربر ادمین از این بخش قابل حذف نیست.")
                    else:
                        action_type = st.radio(
                            "نوع عملیات",
                            ["غیرفعال‌سازی امن", "حذف کامل و دائمی"],
                            horizontal=True,
                            key=f"delete_action_type_{selected_delete_id}"
                        )

                        if action_type == "غیرفعال‌سازی امن":
                            st.warning("در غیرفعال‌سازی، سوابق کارمند حفظ می‌شود و فقط وضعیت کارمند inactive می‌گردد.")
                            confirm_deactivate = st.checkbox(
                                f"تایید می‌کنم {staff_full_name} غیرفعال شود.",
                                key=f"confirm_deactivate_{selected_delete_id}"
                            )

                            if st.button(
                                "غیرفعال‌سازی کارمند",
                                use_container_width=True,
                                disabled=not confirm_deactivate,
                                key=f"deactivate_staff_{selected_delete_id}"
                            ):
                                try:
                                    deactivate_staff_member(selected_delete_id, staff_username_value)
                                    st.success("کارمند با موفقیت غیرفعال شد.")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"خطا در غیرفعال‌سازی کارمند: {e}")

                        else:
                            st.error("حذف کامل دائمی است و سوابق حاضری، معاش، وام و حساب کاربری این کارمند را پاک می‌کند.")
                            typed_confirm = st.text_input(
                                "برای تایید حذف کامل، کلمه DELETE را بنویسید",
                                key=f"typed_delete_confirm_{selected_delete_id}"
                            )

                            if st.button(
                                "حذف کامل کارمند",
                                use_container_width=True,
                                disabled=(typed_confirm.strip() != "DELETE"),
                                key=f"hard_delete_staff_{selected_delete_id}"
                            ):
                                try:
                                    delete_staff_member_completely(selected_delete_id, staff_username_value)
                                    st.success("کارمند و سوابق وابسته با موفقیت حذف شد.")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"خطا در حذف کامل کارمند: {e}")

    # ===== Tab 4: وام و کسورات =====
    with tab4:
        st.subheader("مدیریت وام، بازپرداخت و کسر خودکار از معاش")

        # ستون‌های لازم وام و معاش در ابتدای صفحه آماده می‌شوند؛ اینجا دیگر ALTER تکراری لازم نیست.

        def end_of_month(year_value, month_value):
            last_day = calendar.monthrange(int(year_value), int(month_value))[1]
            return date(int(year_value), int(month_value), last_day)

        def get_due_date_from_loan(loan_row):
            if "due_date" in loan_row and loan_row["due_date"] not in [None, "", "None"]:
                try:
                    return datetime.strptime(str(loan_row["due_date"]), "%Y-%m-%d").date()
                except Exception:
                    pass

            try:
                loan_dt = datetime.strptime(str(loan_row["loan_date"]), "%Y-%m-%d").date()
                return end_of_month(loan_dt.year, loan_dt.month)
            except Exception:
                today_dt = datetime.now().date()
                return end_of_month(today_dt.year, today_dt.month)

        def upsert_payroll_loan_deduction(conn, staff_id_value, year_value, month_value, base_salary_value, deduction_amount_value, note_text):
            existing_payroll = conn.execute("""
                SELECT
                    id,
                    COALESCE(overtime_pay, 0),
                    COALESCE(bonus, 0),
                    COALESCE(absence_deduction, 0),
                    COALESCE(loan_deduction, 0),
                    COALESCE(other_deductions, 0),
                    COALESCE(payment_status, 'pending'),
                    COALESCE(notes, '')
                FROM staff_payroll
                WHERE staff_id = ? AND year = ? AND month = ?
                LIMIT 1
            """, (int(staff_id_value), int(year_value), int(month_value))).fetchone()

            base_salary_value = float(base_salary_value or 0)
            deduction_amount_value = float(deduction_amount_value or 0)

            if existing_payroll:
                payroll_id = existing_payroll[0]
                overtime_pay = float(existing_payroll[1] or 0)
                bonus = float(existing_payroll[2] or 0)
                absence_deduction = float(existing_payroll[3] or 0)
                old_loan_deduction = float(existing_payroll[4] or 0)
                other_deductions = float(existing_payroll[5] or 0)
                payment_status = existing_payroll[6] or "pending"
                old_notes = existing_payroll[7] or ""

                new_loan_deduction = old_loan_deduction + deduction_amount_value
                total_salary = base_salary_value + overtime_pay + bonus
                total_deductions = absence_deduction + new_loan_deduction + other_deductions
                net_salary = max(total_salary - total_deductions, 0)
                new_notes = (old_notes + "\n" + note_text).strip() if old_notes else note_text

                conn.execute("""
                    UPDATE staff_payroll
                    SET base_salary = ?,
                        loan_deduction = ?,
                        total_deductions = ?,
                        total_salary = ?,
                        net_salary = ?,
                        payment_status = ?,
                        notes = ?
                    WHERE id = ?
                """, (
                    base_salary_value,
                    new_loan_deduction,
                    total_deductions,
                    total_salary,
                    net_salary,
                    payment_status,
                    new_notes,
                    payroll_id,
                ))
            else:
                total_salary = base_salary_value
                total_deductions = deduction_amount_value
                net_salary = max(total_salary - total_deductions, 0)

                conn.execute("""
                    INSERT INTO staff_payroll (
                        staff_id,
                        year,
                        month,
                        base_salary,
                        loan_deduction,
                        total_deductions,
                        total_salary,
                        net_salary,
                        payment_status,
                        notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """, (
                    int(staff_id_value),
                    int(year_value),
                    int(month_value),
                    base_salary_value,
                    deduction_amount_value,
                    total_deductions,
                    total_salary,
                    net_salary,
                    note_text,
                ))

        tab_l1, tab_l2, tab_l3 = st.tabs([
            "ثبت وام جدید",
            "لیست وام‌ها و بازپرداخت",
            "کسر خودکار از معاش"
        ])

        # -------------------------------------------------
        # New Loan
        # -------------------------------------------------
        with tab_l1:
            try:
                with get_connection() as conn:
                    staff_for_loan = pd.read_sql_query(
                        "SELECT id, first_name, last_name, salary FROM staff WHERE status = 'active' ORDER BY first_name",
                        conn
                    )
            except Exception:
                staff_for_loan = pd.DataFrame()

            if staff_for_loan.empty:
                st.info("هیچ کارمند فعالی برای ثبت وام یافت نشد.")
            else:
                with st.form("loan_form"):
                    col_l1, col_l2 = st.columns(2)

                    with col_l1:
                        selected_staff_loan = st.selectbox(
                            "انتخاب پرسنل",
                            options=staff_for_loan.apply(lambda x: f"{x['first_name']} {x['last_name']}", axis=1),
                            key="loan_staff_select"
                        )
                        loan_amount = st.number_input("مبلغ وام (AFN)", min_value=0, step=1000, value=0)
                        monthly_deduction_amount = st.number_input(
                            "مبلغ قسط / کسر ماهانه (AFN)",
                            min_value=0,
                            step=500,
                            value=0,
                            help="اگر صفر باشد، در زمان کسر خودکار تمام باقی‌مانده وام از معاش کسر می‌شود."
                        )

                    with col_l2:
                        loan_date = st.date_input("تاریخ وام", value=datetime.now().date())
                        default_due = end_of_month(loan_date.year, loan_date.month)
                        due_date = st.date_input(
                            "آخرین مهلت پرداخت",
                            value=default_due,
                            help="اگر تا این تاریخ پرداخت نشود، از معاش همان ماه کسر می‌شود."
                        )
                        auto_deduct_enabled = st.checkbox("کسر خودکار از معاش در آخر ماه", value=True)
                        loan_description = st.text_input("توضیحات", placeholder="دلیل وام...")

                    if st.form_submit_button("ثبت وام", use_container_width=True, type="primary"):
                        if loan_amount <= 0:
                            st.error("مبلغ وام باید بیشتر از صفر باشد.")
                        else:
                            staff_id_value = staff_for_loan.iloc[
                                staff_for_loan.apply(lambda x: f"{x['first_name']} {x['last_name']}", axis=1).tolist().index(selected_staff_loan)
                            ]["id"]

                            try:
                                with get_connection() as conn:
                                    conn.execute("""
                                        INSERT INTO staff_loans (
                                            staff_id,
                                            loan_date,
                                            amount,
                                            remaining_amount,
                                            description,
                                            status,
                                            due_date,
                                            monthly_deduction_amount,
                                            auto_deduct_enabled,
                                            notes
                                        )
                                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                    """, (
                                        int(staff_id_value),
                                        loan_date.strftime("%Y-%m-%d"),
                                        float(loan_amount),
                                        float(loan_amount),
                                        loan_description,
                                        "active",
                                        due_date.strftime("%Y-%m-%d"),
                                        float(monthly_deduction_amount),
                                        1 if auto_deduct_enabled else 0,
                                        "وام ثبت‌شده از بخش مدیریت پرسنل",
                                    ))
                                    conn.commit()

                                st.success("وام با موفقیت ثبت شد.")
                                time.sleep(1)
                                st.rerun()
                            except Exception as e:
                                st.error(f"خطا در ثبت وام: {e}")

        # -------------------------------------------------
        # Loan list and manual payment
        # -------------------------------------------------
        with tab_l2:
            try:
                with get_connection() as conn:
                    loans_df = pd.read_sql_query("""
                        SELECT
                            l.*,
                            s.first_name,
                            s.last_name,
                            s.position,
                            COALESCE(s.salary, 0) AS salary
                        FROM staff_loans l
                        JOIN staff s ON l.staff_id = s.id
                        WHERE l.status = 'active'
                        ORDER BY l.loan_date DESC, l.id DESC
                    """, conn)
            except Exception:
                loans_df = pd.DataFrame()

            if loans_df.empty:
                st.info("هیچ وام فعالی یافت نشد.")
            else:
                total_active_loan = float(loans_df["remaining_amount"].fillna(0).sum())
                overdue_count = 0
                today_date = datetime.now().date()

                for _, loan_item in loans_df.iterrows():
                    if get_due_date_from_loan(loan_item) <= today_date and float(loan_item.get("remaining_amount", 0) or 0) > 0:
                        overdue_count += 1

                c1, c2, c3 = st.columns(3)
                with c1:
                    st.metric("وام فعال", len(loans_df))
                with c2:
                    st.metric("مجموع باقی‌مانده", f"{total_active_loan:,.0f} AFN")
                with c3:
                    st.metric("سررسید شده", overdue_count)

                for _, loan in loans_df.iterrows():
                    due_dt = get_due_date_from_loan(loan)
                    remaining = float(loan.get("remaining_amount", 0) or 0)
                    monthly_deduction = float(loan.get("monthly_deduction_amount", 0) or 0)
                    auto_flag = int(loan.get("auto_deduct_enabled", 1) or 0)
                    overdue_label = "سررسید شده" if due_dt <= datetime.now().date() else "فعال"
                    auto_label = "فعال" if auto_flag == 1 else "غیرفعال"

                    with st.expander(f"وام {loan['first_name']} {loan['last_name']} - باقی‌مانده {remaining:,.0f} AFN - {overdue_label}"):
                        st.markdown(f"""
                            <div style="background: rgba(20,30,54,0.8); padding: 15px; border-radius: 10px; border:1px solid rgba(0,200,255,.25);">
                                <p><span style="color: #7FBAFF;">مبلغ اصلی وام:</span> {float(loan['amount'] or 0):,.0f} AFN</p>
                                <p><span style="color: #7FBAFF;">باقی‌مانده:</span> <span style="color: #E74C3C; font-weight: 700;">{remaining:,.0f} AFN</span></p>
                                <p><span style="color: #7FBAFF;">تاریخ وام:</span> {loan['loan_date']}</p>
                                <p><span style="color: #7FBAFF;">آخرین مهلت پرداخت:</span> {due_dt.strftime('%Y-%m-%d')}</p>
                                <p><span style="color: #7FBAFF;">قسط / کسر ماهانه:</span> {monthly_deduction:,.0f} AFN</p>
                                <p><span style="color: #7FBAFF;">کسر خودکار:</span> {auto_label}</p>
                                <p><span style="color: #7FBAFF;">توضیحات:</span> {loan['description'] or '---'}</p>
                            </div>
                        """, unsafe_allow_html=True)

                        with st.form(f"payment_form_{loan['id']}"):
                            col_p1, col_p2 = st.columns(2)
                            with col_p1:
                                payment_amount = st.number_input(
                                    "مبلغ بازپرداخت",
                                    min_value=0,
                                    max_value=int(remaining),
                                    step=100,
                                    key=f"pay_{loan['id']}"
                                )
                            with col_p2:
                                payment_method = st.selectbox(
                                    "روش پرداخت",
                                    ["نقدی", "کارت بانکی", "چک", "کسری از معاش"],
                                    key=f"method_{loan['id']}"
                                )

                            payment_notes = st.text_input("یادداشت بازپرداخت", key=f"loan_payment_notes_{loan['id']}")

                            if st.form_submit_button("ثبت بازپرداخت", use_container_width=True):
                                if payment_amount <= 0:
                                    st.error("مبلغ بازپرداخت باید بیشتر از صفر باشد.")
                                else:
                                    try:
                                        with get_connection() as conn:
                                            conn.execute("""
                                                INSERT INTO loan_payments (loan_id, payment_date, amount, payment_method, notes)
                                                VALUES (?, ?, ?, ?, ?)
                                            """, (
                                                int(loan['id']),
                                                datetime.now().strftime('%Y-%m-%d'),
                                                float(payment_amount),
                                                payment_method,
                                                payment_notes,
                                            ))

                                            new_remaining = max(remaining - float(payment_amount), 0)
                                            new_status = 'active' if new_remaining > 0 else 'paid'

                                            conn.execute("""
                                                UPDATE staff_loans
                                                SET remaining_amount = ?, status = ?
                                                WHERE id = ?
                                            """, (new_remaining, new_status, int(loan['id'])))

                                            conn.commit()

                                        st.success("بازپرداخت با موفقیت ثبت شد.")
                                        st.rerun()
                                    except Exception as e:
                                        st.error(f"خطا در ثبت بازپرداخت: {e}")

        # -------------------------------------------------
        # Automatic payroll deduction for unpaid loans
        # -------------------------------------------------
        with tab_l3:
            st.markdown("### کسر وام‌های پرداخت‌نشده از معاش ماهانه")
            st.caption("وام‌هایی که تا آخر ماه پرداخت نشده باشند، با تایید مدیر از معاش همان ماه کسر می‌شوند.")

            current_year_loan = datetime.now().year
            current_month_loan = datetime.now().month

            lc1, lc2 = st.columns(2)
            with lc1:
                deduction_year = st.selectbox(
                    "سال معاش",
                    [current_year_loan - 1, current_year_loan, current_year_loan + 1],
                    index=1,
                    key="loan_deduction_year"
                )
            with lc2:
                month_options = [
                    (1, "جنوری — جدی / دلو"),
                    (2, "فبروری — دلو / حوت"),
                    (3, "مارچ — حوت / حمل"),
                    (4, "اپریل — حمل / ثور"),
                    (5, "می — ثور / جوزا"),
                    (6, "جون — جوزا / سرطان"),
                    (7, "جولای — سرطان / اسد"),
                    (8, "آگست — اسد / سنبله"),
                    (9, "سپتمبر — سنبله / میزان"),
                    (10, "اکتوبر — میزان / عقرب"),
                    (11, "نومبر — عقرب / قوس"),
                    (12, "دسمبر — قوس / جدی"),
                ]
                selected_month_label = st.selectbox(
                    "ماه معاش",
                    [m[1] for m in month_options],
                    index=current_month_loan - 1,
                    key="loan_deduction_month"
                )
                deduction_month = dict((label, value) for value, label in month_options)[selected_month_label]

            payroll_month_end = end_of_month(deduction_year, deduction_month)

            try:
                with get_connection() as conn:
                    due_loans_df = pd.read_sql_query("""
                        SELECT
                            l.*,
                            s.first_name,
                            s.last_name,
                            s.position,
                            COALESCE(s.salary, 0) AS salary
                        FROM staff_loans l
                        JOIN staff s ON l.staff_id = s.id
                        WHERE l.status = 'active'
                        AND COALESCE(l.auto_deduct_enabled, 1) = 1
                        AND COALESCE(l.remaining_amount, 0) > 0
                        ORDER BY s.first_name, l.loan_date
                    """, conn)
            except Exception:
                due_loans_df = pd.DataFrame()

            eligible_rows = []

            if not due_loans_df.empty:
                for _, loan in due_loans_df.iterrows():
                    due_dt = get_due_date_from_loan(loan)
                    remaining = float(loan.get("remaining_amount", 0) or 0)

                    if due_dt <= payroll_month_end and remaining > 0:
                        monthly_deduction = float(loan.get("monthly_deduction_amount", 0) or 0)
                        deduction_amount = remaining if monthly_deduction <= 0 else min(monthly_deduction, remaining)
                        deduction_note = f"Payroll loan deduction {deduction_year}-{deduction_month:02d} loan {int(loan['id'])}"

                        # Prevent duplicate deduction for the same loan/month.
                        with get_connection() as conn:
                            duplicate = conn.execute("""
                                SELECT id
                                FROM loan_payments
                                WHERE loan_id = ? AND notes LIKE ?
                                LIMIT 1
                            """, (int(loan['id']), f"%{deduction_note}%")).fetchone()

                        if duplicate:
                            continue

                        eligible_rows.append({
                            "loan_id": int(loan["id"]),
                            "staff_id": int(loan["staff_id"]),
                            "کارمند": f"{loan['first_name']} {loan['last_name']}",
                            "پوزیشن": loan.get("position", ""),
                            "معاش": float(loan.get("salary", 0) or 0),
                            "تاریخ وام": loan.get("loan_date", ""),
                            "سررسید": due_dt.strftime("%Y-%m-%d"),
                            "باقی‌مانده": remaining,
                            "کسر این ماه": deduction_amount,
                            "یادداشت": deduction_note,
                        })

            if not eligible_rows:
                st.info("برای این ماه هیچ وام سررسیدشده و پرداخت‌نشده‌ای برای کسر از معاش وجود ندارد، یا قبلاً کسر شده است.")
            else:
                eligible_df = pd.DataFrame(eligible_rows)

                st.dataframe(
                    eligible_df[["کارمند", "پوزیشن", "معاش", "تاریخ وام", "سررسید", "باقی‌مانده", "کسر این ماه"]],
                    use_container_width=True,
                    hide_index=True
                )

                total_deduction_preview = float(eligible_df["کسر این ماه"].sum())
                staff_count_preview = eligible_df["staff_id"].nunique()

                d1, d2 = st.columns(2)
                with d1:
                    st.metric("مجموع کسر وام این ماه", f"{total_deduction_preview:,.0f} AFN")
                with d2:
                    st.metric("تعداد کارمندان", staff_count_preview)

                st.warning("با تایید، مبلغ کسر وام در جدول معاش ماهانه ثبت می‌شود و از باقی‌مانده وام کم می‌گردد. این عمل برای هر وام/ماه فقط یک بار انجام می‌شود.")

                confirm_loan_deduction = st.checkbox(
                    "تایید می‌کنم که وام‌های پرداخت‌نشده از معاش این ماه کسر شود.",
                    key=f"confirm_loan_deduction_{deduction_year}_{deduction_month}"
                )

                if st.button(
                    "ثبت کسر وام در معاش ماهانه",
                    use_container_width=True,
                    type="primary",
                    disabled=not confirm_loan_deduction,
                    key=f"apply_loan_deduction_{deduction_year}_{deduction_month}"
                ):
                    try:
                        with get_connection() as conn:
                            for row in eligible_rows:
                                loan_id = int(row["loan_id"])
                                staff_id_value = int(row["staff_id"])
                                deduction_amount = float(row["کسر این ماه"] or 0)
                                remaining_amount = float(row["باقی‌مانده"] or 0)
                                base_salary_value = float(row["معاش"] or 0)
                                deduction_note = row["یادداشت"]

                                conn.execute("""
                                    INSERT INTO loan_payments (
                                        loan_id,
                                        payment_date,
                                        amount,
                                        payment_method,
                                        notes
                                    )
                                    VALUES (?, ?, ?, ?, ?)
                                """, (
                                    loan_id,
                                    payroll_month_end.strftime("%Y-%m-%d"),
                                    deduction_amount,
                                    "کسری از معاش",
                                    deduction_note,
                                ))

                                new_remaining = max(remaining_amount - deduction_amount, 0)
                                new_status = "active" if new_remaining > 0 else "paid"

                                conn.execute("""
                                    UPDATE staff_loans
                                    SET remaining_amount = ?, status = ?
                                    WHERE id = ?
                                """, (new_remaining, new_status, loan_id))

                                upsert_payroll_loan_deduction(
                                    conn=conn,
                                    staff_id_value=staff_id_value,
                                    year_value=deduction_year,
                                    month_value=deduction_month,
                                    base_salary_value=base_salary_value,
                                    deduction_amount_value=deduction_amount,
                                    note_text=f"کسر وام از معاش: Loan #{loan_id} - {deduction_amount:,.0f} AFN - {deduction_note}",
                                )

                            conn.commit()

                        st.success("کسر وام‌های پرداخت‌نشده در معاش ماهانه ثبت شد.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"خطا در ثبت کسر وام از معاش: {e}")

    with tab5:
        st.markdown("""
        <style>
        /* =========================
           Attendance Main Style
        ========================= */
        .att-title {
            text-align: center;
            margin-bottom: 12px;
        }

        .att-title h3 {
            color: #00C8FF;
            font-size: 22px;
            margin: 0;
            text-shadow: 0 0 10px #00C8FF;
            font-weight: 800;
        }

        .att-title p {
            color: #7FBAFF;
            font-size: 13px;
            margin: 5px 0 0 0;
            font-weight: 600;
        }

        .att-box {
            background: #0E1629;
            border: 1px solid #00C8FF;
            border-radius: 8px;
            padding: 8px 10px;
            margin-bottom: 10px;
        }

        .att-day-header {
            background: linear-gradient(135deg, #00C8FF, #0066FF);
            color: white;
            text-align: center;
            padding: 7px 0;
            border-radius: 7px;
            font-size: 12px;
            font-weight: 800;
            width: 100%;
            margin-bottom: 4px;
        }

        .att-empty {
            background: #0A0F1F;
            border: 1px solid #2C3E50;
            border-radius: 7px;
            text-align: center;
            display: flex;
            align-items: center;
            justify-content: center;
            height: 46px;
            width: 100%;
            color: #60758c;
            font-size: 14px;
            font-weight: 800;
        }

        .att-legend {
            display: flex;
            justify-content: center;
            gap: 10px;
            margin: 10px 0 12px 0;
            flex-wrap: wrap;
        }

        .att-legend span {
            padding: 5px 12px;
            border-radius: 14px;
            font-size: 12px;
            font-weight: 800;
            box-shadow: 0 2px 8px rgba(0,0,0,0.22);
        }

        .att-icon {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 22px;
            height: 22px;
            border-radius: 999px;
            margin-left: 6px;
            font-size: 14px;
            font-weight: 900;
            background: rgba(255,255,255,0.16);
            border: 1px solid rgba(255,255,255,0.28);
        }

        .att-stat-card {
            background: #0E1629;
            border: 1px solid #00C8FF;
            border-radius: 8px;
            padding: 10px 6px;
            text-align: center;
            box-shadow: 0 3px 10px rgba(0,0,0,0.22);
        }

        .att-stat-number {
            font-size: 18px;
            font-weight: 900;
            color: #00C8FF;
            line-height: 1.3;
        }

        .att-stat-label {
            font-size: 11px;
            color: #7FBAFF;
            margin-top: 4px;
            font-weight: 700;
        }

        .att-deduction-card {
            background: linear-gradient(135deg, #141E36, #0E1629);
            border: 1px solid rgba(0, 200, 255, 0.45);
            border-radius: 12px;
            padding: 14px 16px;
            margin-top: 14px;
            box-shadow: 0 4px 14px rgba(0,0,0,0.24);
            color: #D4E6F1;
        }

        .att-deduction-title {
            color: #00C8FF;
            font-size: 15px;
            font-weight: 900;
            text-align: center;
            margin-bottom: 10px;
        }

        .att-deduction-line {
            display: flex;
            justify-content: space-between;
            gap: 12px;
            padding: 5px 0;
            border-bottom: 1px solid rgba(255,255,255,0.08);
            font-size: 13px;
        }

        .att-deduction-line strong {
            color: #FFFFFF;
        }

        .att-deduction-danger {
            color: #FF6B6B !important;
            font-weight: 900;
        }

        .att-deduction-net {
            color: #2ECC71 !important;
            font-weight: 900;
        }

        /* =========================
           Streamlit Buttons - Attendance grid
        ========================= */
        .stButton {
            width: 100%;
        }

        .stButton button {
            width: 100% !important;
            height: 46px !important;
            min-height: 46px !important;
            max-height: 46px !important;
            padding: 0 !important;
            margin: 0 !important;
            border-radius: 7px !important;
            font-size: 15px !important;
            font-weight: 900 !important;
            white-space: pre-line !important;
            line-height: 1.15 !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            flex-direction: column !important;
            transition: all 0.2s ease !important;
            border: 1px solid rgba(0, 200, 255, 0.42) !important;
            cursor: pointer !important;
            color: white !important;
            background: linear-gradient(135deg, #0E1629, #14213D) !important;
            box-shadow: 0 2px 5px rgba(0,0,0,0.32) !important;
        }

        .stButton button:hover {
            transform: translateY(-1px);
            box-shadow: 0 0 10px #00C8FF !important;
            filter: brightness(1.08);
        }

        /* =========================
           Layout spacing
        ========================= */
        .stColumn {
            padding: 0 2px !important;
        }

        .stHorizontalBlock {
            gap: 2px !important;
            margin-bottom: 2px !important;
        }

        .element-container {
            margin-bottom: 2px !important;
        }

        .stMarkdown {
            margin-bottom: 0 !important;
        }

        /* =========================
           Selectbox
        ========================= */
        .stSelectbox label {
            display: none;
        }

        .stSelectbox > div {
            background: #0E1629;
            border: 1px solid #00C8FF;
            border-radius: 7px;
            font-size: 13px !important;
        }



        /* Attendance filter row: remove extra blank frames and align selectboxes */
        div[data-testid="stSelectbox"] {
            margin-bottom: 0.35rem !important;
        }
        div[data-testid="stSelectbox"] > label {
            min-height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }

        /* =========================
           Refresh Button
        ========================= */
        .refresh-wrap button {
            background: linear-gradient(135deg, #00C8FF, #0066FF) !important;
            height: 36px !important;
            min-height: 36px !important;
            max-height: 36px !important;
            font-size: 12px !important;
            margin-top: 8px !important;
        }
        </style>
        """, unsafe_allow_html=True)

        # =====================================================
        # Title
        # =====================================================
        st.markdown("""
        <div class="att-title">
            <h3>حضور و غیاب کارکنان</h3>
            <p>روی هر روز کلیک کنید تا وضعیت بین حاضر، نیمه‌حاضر و غایب تغییر کند</p>
        </div>
        """, unsafe_allow_html=True)

        # =====================================================
        # Filters
        # ماه‌ها بر اساس میلادی + ماه‌های رسمی افغانستان
        # سیستم محاسبه تاریخ همچنان میلادی است؛ نام ماه داخلی افغانستان برای راهنمایی کنار ماه میلادی نمایش داده می‌شود.
        # =====================================================
        col1, col2, col3 = st.columns(3)

        month_options = [
            {"value": 1, "gregorian": "جنوری", "afghan": "جدی / دلو"},
            {"value": 2, "gregorian": "فبروری", "afghan": "دلو / حوت"},
            {"value": 3, "gregorian": "مارچ", "afghan": "حوت / حمل"},
            {"value": 4, "gregorian": "اپریل", "afghan": "حمل / ثور"},
            {"value": 5, "gregorian": "می", "afghan": "ثور / جوزا"},
            {"value": 6, "gregorian": "جون", "afghan": "جوزا / سرطان"},
            {"value": 7, "gregorian": "جولای", "afghan": "سرطان / اسد"},
            {"value": 8, "gregorian": "آگست", "afghan": "اسد / سنبله"},
            {"value": 9, "gregorian": "سپتمبر", "afghan": "سنبله / میزان"},
            {"value": 10, "gregorian": "اکتوبر", "afghan": "میزان / عقرب"},
            {"value": 11, "gregorian": "نومبر", "afghan": "عقرب / قوس"},
            {"value": 12, "gregorian": "دسمبر", "afghan": "قوس / جدی"},
        ]

        month_labels = [
            f"{m['gregorian']} — {m['afghan']}"
            for m in month_options
        ]

        with col1:
            selected_month_label = st.selectbox(
                "ماه میلادی / داخلی افغانستان",
                month_labels,
                index=datetime.now().month - 1,
                label_visibility="collapsed",
                key="attendance_month_select"
            )

            selected_month_index = month_labels.index(selected_month_label)
            selected_month = month_options[selected_month_index]["value"]
            selected_month_name = selected_month_label
            selected_gregorian_month_name = month_options[selected_month_index]["gregorian"]
            selected_afghan_month_name = month_options[selected_month_index]["afghan"]

        with col2:
            current_year = datetime.now().year

            selected_year = st.selectbox(
                "سال میلادی",
                [current_year - 1, current_year, current_year + 1],
                index=1,
                label_visibility="collapsed",
                key="attendance_year_select"
            )

        with col3:
            with get_connection() as conn:
                staffs = conn.execute("""
                    SELECT id, first_name, last_name, username
                    FROM staff
                    WHERE COALESCE(status, 'active') IN ('active', 'ACTIVE', 'Active')
                    ORDER BY first_name
                """).fetchall()

            if not staffs:
                st.warning("هیچ کارمندی یافت نشد")
                st.stop()

            staff_list = [f"{s[1]} {s[2]}" for s in staffs]

            staff_idx = st.selectbox(
                "کارمند",
                range(len(staff_list)),
                format_func=lambda x: staff_list[x],
                label_visibility="collapsed",
                key="attendance_staff_select"
            )

            staff_id = staffs[staff_idx][0]
            staff_username = staffs[staff_idx][3]
            staff_name = staff_list[staff_idx]

        # =====================================================
        # Legend - designed icons
        # =====================================================
        st.markdown("""
        <div class="att-legend">
            <span style="background: linear-gradient(135deg, #00C8FF, #0066FF); color:white;">
                <span class="att-icon">✓</span> حاضر کامل
            </span>
            <span style="background: linear-gradient(135deg, #42A5F5, #1E88E5); color:white;">
                <span class="att-icon">◐</span> نیمه حضور
            </span>
            <span style="background: linear-gradient(135deg, #1565C0, #0D47A1); color:white;">
                <span class="att-icon">✕</span> غایب
            </span>
            <span style="background: linear-gradient(135deg, #00C8FF, #0066FF); color:white;">
                کلیک برای تغییر وضعیت
            </span>
        </div>
        """, unsafe_allow_html=True)

        # =====================================================
        # Staff info
        # =====================================================
        st.markdown(f"""
        <div class="att-box" style="text-align:center;">
            <span style="color:#00C8FF; font-weight:800; font-size:14px;">{staff_name}</span>
            <span style="color:#7FBAFF; margin-left:8px; font-size:13px;">{selected_gregorian_month_name} {selected_year}</span>
            <span style="color:#BFD7FF; margin-right:8px; font-size:12px;">ماه داخلی افغانستان: {selected_afghan_month_name}</span>
        </div>
        """, unsafe_allow_html=True)

        # =====================================================
        # Load Attendance Data
        # =====================================================
        days_in_month = calendar.monthrange(selected_year, selected_month)[1]

        with get_connection() as conn:
            rows = conn.execute("""
                SELECT date, check_in, check_out
                FROM staff_attendance
                WHERE (staff_id = ? OR staff_username = ?)
                AND strftime('%Y', date) = ?
                AND strftime('%m', date) = ?
            """, (
                staff_id,
                staff_username,
                str(selected_year),
                f"{selected_month:02d}"
            )).fetchall()

        att_dict = {}

        for r in rows:
            if r[0]:
                try:
                    day = int(str(r[0]).split("-")[2])
                    att_dict[day] = {
                        "in": r[1],
                        "out": r[2]
                    }
                except Exception:
                    pass

        # =====================================================
        # Weekday Headers
        # =====================================================
        weekdays = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه']
        header_cols = st.columns(7, gap="small")

        for i, day in enumerate(weekdays):
            header_cols[i].markdown(
                f'<div class="att-day-header">{day}</div>',
                unsafe_allow_html=True
            )

        # =====================================================
        # Calendar Grid
        # =====================================================
        first_day = datetime(selected_year, selected_month, 1)
        start_weekday = (first_day.weekday() + 1) % 7

        cells = []

        for _ in range(start_weekday):
            cells.append(None)

        for d in range(1, days_in_month + 1):
            cells.append(d)

        rows_grid = [cells[i:i + 7] for i in range(0, len(cells), 7)]

        # =====================================================
        # Day Buttons
        # Status cycle:
        # Empty -> check_in only -> check_in + check_out -> empty
        # =====================================================
        for row in rows_grid:
            cols = st.columns(7, gap="small")

            for i, cell in enumerate(row):
                if cell is None:
                    with cols[i]:
                        st.markdown('<div class="att-empty">—</div>', unsafe_allow_html=True)
                else:
                    day_num = cell
                    info = att_dict.get(day_num, {})

                    has_in = info.get("in")
                    has_out = info.get("out")

                    if has_in and has_out:
                        btn_text = "✓"
                        status_text = "حاضر کامل"
                    elif has_in and not has_out:
                        btn_text = "◐"
                        status_text = "نیمه حضور"
                    else:
                        btn_text = "✕"
                        status_text = "غایب"

                    with cols[i]:
                        btn_key = f"att_{staff_id}_{selected_year}_{selected_month}_{day_num}"

                        if st.button(
                            f"{btn_text}\n{day_num}",
                            key=btn_key,
                            use_container_width=True,
                            help=status_text
                        ):
                            if not has_in and not has_out:
                                new_in = "08:00"
                                new_out = None
                            elif has_in and not has_out:
                                new_in = has_in
                                new_out = "16:00"
                            else:
                                new_in = None
                                new_out = None

                            date_str = f"{selected_year}-{selected_month:02d}-{day_num:02d}"

                            try:
                                with get_connection() as conn:
                                    exist = conn.execute("""
                                        SELECT id
                                        FROM staff_attendance
                                        WHERE (staff_id = ? OR staff_username = ?)
                                        AND date = ?
                                    """, (
                                        staff_id,
                                        staff_username,
                                        date_str
                                    )).fetchone()

                                    if new_in is None and new_out is None:
                                        if exist:
                                            conn.execute(
                                                "DELETE FROM staff_attendance WHERE id = ?",
                                                (exist[0],)
                                            )
                                    else:
                                        if exist:
                                            conn.execute("""
                                                UPDATE staff_attendance
                                                SET check_in = ?,
                                                    check_out = ?,
                                                    staff_username = ?
                                                WHERE id = ?
                                            """, (
                                                new_in,
                                                new_out,
                                                staff_username,
                                                exist[0]
                                            ))
                                        else:
                                            conn.execute("""
                                                INSERT INTO staff_attendance (
                                                    staff_id,
                                                    staff_username,
                                                    date,
                                                    check_in,
                                                    check_out
                                                )
                                                VALUES (?, ?, ?, ?, ?)
                                            """, (
                                                staff_id,
                                                staff_username,
                                                date_str,
                                                new_in,
                                                new_out
                                            ))

                                    conn.commit()

                                st.rerun()

                            except Exception as e:
                                st.error(f"خطا: {e}")

        st.markdown("---")

        # =====================================================
        # Statistics
        # =====================================================
        st.markdown(
            '<div style="text-align:center; margin-bottom:8px;">'
            '<span style="color:#00C8FF; font-size:13px; font-weight:800;">خلاصه آمار</span>'
            '</div>',
            unsafe_allow_html=True
        )

        full = 0
        half = 0
        absent = 0

        for d in range(1, days_in_month + 1):
            info = att_dict.get(d, {})

            if info.get("in") and info.get("out"):
                full += 1
            elif info.get("in") and not info.get("out"):
                half += 1
            else:
                absent += 1

        percent = round(((full + half) / days_in_month) * 100) if days_in_month > 0 else 0

        # =====================================================
        # SIMPLE ABSENCE SALARY DEDUCTION
        # کسر معاش بابت غیرحاضری - نسخه ساده و دقیق
        # فقط: روزهای حاضر، روزهای غایب، معاش روزانه، کسر هر روز غیبت و مجموع کسر
        # فرمول:
        # معاش روزانه = معاش ماهانه ÷ 30
        # کسر هر روز غیبت = معاش روزانه × فیصدی ÷ 100
        # مبلغ کسر هر روز به نزدیک‌ترین مقدار انتخاب‌شده پایین گرد می‌شود.
        # =====================================================
        st.markdown("---")
        st.markdown(
            '<div style="text-align:center; margin-bottom:8px;">'
            '<span style="color:#00C8FF; font-size:13px; font-weight:800;">کسر معاش بابت غیرحاضری</span>'
            '</div>',
            unsafe_allow_html=True
        )

        def _dec(value):
            """تبدیل امن عدد به Decimal برای محاسبه دقیق اعداد کوچک و بزرگ."""
            try:
                if value is None:
                    return Decimal("0")
                return Decimal(str(value).replace(",", "").strip())
            except Exception:
                return Decimal("0")

        def _round_down_to_step(value, step):
            """
            پایین‌گرد کردن مبلغ به قدم انتخاب‌شده.
            مثال با قدم 10:
            33.33 -> 30
            333.33 -> 330
            3333.33 -> 3330
            """
            value = _dec(value)
            step = _dec(step)
            if step <= 0:
                return value
            return (value / step).to_integral_value(rounding=ROUND_DOWN) * step

        def _format_afn(value, decimals=0):
            """نمایش مبلغ به افغانی."""
            value = _dec(value)
            if decimals <= 0:
                value = value.quantize(Decimal("1"), rounding=ROUND_DOWN)
                return f"{int(value):,} AFN"
            quant = Decimal("1." + ("0" * int(decimals)))
            value = value.quantize(quant, rounding=ROUND_DOWN)
            return f"{value:,.{int(decimals)}f} AFN"

        # معاش کارمند
        try:
            with get_connection() as conn:
                salary_row = conn.execute(
                    """
                    SELECT COALESCE(salary, 0)
                    FROM staff
                    WHERE id = ?
                    LIMIT 1
                    """,
                    (staff_id,)
                ).fetchone()
            base_salary_dec = _dec(salary_row[0] if salary_row else 0)
        except Exception:
            base_salary_dec = Decimal("0")

        # در این نسخه ساده:
        # حاضر = هر روزی که check_in داشته باشد؛ چه check_out داشته باشد چه نداشته باشد.
        # غایب = روزی که check_in ندارد.
        simple_present_days = int(full or 0) + int(half or 0)
        simple_absent_days = int(absent or 0)

        deduction_col1, deduction_col2 = st.columns(2)

        with deduction_col1:
            absence_deduction_percent = st.number_input(
                "فیصدی کسر برای هر روز غیبت",
                min_value=0.0,
                max_value=100.0,
                value=10.0,
                step=0.5,
                key=f"simple_absence_deduction_percent_{staff_id}_{selected_year}_{selected_month}",
                help="مثال: معاش 10000 و کسر 10٪ => 33.33 AFN خام، با گرد کردن 10 AFN می‌شود 30 AFN."
            )

        with deduction_col2:
            rounding_step = st.selectbox(
                "گرد کردن کسر هر روز غیبت",
                [1, 5, 10, 50, 100],
                index=2,
                format_func=lambda x: f"به {x} AFN پایین",
                key=f"simple_absence_rounding_step_{staff_id}_{selected_year}_{selected_month}",
                help="فقط مبلغ کسر هر روز غیبت پایین گرد می‌شود."
            )

        standard_month_days_dec = Decimal("30")
        percent_dec = _dec(absence_deduction_percent)
        rounding_step_dec = _dec(rounding_step)

        if base_salary_dec > 0:
            daily_salary_dec = base_salary_dec / standard_month_days_dec
            raw_deduction_per_absent_day_dec = daily_salary_dec * percent_dec / Decimal("100")
            deduction_per_absent_day_dec = _round_down_to_step(
                raw_deduction_per_absent_day_dec,
                rounding_step_dec
            )
        else:
            daily_salary_dec = Decimal("0")
            raw_deduction_per_absent_day_dec = Decimal("0")
            deduction_per_absent_day_dec = Decimal("0")

        total_absence_deduction_dec = deduction_per_absent_day_dec * Decimal(simple_absent_days)
        estimated_net_salary_dec = base_salary_dec - total_absence_deduction_dec
        if estimated_net_salary_dec < 0:
            estimated_net_salary_dec = Decimal("0")

        base_salary = float(base_salary_dec)
        absence_deduction_amount = float(total_absence_deduction_dec)

        st.markdown(f"""
        <div class="att-deduction-card">
            <div class="att-deduction-title">محاسبه ساده کسر معاش</div>
            <div class="att-deduction-line"><span>معاش ماهانه</span><strong>{_format_afn(base_salary_dec)}</strong></div>
            <div class="att-deduction-line"><span>معاش روزانه</span><strong>{_format_afn(daily_salary_dec, 2)}</strong></div>
            <div class="att-deduction-line"><span>روزهای حاضر</span><strong class="att-deduction-net">{simple_present_days} روز</strong></div>
            <div class="att-deduction-line"><span>روزهای غایب</span><strong class="att-deduction-danger">{simple_absent_days} روز</strong></div>
            <div class="att-deduction-line"><span>فیصدی کسر هر روز غیبت</span><strong>{percent_dec}%</strong></div>
            <div class="att-deduction-line"><span>کسر خام هر روز غیبت</span><strong>{_format_afn(raw_deduction_per_absent_day_dec, 2)}</strong></div>
            <div class="att-deduction-line"><span>کسر قابل اجرا هر روز غیبت</span><strong>{_format_afn(deduction_per_absent_day_dec)}</strong></div>
            <div class="att-deduction-line"><span>مجموع کسر معاش</span><strong class="att-deduction-danger">{_format_afn(total_absence_deduction_dec)}</strong></div>
            <div class="att-deduction-line"><span>معاش بعد از کسر</span><strong class="att-deduction-net">{_format_afn(estimated_net_salary_dec)}</strong></div>
        </div>
        """, unsafe_allow_html=True)

        st.caption(
            "فرمول: معاش ماهانه ÷ ۳۰ = معاش روزانه. سپس فیصدی کسر روی معاش روزانه تطبیق می‌شود. "
            "برای مثال 10000 با 10٪: کسر خام 33.33 و با گرد کردن 10 AFN نتیجه 30 AFN می‌شود."
        )

        if st.button(
            "ثبت کسر در معاش ماهانه",
            key=f"save_simple_absence_deduction_{staff_id}_{selected_year}_{selected_month}",
            use_container_width=True
        ):
            try:
                with get_connection() as conn:
                    existing_payroll = conn.execute("""
                        SELECT
                            id,
                            COALESCE(overtime_pay, 0),
                            COALESCE(bonus, 0),
                            COALESCE(loan_deduction, 0),
                            COALESCE(other_deductions, 0),
                            COALESCE(payment_status, 'pending'),
                            notes
                        FROM staff_payroll
                        WHERE staff_id = ? AND year = ? AND month = ?
                        LIMIT 1
                    """, (staff_id, selected_year, selected_month)).fetchone()

                    deduction_note = (
                        f"کسر غیرحاضری ساده: {simple_absent_days} روز غیبت، "
                        f"{simple_present_days} روز حاضر، "
                        f"معاش ماهانه {base_salary_dec:,.0f} AFN، "
                        f"معاش روزانه {daily_salary_dec:,.2f} AFN، "
                        f"کسر هر روز غیبت {deduction_per_absent_day_dec:,.0f} AFN، "
                        f"فیصدی {percent_dec}%، گرد کردن {rounding_step_dec:,.0f} AFN"
                    )

                    if existing_payroll:
                        payroll_id = existing_payroll[0]
                        overtime_pay = float(existing_payroll[1] or 0)
                        bonus = float(existing_payroll[2] or 0)
                        loan_deduction = float(existing_payroll[3] or 0)
                        other_deductions = float(existing_payroll[4] or 0)
                        payment_status = existing_payroll[5] or 'pending'
                        old_notes = existing_payroll[6] or ''

                        total_salary = base_salary + overtime_pay + bonus
                        total_deductions = absence_deduction_amount + loan_deduction + other_deductions
                        net_salary = max(total_salary - total_deductions, 0)
                        new_notes = (old_notes + "\n" + deduction_note).strip() if deduction_note not in old_notes else old_notes

                        conn.execute("""
                            UPDATE staff_payroll
                            SET base_salary = ?,
                                absence_deduction = ?,
                                total_deductions = ?,
                                total_salary = ?,
                                net_salary = ?,
                                payment_status = ?,
                                notes = ?
                            WHERE id = ?
                        """, (
                            base_salary,
                            absence_deduction_amount,
                            total_deductions,
                            total_salary,
                            net_salary,
                            payment_status,
                            new_notes,
                            payroll_id
                        ))
                    else:
                        total_salary = base_salary
                        total_deductions = absence_deduction_amount
                        net_salary = max(total_salary - total_deductions, 0)

                        conn.execute("""
                            INSERT INTO staff_payroll (
                                staff_id, year, month, base_salary,
                                absence_deduction, total_deductions,
                                total_salary, net_salary, payment_status, notes
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                        """, (
                            staff_id,
                            selected_year,
                            selected_month,
                            base_salary,
                            absence_deduction_amount,
                            total_deductions,
                            total_salary,
                            net_salary,
                            deduction_note
                        ))

                    conn.commit()

                st.success(f"کسر غیرحاضری در معاش ماهانه ثبت شد: {_format_afn(total_absence_deduction_dec)}")
                st.rerun()

            except Exception as e:
                st.error(f"خطا در ثبت کسر معاش: {e}")

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.markdown(f"""
            <div class="att-stat-card">
                <div class="att-stat-number">✓ {full}</div>
                <div class="att-stat-label">حاضر کامل</div>
            </div>
            """, unsafe_allow_html=True)

        with c2:
            st.markdown(f"""
            <div class="att-stat-card">
                <div class="att-stat-number">◐ {half}</div>
                <div class="att-stat-label">نیمه حضور</div>
            </div>
            """, unsafe_allow_html=True)

        with c3:
            st.markdown(f"""
            <div class="att-stat-card">
                <div class="att-stat-number">✕ {absent}</div>
                <div class="att-stat-label">غایب</div>
            </div>
            """, unsafe_allow_html=True)

        with c4:
            st.markdown(f"""
            <div class="att-stat-card">
                <div class="att-stat-number">{percent}%</div>
                <div class="att-stat-label">درصد حضور</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown('<div class="refresh-wrap">', unsafe_allow_html=True)

        if st.button("بروزرسانی", key="refresh_btn", use_container_width=True):
            st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

    # ===== Tab 6: پرداخت معاشات =====
    with tab6:
        st.subheader("پرداخت معاشات پرسنل")
        st.caption("ساختار ساده و استاندارد: خلاصه عمومی، انتخاب یک کارمند، دوسیه همان کارمند، و ثبت/پرداخت معاش.")

        def payroll_month_options():
            return [
                (1, "جنوری — جدی / دلو"),
                (2, "فبروری — دلو / حوت"),
                (3, "مارچ — حوت / حمل"),
                (4, "اپریل — حمل / ثور"),
                (5, "می — ثور / جوزا"),
                (6, "جون — جوزا / سرطان"),
                (7, "جولای — سرطان / اسد"),
                (8, "آگست — اسد / سنبله"),
                (9, "سپتمبر — سنبله / میزان"),
                (10, "اکتوبر — میزان / عقرب"),
                (11, "نومبر — عقرب / قوس"),
                (12, "دسمبر — قوس / جدی"),
            ]

        def afn(value):
            try:
                return f"{float(value or 0):,.0f} AFN"
            except Exception:
                return "0 AFN"

        def status_fa(value):
            return {
                "pending": "در انتظار",
                "paid": "پرداخت‌شده",
                "cancelled": "لغو شده",
            }.get(str(value or "pending"), str(value or "pending"))

        def payroll_metric_card(title, value, subtitle="", tone="normal"):
            tone_map = {
                "normal": ("#00C8FF", "rgba(0, 200, 255, 0.18)"),
                "good": ("#2ECC71", "rgba(46, 204, 113, 0.16)"),
                "warn": ("#FFD166", "rgba(255, 209, 102, 0.14)"),
                "bad": ("#FF6B6B", "rgba(255, 107, 107, 0.14)"),
            }
            color, bg = tone_map.get(tone, tone_map["normal"])
            st.markdown(f"""
                <div style="
                    direction: rtl;
                    background: linear-gradient(135deg, #141E36, #0E1629);
                    border: 1px solid {color};
                    border-radius: 14px;
                    padding: 12px 14px;
                    min-height: 92px;
                    display: flex;
                    flex-direction: column;
                    justify-content: center;
                    box-shadow: 0 5px 16px rgba(0,0,0,0.22);
                    overflow: hidden;
                    margin-bottom: 8px;
                ">
                    <div style="
                        color: #9ECFFF;
                        font-size: 12px;
                        font-weight: 800;
                        margin-bottom: 8px;
                        white-space: nowrap;
                        overflow: hidden;
                        text-overflow: ellipsis;
                    ">{title}</div>
                    <div style="
                        display: inline-block;
                        color: #FFFFFF;
                        font-size: 19px;
                        font-weight: 900;
                        line-height: 1.25;
                        letter-spacing: .2px;
                        white-space: nowrap;
                        overflow: hidden;
                        text-overflow: ellipsis;
                        max-width: 100%;
                        text-shadow: 0 0 8px {bg};
                    ">{value}</div>
                    <div style="
                        color: {color};
                        font-size: 11px;
                        font-weight: 700;
                        margin-top: 7px;
                        min-height: 14px;
                        white-space: nowrap;
                        overflow: hidden;
                        text-overflow: ellipsis;
                    ">{subtitle}</div>
                </div>
            """, unsafe_allow_html=True)

        def payroll_section_card(title, subtitle=""):
            st.markdown(f"""
                <div style="
                    direction: rtl;
                    text-align: right;
                    background: linear-gradient(135deg, #0E1629, #141E36);
                    border: 1px solid rgba(0, 200, 255, 0.35);
                    border-radius: 16px;
                    padding: 14px 16px;
                    margin: 16px 0 12px 0;
                    box-shadow: 0 6px 18px rgba(0,0,0,0.18);
                ">
                    <div style="color:#FFFFFF; font-size:18px; font-weight:900; margin-bottom:5px;">{title}</div>
                    <div style="color:#7FBAFF; font-size:12px; font-weight:600;">{subtitle}</div>
                </div>
            """, unsafe_allow_html=True)

        def recalculate_payroll_row(conn, payroll_id):
            row = conn.execute("""
                SELECT
                    COALESCE(base_salary, 0),
                    COALESCE(overtime_pay, 0),
                    COALESCE(bonus, 0),
                    COALESCE(absence_deduction, 0),
                    COALESCE(loan_deduction, 0),
                    COALESCE(other_deductions, 0)
                FROM staff_payroll
                WHERE id = ?
            """, (int(payroll_id),)).fetchone()

            if not row:
                return

            base_salary = float(row[0] or 0)
            overtime_pay = float(row[1] or 0)
            bonus = float(row[2] or 0)
            absence_deduction = float(row[3] or 0)
            loan_deduction = float(row[4] or 0)
            other_deductions = float(row[5] or 0)

            total_salary = base_salary + overtime_pay + bonus
            total_deductions = absence_deduction + loan_deduction + other_deductions
            net_salary = max(total_salary - total_deductions, 0)

            conn.execute("""
                UPDATE staff_payroll
                SET total_salary = ?,
                    total_deductions = ?,
                    net_salary = ?
                WHERE id = ?
            """, (total_salary, total_deductions, net_salary, int(payroll_id)))

        def create_or_refresh_payroll(year_value, month_value):
            """
            برای تمام کارمندان فعال، ردیف معاش ماه را می‌سازد یا معاش پایه را تازه می‌کند.
            کسورات قبلی مثل غیبت و وام حفظ می‌شود.
            """
            with get_connection() as conn:
                staff_rows = conn.execute("""
                    SELECT id, COALESCE(salary, 0)
                    FROM staff
                    WHERE COALESCE(status, 'active') IN ('active', 'ACTIVE', 'Active')
                """).fetchall()

                for staff_row in staff_rows:
                    staff_id_value = int(staff_row[0])
                    base_salary_value = float(staff_row[1] or 0)

                    existing = conn.execute("""
                        SELECT id
                        FROM staff_payroll
                        WHERE staff_id = ? AND year = ? AND month = ?
                        LIMIT 1
                    """, (staff_id_value, int(year_value), int(month_value))).fetchone()

                    if existing:
                        payroll_id = int(existing[0])
                        conn.execute("""
                            UPDATE staff_payroll
                            SET base_salary = ?
                            WHERE id = ?
                        """, (base_salary_value, payroll_id))
                        recalculate_payroll_row(conn, payroll_id)
                    else:
                        conn.execute("""
                            INSERT INTO staff_payroll (
                                staff_id, year, month,
                                base_salary, overtime_hours, overtime_pay, bonus,
                                absence_deduction, loan_deduction, other_deductions,
                                total_deductions, total_salary, net_salary, paid_amount,
                                payment_status, notes
                            )
                            VALUES (?, ?, ?, ?, 0, 0, 0, 0, 0, 0, 0, ?, ?, 0, 'pending', ?)
                        """, (
                            staff_id_value,
                            int(year_value),
                            int(month_value),
                            base_salary_value,
                            base_salary_value,
                            base_salary_value,
                            "ساخته‌شده توسط بخش پرداخت معاشات"
                        ))

                conn.commit()

        def get_attendance_summary(staff_id_value, year_value, month_value):
            """
            آمار ساده همان ماه:
            حاضر = روزهایی که check_in دارد
            غایب = روزهای سپری‌شده ماه که check_in ندارد
            نیمه‌حضور = check_in دارد ولی check_out ندارد
            """
            year_value = int(year_value)
            month_value = int(month_value)
            today_date = datetime.now().date()
            days_in_month = calendar.monthrange(year_value, month_value)[1]

            if year_value == today_date.year and month_value == today_date.month:
                counted_days = today_date.day
            elif date(year_value, month_value, days_in_month) < today_date:
                counted_days = days_in_month
            else:
                counted_days = 0

            try:
                with get_connection() as conn:
                    rows = conn.execute("""
                        SELECT date, check_in, check_out
                        FROM staff_attendance
                        WHERE staff_id = ?
                        AND strftime('%Y', date) = ?
                        AND strftime('%m', date) = ?
                    """, (
                        int(staff_id_value),
                        str(year_value),
                        f"{month_value:02d}",
                    )).fetchall()
            except Exception:
                rows = []

            present_days = 0
            half_days = 0
            for r in rows:
                has_in = r[1] not in [None, ""]
                has_out = r[2] not in [None, ""]
                if has_in:
                    present_days += 1
                if has_in and not has_out:
                    half_days += 1

            absent_days = max(counted_days - present_days, 0)

            return {
                "days_in_month": days_in_month,
                "counted_days": counted_days,
                "present_days": present_days,
                "half_days": half_days,
                "absent_days": absent_days,
            }

        def load_active_loan_summary(staff_id_value):
            try:
                with get_connection() as conn:
                    rows = conn.execute("""
                        SELECT
                            COUNT(*),
                            COALESCE(SUM(remaining_amount), 0)
                        FROM staff_loans
                        WHERE staff_id = ?
                        AND status = 'active'
                        AND COALESCE(remaining_amount, 0) > 0
                    """, (int(staff_id_value),)).fetchone()
                return int(rows[0] or 0), float(rows[1] or 0)
            except Exception:
                return 0, 0.0

        current_year_payroll = datetime.now().year
        current_month_payroll = datetime.now().month
        month_items = payroll_month_options()
        month_label_to_number = {label: number for number, label in month_items}

        payroll_section_card("انتخاب دوره معاش", "سال و ماه معاش را انتخاب کنید و سپس معاشات را بسازید یا تازه‌سازی کنید.")

        pcol1, pcol2, pcol3 = st.columns([1, 1.35, 1])

        with pcol1:
            payroll_year = st.selectbox(
                "سال معاش",
                [current_year_payroll - 1, current_year_payroll, current_year_payroll + 1],
                index=1,
                key="payroll_tab_year"
            )

        with pcol2:
            payroll_month_label = st.selectbox(
                "ماه معاش",
                [label for _, label in month_items],
                index=current_month_payroll - 1,
                key="payroll_tab_month"
            )
            payroll_month = month_label_to_number[payroll_month_label]

        with pcol3:
            st.markdown("<div style='height: 30px;'></div>", unsafe_allow_html=True)
            if st.button("ساخت / تازه‌سازی معاشات", use_container_width=True, type="primary", key="create_refresh_payrolls"):
                try:
                    create_or_refresh_payroll(payroll_year, payroll_month)
                    st.success("معاشات این ماه ساخته/تازه‌سازی شد.")
                    st.rerun()
                except Exception as e:
                    st.error(f"خطا در ساخت معاشات: {e}")

        try:
            with get_connection() as conn:
                payroll_df = pd.read_sql_query("""
                    SELECT
                        p.id,
                        p.staff_id,
                        s.first_name,
                        s.last_name,
                        s.national_id,
                        s.phone,
                        s.address,
                        s.position,
                        s.specialization,
                        s.license_number,
                        s.hire_date,
                        s.username,
                        COALESCE(s.salary, 0) AS current_salary,
                        COALESCE(s.status, 'active') AS staff_status,
                        COALESCE(p.base_salary, 0) AS base_salary,
                        COALESCE(p.overtime_hours, 0) AS overtime_hours,
                        COALESCE(p.overtime_pay, 0) AS overtime_pay,
                        COALESCE(p.bonus, 0) AS bonus,
                        COALESCE(p.absence_deduction, 0) AS absence_deduction,
                        COALESCE(p.loan_deduction, 0) AS loan_deduction,
                        COALESCE(p.other_deductions, 0) AS other_deductions,
                        COALESCE(p.total_deductions, 0) AS total_deductions,
                        COALESCE(p.total_salary, 0) AS total_salary,
                        COALESCE(p.net_salary, 0) AS net_salary,
                        COALESCE(p.paid_amount, 0) AS paid_amount,
                        COALESCE(p.payment_status, 'pending') AS payment_status,
                        p.payment_date,
                        COALESCE(p.notes, '') AS notes
                    FROM staff_payroll p
                    JOIN staff s ON s.id = p.staff_id
                    WHERE p.year = ? AND p.month = ?
                    ORDER BY s.first_name, s.last_name
                """, conn, params=(int(payroll_year), int(payroll_month)))
        except Exception as e:
            payroll_df = pd.DataFrame()
            st.error(f"خطا در خواندن معاشات: {e}")

        # -------------------------------------------------
        # Fix old paid payroll rows
        # اگر معاش پرداخت شده باشد اما paid_amount صفر مانده باشد،
        # مبلغ پرداخت‌شده باید برابر net_salary همان ردیف شود.
        # این بخش هم نمایش جدول را اصلاح می‌کند، هم دیتابیس را sync می‌کند.
        # -------------------------------------------------
        if not payroll_df.empty and "paid_amount" in payroll_df.columns:
            try:
                payroll_df["paid_amount"] = pd.to_numeric(payroll_df["paid_amount"], errors="coerce").fillna(0)
                payroll_df["net_salary"] = pd.to_numeric(payroll_df["net_salary"], errors="coerce").fillna(0)

                paid_zero_mask = (
                    payroll_df["payment_status"].astype(str).str.lower().eq("paid")
                    & (payroll_df["paid_amount"] <= 0)
                    & (payroll_df["net_salary"] > 0)
                )

                if paid_zero_mask.any():
                    with get_connection() as conn:
                        for _, fix_row in payroll_df.loc[paid_zero_mask].iterrows():
                            conn.execute(
                                "UPDATE staff_payroll SET paid_amount = ? WHERE id = ?",
                                (float(fix_row["net_salary"] or 0), int(fix_row["id"]))
                            )
                        conn.commit()

                    payroll_df.loc[paid_zero_mask, "paid_amount"] = payroll_df.loc[paid_zero_mask, "net_salary"]

            except Exception:
                pass

        if payroll_df.empty:
            st.info("برای این ماه هنوز معاش ساخته نشده است. روی دکمه ساخت / تازه‌سازی معاشات کلیک کن.")
        else:
            total_base = float(payroll_df["base_salary"].sum())
            total_additions = float(payroll_df["bonus"].sum() + payroll_df["overtime_pay"].sum())
            total_deductions = float(payroll_df["total_deductions"].sum())
            total_net = float(payroll_df["net_salary"].sum())
            total_paid_amount = float(payroll_df.loc[payroll_df["payment_status"] == "paid", "paid_amount"].fillna(0).sum())
            total_remaining_amount = max(total_net - total_paid_amount, 0)
            paid_count = int((payroll_df["payment_status"] == "paid").sum())
            pending_count = int((payroll_df["payment_status"] != "paid").sum())

            payroll_section_card(
                "خلاصه معاشات این ماه",
                "مبالغ عمومی این ماه به شکل منظم و بدون شکستن متن نمایش داده می‌شود."
            )

            sc1, sc2, sc3 = st.columns(3)
            with sc1:
                payroll_metric_card("مجموع معاش پایه", afn(total_base), "جمع معاش پایه", "normal")
            with sc2:
                payroll_metric_card("اضافات", afn(total_additions), "بونس + اضافه‌کاری", "good")
            with sc3:
                payroll_metric_card("کسورات", afn(total_deductions), "غیبت + وام + سایر", "bad")

            sc4, sc5, sc6 = st.columns(3)
            with sc4:
                payroll_metric_card("قابل پرداخت", afn(total_net), "بعد از کسورات", "warn")
            with sc5:
                payroll_metric_card("مبلغ پرداخت‌شده", afn(total_paid_amount), f"پرداخت‌شده: {paid_count}", "good")
            with sc6:
                payroll_metric_card("باقی‌مانده", afn(total_remaining_amount), f"باقی: {pending_count}", "bad" if total_remaining_amount > 0 else "good")

            st.caption(f"تعداد پرداخت‌شده / باقی: {paid_count} / {pending_count}")

            list_df = payroll_df.copy()
            list_df["کارمند"] = list_df["first_name"].astype(str) + " " + list_df["last_name"].astype(str)
            list_df["وضعیت پرداخت"] = list_df["payment_status"].apply(status_fa)
            display_payroll_df = list_df[[
                "کارمند", "position", "base_salary", "total_deductions", "net_salary", "paid_amount", "وضعیت پرداخت", "payment_date"
            ]].rename(columns={
                "position": "پوزیشن",
                "base_salary": "معاش پایه",
                "total_deductions": "کل کسورات",
                "net_salary": "قابل پرداخت",
                "paid_amount": "مبلغ پرداخت‌شده",
                "payment_date": "تاریخ پرداخت",
            })

            payroll_section_card("لیست معاشات این ماه", "ردیف‌های معاش هر کارمند با مبلغ پرداخت‌شده و وضعیت پرداخت.")
            st.dataframe(display_payroll_df, use_container_width=True, hide_index=True)

            payroll_section_card("دوسیه معاش یک کارمند", "یک کارمند را انتخاب کنید تا مشخصات و آمار پرداخت همان شخص منظم نمایش داده شود.")

            payroll_options = {
                f"{row['first_name']} {row['last_name']} | {row['position']} | قابل پرداخت: {afn(row['net_salary'])} | پرداخت‌شده: {afn(row['paid_amount'])} | {status_fa(row['payment_status'])}": int(row["id"])
                for _, row in payroll_df.iterrows()
            }

            selected_payroll_label = st.selectbox(
                "انتخاب کارمند برای مشاهده دوسیه و پرداخت",
                list(payroll_options.keys()),
                key="selected_payroll_row"
            )

            selected_payroll_id = payroll_options[selected_payroll_label]
            selected_payroll = payroll_df[payroll_df["id"] == selected_payroll_id].iloc[0]
            selected_staff_id = int(selected_payroll["staff_id"])
            full_name = f"{selected_payroll['first_name']} {selected_payroll['last_name']}"

            attendance_summary = get_attendance_summary(selected_staff_id, payroll_year, payroll_month)
            active_loan_count, active_loan_remaining = load_active_loan_summary(selected_staff_id)

            # کارت دوسیه کارمند: برای متن‌های مخلوط دری/انگلیسی از کلاس جدا استفاده شده
            # تا جهت متن و فاصله‌ها به هم نریزد.
            st.markdown(f"""
                <div class="payroll-dossier-card">
                    <h4>دوسیه کارمند: <span class="payroll-dossier-value">{full_name}</span></h4>
                    <div class="payroll-dossier-grid">
                        <div class="payroll-dossier-row">
                            <span class="payroll-dossier-label">پوزیشن:</span>
                            <span class="payroll-dossier-value">{selected_payroll['position'] or '---'}</span>
                        </div>
                        <div class="payroll-dossier-row">
                            <span class="payroll-dossier-label">تخصص:</span>
                            <span class="payroll-dossier-value">{selected_payroll['specialization'] or '---'}</span>
                        </div>
                        <div class="payroll-dossier-row">
                            <span class="payroll-dossier-label">کد ملی:</span>
                            <span class="payroll-dossier-value">{selected_payroll['national_id'] or '---'}</span>
                        </div>
                        <div class="payroll-dossier-row">
                            <span class="payroll-dossier-label">تلفن:</span>
                            <span class="payroll-dossier-value">{selected_payroll['phone'] or '---'}</span>
                        </div>
                        <div class="payroll-dossier-row">
                            <span class="payroll-dossier-label">تاریخ استخدام:</span>
                            <span class="payroll-dossier-value">{selected_payroll['hire_date'] or '---'}</span>
                        </div>
                        <div class="payroll-dossier-row">
                            <span class="payroll-dossier-label">نام کاربری:</span>
                            <span class="payroll-dossier-value">{selected_payroll['username'] or '---'}</span>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)

            payroll_section_card("خلاصه مالی همین کارمند", "این کارت‌ها فقط مربوط به کارمند انتخاب‌شده است.")

            d1, d2, d3 = st.columns(3)
            with d1:
                payroll_metric_card("معاش پایه", afn(selected_payroll["base_salary"]), "قراردادی", "normal")
            with d2:
                payroll_metric_card("اضافات", afn(float(selected_payroll["bonus"] or 0) + float(selected_payroll["overtime_pay"] or 0)), "بونس + اضافه‌کاری", "good")
            with d3:
                payroll_metric_card("کل کسورات", afn(selected_payroll["total_deductions"]), "غیبت + وام + سایر", "bad")

            d4, d5, d6 = st.columns(3)
            with d4:
                payroll_metric_card("قابل پرداخت", afn(selected_payroll["net_salary"]), "مبلغ نهایی", "warn")
            with d5:
                payroll_metric_card("پرداخت‌شده", afn(selected_payroll["paid_amount"]), status_fa(selected_payroll["payment_status"]), "good" if selected_payroll["payment_status"] == "paid" else "normal")
            with d6:
                remaining_pay = max(float(selected_payroll["net_salary"] or 0) - float(selected_payroll["paid_amount"] or 0), 0)
                payroll_metric_card("باقی پرداخت", afn(remaining_pay), "پس از پرداخت", "bad" if remaining_pay > 0 else "good")

            payroll_section_card("آمار حضور و وام همین کارمند", "بر اساس ماه انتخاب‌شده در بالا.")

            a1, a2, a3, a4 = st.columns(4)
            with a1:
                payroll_metric_card("حاضر", attendance_summary["present_days"], "روز", "good")
            with a2:
                payroll_metric_card("نیمه‌حضور", attendance_summary["half_days"], "روز", "warn")
            with a3:
                payroll_metric_card("غایب", attendance_summary["absent_days"], "روز", "bad")
            with a4:
                payroll_metric_card("وام فعال", f"{active_loan_count} | {afn(active_loan_remaining)}", "تعداد | مبلغ", "normal")

            detail_df = pd.DataFrame([{
                "معاش پایه": float(selected_payroll["base_salary"] or 0),
                "اضافه‌کاری": float(selected_payroll["overtime_pay"] or 0),
                "بونس": float(selected_payroll["bonus"] or 0),
                "کسر غیبت": float(selected_payroll["absence_deduction"] or 0),
                "کسر وام": float(selected_payroll["loan_deduction"] or 0),
                "کسورات دیگر": float(selected_payroll["other_deductions"] or 0),
                "کل معاش": float(selected_payroll["total_salary"] or 0),
                "کل کسورات": float(selected_payroll["total_deductions"] or 0),
                "قابل پرداخت": float(selected_payroll["net_salary"] or 0),
                "مبلغ پرداخت‌شده": float(selected_payroll["paid_amount"] or 0),
                "باقی‌مانده پرداخت": max(float(selected_payroll["net_salary"] or 0) - float(selected_payroll["paid_amount"] or 0), 0),
                "وضعیت": status_fa(selected_payroll["payment_status"]),
                "تاریخ پرداخت": selected_payroll["payment_date"] or "---",
            }])
            st.dataframe(detail_df, use_container_width=True, hide_index=True)

            st.markdown("### ثبت یا اصلاح معاش همین کارمند")

            with st.form(key=f"edit_payroll_form_{selected_payroll_id}"):
                ep1, ep2, ep3 = st.columns(3)

                with ep1:
                    base_salary_edit = st.number_input(
                        "معاش پایه",
                        min_value=0.0,
                        value=float(selected_payroll["base_salary"] or 0),
                        step=500.0,
                        key=f"base_salary_{selected_payroll_id}"
                    )
                    overtime_pay_edit = st.number_input(
                        "مبلغ اضافه‌کاری",
                        min_value=0.0,
                        value=float(selected_payroll["overtime_pay"] or 0),
                        step=100.0,
                        key=f"overtime_pay_{selected_payroll_id}"
                    )

                with ep2:
                    bonus_edit = st.number_input(
                        "بونس / امتیاز",
                        min_value=0.0,
                        value=float(selected_payroll["bonus"] or 0),
                        step=100.0,
                        key=f"bonus_{selected_payroll_id}"
                    )
                    absence_deduction_edit = st.number_input(
                        "کسر غیبت",
                        min_value=0.0,
                        value=float(selected_payroll["absence_deduction"] or 0),
                        step=100.0,
                        key=f"absence_deduction_{selected_payroll_id}"
                    )

                with ep3:
                    loan_deduction_edit = st.number_input(
                        "کسر وام",
                        min_value=0.0,
                        value=float(selected_payroll["loan_deduction"] or 0),
                        step=100.0,
                        key=f"loan_deduction_{selected_payroll_id}"
                    )
                    other_deductions_edit = st.number_input(
                        "کسورات دیگر",
                        min_value=0.0,
                        value=float(selected_payroll["other_deductions"] or 0),
                        step=100.0,
                        key=f"other_deductions_{selected_payroll_id}"
                    )

                status_options = ["pending", "paid", "cancelled"]
                current_status = str(selected_payroll["payment_status"] or "pending")
                payment_status_edit = st.selectbox(
                    "وضعیت پرداخت",
                    status_options,
                    index=status_options.index(current_status) if current_status in status_options else 0,
                    format_func=status_fa,
                    key=f"payment_status_{selected_payroll_id}"
                )

                current_payment_date = datetime.now().date()
                if selected_payroll["payment_date"]:
                    try:
                        current_payment_date = datetime.strptime(str(selected_payroll["payment_date"]), "%Y-%m-%d").date()
                    except Exception:
                        current_payment_date = datetime.now().date()

                payment_date_edit = st.date_input(
                    "تاریخ پرداخت",
                    value=current_payment_date,
                    key=f"payment_date_{selected_payroll_id}"
                )

                notes_edit = st.text_area(
                    "یادداشت",
                    value=str(selected_payroll["notes"] or ""),
                    height=80,
                    key=f"payroll_notes_{selected_payroll_id}"
                )

                total_salary_preview = base_salary_edit + overtime_pay_edit + bonus_edit
                total_ded_preview = absence_deduction_edit + loan_deduction_edit + other_deductions_edit
                net_salary_preview = max(total_salary_preview - total_ded_preview, 0)

                st.info(
                    f"کل معاش: {afn(total_salary_preview)} | "
                    f"کل کسورات: {afn(total_ded_preview)} | "
                    f"قابل پرداخت: {afn(net_salary_preview)}"
                )

                save_payroll_changes = st.form_submit_button("ذخیره تغییرات معاش", use_container_width=True, type="primary")

                if save_payroll_changes:
                    try:
                        with get_connection() as conn:
                            conn.execute("""
                                UPDATE staff_payroll
                                SET base_salary = ?,
                                    overtime_hours = ?,
                                    overtime_pay = ?,
                                    bonus = ?,
                                    absence_deduction = ?,
                                    loan_deduction = ?,
                                    other_deductions = ?,
                                    total_salary = ?,
                                    total_deductions = ?,
                                    net_salary = ?,
                                    paid_amount = ?,
                                    payment_status = ?,
                                    payment_date = ?,
                                    notes = ?
                                WHERE id = ?
                            """, (
                                base_salary_edit,
                                0,
                                overtime_pay_edit,
                                bonus_edit,
                                absence_deduction_edit,
                                loan_deduction_edit,
                                other_deductions_edit,
                                total_salary_preview,
                                total_ded_preview,
                                net_salary_preview,
                                net_salary_preview if payment_status_edit == "paid" else 0,
                                payment_status_edit,
                                payment_date_edit.strftime("%Y-%m-%d") if payment_status_edit == "paid" else None,
                                notes_edit,
                                selected_payroll_id,
                            ))
                            conn.commit()
                        st.success("تغییرات معاش ذخیره شد.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"خطا در ذخیره معاش: {e}")

            pay_col1, pay_col2 = st.columns(2)
            with pay_col1:
                if st.button("پرداخت معاش همین کارمند", use_container_width=True, type="primary", key=f"pay_selected_{selected_payroll_id}"):
                    try:
                        with get_connection() as conn:
                            old_notes = str(selected_payroll["notes"] or "")
                            pay_note = f"پرداخت معاش در تاریخ {datetime.now().strftime('%Y-%m-%d')}"
                            new_notes = (old_notes + "\n" + pay_note).strip() if old_notes else pay_note
                            conn.execute("""
                                UPDATE staff_payroll
                                SET payment_status = 'paid',
                                    payment_date = ?,
                                    paid_amount = COALESCE(net_salary, 0),
                                    notes = ?
                                WHERE id = ?
                            """, (datetime.now().strftime("%Y-%m-%d"), new_notes, selected_payroll_id))
                            conn.commit()
                        st.success("معاش این کارمند پرداخت شد.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"خطا در پرداخت معاش: {e}")

            with pay_col2:
                if st.button("پرداخت همه معاشات در انتظار", use_container_width=True, key=f"pay_all_pending_{payroll_year}_{payroll_month}"):
                    try:
                        with get_connection() as conn:
                            conn.execute("""
                                UPDATE staff_payroll
                                SET payment_status = 'paid',
                                    payment_date = ?,
                                    paid_amount = COALESCE(net_salary, 0)
                                WHERE year = ? AND month = ?
                                AND COALESCE(payment_status, 'pending') = 'pending'
                            """, (datetime.now().strftime("%Y-%m-%d"), int(payroll_year), int(payroll_month)))
                            conn.commit()
                        st.success("همه معاشات در انتظار برای این ماه پرداخت شد.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"خطا در پرداخت همه معاشات: {e}")
