import sys
import os

# هذا السطر يخبر بايثون بالرجوع خطوة واحدة للخلف (إلى المجلد الرئيسي حيث يوجد siggmra_module.py)
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

import streamlit as st
import sqlite3
import pandas as pd
import io
import base64
import zipfile
from datetime import datetime
from openpyxl.utils import column_index_from_string

# ═══════════════════════════════════════════════════════════
# 🛡️ حماية الصفحة
# ═══════════════════════════════════════════════════════════
if 'user_level' not in st.session_state or st.session_state.user_level == 0:
    st.error("⛔ غير مصرح لك بالدخول. يرجى تسجيل الدخول أولاً.")
    st.stop()

# صلاحية الخرائط (الجميع مسموح له بالدخول، ولكن الزائر سيكون للعرض فقط)
if st.session_state.user_level not in [1, 2, 3, 4, 5]:
    st.error("⛔ عذراً، حسابك لا يملك الصلاحية لعرض هذه الصفحة.")
    st.stop()

# هل المستخدم الحالي زائر؟ (لتفعيل وضع العرض فقط)
is_viewer_only = st.session_state.user_level == 5

# استيراد الدوال المشتركة من ملف shared.py
from shared import check_login, apply_common_css, back_to_home_button

try:
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

try:
    import folium
    from streamlit_folium import st_folium
    from pyproj import Transformer
    FOLIUM_AVAILABLE = True
except ImportError:
    FOLIUM_AVAILABLE = False

try:
    import siggmra_module as sgm
    SGM_AVAILABLE = True
except ImportError:
    SGM_AVAILABLE = False

# ═══════════════════════════════════════════════════════════
# 🚀 الإعداد الأولي
# ═══════════════════════════════════════════════════════════
st.set_page_config(page_title="الخطوط والمحطات", page_icon="🗺️", layout="wide")

# تطبيق التنسيقات المشتركة (RTL وغيره)
apply_common_css()

# ═══════════════════════════════════════════════════════════
# 🖼️ الإطار الجمالي للصفحة
# ═══════════════════════════════════════════════════════════
st.markdown("""
<style>
    [data-testid="stAppViewContainer"] {
        background-color: #f4f6f9;
    }
    .block-container {
        background-color: #ffffff;
        border: 2px solid #1f77b4;
        border-radius: 15px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.08);
        margin-top: 2rem !important;
        margin-bottom: 2rem !important;
        padding: 2rem !important;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
    .js-plotly-plot .plotly .xtick text,
    .js-plotly-plot .plotly .ytick text {
        font-size: 18px !important;
        font-weight: bold !important;
    }
    .js-plotly-plot .plotly .xaxis-title text,
    .js-plotly-plot .plotly .yaxis-title text {
        font-size: 20px !important;
        font-weight: bold !important;
    }
    .js-plotly-plot .plotly .legendtext {
        font-size: 18px !important;
        font-weight: bold !important;
    }
    .js-plotly-plot .plotly .modebar-btn {
        transform: scale(1.5) !important;
        margin: 5px !important;
    }
</style>
""", unsafe_allow_html=True)
# التحقق من تسجيل الدخول
check_login()

