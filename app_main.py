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

# مسار صورة الخلفية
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
# 🎨 CSS العام (تم تعديله للسماح بالتمرير ومنع القص)
# ═══════════════════════════════════════════════════════════
st.markdown("""
<style>
    section[data-testid="stSidebar"] { display: none !important; }
    header[data-testid="stHeader"] { display: none !important; }
    [data-testid="stToolbar"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    [data-testid="manage-app-button"] { display: none !important; }
    footer { display: none !important; }
    
    /* ✅ إزالة overflow: hidden للسماح بالتمرير لأسفل */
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
    
    .block-container {
        padding: 0 !important;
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
    
    /* صورة الخلفية الثابتة */
    .map-bg {
        position: fixed;
        top: 0;
        left: 0;
        width: 100vw;
        height: 100vh;
        min-width: 100vw;
        min-height: 100vh;
        object-fit: cover;
        object-position: center center;
        z-index: 0;
        margin: 0;
        padding: 0;
        border: none;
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
# 🎨 CSS للأزرار
# ═══════════════════════════════════════════════════════════
st.html("""
<style>
    div[data-testid="stButton"] > button {
        min-height: 85px !important;
        font-family: Arial, sans-serif !important;
        font-weight: 900 !important;
        font-size: 22px !important;
        border-radius: 14px !important;
        border: 3px solid #FFFFFF !important;
        color: #FFFFFF !important;
        text-shadow: 2px 2px 8px rgba(0,0,0,0.85) !important;
        letter-spacing: 0.4px !important;
        transition: all 0.3s ease !important;
        padding: 20px 22px !important;
        width: 100% !important;
        line-height: 1.3 !important;
        box-shadow: 0 8px 25px rgba(0,0,0,0.6) !important;
        margin-bottom: 22px !important;
    }
    
    div[data-testid="stButton"] > button:hover {
        transform: translateY(-4px) scale(1.03) !important;
        box-shadow: 0 14px 35px rgba(0,0,0,0.9) !important;
    }
    
    div[data-testid="stButton"] > button *,
    div[data-testid="stButton"] > button p,
    div[data-testid="stButton"] > button span,
    div[data-testid="stButton"] > button div {
        color: #000000 !important;
        font-family: Arial, sans-serif !important;
        font-size: 22px !important;
        font-weight: 900 !important;
        text-shadow: 2px 2px 8px rgba(0,0,0,0.85) !important;
    }
    
    button[key="go_daily"] {
        background: linear-gradient(135deg, #FF416C 0%, #FF4B2B 50%, #E74C3C 100%) !important;
        box-shadow: 0 8px 25px rgba(231, 76, 60, 0.7) !important;
    }
    button[key="go_daily"]:hover { box-shadow: 0 14px 35px rgba(231, 76, 60, 1) !important; }
    
    button[key="go_archive"] {
        background: linear-gradient(135deg, #8E2DE2 0%, #A569BD 50%, #7D3C98 100%) !important;
        box-shadow: 0 8px 25px rgba(125, 60, 152, 0.7) !important;
    }
    button[key="go_archive"]:hover { box-shadow: 0 14px 35px rgba(125, 60, 152, 1) !important; }
    
    button[key="go_maps"] {
        background: linear-gradient(135deg, #11998E 0%, #38EF7D 50%, #1E8449 100%) !important;
        box-shadow: 0 8px 25px rgba(30, 132, 73, 0.7) !important;
    }
    button[key="go_maps"]:hover { box-shadow: 0 14px 35px rgba(30, 132, 73, 1) !important; }
    
    button[key="go_album"] {
        background: linear-gradient(135deg, #2980B9 0%, #6DD5FA 50%, #FFFFFF 100%) !important;
        box-shadow: 0 8px 25px rgba(41, 128, 185, 0.7) !important;
        color: #000 !important;
    }
    button[key="go_album"]:hover { box-shadow: 0 14px 35px rgba(41, 128, 185, 1) !important; }
    
    button[key="logout_main"] {
        background: linear-gradient(135deg, #C0392B 0%, #E74C3C 100%) !important;
        min-height: 55px !important;
        font-size: 18px !important;
    }
    button[key="logout_main"] * { font-size: 18px !important; }
</style>
""")

# ═══════════════════════════════════════════════════════════
# 🎯 الأزرار الرئيسية (مع الصلاحيات)
# ═══════════════════════════════════════════════════════════

# ✅ تصغير المسافة العلوية من 12 إلى 2 لتوفير مساحة للأزرار بالأسفل
st.markdown("<br>" * 2, unsafe_allow_html=True)

# عرض رسالة ترحيبية
st.markdown(f"<h3 style='text-align: right; color: white; padding-right: 20px; margin-top: 0;'>مرحباً، {st.session_state.user_name} 👋</h3>", unsafe_allow_html=True)

col_left, col_spacer = st.columns([1, 3])

with col_left:
    level = st.session_state.user_level

    # المستوى 1 (المدير): يرى كل شيء
    if level == 1:
        if st.button("📋  التقرير اليومي + الكاميرات", key="go_daily", use_container_width=True):
            st.switch_page("pages/1_📋_Daily.py")
        if st.button("📈  أرشيف القراءات 2025 + 2026", key="go_archive", use_container_width=True):
            st.switch_page("pages/2_📈_Archive.py")
        if st.button("🗺️  الخطوط والمحطات وخرائط Google", key="go_maps", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
        if st.button("🖼️  معرض الصور (الألبوم)", key="go_album", use_container_width=True):
            st.switch_page("pages/4_🖼️_Album.py")
            
    # المستوى 2: يرى التقارير والأرشيف فقط
    elif level == 2:
        if st.button("📋  التقرير اليومي + الكاميرات", key="go_daily", use_container_width=True):
            st.switch_page("pages/1_📋_Daily.py")
        if st.button("📈  أرشيف القراءات 2025 + 2026", key="go_archive", use_container_width=True):
            st.switch_page("pages/2_📈_Archive.py")

    # المستوى 3: يرى الخرائط والألبوم فقط
    elif level == 3:
        if st.button("🗺️  الخطوط والمحطات وخرائط Google", key="go_maps", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
        if st.button("🖼️  معرض الصور (الألبوم)", key="go_album", use_container_width=True):
            st.switch_page("pages/4_🖼️_Album.py")

    # المستوى 4: يرى الأرشيف فقط
    elif level == 4:
        if st.button("📋  التقرير اليومي + الكاميرات", key="go_daily", use_container_width=True):
            st.switch_page("pages/1_📋_Daily.py")
        if st.button("📈  أرشيف القراءات 2025 + 2026", key="go_archive", use_container_width=True):
            st.switch_page("pages/2_📈_Archive.py")
        if st.button("🗺️  الخطوط والمحطات وخرائط Google", key="go_maps", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
        if st.button("🖼️  معرض الصور (الألبوم)", key="go_album", use_container_width=True):
            st.switch_page("pages/4_🖼️_Album.py")

    # المستوى 5 (زائر): يرى الرسومات (الخرائط) فقط
    elif level == 5:
         if st.button("🗺️  الخطوط والمحطات وخرائط Google", key="go_maps", use_container_width=True):
            st.switch_page("pages/3_🗺️_Maps.py")
            
    # ✅ إضافة مسافة سفلية (Padding) لإجبار المتصفح على إظهار شريط التمرير 
    # وبالتالي لن يتم قص زر الخروج أبداً
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # زر الخروج يظهر للجميع
    if st.button("🚪  تسجيل الخروج", key="logout_main", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.user_level = 0
        st.session_state.user_name = ""
        st.query_params.clear()
        st.rerun()

st.markdown("<br><br><br>", unsafe_allow_html=True)
