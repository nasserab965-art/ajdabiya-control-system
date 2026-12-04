import streamlit as st
import requests
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="كاميرا غرفة التحكم", layout="wide")

st.markdown("<h1 style='text-align: center;'>📹 الكاميرا المباشرة</h1>", unsafe_allow_html=True)

# تحديث الصفحة تلقائياً كل 5 ثوانٍ
st_autorefresh(interval=5000, key="camera_refresh")

# رابط الصورة المباشر مع إضافة بصمة زمنية لكسر الكاش
timestamp = int(datetime.now().timestamp())
image_url = f"https://raw.githubusercontent.com/nasserab965-art/ajdabiya-control-system/main/live_camera.jpg?t={timestamp}"

try:
    # محاولة جلب الصورة من الرابط المباشر
    response = requests.get(image_url, timeout=10)
    
    if response.status_code == 200:
        st.image(response.content, use_container_width=True)
        st.success(f"🟢 تم جلب الصورة بنجاح - التحديث التلقائي يعمل (آخر تحديث: {datetime.now().strftime('%H:%M:%S')})")
    else:
        st.error(f"⚠️ فشل جلب الصورة. كود الخطأ: {response.status_code}")
        
except Exception as e:
    st.error(f"❌ حدث خطأ أثناء الاتصال: {e}")
