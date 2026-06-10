#!/bin/bash

# ۱. اجرای ربات تلگرام در پس‌زمینه و ذخیره لاگ‌ها
echo "Starting Telegram Bot..."
python bot_main.py > bot.log 2>&1 &

# ۲. اجرای وب‌سایت استریم‌لیت روی پورت استاندارد هاست
echo "Starting Streamlit Web App..."
streamlit run app.py --server.port $PORT --server.address 0.0.0.0