# ═══════════════════════════════════════════════════════════
# 🎨 CSS خاص بالأزرار فقط
# ═══════════════════════════════════════════════════════════
GLOBAL_BUTTON_CSS = """
<style>
    html, body, [class*="css"] { font-size: 22px !important; }
    h1 { font-size: 3rem !important; }
    h2 { font-size: 2.5rem !important; }
    h3 { font-size: 2rem !important; }
    h4 { font-size: 1.6rem !important; }
    .stButton > button, .stButton > button *, div[data-testid="stButton"] > button, div[data-testid="stButton"] > button * {
        font-size: 24px !important;
        font-weight: bold !important;
    }
    .stButton > button, div[data-testid="stButton"] > button {
        min-height: 55px !important;
        border-radius: 10px !important;
    }
    div[data-baseweb="select"] * { font-size: 20px !important; }
    details > summary { font-size: 22px !important; font-weight: bold !important; }
    div[data-testid="stDataFrame"] * { font-size: 18px !important; }
    div[data-testid="stNotification"] * { font-size: 20px !important; }
</style>
"""
st.markdown(GLOBAL_BUTTON_CSS, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# ❓ نافذة المساعدة باستخدام st.popover (بدون JS - مضمونة 100%)
# ═══════════════════════════════════════════════════════════
def render_help_popover():
    """زر مساعدة بنافذة منبثقة رسمية من Streamlit تعمل بضغطة واحدة."""

    st.markdown("""
    <style>
        div[data-testid="stPopover"] > div > button {
            background: #FFFFFF !important;
            border: 2px solid #4A90D9 !important;
            color: #1A5276 !important;
            font-weight: bold !important;
            font-family: Arial, sans-serif !important;
            border-radius: 8px !important;
            box-shadow: 0 2px 8px rgba(74,144,217,0.25) !important;
            width: 100% !important;
            min-height: 55px !important;
            font-size: 20px !important;
        }
        div[data-testid="stPopover"] > div > button:hover {
            background: #4A90D9 !important;
            color: #FFFFFF !important;
        }
        div[data-testid="stPopoverBody"] {
            background: linear-gradient(135deg, #0B1E3F 0%, #163A6B 100%) !important;
            border: 2px solid #4A90D9 !important;
            border-radius: 14px !important;
            padding: 25px !important;
            direction: rtl !important;
            text-align: right !important;
            font-family: Arial, sans-serif !important;
            box-shadow: 0 0 40px rgba(74,144,217,0.5) !important;
            max-width: 650px !important;
        }
        div[data-testid="stPopoverBody"] * {
            color: #E8F4FD !important;
            font-family: Arial, sans-serif !important;
        }
        div[data-testid="stPopoverBody"] h1,
        div[data-testid="stPopoverBody"] h2,
        div[data-testid="stPopoverBody"] h3 {
            color: #F9CA24 !important;
            border-bottom: 1px solid #4A90D9 !important;
            padding-bottom: 6px !important;
        }
        div[data-testid="stPopoverBody"] strong,
        div[data-testid="stPopoverBody"] b {
            color: #AFFF00 !important;
        }
        div[data-testid="stPopoverBody"] code {
            color: #AFFF00 !important;
            background: rgba(0,0,0,0.4) !important;
            padding: 2px 6px !important;
            border-radius: 4px !important;
        }
        div[data-testid="stPopoverBody"] li {
            font-size: 15px !important;
            line-height: 1.9 !important;
            color: #E8F4FD !important;
        }
    </style>
    """, unsafe_allow_html=True)

    with st.popover("❓ مساعدة", use_container_width=True):
        st.markdown("## ❓ دليل استخدام صفحة الخطوط والمحطات")

        st.markdown("""
### 1️⃣ الأزرار العلوية
- **🏠 العودة للرئيسية:** للرجوع إلى الصفحة الرئيسية للمنظومة.
- **❓ مساعدة:** لفتح هذه النافذة.

### 2️⃣ 📊 بيانات GMRALINES
- عند فتح الصفحة يتم تحميل البيانات تلقائياً من ملف `GMRALINES.xlsx` (أو `ALLINES.xlsx` كبديل).
- يظهر عدد الصفوف المحمّلة في شريط أخضر أعلى القسم.

### 3️⃣ 🗺️📊 خرائط الخطوط ورسوم GMRALINES
لكل خط من الخطوط الأربعة (`SSSA`، `SSAS`، `TBSA`، `TBAB`):
- **زر 🗺️ عرض [الخط]:** يفتح خريطة تفاعلية كاملة للخط مع:
  - مسار الخط مرسوم على الخريطة.
  - علامات بداية (🟢) ونهاية (🔴) الخط.
  - إمكانية تصفية الأنواع (MH / AV / PW / BO / ...).
  - خيار إضافة نقاط البداية/النهاية.
  - تصدير **KML** أو **KMZ** (موصى به لـ Google Earth).
  - تصدير **Excel** للنقاط.
  - زر **🌍 فتح Google Earth**.
  - جدول كامل بالنقاط داخل قائمة قابلة للفتح.
- **📊 الرسم البياني (GMR):** يعرض قراءات GMRALINES لكل خط:
  - المحور الأفقي: ثلاث خانات (مثل رقم المحطة - اسم المحطة - النوع).
  - المحور العمودي: قيمة GMRALINES.
  - **📋 عرض البيانات:** جدول بالقراءات + زر طباعة.
  - **📊 عرض مرتب تصاعدياً:** ترتيب القيم من الأقل إلى الأعلى.
  - **📥 تحميل الرسم HTML:** لحفظ الرسم كملف مستقل.
- للمستخدم **الزائر (مستوى 5):** الرسم يكون للعرض فقط (بدون أدوات تحكم تفاعلية).

### 4️⃣ 📍 مواقع غرف التحكم (Google Maps)
- شبكة أزرار ملونة لكل موقع (خزان التجميع والموازنة اجدابيا، خزان سرت النهائي، خزان بنغازي النهائي، حقل آبار السرير، حقل آبار تازربو، ...).
- عند النقر على أي زر يفتح الموقع مباشرة في Google Maps في تبويب جديد.
- يظهر تحت كل اسم إحداثيات الموقع (خط العرض، خط الطول).

### 5️⃣ 🖼️ زر الذهاب إلى معرض الصور
- زر أسفل الصفحة ينقلك مباشرة إلى صفحة **معرض الصور** (`Album`).

### 💡 نصائح عامة
- استخدم **عجلة الماوس** للتكبير/التصغير على الرسوم البيانية.
- **اسحب** الرسم البياني أفقياً للتنقل.
- زر **📷** في شريط الأدوات يحفظ الرسم كصورة PNG.
- عند فتح خريطة خط، تُخفى عناصر الصفحة الأخرى (ملء الشاشة) ويظهر زر **⬅️ رجوع** أعلى الخريطة.
- ملف `ALLINES.xlsx` يجب أن يكون بجانب `siggmra_module.py` لتعمل الخرائط.
        """)


# ═══════════════════════════════════════════════════════════
# 🏠 زر العودة للرئيسية + ❓ المساعدة (أعلى الصفحة)
# ═══════════════════════════════════════════════════════════
col1, col2, col_btns = st.columns([1, 2, 1.4])
with col_btns:
    btn_col1, btn_col2 = st.columns([2.4, 1])
    with btn_col1:
        if st.button("🏠 العودة للرئيسية", use_container_width=True, type="primary", key="back_top"):
            st.switch_page("app_main.py")
    with btn_col2:
        render_help_popover()

st.markdown("---")

# ═══════════════════════════════════════════════════════════
# ⭐⭐ دالة KMZ ⭐⭐
# ═══════════════════════════════════════════════════════════
def kml_to_kmz_bytes(kml_content: str, doc_name: str = "doc.kml") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(doc_name, kml_content.encode('utf-8'))
    return buf.getvalue()

# ═══════════════════════════════════════════════════════════
# 🖨️ دالة فتح نافذة الطباعة
# ═══════════════════════════════════════════════════════════
def open_print_window(df, title, rows_per_column=30):
    total_rows = len(df)
    if total_rows <= rows_per_column:
        num_columns_display = 1
        rows_per_column_actual = total_rows
    else:
        num_columns_display = (total_rows + rows_per_column - 1) // rows_per_column
        rows_per_column_actual = rows_per_column
    
    import re
    clean_title = re.sub(r'[^\w\s\-]', '', title).replace(' ', '_')
    html_parts = []
    
    html_parts.append(f"""
    <!DOCTYPE html><html dir="rtl"><head><meta charset="UTF-8"><title>{title}</title>
    <style>
        body {{ font-family: Arial, sans-serif; padding: 20px; }}
        h1 {{ text-align: center; color: #333; border-bottom: 3px solid #667eea; padding-bottom: 10px; }}
        .print-container {{ display: flex; flex-wrap: wrap; gap: 20px; direction: rtl; }}
        .print-column {{ flex: 1; min-width: 250px; max-width: 350px; border: 1px solid #ddd; border-radius: 8px; padding: 10px; background: #f9f9f9; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 10px; direction: rtl; }}
        th {{ background: #667eea; color: white; padding: 5px; border: 1px solid #ddd; text-align: center; }}
        td {{ padding: 4px; border: 1px solid #ddd; text-align: center; font-size: 9px; }}
        tr:nth-child(even) {{ background: #f2f2f2; }}
        .no-print {{ text-align: center; margin: 20px 0; }}
        .no-print button {{ padding: 12px 30px; background: #667eea; color: white; border: none; border-radius: 8px; font-size: 18px; cursor: pointer; }}
        @media print {{ .no-print {{ display: none !important; }} }}
    </style></head><body>
    <h1>🖨️ {title}</h1>
    <div class="no-print"><button onclick="window.print()">🖨️ طباعة</button></div>
    <hr><div class="print-container">
    """)
    
    for i in range(num_columns_display):
        start_idx = i * rows_per_column_actual
        end_idx = min((i + 1) * rows_per_column_actual, total_rows)
        if start_idx >= total_rows: break
        subset = df.iloc[start_idx:end_idx]
        
        html_parts.append(f'''
            <div class="print-column">
                <h3>📌 {start_idx + 1} - {end_idx}</h3>
                <table><thead><tr><th>م</th>
        ''')
        for col in subset.columns:
            html_parts.append(f"<th>{col}</th>")
        html_parts.append("</tr></thead><tbody>")
        
        for idx, (_, row) in enumerate(subset.iterrows()):
            html_parts.append(f"<tr><td>{start_idx + idx + 1}</td>")
            for col in subset.columns:
                val = str(row[col])[:22].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                html_parts.append(f"<td>{val}</td>")
            html_parts.append("</tr>")
        
        html_parts.append("</tbody></table></div>")
    
    html_parts.append("</div></body></html>")
    html_content = ''.join(html_parts)
    html_base64 = base64.b64encode(html_content.encode('utf-8')).decode('utf-8')
    
    st.markdown(f'''
    <div style="text-align: center; padding: 20px; direction: rtl; border: 2px solid #667eea; border-radius: 10px; background: #f8f9ff;">
        <p style="font-size: 18px;">📄 {title}</p>
        <p>📊 إجمالي الصفوف: <strong>{total_rows}</strong></p>
        <a href="data:text/html;base64,{html_base64}" download="{clean_title}.html" 
           style="display: inline-block; padding: 15px 40px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
           color: white; border-radius: 12px; font-size: 20px; text-decoration: none; font-weight: bold;">
            📥 تحميل ملف الطباعة
        </a>
    </div>
    ''', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════
# 📊 دالة إنشاء رسوم GMRALINES
# ═══════════════════════════════════════════════════════════
def create_gmr_chart(df, x_cols, y_col, title, chart_id, color='#667eea', sort_col=None, view_only=False):
    if not PLOTLY_AVAILABLE:
        st.error("❌ مكتبة Plotly غير مثبتة. الرجاء تشغيل: pip install plotly")
        return
    
    st.markdown(f'<div id="{chart_id}"></div>', unsafe_allow_html=True)
    st.markdown(f"<h4 style='margin: 5px 0;'>📊 {title}</h4>", unsafe_allow_html=True)
    
    try:
        try:
            x_idx = [column_index_from_string(c) - 1 for c in x_cols]
            y_idx = column_index_from_string(y_col) - 1
            
            if len(df.columns) <= max(x_idx + [y_idx]):
                st.warning(f"⚠️ الملف لا يحتوي على عدد كافٍ من الأعمدة. (الملف يحتوي على {len(df.columns)} عمود فقط).")
                return
                
            df_clean = pd.DataFrame()
            for i, idx in enumerate(x_idx):
                df_clean[f'X_{i}'] = df.iloc[:, idx]
            df_clean['Y_Val'] = df.iloc[:, y_idx]
            
            x_cols = [f'X_{i}' for i in range(len(x_idx))]
            y_col = 'Y_Val'

        except Exception as e:
            st.error(f"❌ خطأ في قراءة الأعمدة: {e}")
            return

        df_clean = df_clean.dropna(subset=x_cols + [y_col])
        if df_clean.empty:
            st.warning("⚠️ لا توجد بيانات كافية!")
            return
        
        def _shorten(v, max_len=12):
               s = str(v).strip()
               return s if len(s) <= max_len else s[:max_len] + '…'
        df_clean['X_Axis'] = (
        df_clean[x_cols[0]].astype(str).apply(_shorten) + ' - ' +
        df_clean[x_cols[1]].astype(str).apply(_shorten) + ' - ' +
        df_clean[x_cols[2]].astype(str).apply(_shorten)
        )
        df_clean[y_col] = pd.to_numeric(df_clean[y_col], errors='coerce')
        df_clean = df_clean.dropna(subset=[y_col])
        
        if df_clean.empty:
            st.warning("⚠️ لا توجد قيم رقمية صالحة!")
            return
        
        if len(df_clean) > 500:
            step = max(1, len(df_clean) // 500)
            df_clean = df_clean.iloc[::step]
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df_clean['X_Axis'], y=df_clean[y_col],
            mode='lines+markers', name=y_col,
            line=dict(color=color, width=3),
            marker=dict(size=6, color=color)
        ))
        
        fig.update_layout(
            title=None, xaxis_title='الموقع', yaxis_title='م.ف.م.س.ب',
            hovermode='x unified', height=380,
            plot_bgcolor='rgba(255,255,255,0.95)', paper_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=50, r=20, t=20, b=100)
        )
        fig.update_xaxes(
            showgrid=True, gridcolor='lightgray', tickangle=30,
            tickfont=dict(size=11, color="#0B450E", family="Arial Black, Helvetica, sans-serif"),
            nticks=60, tickmode='auto', ticklabelstep=2, automargin=True,
            showspikes=True, spikemode='across', spikesnap='cursor', spikecolor='gray', spikethickness=1, spikedash='dot',
        )
        fig.update_yaxes(showgrid=True, gridcolor='lightgray', tickfont=dict(size=12))
        
        if view_only:
            chart_config = {
                'displayModeBar': False,
                'staticPlot': True
            }
            fig.update_layout(
                showlegend=True,
                legend_itemclick=False, 
                legend_itemdoubleclick=False
            )
        else:
            chart_config = {
                'displayModeBar': True,
                'scrollZoom': True,
                'staticPlot': False
            }

        st.plotly_chart(fig, use_container_width=True, config=chart_config)
        
        with st.expander("📋 عرض البيانات"):
            display_df = df_clean[['X_Axis'] + [y_col]].rename(columns={'X_Axis': 'الموقع'}).reset_index(drop=True)
            display_df.index += 1
            st.dataframe(display_df, width="stretch", height=300)
            
            if st.button(f"🖨️ طباعة - {chart_id}", key=f"print_{chart_id}", width="stretch"):
                open_print_window(display_df, title)
        
        if sort_col is not None:
            with st.expander("📊 عرض مرتب تصاعدياً"):
                sorted_df = df_clean[['X_Axis'] + [y_col]].copy()
                sorted_df[y_col] = pd.to_numeric(sorted_df[y_col], errors='coerce')
                sorted_df = sorted_df.dropna().sort_values(by=y_col, ascending=True)
                sorted_df['الترتيب'] = range(1, len(sorted_df) + 1)
                sorted_df = sorted_df.rename(columns={'X_Axis': 'الموقع', y_col: 'القيمة'})
                sorted_df = sorted_df[['الترتيب', 'الموقع', 'القيمة']].reset_index(drop=True)
                
                st.dataframe(sorted_df, width="stretch", height=300)
                st.info(f"📊 أقل = **{sorted_df['القيمة'].min():.2f}** | أعلى = **{sorted_df['القيمة'].max():.2f}**")
                
                if st.button(f"🖨️ طباعة (مرتب) - {chart_id}", key=f"print_sorted_{chart_id}", width="stretch"):
                    open_print_window(sorted_df, f"{title} - مرتب")
        
        st.download_button(
            label="📥 تحميل الرسم HTML",
            data=fig.to_html(),
            file_name=f"{chart_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
            mime="text/html", width="stretch"
        )
        
    except Exception as e:
        st.error(f"❌ خطأ: {e}")
        import traceback
        st.code(traceback.format_exc())

