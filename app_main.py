"""
🏠 الصفحة الرئيسية — نظام تسجيل الدخول متعدد المستويات
"""
import streamlit as st
import os
import hashlib
import base64

# ═══════════════════════════════════════════════════════════
# 🔐 إعدادات المستخدمين والصلاحيات
# ═══════════════════════════════════════════════════════════
USERS = {
    "c6710778a5df9e92f1857abddff9d8a4c0c2b973c0d23e2988a042f940eadd7a": {"level": 1, "name": "1"}, 
    "208d20407831067e438cd6b364e86ae98b9864cabc0658b812f8d8dedc00ec2da": {"level": 2, "name": "2"},
    "2dbd07bad64ae51e48cdadd7c59db0a99b514411724441b3ebd64684983702d9": {"level": 3, "name": "3"},
    "76801bb51278ecf1e54d6a4802dd48bcf92866ecfe6a177d20c09bad83fe4db0": {"level": 4, "name": "4"},
    "2d1e844ff58e0ddaadd2e721d4cbfbaeea97f93401146acd936b1b95c7c06292": {"level": 5, "name": "5"},
}

BACKGROUND_IMAGE_PATH = "gmmra1.jpg"

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

st.set_page_config(
    page_title="قراءات غرف التحكم-PH1",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ═══════════════════════════════════════════════════════════
# 🔐 تسجيل الدخول
# ═══════════════════════════════════════════════════════════
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_level = 0
    st.session_state.user_name = ""

if not st.session_state.logged_in:
    st.markdown("""
    <style>
        section[data-testid="stSidebar"] { display: none !important; }
        header[data-testid="stHeader"] { display: none !important; }
    </style>
    """, unsafe_allow_html=True)
    
    if os.path.exists(BACKGROUND_IMAGE_PATH):
        with open(BACKGROUND_IMAGE_PATH, "rb") as f:
            img_data = base64.b64encode(f.read()).decode()
        st.markdown(f"""
        <style>
            .stApp {{
                background-image: url("data:image/jpeg;base64,{img_data}");
                background-size: cover;
                background-position: center;
            }}
            .stApp::before {{
                content: ""; position: fixed; top:0; left:0;
                width:100%; height:100%; background: rgba(0,0,0,0.35); z-index:0;
            }}
            .stApp > * {{ position: relative; z-index: 1; }}
        </style>
        """, unsafe_allow_html=True)
    
    col1, col2 = st.columns([3, 1])
    with col2:
        st.markdown("<br><br><br><br>", unsafe_allow_html=True)
        st.markdown("""
        <div style="background: rgba(255,255,255,0.95); padding: 20px;
            border-radius: 15px; text-align: center;
            box-shadow: 0 10px 40px rgba(0,0,0,0.5);">
            <h3 style="color: #1A5276; margin: 0;">🔐 الدخول</h3>
        </div>
        """, unsafe_allow_html=True)
        
        pwd = st.text_input("🔑 الرقم السري", type="password", key="pwd_main")
        if st.button("🚪 دخول", use_container_width=True, type="primary", key="login_main"):
            hashed_input = hash_password(pwd)
            if hashed_input in USERS:
                st.session_state.logged_in = True
                st.session_state.user_level = USERS[hashed_input]["level"]
                st.session_state.user_name = USERS[hashed_input]["name"]
                st.rerun()
            else:
                st.error("❌ الرقم غير صحيح")
    st.stop()

# ═══════════════════════════════════════════════════════════
# 🎨 إزالة الحواف والهوامش الافتراضية
# ═══════════════════════════════════════════════════════════
st.markdown("""
<style>
    header[data-testid="stHeader"] { display: none !important; }
    [data-testid="stToolbar"] { display: none !important; }
    footer { display: none !important; }
    
    /* إزالة الهوامش من الحاوية الرئيسية */
    .block-container {
        padding: 0 !important;
        margin: 0 !important;
        max-width: 100vw !important;
    }
    
    /* إزالة المسافات بين الأعمدة */
    [data-testid="stHorizontalBlock"] {
        gap: 0 !important;
    }
    
    /* تصميم الصورة لتكون خلفية للعمود الأيمن */
    .stImage img {
        object-fit: contain !important; 
        width: 100% !important;
        height: 100vh !important;
    }
    
    /* تصميم الأزرار */
    div[data-testid="stButton"] > button {
        background-color: #FFFFFF !important;
        border: 2px solid #ccc !important;
        border-radius: 10px !important;
        padding: 12px 15px !important;
        box-shadow: 0 4px 10px rgba(0,0,0,0.1) !important;
        width: 100% !important;
        display: flex !important;
        justify-content: flex-start !important;
        margin-bottom: 10px !important;
    }
    
    div[data-testid="stButton"] > button:hover {
        background-color: #f0f4f8 !important;
        border-color: #2980B9 !important;
    }

    div[data-testid="stButton"] > button p {
        color: #000000 !important;
        font-family: Arial, sans-serif !important;
        font-size: 16px !important;
        font-weight: bold !important;
        margin: 0 !important;
    }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# 🎯 تصميم الصفحة (عمود للأزرار + عمود للخريطة)
# ═══════════════════════════════════════════════════════════

# نسبة الأعمدة: 1 للأزرار، 4 للخريطة
col_menu, col_map = st.columns([1, 4])

with col_menu:
    # تصميم القائمة
    st.markdown("<h3 style='text-align: center; color: #1A5276;'>القائمة</h3>", unsafe_allow_html=True)
    st.markdown("<hr style='margin: 10px 0;'>", unsafe_allow_html=True)
    
    level = st.session_state.user_level

    if level == 1:
        if st.button("📋 التقرير اليومي + الكاميرات", use_container_width=True):
            st.switch_page("pages/1_📋_Daily.py")
        if st.button("📈 أرشيف القراءات 2025 + 2026", use_container_width=True):
            st.switch_page("pages/2_📈_Archive.py")
        if st.button("🗺️ الخطوط والمحطات وخرائط Google", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
        if st.button("🖼️ معرض الصور (الألبوم)", use_container_width=True):
            st.switch_page("pages/4_🖼️_Album.py")
            
    elif level == 2:
        if st.button("📋 التقرير اليومي + الكاميرات", use_container_width=True):
            st.switch_page("pages/1_📋_Daily.py")
        if st.button("📈 أرشيف القراءات 2025 + 2026", use_container_width=True):
            st.switch_page("pages/2_📈_Archive.py")

    elif level == 3:
        if st.button("🗺️ الخطوط والمحطات وخرائط Google", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
        if st.button("🖼️ معرض الصور (الألبوم)", use_container_width=True):
            st.switch_page("pages/4_🖼️_Album.py")

    elif level == 4:
        if st.button("📋 التقرير اليومي + الكاميرات", use_container_width=True):
            st.switch_page("pages/1_📋_Daily.py")
        if st.button("📈 أرشيف القراءات 2025 + 2026", use_container_width=True):
            st.switch_page("pages/2_📈_Archive.py")
        if st.button("🗺️ الخطوط والمحطات وخرائط Google", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
        if st.button("🖼️ معرض الصور (الألبوم)", use_container_width=True):
            st.switch_page("pages/4_🖼️_Album.py")

    elif level == 5:
         if st.button("🗺️ الخطوط والمحطات وخرائط Google", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
            
    st.markdown("<hr style='margin: 10px 0;'>", unsafe_allow_html=True)
    if st.button("🚪 تسجيل الخروج", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.user_level = 0
        st.session_state.user_name = ""
        st.query_params.clear()
        st.rerun()

with col_map:
    # عرض الخريطة كصورة داخل العمود الأيمن (وليس كخلفية)
    if os.path.exists(BACKGROUND_IMAGE_PATH):
        # نستخدم st.image مع use_column_width لضمان عدم تشوه الصورة
        st.image(BACKGROUND_IMAGE_PATH, use_column_width=True, output_format="auto")
    else:
        st.error("⚠️ لم يتم العثور على صورة الخريطة (gmmra1.jpg)")
