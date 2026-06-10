# modules/database.py
# =====================================================
# FIXED DATABASE.PY
# این فایل را کامل جایگزین فایل قبلی کن.
# خط زیر نباید در این فایل باشد:
# from database import get_connection
# =====================================================

import os
import sqlite3


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "clinic.db")


def get_connection():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def table_exists(cursor, table_name):
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,)
    )
    return cursor.fetchone() is not None


def get_columns(cursor, table_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    return [row[1] for row in cursor.fetchall()]


def clean_column_definition_for_alter(column_definition):
    definition = str(column_definition).strip()

    unsafe_defaults = [
        "DEFAULT CURRENT_TIMESTAMP",
        "DEFAULT CURRENT_DATE",
        "DEFAULT CURRENT_TIME",
    ]

    upper_definition = definition.upper()

    for unsafe in unsafe_defaults:
        if unsafe in upper_definition:
            parts = definition.split()
            cleaned_parts = []
            skip_next = False

            for i, part in enumerate(parts):
                if skip_next:
                    skip_next = False
                    continue

                if part.upper() == "DEFAULT" and i + 1 < len(parts):
                    next_part = parts[i + 1].upper()

                    if next_part in ["CURRENT_TIMESTAMP", "CURRENT_DATE", "CURRENT_TIME"]:
                        skip_next = True
                        continue

                cleaned_parts.append(part)

            definition = " ".join(cleaned_parts).strip()
            break

    if not definition:
        definition = "TEXT"

    return definition


def add_column_if_not_exists(cursor, table_name, column_name, column_definition):
    if not table_exists(cursor, table_name):
        return

    columns = get_columns(cursor, table_name)

    if column_name not in columns:
        safe_definition = clean_column_definition_for_alter(column_definition)

        cursor.execute(
            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {safe_definition}"
        )


def create_project_folders():
    folders = [
        DATA_DIR,
        os.path.join(BASE_DIR, "patient_files"),
        os.path.join(BASE_DIR, "xray_files"),
        os.path.join(BASE_DIR, "backups"),
        os.path.join(BASE_DIR, "exports"),
    ]

    for folder in folders:
        os.makedirs(folder, exist_ok=True)


def init_database():
    create_project_folders()

    with get_connection() as conn:
        cursor = conn.cursor()

        # =====================================================
        # USERS
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                role TEXT DEFAULT 'staff',
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        add_column_if_not_exists(cursor, "users", "full_name", "TEXT")
        add_column_if_not_exists(cursor, "users", "role", "TEXT DEFAULT 'staff'")
        add_column_if_not_exists(cursor, "users", "status", "TEXT DEFAULT 'active'")
        add_column_if_not_exists(cursor, "users", "created_at", "TIMESTAMP")

        # =====================================================
        # PATIENTS
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL DEFAULT '',
                last_name TEXT DEFAULT '',
                name TEXT,
                full_name TEXT,
                patient_name TEXT,
                national_id TEXT,
                age INTEGER,
                gender TEXT,
                phone TEXT,
                phone_number TEXT,
                mobile TEXT,
                contact TEXT,
                address TEXT,
                service_type TEXT,
                cost REAL DEFAULT 0,
                paid_amount REAL DEFAULT 0,
                discount REAL DEFAULT 0,
                appointment_date TEXT,
                next_visit_date TEXT,
                next_visit_time TEXT,
                status TEXT DEFAULT 'ACTIVE',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        patient_columns = [
            ("first_name", "TEXT DEFAULT ''"),
            ("last_name", "TEXT DEFAULT ''"),
            ("name", "TEXT"),
            ("full_name", "TEXT"),
            ("patient_name", "TEXT"),
            ("national_id", "TEXT"),
            ("age", "INTEGER"),
            ("gender", "TEXT"),
            ("phone", "TEXT"),
            ("phone_number", "TEXT"),
            ("mobile", "TEXT"),
            ("contact", "TEXT"),
            ("address", "TEXT"),
            ("service_type", "TEXT"),
            ("cost", "REAL DEFAULT 0"),
            ("paid_amount", "REAL DEFAULT 0"),
            ("discount", "REAL DEFAULT 0"),
            ("appointment_date", "TEXT"),
            ("next_visit_date", "TEXT"),
            ("next_visit_time", "TEXT"),
            ("status", "TEXT DEFAULT 'ACTIVE'"),
            ("created_at", "TIMESTAMP"),
            ("updated_at", "TIMESTAMP"),
        ]

        for column_name, column_def in patient_columns:
            add_column_if_not_exists(cursor, "patients", column_name, column_def)

        # =====================================================
        # EMR RECORDS
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS emr_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                medical_history TEXT,
                allergies TEXT,
                current_medications TEXT,
                diagnosis TEXT,
                treatment_notes TEXT,
                doctor_notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE
            )
        """)

        emr_columns = [
            ("medical_history", "TEXT"),
            ("allergies", "TEXT"),
            ("current_medications", "TEXT"),
            ("diagnosis", "TEXT"),
            ("treatment_notes", "TEXT"),
            ("doctor_notes", "TEXT"),
            ("created_at", "TIMESTAMP"),
            ("updated_at", "TIMESTAMP"),
        ]

        for column_name, column_def in emr_columns:
            add_column_if_not_exists(cursor, "emr_records", column_name, column_def)

        # =====================================================
        # OLD DENTAL CHARTING
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dental_charting (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                tooth_number INTEGER NOT NULL,
                tooth_status TEXT,
                notes TEXT,
                is_treatment INTEGER DEFAULT 0,
                date_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE
            )
        """)

        add_column_if_not_exists(cursor, "dental_charting", "date_updated", "TIMESTAMP")

        # =====================================================
        # DENTAL SERVICES
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dental_services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service_name TEXT UNIQUE NOT NULL,
                default_price REAL DEFAULT 0,
                category TEXT,
                description TEXT,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        add_column_if_not_exists(cursor, "dental_services", "category", "TEXT")
        add_column_if_not_exists(cursor, "dental_services", "description", "TEXT")
        add_column_if_not_exists(cursor, "dental_services", "is_active", "INTEGER DEFAULT 1")
        add_column_if_not_exists(cursor, "dental_services", "created_at", "TIMESTAMP")

        # =====================================================
        # NORMAL FINANCE: INVOICES
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patient_invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                invoice_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                service_name TEXT NOT NULL,
                unit_price REAL DEFAULT 0,
                quantity INTEGER DEFAULT 1,
                total_price REAL DEFAULT 0,
                notes TEXT,
                FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE
            )
        """)

        add_column_if_not_exists(cursor, "patient_invoices", "invoice_date", "TIMESTAMP")
        add_column_if_not_exists(cursor, "patient_invoices", "quantity", "INTEGER DEFAULT 1")
        add_column_if_not_exists(cursor, "patient_invoices", "total_price", "REAL DEFAULT 0")
        add_column_if_not_exists(cursor, "patient_invoices", "notes", "TEXT")

        # =====================================================
        # NORMAL FINANCE: PAYMENTS
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patient_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                amount REAL DEFAULT 0,
                payment_method TEXT,
                notes TEXT,
                FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE
            )
        """)

        add_column_if_not_exists(cursor, "patient_payments", "payment_date", "TIMESTAMP")
        add_column_if_not_exists(cursor, "patient_payments", "notes", "TEXT")

        # =====================================================
        # TREATMENT PLAN: CHART ITEMS
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patient_dental_chart_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                tooth_code TEXT NOT NULL,
                tooth_type TEXT NOT NULL DEFAULT 'دایمی',
                status TEXT NOT NULL DEFAULT 'سالم',
                notes TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(patient_id, tooth_code),
                FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE
            )
        """)

        add_column_if_not_exists(cursor, "patient_dental_chart_items", "updated_at", "TIMESTAMP")

        # =====================================================
        # TREATMENT PLAN: TOOTH DETAILS
        # =====================================================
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
                UNIQUE(patient_id, tooth_code),
                FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE
            )
        """)

        add_column_if_not_exists(cursor, "patient_tooth_details", "updated_at", "TIMESTAMP")

        # =====================================================
        # TREATMENT PLAN: TOOTH INVOICES
        # این جدول به EMR Tab 5 و Dashboard وصل است
        # =====================================================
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
                UNIQUE(patient_id, tooth_code),
                FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE
            )
        """)

        tooth_invoice_columns = [
            ("invoice_title", "TEXT DEFAULT 'بل تداوی دندان'"),
            ("treatment_cost", "REAL DEFAULT 0"),
            ("material_cost", "REAL DEFAULT 0"),
            ("lab_cost", "REAL DEFAULT 0"),
            ("discount", "REAL DEFAULT 0"),
            ("tax", "REAL DEFAULT 0"),
            ("total_amount", "REAL DEFAULT 0"),
            ("paid_amount", "REAL DEFAULT 0"),
            ("balance", "REAL DEFAULT 0"),
            ("payment_method", "TEXT DEFAULT 'نقدی'"),
            ("payment_status", "TEXT DEFAULT 'پرداخت‌نشده'"),
            ("payment_notes", "TEXT"),
            ("updated_at", "TIMESTAMP"),
        ]

        for column_name, column_def in tooth_invoice_columns:
            add_column_if_not_exists(cursor, "patient_tooth_invoices", column_name, column_def)

        # =====================================================
        # OLD TREATMENT PLANS
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS treatment_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                plan_name TEXT NOT NULL,
                plan_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                plan_status TEXT DEFAULT 'active',
                priority TEXT DEFAULT 'normal',
                estimated_start_date DATE,
                estimated_end_date DATE,
                total_estimated_cost REAL DEFAULT 0,
                total_actual_cost REAL DEFAULT 0,
                discount REAL DEFAULT 0,
                notes TEXT,
                is_completed BOOLEAN DEFAULT 0,
                completed_date TIMESTAMP,
                created_by TEXT,
                FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE
            )
        """)

        add_column_if_not_exists(cursor, "treatment_plans", "plan_date", "TIMESTAMP")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS treatment_plan_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id INTEGER NOT NULL,
                tooth_number INTEGER,
                procedure_name TEXT NOT NULL,
                procedure_code TEXT,
                category TEXT,
                estimated_cost REAL DEFAULT 0,
                actual_cost REAL DEFAULT 0,
                discount REAL DEFAULT 0,
                status TEXT DEFAULT 'planned',
                scheduled_date DATE,
                completed_date TIMESTAMP,
                notes TEXT,
                FOREIGN KEY (plan_id) REFERENCES treatment_plans (id) ON DELETE CASCADE
            )
        """)

        # =====================================================
        # PROCEDURE CODES
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS procedure_codes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                default_cost REAL DEFAULT 0,
                description TEXT,
                is_active BOOLEAN DEFAULT 1
            )
        """)

        # =====================================================
        # STAFF
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staff (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                national_id TEXT,
                phone TEXT,
                address TEXT,
                position TEXT,
                specialization TEXT,
                license_number TEXT,
                hire_date DATE,
                salary REAL DEFAULT 0,
                status TEXT DEFAULT 'active',
                username TEXT UNIQUE,
                password_hash TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        staff_columns = [
            ("national_id", "TEXT"),
            ("phone", "TEXT"),
            ("address", "TEXT"),
            ("position", "TEXT"),
            ("specialization", "TEXT"),
            ("license_number", "TEXT"),
            ("hire_date", "DATE"),
            ("salary", "REAL DEFAULT 0"),
            ("status", "TEXT DEFAULT 'active'"),
            ("username", "TEXT"),
            ("password_hash", "TEXT"),
            ("created_at", "TIMESTAMP"),
        ]

        for column_name, column_def in staff_columns:
            add_column_if_not_exists(cursor, "staff", column_name, column_def)

        # =====================================================
        # STAFF LOANS
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staff_loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL,
                loan_date DATE NOT NULL,
                amount REAL NOT NULL,
                remaining_amount REAL NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'active',
                FOREIGN KEY (staff_id) REFERENCES staff (id) ON DELETE CASCADE
            )
        """)

        # =====================================================
        # STAFF ATTENDANCE
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staff_attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER,
                staff_username TEXT,
                date TEXT,
                check_in TEXT,
                check_out TEXT,
                check_in_status TEXT,
                check_out_status TEXT,
                late_minutes INTEGER DEFAULT 0,
                early_leave_minutes INTEGER DEFAULT 0,
                hours_worked REAL DEFAULT 0,
                status TEXT DEFAULT 'absent',
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(staff_id, date)
            )
        """)

        attendance_columns = [
            ("staff_username", "TEXT"),
            ("check_in", "TEXT"),
            ("check_out", "TEXT"),
            ("check_in_status", "TEXT"),
            ("check_out_status", "TEXT"),
            ("late_minutes", "INTEGER DEFAULT 0"),
            ("early_leave_minutes", "INTEGER DEFAULT 0"),
            ("hours_worked", "REAL DEFAULT 0"),
            ("status", "TEXT DEFAULT 'absent'"),
            ("notes", "TEXT"),
            ("created_at", "TIMESTAMP"),
        ]

        for column_name, column_def in attendance_columns:
            add_column_if_not_exists(cursor, "staff_attendance", column_name, column_def)

        # =====================================================
        # ATTENDANCE SETTINGS
        # =====================================================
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

        # =====================================================
        # PATIENT FILES
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patient_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                file_name TEXT NOT NULL,
                file_type TEXT,
                file_path TEXT NOT NULL,
                description TEXT,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES patients (id) ON DELETE CASCADE
            )
        """)

        add_column_if_not_exists(cursor, "patient_files", "uploaded_at", "TIMESTAMP")

        # =====================================================
        # USER PERMISSIONS
        # =====================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_permissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                permission_key TEXT NOT NULL,
                permission_value BOOLEAN DEFAULT 0,
                UNIQUE(user_id, permission_key)
            )
        """)

        # =====================================================
        # DEFAULT SERVICES
        # =====================================================
        cursor.execute("SELECT COUNT(*) FROM dental_services")
        service_count = cursor.fetchone()[0]

        if service_count == 0:
            default_services = [
                ("ویزیت و معاینه", 500, "Diagnostic", "معاینه عمومی دندان"),
                ("رادیوگرافی پانورامیک", 1200, "Radiology", "عکس کامل فک"),
                ("عصب‌کشی تک کانال", 3500, "Endodontic", "Root canal single canal"),
                ("عصب‌کشی چند کانال", 6000, "Endodontic", "Root canal multi canal"),
                ("پر کردن دندان", 1500, "Restorative", "Dental filling"),
                ("ترمیم کامپوزیت", 2500, "Restorative", "Composite restoration"),
                ("کشیدن ساده", 1200, "Surgery", "Simple extraction"),
                ("کشیدن جراحی", 2500, "Surgery", "Surgical extraction"),
                ("جرم‌گیری", 1000, "Preventive", "Scaling"),
                ("پاک‌کاری عمیق بیره", 2500, "Periodontal", "Deep cleaning"),
                ("ایمپلنت", 25000, "Implant", "Dental implant"),
                ("لمینت", 18000, "Cosmetic", "Laminate veneer"),
                ("روکش تمام سرامیک", 10000, "Prosthodontic", "Ceramic crown"),
                ("بریج دندان", 12000, "Prosthodontic", "Dental bridge"),
                ("بلیچینگ", 7000, "Cosmetic", "Teeth whitening"),
            ]

            cursor.executemany("""
                INSERT INTO dental_services (
                    service_name,
                    default_price,
                    category,
                    description
                )
                VALUES (?, ?, ?, ?)
            """, default_services)

        # =====================================================
        # DEFAULT PROCEDURE CODES
        # =====================================================
        cursor.execute("SELECT COUNT(*) FROM procedure_codes")
        procedure_count = cursor.fetchone()[0]

        if procedure_count == 0:
            default_codes = [
                ("D0120", "Periodic Oral Evaluation", "Diagnostic", 500, "Routine checkup"),
                ("D0140", "Limited Oral Evaluation", "Diagnostic", 400, "Problem focused"),
                ("D0150", "Comprehensive Oral Evaluation", "Diagnostic", 800, "New patient"),
                ("D0210", "Intraoral - Complete Series", "Radiology", 1200, "Full mouth X-rays"),
                ("D0220", "Intraoral - Periapical", "Radiology", 300, "Single tooth X-ray"),
                ("D0230", "Intraoral - Bitewing", "Radiology", 250, "Caries detection"),
                ("D0330", "Panoramic Film", "Radiology", 800, "Full jaw X-ray"),
                ("D1110", "Prophylaxis - Adult", "Preventive", 800, "Teeth cleaning"),
                ("D1120", "Prophylaxis - Child", "Preventive", 600, "Child cleaning"),
                ("D1206", "Topical Fluoride", "Preventive", 300, "Fluoride varnish"),
                ("D2140", "Amalgam - 1 Surface", "Restorative", 800, "Silver filling"),
                ("D2150", "Amalgam - 2 Surfaces", "Restorative", 1200, "Silver filling"),
                ("D2160", "Amalgam - 3 Surfaces", "Restorative", 1600, "Silver filling"),
                ("D2330", "Resin - 1 Surface", "Restorative", 1000, "Tooth colored filling"),
                ("D2331", "Resin - 2 Surfaces", "Restorative", 1500, "Tooth colored filling"),
                ("D2332", "Resin - 3 Surfaces", "Restorative", 2000, "Tooth colored filling"),
                ("D3110", "Pulp Cap - Direct", "Endodontic", 800, "Direct pulp cap"),
                ("D3220", "Pulpotomy", "Endodontic", 1200, "Partial root canal"),
                ("D3230", "RCT - Anterior", "Endodontic", 3500, "Root canal - front tooth"),
                ("D3240", "RCT - Premolar", "Endodontic", 4500, "Root canal - premolar"),
                ("D3250", "RCT - Molar", "Endodontic", 6000, "Root canal - molar"),
                ("D7140", "Extraction - Simple", "Oral Surgery", 1200, "Simple tooth removal"),
                ("D7210", "Extraction - Surgical", "Oral Surgery", 2000, "Surgical removal"),
                ("D7220", "Extraction - Soft Tissue Impacted", "Oral Surgery", 2500, "Impacted tooth"),
                ("D7240", "Extraction - Bony Impacted", "Oral Surgery", 4500, "Bony impacted tooth"),
                ("D6010", "Implant Placement", "Implant", 25000, "Single implant"),
                ("D6058", "Implant Crown", "Implant", 9000, "Crown on implant"),
                ("D2740", "Crown - Porcelain", "Prosthodontic", 8000, "Porcelain crown"),
                ("D2750", "Crown - PFM", "Prosthodontic", 6000, "Porcelain fused to metal"),
                ("D2790", "Crown - Full Cast", "Prosthodontic", 5000, "Full metal crown"),
                ("D6240", "Bridge - PFM", "Prosthodontic", 6000, "Porcelain bridge per unit"),
                ("D8080", "Ortho - Comprehensive", "Orthodontic", 25000, "Full orthodontic treatment"),
                ("D8670", "Ortho - Periodic Visit", "Orthodontic", 500, "Adjustment visit"),
                ("D9110", "Palliative Treatment", "Emergency", 500, "Emergency pain relief"),
                ("D9940", "Occlusal Guard", "Preventive", 2000, "Night guard"),
            ]

            cursor.executemany("""
                INSERT INTO procedure_codes (
                    code,
                    name,
                    category,
                    default_cost,
                    description
                )
                VALUES (?, ?, ?, ?, ?)
            """, default_codes)

        # =====================================================
        # INDEXES
        # =====================================================
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_national_id ON patients(national_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_status ON patients(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_appointment_date ON patients(appointment_date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_patients_next_visit_date ON patients(next_visit_date)")

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_emr_patient ON emr_records(patient_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_dental_charting_patient ON dental_charting(patient_id)")

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoices_patient ON patient_invoices(patient_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_payments_patient ON patient_payments(patient_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_tooth_invoices_patient ON patient_tooth_invoices(patient_id)")

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_treatment_plans_patient ON treatment_plans(patient_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_treatment_items_plan ON treatment_plan_items(plan_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_procedure_codes_code ON procedure_codes(code)")

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_staff_status ON staff(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_staff_attendance_date ON staff_attendance(date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_staff_attendance_username ON staff_attendance(staff_username)")

        conn.commit()

    create_project_folders()


def init_emr_tables():
    init_database()


def ensure_database():
    init_database()


def initialize_database():
    init_database()


def setup_database():
    init_database()


if __name__ == "__main__":
    init_database()
    print(f"Database initialized successfully: {DB_PATH}")