if 'active_line_map' not in st.session_state:
    st.session_state.active_line_map = None

# ═══════════════════════════════════════════════════════════
# 🗺️ صفحة عرض خريطة الخط (ملء الشاشة)
# ═══════════════════════════════════════════════════════════
if st.session_state.active_line_map is not None:
    line_key = st.session_state.active_line_map
    cfg = sgm.LINES_CONFIG[line_key]

    if not FOLIUM_AVAILABLE:
        st.error("❌ مكتبات الخرائط (folium / streamlit-folium) غير مثبتة. الرجاء إضافتها إلى requirements.txt وإعادة التشغيل.")
        st.stop()

    st.markdown("""
    <style>
        section[data-testid="stSidebar"] { display: none !important; }
        header[data-testid="stHeader"] { display: none !important; }
        [data-testid="stToolbar"] { display: none !important; }
        [data-testid="collapsedControl"] { display: none !important; }
        footer { display: none !important; }
        .block-container {
            padding: 1rem !important;
            max-width: 100vw !important;
        }
    </style>
    """, unsafe_allow_html=True)

    col_top1, col_top2 = st.columns([4, 1])
    with col_top1:
        st.markdown(f"""
        <h2 style="color: #1A5276; margin: 0;">
            🗺️ خريطة {line_key} — {cfg['name']}
        </h2>
        """, unsafe_allow_html=True)
    with col_top2:
        if st.button("⬅️ رجوع", width='stretch', type="primary", key="back_from_line_map"):
            st.session_state.active_line_map = None
            st.rerun()

    st.markdown("---")

    with st.spinner(f"⏳ جاري تحميل نقاط {line_key}..."):
        try:
            result_df = sgm.project_line_points(
                line_key=line_key,
                allines_path="ALLINES.xlsx"
            )

            if result_df.empty:
                st.warning(f"⚠️ لا توجد نقاط للخط {line_key}")
            else:
                col_i1, col_i2, col_i3, col_i4 = st.columns(4)
                with col_i1:
                    st.metric("عدد النقاط", len(result_df))
                with col_i2:
                    st.metric("أول محطة", str(result_df['Station'].iloc[0]))
                with col_i3:
                    st.metric("آخر محطة", str(result_df['Station'].iloc[-1]))
                with col_i4:
                    st.metric("طول الخط",
                              f"{result_df['Distance_m'].max()/1000:.1f} كم")

                st.markdown("---")

                st.markdown("### ⚙️ خيارات التصدير")

                col_f1, col_f2 = st.columns([2, 1])
                with col_f1:
                    all_types = sorted(
                        result_df['Type'].astype(str).str.upper()
                        .str.extract(r'(AV|MH|PW|BO|TO|VA|TEE|FM|BV)')[0]
                        .dropna().unique().tolist()
                    )
                    selected_types = st.multiselect(
                        "🎯 اختر الأنواع للتصدير (اترك فارغاً = الكل):",
                        options=all_types,
                        default=[],
                        key=f"filter_types_{line_key}",
                        help="مثلاً: اختر MH فقط لعرض غرف التفتيش"
                    )

                with col_f2:
                    add_start_end = st.checkbox(
                        "⭐ إضافة نقاط البداية/النهاية",
                        value=True,
                        key=f"add_se_{line_key}"
                    )

                filter_types = selected_types if selected_types else None

                lat_min = result_df['Latitude'].min()
                lat_max = result_df['Latitude'].max()
                lon_min = result_df['Longitude'].min()
                lon_max = result_df['Longitude'].max()

                center_lat = (lat_min + lat_max) / 2
                center_lon = (lon_min + lon_max) / 2

                m = folium.Map(
                    location=[center_lat, center_lon],
                    zoom_start=8,
                    tiles='OpenStreetMap',
                    prefer_canvas=True
                )

                m.fit_bounds([
                    [lat_min - 0.05, lon_min - 0.05],
                    [lat_max + 0.05, lon_max + 0.05]
                ])

                try:
                    line_geom = sgm.load_line_from_kml(
                        cfg["kml_file"],
                        reverse=cfg.get("reverse_kml", False)
                    )
                    line_geom_simple = line_geom.simplify(0.001)

                    t_wgs = sgm.Transformer.from_crs(
                        "EPSG:32634", "EPSG:4326", always_xy=True
                    )
                    line_coords = [
                        t_wgs.transform(x, y)
                        for x, y in line_geom_simple.coords
                    ]

                    folium.PolyLine(
                        locations=[(lat, lon) for lon, lat in line_coords],
                        color=cfg.get('color', '#00008B'),
                        weight=4,
                        opacity=0.8,
                        tooltip=f"مسار {line_key}"
                    ).add_to(m)

                    if line_coords:
                        start_lon, start_lat = line_coords[0]
                        end_lon, end_lat = line_coords[-1]

                        folium.Marker(
                            [start_lat, start_lon],
                            popup=f"🟢 بداية {line_key}",
                            icon=folium.Icon(color='green', icon='play')
                        ).add_to(m)

                        folium.Marker(
                            [end_lat, end_lon],
                            popup=f"🔴 نهاية {line_key}",
                            icon=folium.Icon(color='red', icon='stop')
                        ).add_to(m)
                except Exception as e:
                    st.warning(f"⚠️ لم يتم رسم المسار: {e}")

                if len(result_df) > 0:
                    df_sorted = result_df.sort_values('Station_m').reset_index(drop=True)
                    first = df_sorted.iloc[0]
                    last = df_sorted.iloc[-1]

                    folium.Marker(
                        location=[first['Latitude'], first['Longitude']],
                        popup=folium.Popup(
                            f"<b>🟢 بداية {line_key}</b><br>"
                            f"المحطة: {first['Station']}<br>"
                            f"النوع: {first['Type']}<br>"
                            f"الموقع: {first['Distance_m']/1000:.3f} كم",
                            max_width=250
                        ),
                        tooltip=f"🟢 بداية — {first['Station']}",
                        icon=folium.Icon(color='green', icon='play', prefix='fa')
                    ).add_to(m)

                    folium.Marker(
                        location=[last['Latitude'], last['Longitude']],
                        popup=folium.Popup(
                            f"<b>🔴 نهاية {line_key}</b><br>"
                            f"المحطة: {last['Station']}<br>"
                            f"النوع: {last['Type']}<br>"
                            f"الموقع: {last['Distance_m']/1000:.3f} كم",
                            max_width=250
                        ),
                        tooltip=f"🔴 نهاية — {last['Station']}",
                        icon=folium.Icon(color='red', icon='stop', prefix='fa')
                    ).add_to(m)

                folium.LayerControl().add_to(m)

                st_folium(
                    m,
                    width=None,
                    height=650,
                    key=f"full_map_{line_key}",
                    returned_objects=[]
                )

                st.markdown("---")

                kml_content = sgm.build_kml_enhanced(
                    result_df,
                    line_key,
                    include_path=True,
                    filter_types=filter_types,
                    add_start_end=add_start_end
                )

                if kml_content is None:
                    st.warning("⚠️ لا توجد نقاط بعد التصفية — عدّل الفلتر")
                else:
                    col_dl1, col_dl2, col_dl3 = st.columns(3)

                    with col_dl1:
                        st.download_button(
                            "📥 تنزيل KML",
                            data=kml_content.encode('utf-8'),
                            file_name=f"{line_key}_full.kml",
                            mime="application/vnd.google-earth.kml+xml",
                            key=f"dl_kml_{line_key}",
                            width="stretch"
                        )

                    with col_dl2:
                        kmz_bytes = kml_to_kmz_bytes(
                            kml_content,
                            doc_name=f"{line_key}.kml"
                        )
                        st.download_button(
                            "📦 تنزيل KMZ (موصى به)",
                            data=kmz_bytes,
                            file_name=f"{line_key}_full.kmz",
                            mime="application/vnd.google-earth.kmz",
                            key=f"dl_kmz_{line_key}",
                            width="stretch"
                        )

                    with col_dl3:
                        output = io.BytesIO()
                        with pd.ExcelWriter(output, engine='openpyxl') as w:
                            result_df.to_excel(w, index=False)
                        st.download_button(
                            "📥 تنزيل Excel",
                            data=output.getvalue(),
                            file_name=f"{line_key}_points.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            key=f"dl_xlsx_{line_key}",
                            width="stretch"
                        )

                    st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)
                    
                    earth_url = "https://earth.google.com/web/"
                    
                    st.markdown(
                        f'<a href="{earth_url}" target="_blank" style="text-decoration:none;">'
                        '<button style="width:100%; padding:15px; '
                        'background:linear-gradient(135deg, #0F9D58 0%, #34A853 100%); '
                        'color:white; border:none; border-radius:8px; '
                        'font-size:22px; font-weight:bold; cursor:pointer; '
                        'box-shadow: 0 4px 10px rgba(15, 157, 88, 0.3);">'
                        '🌍 فتح Google Earth</button></a>',
                        unsafe_allow_html=True
                    )

                st.markdown("<div style='margin-top: 25px;'></div>", unsafe_allow_html=True)

                with st.expander("📊 عرض الجدول الكامل (Excel Style)"):
                    st.dataframe(result_df, width="stretch", height=400)
                    
                st.markdown("<div style='margin-bottom: 30px;'></div>", unsafe_allow_html=True)

        except FileNotFoundError as e:
            st.error(f"❌ ملف غير موجود: {e}")
            st.info(f"💡 تأكد من وجود `{cfg['kml_file']}` في مجلد التطبيق")
        except Exception as e:
            st.error(f"❌ خطأ: {e}")
            import traceback
            st.code(traceback.format_exc())

    st.stop()


