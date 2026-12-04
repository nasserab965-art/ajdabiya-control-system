import streamlit as st
import requests
import base64
from io import BytesIO
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="الكاميرا المباشرة", layout="wide")

# 1. إعدادات GitHub (تأكد أن التوكن يعمل هنا)
GITHUB_TOKEN = st.secrets.get("GITHUB_TOKEN", "")
GITHUB_API_URL = "https://api.github.com/repos/nasserab965-art/ajdabiya-control-system/contents/live_camera.jpg"

# 2. التحديث التلقائي كل 5 ثوانٍ
st_autorefresh(interval=5000, key="camera_refresh")

st.markdown("<h2 style='text-align: center; color: #4A90D9;'>📹 الكاميرا المباشرة (تحديث ذكي)</h2>", unsafe_allow_html=True)

# 3. الحيلة الذكية: جلب البصمة (SHA) أولاً
try:
    headers = {"Authorization": f"token {GITHUB_TOKEN}"}
    
    # طلب البصمة فقط
    meta_response = requests.get(GITHUB_API_URL, headers=headers, timeout=10)
    
    if meta_response.status_code == 200:
        meta_data = meta_response.json()
        file_sha = meta_data.get("sha") # هذه البصمة تتغير فوراً مع كل صورة جديدة
        
        # عرض الصورة باستخدام الرابط المباشر مع بصمة الملف (يكسر الكاش 100%)
        raw_url = f"https://raw.githubusercontent.com/nasserab965-art/ajdabiya-control-system/main/live_camera.jpg?v={file_sha}"
        
        st.image(raw_url, use_container_width=True)
        st.success(f"🟢 متصل بالكاميرا - آخر تحديث: {datetime.now().strftime('%H:%M:%S')}")
        
    elif meta_response.status_code == 401:
        st.error("❌ خطأ 401: التوكن (GITHUB_TOKEN) غير موجود أو غير صالح في إعدادات Streamlit.")
    else:
        st.warning(f"⚠️ لم يتم العثور على الصورة في GitHub. كود: {meta_response.status_code}")
        
except Exception as e:
    st.error(f"❌ حدث خطأ: {e}")
