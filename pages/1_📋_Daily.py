"""
الصفحة 1: التقرير اليومي + الكاميرات + قراءات الخطوط (نسخة موحدة)
"""
import sys
import os
import platform
import time
import base64
from datetime import datetime, date, timedelta
from io import BytesIO
import streamlit as st
import requests

# ═══════════════════════════════════════════════════════════
# 🛡️ حماية الصفحة والتحقق من الصلاحيات
# ═══════════════════════════════════════════════════════════
if 'user_level' not in st.session_state or st.session_state.user_level == 0:
    st.error("⛔ غير مصرح لك بالدخول. يرجى تسجيل الدخول أولاً.")
    st.stop()

if st.session_state.user_level not in [1, 2, 3, 4]:
    st.error("⛔ عذراً، حسابك لا يملك الصلاحية لعرض هذه الصفحة.")
    st.stop()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import plotly.graph_objects as go
import fitz
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from streamlit_autorefresh import st_autorefresh

from shared import check_login, apply_common_css, back_to_home_button, load_table

st.set_page_config(page_title="التقرير اليومي", page_icon="📋", layout="wide")
apply_common_css()

st.markdown("""
<style>
    header[data-testid="stHeader"] { display: none !important; }
    [data-testid="stToolbar"] { display: none !important; }
    [data-testid="stDecoration"] { display: none !important; }
    #MainMenu { visibility: hidden !important; }
    footer { visibility: hidden !important; }
    .block-container { padding-top: 1rem !important; padding-bottom: 0rem !important; }
    div[data-testid="stTabs"] { margin-top: -10px !important; }
    .modebar-container { top: 15px !important; right: 15px !important; }
    .modebar-btn { padding: 10px !important; margin: 4px 2px !important; }
    .modebar-btn svg { width: 24px !important; height: 24px !important; transform: scale(1.3) !important; }
    .modebar-group { padding: 5px !important; margin-bottom: 12px !important; }
    .modebar { padding: 8px !important; border-radius: 8px !important; }
</style>
""", unsafe_allow_html=True)

is_local_network = platform.system() == "Windows"

NETWORK_PDF_PATH = r'\\CTRL-ROOM\ctsh\Daily_rep.pdf'
LOCAL_IMAGE_PATH = 'Daily_rep.png'
LOCAL_CAMERA_PATH = 'live_camera.jpg'
MAINJOB_PATH = 'mainjob.xlsx'

MAINJOB_SHEETS = [
    'my_job - 2025', 'my_job2 - 2026', 'my_job - 2027',
    'my_job - 2028', 'my_job - 2029', 'my_job - 2030',
]

MIN_DATE = '2025-01-01'

# ═══════════════════════════════════════════════════════════
# 🖼️ دوال معالجة الصور والتقارير
# ═══════════════════════════════════════════════════════════
def optimize_image(image_path, max_width=2500):
    try:
        img = Image.open(image_path)
        if img.width > max_width:
            ratio = max_width / img.width
            img = img.resize((max_width, int(img.height * ratio)), Image.LANCZOS)
        img.save(image_path, optimize=True, quality=92)
    except Exception: pass

def add_timestamp_to_image(image_path):
    try:
        img = Image.open(image_path).convert("RGB")
        draw = ImageDraw.Draw(img)
        draw.text((12, 12), datetime.now().strftime("%Y-%m-%d  %H:%M"), fill=(200, 0, 0))
        img.save(image_path, optimize=True, quality=92)
    except Exception: pass

def is_valid_image(image_path):
    try:
        if not os.path.exists(image_path) or os.path.getsize(image_path) == 0: return False
        with Image.open(image_path) as img: img.verify()
        return True
    except Exception:
        if os.path.exists(image_path): os.remove(image_path)
        return False