# ═══════════════════════════════════════════════════════════
# 🏠 الصفحة الرئيسية
# ═══════════════════════════════════════════════════════════
st.title("🗺️ الخطوط والمحطات وخرائط Google")
st.markdown("---")

# ═══════════════════════════════════════════════════════════
# 📊 تحميل بيانات GMRALINES (مباشرة من الإكسيل)
# ═══════════════════════════════════════════════════════════
st.header("📊 بيانات GMRALINES")


@st.cache_data
def load_gmr():
    """تحميل بيانات GMRALINES من الإكسيل مباشرة"""
    try:
        excel_path = 'GMRALINES.xlsx'
        if not os.path.exists(excel_path):
            excel_path = 'ALLINES.xlsx'
            if not os.path.exists(excel_path):
                return None
                
        df = pd.read_excel(excel_path)
        df.columns = [str(c).strip() for c in df.columns]
        return None if df.empty else df
    except Exception:
        return None


df_gmr = load_gmr()
if df_gmr is not None:
    st.success(f"✅ تم تحميل {len(df_gmr)} صف")
else:
    st.warning("⚠️ لا توجد بيانات GMRALINES")

st.markdown("---")


# ═══════════════════════════════════════════════════════════
# 🗺️📊 خرائط الخطوط + رسوم GMRALINES (مدمجة)
# ═══════════════════════════════════════════════════════════
st.header("🗺️📊 خرائط الخطوط ورسوم GMRALINES")

