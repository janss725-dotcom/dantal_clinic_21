import os
import subprocess
import sys
import streamlit as st

@st.cache_resource
def start_telegram_bot_safe():
    """اجرای ربات تلگرام به صورت کاملاً امن و فقط برای یک‌بار در پس‌زمینه"""
    try:
        # پیدا کردن مسیر دقیق فایل ربات
        bot_path = os.path.join(os.path.dirname(__file__), "telegram_bot.py")
        
        if os.path.exists(bot_path):
            # اجرای ربات در یک پروسس مستقل بدون مزاحمت برای استریم‌لیت
            subprocess.Popen(
                [sys.executable, bot_path], 
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL
            )
            return "🚀 ربات تلگرام با موفقیت و به صورت ایمن در پس‌زمینه فعال شد."
        else:
            return "⚠️ فایل telegram_bot.py یافت نشد."
    except Exception as e:
        return f"❌ خطای استارت ربات: {e}"

# صدا زدن تابع (استریم‌لیت به خاطر دکوراتور بالا فقط یک‌بار این را اجرا می‌کند)
bot_status = start_telegram_bot_safe()

# برای اطمینان، فقط یک‌بار پیام را در ترمینال چاپ می‌کنیم
if "printed" not in st.session_state:
    print(bot_status)
    st.session_state["printed"] = True


import sys
import os
import json

# Allow Python to find local modules
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

import streamlit as st

from modules.database import init_database
from modules.auth import login_user, create_default_admin
from modules.dashboard import render_dashboard
from modules.patients import render_add_patient, render_patient_list
from modules.emr import render_emr_section
from modules.settings import render_settings
from modules.treatment_plan import render_treatment_plan_selector
from modules.staff import render_staff_management
from modules.prescription import render_prescription_section


# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="سیستم مدیریت کلینیک دندان",
    layout="wide"
)


# =====================================================
# PERMISSIONS JSON
# =====================================================

PERMISSIONS_FILE = "user_permissions.json"

DEFAULT_PERMISSIONS = {
    "patients_add": False,
    "patients_view": False,
    "emr_view": False,
    "settings_access": False,
    "treatment_plan_view": False,
    "prescription_view": False,
}


