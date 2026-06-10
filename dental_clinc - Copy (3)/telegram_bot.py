import os
import sys
import asyncio
import logging

# ۱. مخفی کردن خطاهای داخلی آپدیت‌های تلگرام و تمیز نگه‌داشتن ترمینال
logging.basicConfig(level=logging.ERROR)
logging.getLogger("pyrogram").setLevel(logging.CRITICAL)

# ۲. تنظیم اولیه لوپ همگام با پایتون نسخه 3.14 قبل از ایمپورت پایروگرام
try:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
except Exception as e:
    pass

# ۳. ایمپورت کتابخانه‌های مورد نیاز
try:
    from pyrogram import Client, filters
except ImportError:
    print("❌ خطای لود: کتابخانه 'pyrogram' نصب نیست.")
    sys.exit(1)

try:
    from modules.database import get_connection
except ImportError:
    print("❌ خطای لود: ماژول دیتابیس پروژه شما ('modules.database') یافت نشد.")
    print("💡 مطمئن شوید که برنامه را از پوشه اصلی پروژه رن می‌کنید.")
    sys.exit(1)

# ۴. تنظیمات ربات تلگرام با آیدی‌های شما
API_ID = "21184328" 
API_HASH = "efe2cc8aa29da6005acd3e15dabcbfa1"

app = Client("clinic_assistant", api_id=API_ID, api_hash=API_HASH)

def get_detailed_info(p_id):
    """دریافت اطلاعات مالی و نوبت بیمار از طریق کانکشن ماژولار دیتابیس"""
    try:
        with get_connection() as conn:
            # تبدیل خروجی دیتابیس به دیکشنری برای دسترسی راحت با اسم کالم‌ها
            conn.row_factory = lambda cursor, row: dict((cursor.description[idx][0], value) for idx, value in enumerate(row))
            cursor = conn.cursor()
            
            # اجرای کوئری روی جدول بیماران
            cursor.execute("SELECT * FROM patients WHERE id=?", (p_id,))
            return cursor.fetchone()
    except Exception as e:
        print(f"❌ خطا در بخش دیتابیس ماژولار: {e}")
        return None

def get_tooth_status(p_id, tooth_num):
    """دریافت وضعیت و یادداشت‌های یک دندان خاص از چارت دندان"""
    try:
        with get_connection() as conn:
            conn.row_factory = lambda cursor, row: dict((cursor.description[idx][0], value) for idx, value in enumerate(row))
            cursor = conn.cursor()
            
            # کوئری روی جدول چارت دندان
            cursor.execute(
                "SELECT status, notes FROM patient_dental_chart WHERE patient_id=? AND tooth_number=?", 
                (p_id, tooth_num)
            )
            return cursor.fetchone()
    except Exception as e:
        print(f"❌ خطا در خواندن وضعیت دندان: {e}")
        return None