LINE_TO_CHART = {
    'SSSA': {
        'x_cols': ['B', 'C', 'D'],
        'y_col': 'E',
        'title': 'منظومة السرير / سرت (S/S) - مقطع السرير / اجدابيا (S/A)',
        'color': '#00008B',
        'sort_col': 'E',
    },
    'SSAS': {
        'x_cols': ['H', 'I', 'J'],
        'y_col': 'K',
        'title': 'منظومة السرير / سرت (S/S) - مقطع اجدابيا / سرت (A/S)',
        'color': '#114E5C',
        'sort_col': 'K',
    },
    'TBSA': {
        'x_cols': ['N', 'O', 'P'],
        'y_col': 'Q',
        'title': 'منظومة تازربو / بنغازى (T/B) - مقطع السرير / اجدابيا (S/A)',
        'color': '#C0960E',
        'sort_col': 'Q',
    },
    'TBAB': {
        'x_cols': ['T', 'U', 'V'],
        'y_col': 'W',
        'title': 'منظومة تازربو / بنغازى (T/B) - مقطع اجدابيا / بنغازى (A/B)',
        'color': '#DDA0DD',
        'sort_col': 'W',
    },
}

if not SGM_AVAILABLE:
    st.error("❌ وحدة siggmra_module غير متوفرة — تحقق من وجود الملف")