def load_all_permissions():
    """Load all user permissions from JSON."""
    if os.path.exists(PERMISSIONS_FILE):
        try:
            with open(PERMISSIONS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            return {}
        except Exception:
            return {}
    return {}


def save_all_permissions(permissions):
    """Save all user permissions to JSON."""
    with open(PERMISSIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(permissions, f, indent=2, ensure_ascii=False)


def get_user_permissions(username):
    """
    Return merged permissions for a user.
    Important: old JSON files may not contain new keys such as prescription_view.
    """
    all_perms = load_all_permissions()
    saved = all_perms.get(username, {})

    if not isinstance(saved, dict):
        saved = {}

    merged = DEFAULT_PERMISSIONS.copy()
    merged.update(saved)

    return merged


# =====================================================
# INITIALIZE DATABASE
# =====================================================

init_database()
create_default_admin()

if not os.path.exists(PERMISSIONS_FILE):
    save_all_permissions({})


# =====================================================
# SESSION STATE
# =====================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_info = {}


# =====================================================
# LOGIN PAGE
# =====================================================

if not st.session_state.logged_in:
    st.markdown("""
    <style>
        .login-shell {
            max-width: 520px;
            margin: 40px auto 0 auto;
            background: linear-gradient(135deg, #0A0F1F, #0E1629);
            border: 1.5px solid rgba(0, 200, 255, 0.45);
            border-radius: 24px;
            padding: 30px;
            box-shadow: 0 14px 36px rgba(0,0,0,.30);
            text-align: center;
        }

        .login-logo {
            width: 58px;
            height: 58px;
            border-radius: 18px;
            margin: 0 auto 14px auto;
            display: flex;
            align-items: center;
            justify-content: center;
            background: linear-gradient(135deg, #00C8FF, #0066FF);
            color: #07101F;
            font-size: 14px;
            font-weight: 900;
            box-shadow: 0 0 22px rgba(0,200,255,.35);
        }

        .login-title {
            color: #FFFFFF;
            font-size: 25px;
            font-weight: 900;
            margin: 0;
            letter-spacing: .2px;
        }

        .login-subtitle {
            color: #A7C7FF;
            font-size: 13px;
            margin: 8px 0 0 0;
        }
    </style>

    <div class="login-shell">
        <div class="login-logo">DC</div>
        <h1 class="login-title">ورود به سیستم کلینیک</h1>
        <p class="login-subtitle">Dental Clinic Management System</p>
    </div>
    """, unsafe_allow_html=True)

    with st.form("login_form"):
        username = st.text_input("نام کاربری")
        password = st.text_input("رمز عبور", type="password")
        submit = st.form_submit_button("ورود", use_container_width=True)

        if submit:
            user = login_user(username, password)

            if user:
                user_id = user[0]
                user_role = user[4] if len(user) > 4 else "staff"
                user_fullname = user[3] if len(user) > 3 else username

                user_permissions = get_user_permissions(username)

                if user_role == "admin":
                    user_permissions = {key: True for key in DEFAULT_PERMISSIONS.keys()}

                st.session_state.logged_in = True
                st.session_state.user_info = {
                    "id": user_id,
                    "username": username,
                    "full_name": user_fullname,
                    "role": user_role,
                    "permissions": user_permissions,
                }

                st.success(f"خوش آمدید {user_fullname}")
                st.rerun()
            else:
                st.error("نام کاربری یا رمز عبور اشتباه است")

    st.stop()


# =====================================================
# SIDEBAR STYLE
# =====================================================

st.markdown("""
<style>
    /* Main app polish */
    /* Main pages: slightly zoomed out / more breathing room */
    .main .block-container {
        padding-top: 0.55rem !important;
        padding-bottom: 1.4rem !important;
        max-width: 1680px !important;
        zoom: 0.93;
    }

    @supports not (zoom: 0.93) {
        .main .block-container {
            transform: scale(0.93);
            transform-origin: top center;
            width: 107.5%;
            margin-left: -3.75%;
        }
    }

    html, body, [class*="css"] {
        font-family: Tahoma, Arial, sans-serif !important;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #070B16 0%, #0A0F1F 45%, #0E1629 100%);
        border-right: 1px solid rgba(0, 200, 255, 0.42);
        box-shadow: 8px 0 28px rgba(0,0,0,0.22);
    }

    [data-testid="stSidebar"] > div {
        padding-top: 0.55rem;
    }

    .sidebar-brand {
        background:
            radial-gradient(circle at top left, rgba(0, 200, 255, 0.20), transparent 34%),
            linear-gradient(135deg, rgba(20, 30, 54, .98), rgba(10, 15, 31, .98));
        border: 1px solid rgba(0, 200, 255, .35);
        border-radius: 16px;
        padding: 15px 12px;
        margin: 3px 7px 12px 7px;
        text-align: center;
        box-shadow: 0 10px 25px rgba(0,0,0,.22);
    }

    .brand-icon {
        width: 46px;
        height: 46px;
        margin: 0 auto 8px auto;
        border-radius: 14px;
        background: linear-gradient(135deg, #00C8FF, #0066FF);
        color: #06111F;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 900;
        font-size: 15px;
        letter-spacing: .5px;
        box-shadow: 0 0 22px rgba(0, 200, 255, .35);
    }

    .brand-title {
        margin: 0;
        color: #FFFFFF;
        font-size: 16px;
        font-weight: 800;
        letter-spacing: .3px;
    }

    .brand-subtitle {
        margin: 4px 0 0 0;
        color: #9CCBFF;
        font-size: 11px;
        line-height: 1.6;
    }

    .sidebar-user-card {
        margin: 0 7px 12px 7px;
        padding: 12px;
        border-radius: 14px;
        background: rgba(20, 30, 54, 0.82);
        border: 1px solid rgba(0, 200, 255, .28);
        box-shadow: 0 8px 20px rgba(0,0,0,.18);
    }

    .sidebar-user-row {
        display: flex;
        align-items: center;
        gap: 10px;
    }

    .sidebar-user-icon {
        width: 40px;
        height: 40px;
        min-width: 40px;
        border-radius: 13px;
        background: linear-gradient(135deg, #14213D, #00C8FF);
        border: 1px solid rgba(255,255,255,.16);
        color: #FFFFFF;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 900;
        font-size: 12px;
        letter-spacing: .2px;
    }

    .sidebar-user-name {
        color: #FFFFFF;
        font-size: 13px;
        font-weight: 800;
        line-height: 1.4;
        margin: 0;
        direction: rtl;
        text-align: right;
    }

    .sidebar-user-meta {
        color: #A7C7FF;
        font-size: 10.5px;
        margin-top: 2px;
        direction: ltr;
        unicode-bidi: plaintext;
        text-align: left;
    }

    .online-row {
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: 6px;
        margin-top: 8px;
        color: #00C8FF;
        font-size: 11px;
        font-weight: 700;
    }

    .online-dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 999px;
        background: #2ECC71;
        box-shadow: 0 0 12px rgba(46, 204, 113, .65);
    }

    .sidebar-section-title {
        margin: 11px 10px 6px 10px;
        padding: 0 2px;
        color: #00C8FF;
        font-size: 12px;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: .45px;
        text-shadow: 0 0 10px rgba(0, 200, 255, .35);
    }

    .sidebar-menu-count {
        color: #A7C7FF;
        font-size: 10.5px;
        margin: -1px 10px 8px 10px;
        display: block;
    }

    /* Radio menu as clean nav cards */
    [data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 5px;
    }

    [data-testid="stSidebar"] label[data-baseweb="radio"] {
        background: rgba(20, 30, 54, .76) !important;
        border: 1px solid rgba(0, 200, 255, .26) !important;
        border-radius: 13px !important;
        padding: 10px 12px !important;
        margin: 4px 7px !important;
        color: #DCEEFF !important;
        width: calc(100% - 14px) !important;
        transition: all .18s ease !important;
        box-shadow: 0 4px 12px rgba(0,0,0,.14);
    }

    [data-testid="stSidebar"] label[data-baseweb="radio"]:hover {
        transform: translateX(2px);
        border-color: rgba(0, 200, 255, .62) !important;
        background: rgba(0, 200, 255, .10) !important;
    }

    [data-testid="stSidebar"] label[data-baseweb="radio"] p {
        font-size: 12.5px !important;
        font-weight: 700 !important;
        letter-spacing: .05px;
        color: #DCEEFF !important;
    }

    [data-testid="stSidebar"] input:checked + div + p,
    [data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked) p {
        color: #06111F !important;
        font-weight: 900 !important;
    }

    [data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked) {
        background: linear-gradient(135deg, #00C8FF, #0066FF) !important;
        border-color: rgba(255,255,255,.82) !important;
        box-shadow: 0 0 20px rgba(0, 200, 255, .38) !important;
        color: #06111F !important;
    }

    /* Fallback for Streamlit versions without :has */
    [data-testid="stSidebar"] div[data-baseweb="radio"] input:checked + label {
        background: linear-gradient(135deg, #00C8FF, #0066FF) !important;
        color: #06111F !important;
    }

    /* Expander */
    [data-testid="stSidebar"] details {
        background: rgba(20, 30, 54, .52);
        border: 1px solid rgba(0, 200, 255, .18);
        border-radius: 13px;
        margin: 0 7px 10px 7px;
        padding: 1px 3px;
    }

    [data-testid="stSidebar"] details summary {
        color: #DCEEFF !important;
        font-size: 11.5px !important;
        font-weight: 800 !important;
    }

    .perm-line {
        display: flex;
        justify-content: space-between;
        gap: 10px;
        padding: 4px 0;
        color: #DCEEFF;
        border-bottom: 1px solid rgba(255,255,255,.07);
        font-size: 11px;
    }

    .perm-ok {
        color: #2ECC71;
        font-weight: 900;
    }

    .perm-off {
        color: #FF6B6B;
        font-weight: 900;
    }

    .sidebar-footer {
        margin: 13px 7px 8px 7px;
        padding: 12px;
        text-align: center;
        border-radius: 18px;
        border: 1px solid rgba(0, 200, 255, .20);
        background: rgba(7, 11, 22, .55);
    }

    .footer-info {
        color: #A7C7FF;
        font-size: 10.5px;
        line-height: 1.5;
    }

    .version-badge {
        display: inline-block;
        margin-top: 6px;
        padding: 4px 8px;
        border-radius: 999px;
        color: #00C8FF;
        background: rgba(0, 200, 255, .08);
        border: 1px solid rgba(0, 200, 255, .34);
        font-size: 10px;
        font-weight: 800;
    }

    [data-testid="stSidebar"] .stButton > button {
        background: linear-gradient(135deg, #FF6B6B, #C0392B) !important;
        border: none !important;
        border-radius: 14px !important;
        color: #FFFFFF !important;
        font-size: 11.5px !important;
        font-weight: 800 !important;
        padding: 8px 9px !important;
        margin: 3px 6px !important;
        width: calc(100% - 14px) !important;
        box-shadow: 0 8px 18px rgba(192, 57, 43, .22);
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        filter: brightness(1.05);
        transform: translateY(-1px);
    }
</style>
""", unsafe_allow_html=True)


# =====================================================
# SIDEBAR DATA
# =====================================================

MENU_DEFINITIONS = {
    "dashboard": {
        "code": "DB",
        "label": "Dashboard Analytics",
        "permission": None,
        "admin_only": False,
    },
    "add_patient": {
        "code": "AP",
        "label": "Add New Patient",
        "permission": "patients_add",
        "admin_only": False,
    },
    "patient_records": {
        "code": "PR",
        "label": "Patient Records",
        "permission": "patients_view",
        "admin_only": False,
    },
    "prescription": {
        "code": "RX",
        "label": "Prescription / نسخه نویسی",
        "permission": "prescription_view",
        "admin_only": False,
    },
    "emr": {
        "code": "EM",
        "label": "Electronic Medical Record",
        "permission": "emr_view",
        "admin_only": False,
    },
    "settings": {
        "code": "ST",
        "label": "Settings",
        "permission": "settings_access",
        "admin_only": False,
    },
    "treatment_plan": {
        "code": "TP",
        "label": "Treatment Plan",
        "permission": "treatment_plan_view",
        "admin_only": False,
    },
    "staff": {
        "code": "HR",
        "label": "مدیریت پرسنل",
        "permission": None,
        "admin_only": True,
    },
}


def build_menu_entries(user_role, user_permissions):
    entries = []

    for key, item in MENU_DEFINITIONS.items():
        if item["admin_only"]:
            if user_role == "admin":
                entries.append((key, item))
            continue

        permission_key = item["permission"]

        if permission_key is None:
            entries.append((key, item))
            continue

        if user_role == "admin" or user_permissions.get(permission_key, False):
            entries.append((key, item))

    return entries


def menu_display(item):
    return f"{item['code']}  {item['label']}"


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:
    st.markdown("""
    <div class="sidebar-brand">
        <div class="brand-icon">DC</div>
        <h1 class="brand-title">ASIF DENTAL CLINIC</h1>
        <p class="brand-subtitle">مرکز تخصصی مراقبت‌های دهان و دندان</p>
    </div>
    """, unsafe_allow_html=True)

    user_info = st.session_state.user_info
    user_role = user_info.get("role", "staff")
    user_permissions = user_info.get("permissions", {})

    user_initials = "US"
    full_name = str(user_info.get("full_name", "کاربر") or "کاربر").strip()
    if full_name:
        parts = full_name.split()
        if len(parts) >= 2:
            user_initials = (parts[0][:1] + parts[1][:1]).upper()
        else:
            user_initials = parts[0][:2].upper()

    st.markdown(f"""
    <div class="sidebar-user-card">
        <div class="sidebar-user-row">
            <div class="sidebar-user-icon">{user_initials}</div>
            <div style="flex: 1;">
                <p class="sidebar-user-name">{full_name}</p>
                <div class="sidebar-user-meta">Role: {user_role}</div>
                <div class="sidebar-user-meta">User: {user_info.get("username", "?")}</div>
            </div>
        </div>
        <div class="online-row">
            <span>آنلاین</span>
            <span class="online-dot"></span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("دسترسی‌های من", expanded=False):
        permissions = user_info.get("permissions", {})

        permission_labels = [
            ("ثبت بیمار جدید", "patients_add"),
            ("مشاهده بیماران", "patients_view"),
            ("پرونده الکترونیک", "emr_view"),
            ("تنظیمات", "settings_access"),
            ("طرح درمان", "treatment_plan_view"),
            ("نسخه نویسی", "prescription_view"),
        ]

        for label, perm_key in permission_labels:
            active = user_role == "admin" or permissions.get(perm_key, False)
            status_text = "فعال" if active else "غیرفعال"
            status_class = "perm-ok" if active else "perm-off"

            st.markdown(f"""
            <div class="perm-line">
                <span>{label}</span>
                <strong class="{status_class}">{status_text}</strong>
            </div>
            """, unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section-title">Main Menu</div>', unsafe_allow_html=True)

    menu_entries = build_menu_entries(user_role, user_permissions)
    st.markdown(
        f'<span class="sidebar-menu-count">{len(menu_entries)} بخش قابل دسترسی است</span>',
        unsafe_allow_html=True
    )

    menu_labels = [menu_display(item) for _, item in menu_entries]
    label_to_key = {
        menu_display(item): key
        for key, item in menu_entries
    }

    if menu_labels:
        default_key = st.session_state.get("menu_key", "dashboard")
        default_index = 0

        for idx, (key, item) in enumerate(menu_entries):
            if key == default_key:
                default_index = idx
                break

        selected_label = st.radio(
            "انتخاب بخش:",
            options=menu_labels,
            index=default_index,
            label_visibility="collapsed",
            key="sidebar_menu_radio"
        )

        menu_key = label_to_key.get(selected_label, "dashboard")
    else:
        menu_key = "dashboard"

    st.session_state.menu_key = menu_key

    st.markdown("<hr>", unsafe_allow_html=True)

    if st.button("خروج از سیستم", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.user_info = {}
        st.session_state.menu_key = "dashboard"
        st.rerun()

    st.markdown("""
    <div class="sidebar-footer">
        <div class="footer-info">
            <div>© 2026 Asif Dental Clinic</div>
            <div>نسخه 3.1</div>
        </div>
        <div class="version-badge">Standard Sidebar</div>
    </div>
    """, unsafe_allow_html=True)


# =====================================================
# MAIN CONTROLLER
# =====================================================

if menu_key == "dashboard":
    render_dashboard()

elif menu_key == "add_patient":
    render_add_patient()

elif menu_key == "patient_records":
    render_patient_list()

elif menu_key == "prescription":
    render_prescription_section()

elif menu_key == "emr":
    render_emr_section()

elif menu_key == "settings":
    render_settings()

elif menu_key == "treatment_plan":
    render_treatment_plan_selector()

elif menu_key == "staff":
    render_staff_management()

else:
    render_dashboard()