def convert_pdf_to_image():
    if not is_local_network:
        GITHUB_TOKEN = st.secrets.get("GITHUB_TOKEN", "")
        if not GITHUB_TOKEN: return False, "❌ لم يتم العثور على GITHUB_TOKEN"
        try:
            headers = {"Authorization": f"token {GITHUB_TOKEN}"}
            url = "https://api.github.com/repos/nasserab965-art/ajdabiya-control-system/contents/Daily_rep.pdf"
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                content_b64 = response.json().get("content")
                if content_b64:
                    doc = fitz.open(stream=base64.b64decode(content_b64), filetype="pdf")
                    pix = doc[0].get_pixmap(matrix=fitz.Matrix(3, 3), alpha=False)
                    pix.save(LOCAL_IMAGE_PATH)
                    doc.close()
                    optimize_image(LOCAL_IMAGE_PATH)
                    add_timestamp_to_image(LOCAL_IMAGE_PATH)
                    return True, "✅ تم التحديث"
            return False, f"⚠️ خطأ: {response.status_code}"
        except Exception as e: return False, str(e)
    else:
        if not os.path.exists(NETWORK_PDF_PATH): return False, "❌ المسار غير موجود"
        try:
            doc = fitz.open(NETWORK_PDF_PATH)
            pix = doc[0].get_pixmap(matrix=fitz.Matrix(3, 3), alpha=False)
            pix.save(LOCAL_IMAGE_PATH)
            doc.close()
            optimize_image(LOCAL_IMAGE_PATH)
            add_timestamp_to_image(LOCAL_IMAGE_PATH)
            return True, "✅ تم التحديث"
        except Exception as e: return False, str(e)

DATE_COL = 'DATE_INTERNAL'
VALUE_COLS = {
    'COL_SS':  {'label': 'S/S TOT AJD', 'color': '#F9CA24', 'index': 14},
    'COL_TB':  {'label': 'T/B TOT AJD', 'color': '#AFFF00', 'index': 16},
    'COL_AB':  {'label': 'A/B TOT AJD', 'color': '#4A90D9', 'index': 20},
    'COL_AS':  {'label': 'A/S TOT AJD', 'color': '#FF6B6B', 'index': 21},
    'COL_LOS': {'label': 'AJD_LOSES', 'color': '#FFFB6B', 'index': 29},
    'COL_RES': {'label': 'RES. LEVEL AJD', 'color': '#FFFFFF', 'index': 24},
}
YEAR_COLORS = {2025: '#4A90D9', 2026: '#AFFF00', 2027: '#F9CA24', 2028: '#FF6B6B', 2029: '#B084FF', 2030: '#00E5FF'}

@st.cache_data(ttl=10, show_spinner=False)
def load_tank_data(path, sheet_names):
    frames = []
    for sheet in sheet_names:
        try:
            raw = pd.read_excel(path, sheet_name=sheet, header=None)
            if raw.empty or raw.shape[1] <= 29: continue
            data = pd.DataFrame()
            data[DATE_COL] = pd.to_datetime(raw.iloc[:, 0], errors='coerce')
            for key, meta in VALUE_COLS.items():
                data[key] = pd.to_numeric(raw.iloc[:, meta['index']], errors='coerce')
            data = data.dropna(subset=[DATE_COL]).dropna(how='all', subset=list(VALUE_COLS.keys()))
            if not data.empty:
                data['_sheet'] = sheet
                frames.append(data)
        except Exception: pass
    if not frames: return None, "لا توجد بيانات"
    combined = pd.concat(frames, ignore_index=True)
    combined = combined[combined[DATE_COL] >= pd.to_datetime(MIN_DATE)]
    combined = combined.sort_values([DATE_COL, '_sheet']).drop_duplicates(subset=[DATE_COL], keep='last').drop(columns=['_sheet']).sort_values(DATE_COL)
    return combined.reset_index(drop=True), "تم التحميل"

