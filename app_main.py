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
# 🎨 CSS الجذري (الخريطة كخلفية حقيقية)
# ═══════════════════════════════════════════════════════════
# نجهز رابط الصورة أولاً
bg_css_url = ""
if os.path.exists(BACKGROUND_IMAGE_PATH):
    with open(BACKGROUND_IMAGE_PATH, "rb") as f:
        img_data = base64.b64encode(f.read()).decode()
    bg_css_url = f'data:image/jpeg;base64,{img_data}'

st.markdown(f"""
<style>
    section[data-testid="stSidebar"] {{ display: none !important; }}
    header[data-testid="stHeader"] {{ display: none !important; }}
    [data-testid="stToolbar"] {{ display: none !important; }}
    [data-testid="collapsedControl"] {{ display: none !important; }}
    footer {{ display: none !important; }}
    
    html, body {{
        margin: 0 !important;
        padding: 0 !important;
        height: 100vh !important;
        width: 100vw !important;
        overflow: hidden !important; 
    }}
    
    /* إعداد الخريطة كخلفية ثابتة للصفحة */
    .stApp {{
        background-image: url("{bg_css_url}") !important;
        background-size: cover !important;
        background-position: center center !important;
        background-repeat: no-repeat !important;
        background-attachment: fixed !important;
        margin: 0 !important;
        padding: 0 !important;
    }}

    /* تصفير كل المسافات الداخلية لـ Streamlit */
    .block-container {{
        padding-top: 0rem !important; 
        padding-bottom: 0rem !important;
        padding-left: 0rem !important;
        padding-right: 0rem !important;
        margin-top: 0rem !important;
        max-width: 100vw !important;
    }}
    
    [data-testid="stAppViewContainer"],
    [data-testid="stVerticalBlock"],
    [data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stHorizontalBlock"],
    section.main, .main {{
        padding: 0 !important;
        margin: 0 !important;
        gap: 0 !important;
    }}

    div[data-testid="stElementContainer"] {{
        margin: 0 !important;
        padding: 0 !important;
    }}
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# 🎨 تصميم الأزرار
# ═══════════════════════════════════════════════════════════
st.html("""
<style>
    .menu-container {
        display: flex;
        flex-direction: column;
        gap: 15px;
        width: 350px;
        padding-top: 20px;
        padding-left: 20px;
    }

    .menu-card {
        background-color: #FFFFFF;
        border-radius: 12px;
        padding: 15px 20px;
        display: flex;
        align-items: center;
        text-decoration: none !important;
        color: #000000 !important;
        box-shadow: 0 4px 15px rgba(0,0,0,0.4);
        transition: all 0.2s ease-in-out;
        cursor: pointer;
    }

    .menu-card:hover {
        transform: scale(1.02);
        background-color: #f0f0f0;
    }

    .menu-card .icon {
        font-size: 26px;
        margin-left: 15px;
    }

    .menu-card .text {
        font-family: 'Arial', sans-serif;
        font-size: 20px;
        font-weight: 900;
    }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# 🎯 عرض الأزرار
# ═══════════════════════════════════════════════════════════

st.markdown('<div class="menu-container">', unsafe_allow_html=True)

level = st.session_state.user_level

def render_card(icon, text, page_path):
    html = f"""
    <a href="{page_path}" target="_self" class="menu-card">
        <span class="icon">{icon}</span>
        <span class="text">{text}</span>
    </a>
    """
    st.markdown(html, unsafe_allow_html=True)

if level == 1:
    render_card("📋", "التقرير اليومي + الكاميرات", "/1_📋_Daily")
    render_card("📈", "أرشيف القراءات 2025 + 2026", "/2_📈_Archive")
    render_card("🗺️", "الخطوط والمحطات وخرائط Google", "/3_🗺️_Maps")
    render_card("🖼️", "معرض الصور (الألبوم)", "/4_🖼️_Album")

elif level == 2:
    render_card("📋", "التقرير اليومي + الكاميرات", "/1_📋_Daily")
    render_card("📈", "أرشيف القراءات 2025 + 2026", "/2_📈_Archive")

elif level == 3:
    render_card("🗺️", "الخطوط والمحطات وخرائط Google", "/3_🗺️_Maps")
    render_card("🖼️", "معرض الصور (الألبوم)", "/4_🖼️_Album")

elif level == 4:
    render_card("📋", "التقرير اليومي + الكاميرات", "/1_📋_Daily")
    render_card("📈", "أرشيف القراءات 2025 + 2026", "/2_📈_Archive")
    render_card("🗺️", "الخطوط والمحطات وخرائط Google", "/3_🗺️_Maps")
    render_card("🖼️", "معرض الصور (الألبوم)", "/4_🖼️_Album")

elif level == 5:
    render_card("🗺️", "الخطوط والمحطات وخرائط Google", "/3_🗺️_Maps")

st.markdown('</div>', unsafe_allow_html=True)