else:
    lines_list = list(sgm.LINES_CONFIG.items())

    for line_key, cfg in lines_list:
        chart_cfg = LINE_TO_CHART.get(line_key)

        col_left, col_right = st.columns([1, 4], gap="medium")

        with col_left:
            st.markdown("<div style='margin-top: 35px;'></div>", unsafe_allow_html=True)
            if st.button(
                f"🗺️ عرض {line_key}",
                key=f"merged_show_map_{line_key}",
                use_container_width=True,
                type="primary"
            ):
                st.session_state.active_line_map = line_key
                st.rerun()

        with col_right:
            if df_gmr is not None and chart_cfg is not None:
                create_gmr_chart(
                    df_gmr,
                    x_cols=chart_cfg['x_cols'],
                    y_col=chart_cfg['y_col'],
                    title=chart_cfg['title'],
                    chart_id=f"gmr_chart_{line_key}",
                    color=chart_cfg['color'],
                    sort_col=chart_cfg['sort_col'],
                    view_only=is_viewer_only
                )
            elif df_gmr is None:
                st.warning("⚠️ لا توجد بيانات GMRALINES")

        st.markdown("---")
        
# ═══════════════════════════════════════════════════════════
# 📍 مواقع غرف التحكم
# ═══════════════════════════════════════════════════════════
st.header("📍 مواقع غرف التحكم - Google Maps")