def plot_tank_data(df, chart_type='lines+markers', year_label=''):
    fig = go.Figure()
    for col, meta in VALUE_COLS.items():
        if col in df.columns:
            if chart_type == 'bar':
                fig.add_trace(go.Bar(x=df[DATE_COL], y=df[col], name=meta['label'], marker=dict(color=meta['color'])))
            else:
                fig.add_trace(go.Scatter(x=df[DATE_COL], y=df[col], mode=chart_type, name=meta['label'], line=dict(color=meta['color'], width=2.5)))
    fig.update_layout(
        title=dict(text=f'📊 قراءات الخطوط - {year_label}', font=dict(size=24, color='#F9CA24'), x=0.5),
        paper_bgcolor='#0B1E3F', plot_bgcolor='#163A6B', font=dict(color='#E8F4FD', family='Arial'),
        xaxis=dict(gridcolor='rgba(74, 144, 217, 0.25)', tickformat='%Y-%m-%d'),
        yaxis=dict(gridcolor='rgba(74, 144, 217, 0.25)', tickformat=',.0f'),
        hovermode='x unified', barmode='group' if chart_type == 'bar' else None,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5, bgcolor='rgba(11, 30, 63, 0.9)'),
        margin=dict(l=70, r=30, t=100, b=70), height=550
    )
    return fig

def plot_yoy(df, column_key, value_cols_meta, chart_mode='lines+markers'):
    meta = value_cols_meta[column_key]
    d = df[['DATE_INTERNAL', column_key]].dropna().copy()
    d['year'] = d['DATE_INTERNAL'].dt.year
    d['month'] = d['DATE_INTERNAL'].dt.month
    d['day'] = d['DATE_INTERNAL'].dt.day
    d['mmdd'] = pd.to_datetime(dict(year=2024, month=d['month'], day=d['day']), errors='coerce')
    d = d.dropna(subset=['mmdd'])
    fig = go.Figure()
    for year in sorted(d['year'].unique()):
        sub = d[d['year'] == year].sort_values('mmdd')
        if sub.empty: continue
        color = YEAR_COLORS.get(year, '#FFFFFF')
        if chart_mode == 'bar':
            fig.add_trace(go.Bar(x=sub['mmdd'], y=sub[column_key], name=str(year), marker=dict(color=color, opacity=0.75)))
        else:
            fig.add_trace(go.Scatter(x=sub['mmdd'], y=sub[column_key], mode=chart_mode, name=str(year), line=dict(color=color, width=2.5)))
    fig.update_layout(
        title=dict(text=f"📊 مقارنة سنوية (YoY) — {meta['label']}", font=dict(size=22, color='#F9CA24'), x=0.5),
        paper_bgcolor='#0B1E3F', plot_bgcolor='#163A6B', font=dict(color='#E8F4FD'),
        xaxis=dict(tickformat='%b', dtick='M1', gridcolor='rgba(74,144,217,0.25)'),
        yaxis=dict(gridcolor='rgba(74,144,217,0.25)'),
        hovermode='x unified', barmode='group' if chart_mode == 'bar' else None,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5, bgcolor='rgba(11,30,63,0.9)'),
        margin=dict(l=70, r=30, t=100, b=70), height=560
    )
    return fig

def render_tank_stats(df):
    valid_items = [(col, meta, df[col].dropna()) for col, meta in VALUE_COLS.items() if col in df.columns and not df[col].dropna().empty]
    if not valid_items: return
    stat_cols = st.columns(len(valid_items))
    for idx, (col, meta, series) in enumerate(valid_items):
        last_val = series.iloc[-1]
        delta = last_val - (series.iloc[-2] if len(series) > 1 else last_val)
        with stat_cols[idx]:
            st.metric(label=f"🛢️ {meta['label']}", value=f"{last_val:,.2f}", delta=f"{delta:,.2f}")

# ═══════════════════════════════════════════════════════════
# 🎯 بناء الواجهة
# ═══════════════════════════════════════════════════════════
col_title, col_btn = st.columns([3, 1])
with col_title:
    st.markdown("<h2 style='color: #1A5276; margin: 0;'>📋 التقرير اليومي + 📹 المباشر</h2>", unsafe_allow_html=True)
