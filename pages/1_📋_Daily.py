import streamlit as st
import requests
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="الكاميرا المباشرة", layout="wide")

# تحديث الصفحة تلقائياً كل 5 ثوانٍ
st_autorefresh(interval=5000, key="camera_refresh")

st.markdown("<h2 style='text-align: center; color: #4A90D9;'>📹 الكاميرا المباشرة</h2>", unsafe_allow_html=True)

# حاوية فارغة سيتم مسحها وتحديثها في كل مرة
image_placeholder = st.empty()

# إضافة بصمة زمنية لكسر الكاش
timestamp = int(datetime.now().timestamp())
url = f"https://raw.githubusercontent.com/nasserab965-art/ajdabiya-control-system/main/live_camera.jpg?t={timestamp}"

try:
    # جلب الصورة
    response = requests.get(url, timeout=10)
    if response.status_code == 200:
        # عرض الصورة داخل الحاوية
        image_placeholder.image(response.content, use_container_width=True)
        st.success(f"🟢 الصورة محدثة تلقائياً - آخر فحص: {datetime.now().strftime('%H:%M:%S')}")
    else:
        st.warning(f"⚠️ تعذر جلب الصورة (كود {response.status_code})")
except Exception as e:
    st.error(f"❌ خطأ في الاتصال: {e}")