@app.on_message(filters.text & filters.private)
async def reply_handler(client, message):
    text = message.text.strip()
    
    # ─── حالت اول: استعلام وضعیت دندان با دستور /tooth ───
    if text.startswith("/tooth"):
        parts = text.split()
        if len(parts) == 3:
            try:
                p_id = int(parts[1])
                tooth_num = int(parts[2])
                
                if not (1 <= tooth_num <= 32):
                    await message.reply("⚠️ نمبر دندان باید بین 1 تا 32 باشد (Universal System).")
                    return
                
                patient = get_detailed_info(p_id)
                p_name = f"{patient['first_name']} {patient['last_name']}" if patient else f"مریض آی‌دی {p_id}"
                
                tooth_data = get_tooth_status(p_id, tooth_num)
                
                if tooth_data:
                    status = tooth_data.get('status', 'ثبت نشده')
                    notes = tooth_data.get('notes', 'بدون یادداشت')
                    status_emoji = "🟢" if status.lower() == "healthy" else "🔴" if status.lower() == "decay" else "⚪"
                    
                    msg = (
                        f"🦷 **وضعیت دندان در سیستم**\n"
                        f"━━━━━━━━━━━━━━\n"
                        f"👤 **مریض:** {p_name}\n"
                        f"🔢 **نمبر دندان:** {tooth_num}\n"
                        f"━━━━━━━━━━━━━━\n"
                        f"{status_emoji} **وضعیت:** {status}\n"
                        f"📝 **یادداشت داکتر:** {notes}"
                    )
                else:
                    msg = f"⚪ برای دندان شماره {tooth_num} این مریض، هنوز وضعیتی در چارت دندان کلینیک ثبت نشده است."
                
                await message.reply(msg)
                
            except ValueError:
                await message.reply("⚠️ لطفا آی‌دی مریض و نمبر دندان را به صورت عدد وارد کنید.\nمثال: `/tooth 5 30`")
        else:
            await message.reply("ℹ️ طریقه استفاده:\n`/tooth [آی‌دی مریض] [نمبر دندان]`\nمثال: `/tooth 5 30`")
        return

    # ─── حالت دوم: استعلام مالی (ارسال فقط عدد آی‌دی) ───
    elif text.isdigit():
        data = get_detailed_info(int(text))
        if data:
            try:
                total = data.get('cost', 0) if data.get('cost') is not None else 0
                paid = data.get('paid_amount', 0) if data.get('paid_amount') is not None else 0
                disc = data.get('discount', 0) if data.get('discount') is not None else 0
                n_date = data.get('next_visit_date', "تعیین نشده")
                n_time = data.get('next_visit_time', "تعیین نشده")
                
                balance = total - (paid + disc)
                fin_status = "✅ حساب شما تصفیه است" if balance <= 0 else f"⚠️ باقی‌مانده: {balance:,.0f} افغانی"
                
                msg = (
                    f"🦷 **کارت حساب و نوبت مریض**\n"
                    f"🏥 **کلینیک تخصصی محمد آصف عثمان**\n"
                    f"━━━━━━━━━━━━━━\n"
                    f"👤 **نام مریض:** {data.get('first_name', '')} {data.get('last_name', '')}\n"
                    f"🛠 **نوع خدمت:** {data.get('service_type', 'تعیین نشده')}\n"
                    f"━━━━━━━━━━━━━━\n"
                    f"🗓 **نوبت مراجعه بعدی:**\n"
                    f"📅 **تاریخ:** {n_date}\n"
                    f"⏰ **ساعت:** {n_time}\n"
                    f"━━━━━━━━━━━━━━\n"
                    f"💰 **هزینه کل:** {total:,.0f} AFN\n"
                    f"💵 **پرداخت شده:** {paid:,.0f} AFN\n"
                    f"🎁 **تخفیف:** {disc:,.0f} AFN\n"
                    f"📢 **وضعیت مالی:**\n**{fin_status}**\n"
                    f"━━━━━━━━━━━━━━\n"
                    f"📍 *نکته: لطفاً ۱۵ دقیقه قبل از وقت تعیین شده در کلینیک حضور داشته باشید.*"
                )
                await message.reply(msg)
            except Exception as e:
                await message.reply(f"❌ خطای داخلی ربات در پردازش اطلاعات: {e}")
        else:
            await message.reply("❌ معذرت، مریضی با این آی‌دی (ID) در سیستم یافت نشد.")
    else:
        await message.reply("👋 سلام! لطفاً برای دریافت معلومات نوبت و حساب، **نمبر آی‌دی (ID)** را بفرستید.\n\nو برای چک کردن چارت دندان از دستور زیر استفاده کنید:\n`/tooth [آی‌دی مریض] [نمبر دندان]`")

# ۵. متد اصلی رن کردن برای مدیریت چرخه حیات ربات در پایتون 3.14
async def main():
    print("⚡ Bot is starting safely...")
    await app.start()
    print("✅ ربات تلگرام با موفقیت آنلاین شد و آماده پاسخگویی است!")
    # زنده نگه داشتن لوپ ربات
    while True:
        await asyncio.sleep(3600)

if __name__ == "__main__":
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        print("\n👋 ربات متوقف شد.")