with col_btn:
    if st.button("🏠 العودة للرئيسية", use_container_width=True, type="primary"):
        st.switch_page("app_main.py")

can_view_camera = st.session_state.user_level in [1] 

if can_view_camera:
    tab1, tab2 = st.tabs(["📋 التقرير اليومي", "📹 المباشر"])
else:
    tab1, = st.tabs(["📋 التقرير اليومي"])

with tab1:
    st.markdown("### 📋 التقرير اليومي - Daily_rep")
    if not is_valid_image(LOCAL_IMAGE_PATH) or (is_local_network and os.path.exists(NETWORK_PDF_PATH) and os.path.getmtime(NETWORK_PDF_PATH) > os.path.getmtime(LOCAL_IMAGE_PATH)):
        with st.spinner('🔄 جاري التحديث...'): convert_pdf_to_image()
    
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("🔄 إعادة توليد التقرير", use_container_width=True, type="primary"):
            ok, msg = convert_pdf_to_image()
            if ok: st.success(msg); st.rerun()
            else: st.error(msg)
    with col2:
        if os.path.exists(LOCAL_IMAGE_PATH):
            mtime = datetime.fromtimestamp(os.path.getmtime(LOCAL_IMAGE_PATH))
            st.info(f"📅 آخر تحديث: {mtime.strftime('%Y-%m-%d %H:%M')}")

    st.markdown("---")
    if os.path.exists(LOCAL_IMAGE_PATH):
        st.image(LOCAL_IMAGE_PATH, use_container_width=True)
    
    st.markdown("---")
    st.markdown("## 📊 قراءات الخطوط")
    df_tank, _ = load_tank_data(MAINJOB_PATH, MAINJOB_SHEETS)
    if df_tank is not None:
        st.plotly_chart(plot_tank_data(df_tank, 'lines+markers', "الكل"), use_container_width=True)
        st.dataframe(df_tank.tail(20), use_container_width=True)

# ═══════════════════════════════════════════════════════════
# 🚨 قسم الكاميرا (الحل النهائي الموفق)
# ═══════════════════════════════════════════════════════════
if can_view_camera:
    with tab2:
        if is_local_network:
            # 🏢 التطبيق المحلي (سريع - يقرأ من الملف مباشرة)
            st_autorefresh(interval=1000, key="local_camera_refresh")  # تحديث كل ثانية
            st.markdown("<h3 style='text-align: center;'>📹 الكاميرا المباشرة (محلي)</h3>", unsafe_allow_html=True)
            
            if os.path.exists(LOCAL_CAMERA_PATH):
                st.image(LOCAL_CAMERA_PATH, use_container_width=True)
                st.caption(f"🕐 {datetime.now().strftime('%H:%M:%S')}")
            else:
                st.warning("⏳ لم يتم العثور على `live_camera.jpg` بعد.")
        else:
            # ☁️ التطبيق السحابي (أبطأ - يقرأ من GitHub كل 20 ثانية)
            st_autorefresh(interval=20000, key="cloud_camera_refresh")  # تحديث كل 20 ثانية
            st.markdown("<h3 style='text-align: center;'>📹 الكاميرا المباشرة (سحابي)</h3>", unsafe_allow_html=True)
            
            RAW_URL = f"https://raw.githubusercontent.com/nasserab965-art/ajdabiya-control-system/main/live_camera.jpg?t={int(time.time())}"
            
            try:
                st.image(RAW_URL, use_container_width=True)
                st.success(f"🟢 متصل - آخر تحديث: {datetime.now().strftime('%H:%M:%S')}")
            except Exception as e:
                st.error(f"❌ خطأ في تحميل الصورة: {e}")

st.markdown("---")
st.markdown("## 📊 الفاقد فى كميات المياه بخزان اجدابيا")
if st.button("🏠 العودة للرئيسية", use_container_width=True, type="primary", key="back_bottom"):
    st.switch_page("app_main.py")