locations = {
    "خزان التجميع و الموازنة اجدابيا": (30.582070, 20.349818),
    "خزان سرت النهائى": (31.163098, 16.681146),
    "خزان بنغازى النهائى": (31.729474, 20.266646),
    "حقل آبار السرير": (27.591483, 21.601081),
    "حقل آبار تازربو": (25.553332, 21.606476),
    "زر جديد (مثال)": (30.000000, 20.000000), 
}

locations_list = list(locations.items())
cols_per_row = 4 

for i in range(0, len(locations_list), cols_per_row):
    row_items = locations_list[i:i + cols_per_row]
    cols = st.columns(cols_per_row)
    for col, (name, (lat, lon)) in zip(cols, row_items):
        url = f"https://www.google.com/maps?q={lat},{lon}"
        with col:
            st.markdown(f"""
            <a href="{url}" target="_blank" style="text-decoration:none; display:block; margin-bottom: 10px;">
                <button style="width:100%; padding:8px 5px; 
                    background:linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                    color:white; border:none; border-radius:8px;
                    font-size:24px; font-weight:bold; cursor:pointer;
                    box-shadow:0 3px 8px rgba(245,87,108,0.4); text-align:center;
                    min-height:50px; line-height:1.2;">
                    <span style="font-size:14px;">📍</span> {name}
                    <span style="font-size:11px; opacity:0.9; display:block; margin-top:2px;">
                        ({lat:.4f}, {lon:.4f})
                    </span>
                </button>
            </a>
            """, unsafe_allow_html=True)
            
# ═══════════════════════════════════════════════════════════
# 🖼️ زر الانتقال لمعرض الصور
# ═══════════════════════════════════════════════════════════
st.markdown("---")
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    if st.button("🖼️ الذهاب إلى معرض الصور", width="stretch", type="primary", key="go_to_album"):
        st.switch_page("pages/4_🖼️_Album.py")

st.markdown("---")
