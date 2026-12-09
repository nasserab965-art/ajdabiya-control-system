"""
🏠 الصفحة الرئيسية — نظام تسجيل الدخول متعدد المستويات
"""
import streamlit as st
import os
import hashlib
import base64

# ═══════════════════════════════════════════════════════════
# 🔐 إعدادات المستخدمين والصلاحيات (5 مستويات)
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
# 🎨 CSS العام (إعدادات نظيفة تماماً)
# ═══════════════════════════════════════════════════════════
st.markdown("""
<style>
    section[data-testid="stSidebar"] { display: none !important; }
    header[data-testid="stHeader"] { display: none !important; }
    [data-testid="stToolbar"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    [data-testid="manage-app-button"] { display: none !important; }
    footer { display: none !important; }
    
    html, body {
        height: 100vh !important;
        width: 100vw !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    
    .stApp {
        background: #000 !important;
        width: 100vw !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    
    /* إزالة المسافات العلوية تماماً */
    .block-container {
        padding-top: 10px !important;
        padding-bottom: 0px !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        margin: 0 !important;
        max-width: 100vw !important;
        width: 100vw !important;
    }
    
    [data-testid="stAppViewContainer"],
    [data-testid="stVerticalBlock"],
    [data-testid="stVerticalBlockBorderWrapper"],
    section.main,
    .main {
        padding: 0 !important;
        margin: 0 !important;
        gap: 0 !important;
    }
    
    /* صورة الخلفية */
    .map-bg {
        position: fixed;
        top: 0;
        left: 0;
        width: 100vw;
        height: 100vh;
        object-fit: cover;
        object-position: center center;
        z-index: 0;
        margin: 0;
        padding: 0;
        display: block;
    }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# 🗺️ الخريطة كخلفية
# ═══════════════════════════════════════════════════════════
if os.path.exists(BACKGROUND_IMAGE_PATH):
    with open(BACKGROUND_IMAGE_PATH, "rb") as f:
        img_data = base64.b64encode(f.read()).decode()
    st.markdown(
        f'<img src="data:image/jpeg;base64,{img_data}" class="map-bg"/>',
        unsafe_allow_html=True
    )

# ═══════════════════════════════════════════════════════════
# 🎨 CSS للأزرار (معدل لمنع التداخل)
# ═══════════════════════════════════════════════════════════
st.html("""
<style>
    /* الحاوية الخاصة بكل زر */
    div[data-testid="stButton"] {
        margin-bottom: 15px !important; /* مسافة سفلية ثابتة تمنع التداخل */
    }

    /* تصميم الزر نفسه */
    div[data-testid="stButton"] > button {
        min-height: 70px !important;
        height: auto !important;
        font-family: Arial, sans-serif !important;
        font-weight: 900 !important;
        font-size: 20px !important;
        border-radius: 12px !important;
        border: 2px solid #FFFFFF !important;
        color: #FFFFFF !important;
        text-shadow: 1px 1px 4px rgba(0,0,0,0.8) !important;
        transition: all 0.2s ease !important;
        padding: 15px 20px !important;
        width: 100% !important;
        box-shadow: 0 4px 15px rgba(0,0,0,0.5) !important;
    }
    
    div[data-testid="stButton"] > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 20px rgba(0,0,0,0.7) !important;
    }
    
    /* تنسيق النص داخل الزر */
    div[data-testid="stButton"] > button p {
        color: #000000 !important;
        font-family: Arial, sans-serif !important;
        font-size: 20px !important;
        font-weight: 900 !important;
        margin: 0 !important;
    }
    
    /* ألوان الأزرار بناءً على الـ key */
    button[key="go_daily"] {
        background: linear-gradient(135deg, #FF416C 0%, #FF4B2B 100%) !important;
    }
    button[key="go_archive"] {
        background: linear-gradient(135deg, #8E2DE2 0%, #A569BD 100%) !important;
    }
    button[key="go_maps"] {
        background: linear-gradient(135deg, #11998E 0%, #38EF7D 100%) !important;
    }
    button[key="go_album"] {
        background: linear-gradient(135deg, #2980B9 0%, #6DD5FA 100%) !important;
        color: #000 !important;
    }
    button[key="logout_main"] {
        background: linear-gradient(135deg, #C0392B 0%, #E74C3C 100%) !important;
        min-height: 50px !important;
        font-size: 16px !important;
    }
</style>
""")

# ═══════════════════════════════════════════════════════════
# 🎯 الأزرار الرئيسية
# ═══════════════════════════════════════════════════════════

# عرض رسالة ترحيبية
st.markdown(f"<h3 style='text-align: right; color: white; padding-right: 20px; margin-top: 0; margin-bottom: 20px; text-shadow: 1px 1px 4px black;'>مرحباً، {st.session_state.user_name} 👋</h3>", unsafe_allow_html=True)

col_left, col_spacer = st.columns([1, 2])

with col_left:
    level = st.session_state.user_level

    if level == 1:
        if st.button("📋  التقرير اليومي + الكاميرات", key="go_daily", use_container_width=True):
            st.switch_page("pages/1_📋_Daily.py")
        if st.button("📈  أرشيف القراءات 2025 + 2026", key="go_archive", use_container_width=True):
            st.switch_page("pages/2_📈_Archive.py")
        if st.button("🗺️  الخطوط والمحطات وخرائط Google", key="go_maps", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
        if st.button("🖼️  معرض الصور (الألبوم)", key="go_album", use_container_width=True):
            st.switch_page("pages/4_🖼️_Album.py")
            
    elif level == 2:
        if st.button("📋  التقرير اليومي + الكاميرات", key="go_daily", use_container_width=True):
            st.switch_page("pages/1_📋_Daily.py")
        if st.button("📈  أرشيف القراءات 2025 + 2026", key="go_archive", use_container_width=True):
            st.switch_page("pages/2_📈_Archive.py")

    elif level == 3:
        if st.button("🗺️  الخطوط والمحطات وخرائط Google", key="go_maps", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
        if st.button("🖼️  معرض الصور (الألبوم)", key="go_album", use_container_width=True):
            st.switch_page("pages/4_🖼️_Album.py")

    elif level == 4:
        if st.button("📋  التقرير اليومي + الكاميرات", key="go_daily", use_container_width=True):
            st.switch_page("pages/1_📋_Daily.py")
        if st.button("📈  أرشيف القراءات 2025 + 2026", key="go_archive", use_container_width=True):
            st.switch_page("pages/2_📈_Archive.py")
        if st.button("🗺️  الخطوط والمحطات وخرائط Google", key="go_maps", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
        if st.button("🖼️  معرض الصور (الألبوم)", key="go_album", use_container_width=True):
            st.switch_page("pages/4_🖼️_Album.py")

    elif level == 5:
         if st.button("🗺️  الخطوط والمحطات وخرائط Google", key="go_maps", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
            
    # مسافة قبل زر الخروج
    st.markdown("<div style='margin-top: 30px;'></div>", unsafe_allow_html=True)
    
    # زر الخروج
    if st.button("🚪  تسجيل الخروج", key="logout_main", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.user_level = 0
        st.session_state.user_name = ""
        st.query_params.clear()
        st.rerun()
