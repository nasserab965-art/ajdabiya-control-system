"""
الصفحة 1: التقرير اليومي + الكاميرات + قراءات الخطوط (نسخة ذكية مع الصلاحيات)
+ المقارنة السنوية (Year-over-Year)
+ نافذة مساعدة مخصصة (Overlay) تعمل بـ components.html - بدون ومضات
"""
import sys
import os
import platform
import time
import base64
from datetime import datetime, date, timedelta
from io import BytesIO
import streamlit as st
import streamlit.components.v1 as components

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
import requests
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from streamlit_autorefresh import st_autorefresh

from shared import check_login, apply_common_css, back_to_home_button, load_table

st.set_page_config(page_title="التقرير اليومي", page_icon="📋", layout="wide")
apply_common_css()

# ═══════════════════════════════════════════════════════════
# 🛑 إخفاء الشريط وتقليل المسافات العلوية + تكبير الأيقونات
# ═══════════════════════════════════════════════════════════
st.markdown("""
<style>
    header[data-testid="stHeader"] { display: none !important; }
    [data-testid="stToolbar"] { display: none !important; }
    [data-testid="stDecoration"] { display: none !important; }
    #MainMenu { visibility: hidden !important; }
    footer { visibility: hidden !important; }

    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 0rem !important;
    }

    div[data-testid="stTabs"] {
        margin-top: -10px !important;
    }

    .modebar-container {
        top: 15px !important;
        right: 15px !important;
    }

    .modebar-btn {
        padding: 10px !important;
        margin: 4px 2px !important;
    }

    .modebar-btn svg {
        width: 24px !important;
        height: 24px !important;
        transform: scale(1.3) !important;
    }

    .modebar-group {
        padding: 5px !important;
        margin-bottom: 12px !important;
    }

    .modebar {
        padding: 8px !important;
        border-radius: 8px !important;
    }
</style>
""", unsafe_allow_html=True)

is_local_network = platform.system() == "Windows"

NETWORK_PDF_PATH = r'\\CTRL-ROOM\ctsh\Daily_rep.pdf'
LOCAL_IMAGE_PATH = 'Daily_rep.png'
LOCAL_CAMERA_PATH = 'live_camera.jpg'
MAINJOB_PATH = 'mainjob.xlsx'

MAINJOB_SHEETS = [
    'my_job - 2025',
    'my_job2 - 2026',
    'my_job - 2027',
    'my_job - 2028',
    'my_job - 2029',
    'my_job - 2030',
]

MIN_DATE = '2025-01-01'

# ═══════════════════════════════════════════════════════════
# 🖼️ دوال معالجة الصور
# ═══════════════════════════════════════════════════════════
def optimize_image(image_path, max_width=2500):
    try:
        img = Image.open(image_path)
        if img.width > max_width:
            ratio = max_width / img.width
            new_size = (max_width, int(img.height * ratio))
            img = img.resize(new_size, Image.LANCZOS)
        img.save(image_path, optimize=True, quality=92)
    except Exception:
        pass

def add_timestamp_to_image(image_path):
    try:
        img = Image.open(image_path).convert("RGB")
        draw = ImageDraw.Draw(img)
        ts = datetime.now().strftime("%Y-%m-%d  %H:%M")
        x, y = 12, 12
        try:
            bbox = draw.textbbox((x, y), ts)
            draw.rectangle([bbox[0]-4, bbox[1]-4, bbox[2]+4, bbox[3]+4], fill=(255, 255, 255))
        except Exception:
            pass
        draw.text((x, y), ts, fill=(200, 0, 0))
        img.save(image_path, optimize=True, quality=92)
    except Exception:
        pass

def add_watermark_to_image(image_path, text="غرفة تحكم اجدابيا"):
    try:
        img = Image.open(image_path).convert("RGBA")
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        font_size = max(14, img.width // 60)
        font = None
        for fn in ["arial.ttf", "tahoma.ttf", "segoeui.ttf"]:
            try:
                font = ImageFont.truetype(fn, font_size)
                break
            except Exception:
                continue
        if font is None:
            font = ImageFont.load_default()
        try:
            bbox = draw.textbbox((0, 0), text, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        except Exception:
            tw, th = font_size * len(text) // 2, font_size
        margin = 15
        x = img.width - tw - margin
        y = img.height - th - margin
        pad = 6
        draw.rectangle([x - pad, y - pad, x + tw + pad, y + th + pad], fill=(255, 255, 255, 180))
        draw.text((x, y), text, fill=(180, 0, 0, 220), font=font)
        combined = Image.alpha_composite(img, overlay)
        combined.convert("RGB").save(image_path, optimize=True, quality=92)
    except Exception:
        pass

def is_valid_image(image_path):
    try:
        if not os.path.exists(image_path) or os.path.getsize(image_path) == 0:
            return False
        with Image.open(image_path) as img:
            img.verify()
        return True
    except Exception:
        try:
            os.remove(image_path)
        except Exception:
            pass
        return False

# ═══════════════════════════════════════════════════════════
# 🌟 دالة التحويل الذكية
# ═══════════════════════════════════════════════════════════
def convert_pdf_to_image():
    if not is_local_network:
        GITHUB_TOKEN = st.secrets.get("GITHUB_TOKEN", "")
        if not GITHUB_TOKEN:
            return False, "❌ لم يتم العثور على GITHUB_TOKEN في إعدادات Streamlit Cloud.", None
        try:
            headers = {"Authorization": f"token {GITHUB_TOKEN}"}
            url = f"https://api.github.com/repos/nasserab965-art/ajdabiya-control-system/contents/Daily_rep.pdf?t={int(time.time())}"
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                file_data = response.json()
                content_b64 = file_data.get("content")
                if content_b64:
                    pdf_bytes = base64.b64decode(content_b64)
                    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
                    page = doc[0]
                    mat = fitz.Matrix(3, 3)
                    pix = page.get_pixmap(matrix=mat, alpha=False)

                    unique_image_name = f"Daily_rep_{int(time.time())}.png"
                    pix.save(unique_image_name)
                    doc.close()

                    optimize_image(unique_image_name, max_width=2500)
                    add_timestamp_to_image(unique_image_name)
                    add_watermark_to_image(unique_image_name, text="غرفة تحكم اجدابيا")

                    return True, "✅ تم تحديث التقرير من GitHub بنجاح!", unique_image_name
                return False, "⚠️ ملف الـ PDF موجود في GitHub لكنه فارغ.", None
            return False, f"⚠️ فشل جلب الـ PDF من GitHub. كود الخطأ: {response.status_code}", None
        except Exception as e:
            return False, f"❌ حدث خطأ أثناء جلب الـ PDF: {e}", None
    else:
        if not os.path.exists(NETWORK_PDF_PATH):
            return False, f"❌ لا يمكن الوصول لملف الـ PDF في المسار:\n`{NETWORK_PDF_PATH}`", None
        try:
            doc = fitz.open(NETWORK_PDF_PATH)
            page = doc[0]
            mat = fitz.Matrix(3, 3)
            pix = page.get_pixmap(matrix=mat, alpha=False)

            unique_image_name = f"Daily_rep_{int(time.time())}.png"
            pix.save(unique_image_name)
            doc.close()

            optimize_image(unique_image_name, max_width=2500)
            add_timestamp_to_image(unique_image_name)
            add_watermark_to_image(unique_image_name, text="غرفة تحكم اجدابيا")

            return True, "✅ تم تحديث صورة التقرير من الشبكة بنجاح!", unique_image_name
        except Exception as e:
            return False, f"❌ خطأ أثناء التحويل: {e}", None

# ═══════════════════════════════════════════════════════════
# 🌟 تعريف الأعمدة
# ═══════════════════════════════════════════════════════════
DATE_COL_INDEX = 0
DATE_COL = 'DATE_INTERNAL'

VALUE_COLS = {
    'COL_SS':  {'label': 'S/S TOT AJD',    'color': '#F9CA24', 'index': 14, 'name': 'S/S TOT'},
    'COL_TB':  {'label': 'T/B TOT AJD',    'color': '#AFFF00', 'index': 16, 'name': 'T/B TOT'},
    'COL_AB':  {'label': 'A/B TOT AJD',    'color': '#4A90D9', 'index': 20, 'name': 'A/B TOT'},
    'COL_AS':  {'label': 'A/S TOT AJD',    'color': '#FF6B6B', 'index': 21, 'name': 'A/S TOT'},
    'COL_LOS': {'label': 'AJD_LOSES',      'color': '#FFFB6B', 'index': 29, 'name': 'AJD_LOSES'},
    'COL_RES': {'label': 'RES. LEVEL AJD', 'color': '#FFFFFF', 'index': 24, 'name': 'RES. LEVEL'},
}

YEAR_COLORS = {
    2025: '#4A90D9',
    2026: '#AFFF00',
    2027: '#F9CA24',
    2028: '#FF6B6B',
    2029: '#B084FF',
    2030: '#00E5FF',
}

@st.cache_data(ttl=10, show_spinner=False)
def load_tank_data(path, sheet_names):
    if isinstance(sheet_names, str):
        sheet_names = [sheet_names]

    frames = []
    info_lines = []
    loaded_sheets = []

    for sheet in sheet_names:
        try:
            raw = pd.read_excel(path, sheet_name=sheet, header=None)

            if raw.empty:
                info_lines.append(f"ℹ️ شيت '{sheet}': فارغ → تم التخطي")
                continue

            data = pd.DataFrame()
            data[DATE_COL] = pd.to_datetime(raw.iloc[:, DATE_COL_INDEX], errors='coerce')

            for key, meta in VALUE_COLS.items():
                col_found = False

                if not raw.empty:
                    header_row = raw.iloc[0].astype(str).str.upper().str.strip()
                    matched_cols = [i for i, val in enumerate(header_row) if meta['name'].upper() in val]
                    if matched_cols:
                        data[key] = pd.to_numeric(raw.iloc[:, matched_cols[0]], errors='coerce')
                        col_found = True

                if not col_found and raw.shape[1] > meta['index']:
                    data[key] = pd.to_numeric(raw.iloc[:, meta['index']], errors='coerce')
                    col_found = True

                if not col_found:
                    data[key] = np.nan

            data = data.dropna(subset=[DATE_COL])
            data = data.dropna(how='all', subset=list(VALUE_COLS.keys()))

            if data.empty:
                info_lines.append(f"ℹ️ شيت '{sheet}': لا توجد قراءات رقمية صالحة → تم التخطي")
                continue

            data['_sheet'] = sheet
            frames.append(data)
            loaded_sheets.append(f"{sheet} ({len(data)})")

        except ValueError:
            info_lines.append(f"⚠️ شيت '{sheet}': غير موجود في الملف")
        except Exception as e:
            info_lines.append(f"❌ شيت '{sheet}': {e}")

    if not frames:
        return None, "❌ لم يتم تحميل أي شيت.\n" + "\n".join(info_lines)

    combined = pd.concat(frames, ignore_index=True)
    combined = combined[combined[DATE_COL] >= pd.to_datetime(MIN_DATE)]

    if combined.empty:
        return None, f"ℹ️ لا توجد بيانات بعد تاريخ {MIN_DATE}."

    combined = (combined
                .sort_values([DATE_COL, '_sheet'])
                .drop_duplicates(subset=[DATE_COL], keep='last')
                .drop(columns=['_sheet'])
                .sort_values(DATE_COL)
                .reset_index(drop=True))

    header = f"✅ تم تحميل {len(combined)} صف من: " + " | ".join(loaded_sheets)
    msg = header + ("\n" + "\n".join(info_lines) if info_lines else "")

    return combined, msg

def plot_tank_data(df, chart_type='lines+markers', year_label=''):
    fig = go.Figure()
    for col, meta in VALUE_COLS.items():
        if col in df.columns and df[col].notna().any():
            if chart_type == 'bar':
                fig.add_trace(go.Bar(
                    x=df[DATE_COL], y=df[col], name=meta['label'],
                    marker=dict(color=meta['color']),
                    hovertemplate=f"<b>{meta['label']}</b><br>التاريخ: %{{x|%Y-%m-%d}}<br>القيمة: %{{y:,.2f}}<extra></extra>",
                ))
            else:
                fig.add_trace(go.Scatter(
                    x=df[DATE_COL], y=df[col], mode=chart_type, name=meta['label'],
                    line=dict(color=meta['color'], width=2.5),
                    marker=dict(size=6, color=meta['color']),
                    hovertemplate=f"<b>{meta['label']}</b><br>التاريخ: %{{x|%Y-%m-%d}}<br>القيمة: %{{y:,.2f}}<extra></extra>",
                ))

    barmode = 'group' if chart_type == 'bar' else None
    title_text = f'📊 قراءات الخطوط - {year_label}' if year_label else '📊 قراءات الخطوط'

    fig.update_layout(
        title=dict(text=title_text, font=dict(size=24, color='#F9CA24', family='Arial'), x=0.5, xanchor='center'),
        paper_bgcolor='#0B1E3F', plot_bgcolor='#163A6B',
        font=dict(color='#E8F4FD', size=14, family='Arial'),
        xaxis=dict(title='📅 التاريخ', gridcolor='rgba(74, 144, 217, 0.25)', showline=True, linecolor='#4A90D9', linewidth=2, tickformat='%Y-%m-%d'),
        yaxis=dict(title='📈 القراءة', gridcolor='rgba(74, 144, 217, 0.25)', showline=True, linecolor='#4A90D9', linewidth=2, tickformat=',.0f'),
        hovermode='x unified', barmode=barmode,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5, bgcolor='rgba(11, 30, 63, 0.9)', bordercolor='#4A90D9', borderwidth=2, font=dict(size=14, color='#FFFFFF')),
        margin=dict(l=70, r=30, t=100, b=70), height=550, dragmode='pan',
        modebar=dict(
            orientation='v',
            bgcolor='rgba(11, 30, 63, 0.7)',
            color='#FFFFFF',
            activecolor='#F9CA24'
        )
    )
    return fig

# ═══════════════════════════════════════════════════════════
# 📅 دوال المقارنة السنوية (Year-over-Year)
# ═══════════════════════════════════════════════════════════
def plot_yoy(df, column_key, value_cols_meta, chart_mode='lines+markers'):
    meta  = value_cols_meta[column_key]
    label = meta['label']

    d = df[['DATE_INTERNAL', column_key]].dropna().copy()
    d['year']  = d['DATE_INTERNAL'].dt.year
    d['month'] = d['DATE_INTERNAL'].dt.month
    d['day']   = d['DATE_INTERNAL'].dt.day

    d['mmdd'] = pd.to_datetime(
        dict(year=2024, month=d['month'], day=d['day']), errors='coerce'
    )
    d = d.dropna(subset=['mmdd'])

    fig = go.Figure()

    for year in sorted(d['year'].unique()):
        sub = d[d['year'] == year].sort_values('mmdd')
        if sub.empty:
            continue

        color = YEAR_COLORS.get(year, '#FFFFFF')

        if chart_mode == 'bar':
            fig.add_trace(go.Bar(
                x=sub['mmdd'], y=sub[column_key],
                name=str(year),
                marker=dict(color=color, opacity=0.75),
                hovertemplate=(
                    f"<b>{label} — {year}</b><br>"
                    "التاريخ: %{x|%d %b}<br>"
                    "القيمة: %{y:,.2f}<extra></extra>"
                ),
            ))
        else:
            fig.add_trace(go.Scatter(
                x=sub['mmdd'], y=sub[column_key],
                mode=chart_mode,
                name=str(year),
                line=dict(color=color, width=2.5),
                marker=dict(size=5, color=color),
                hovertemplate=(
                    f"<b>{label} — {year}</b><br>"
                    "التاريخ: %{x|%d %b}<br>"
                    "القيمة: %{y:,.2f}<extra></extra>"
                ),
            ))

    fig.update_layout(
        title=dict(
            text=f"📊 مقارنة سنوية (YoY) — {label}",
            font=dict(size=22, color='#F9CA24', family='Arial'),
            x=0.5, xanchor='center',
        ),
        paper_bgcolor='#0B1E3F',
        plot_bgcolor='#163A6B',
        font=dict(color='#E8F4FD', size=13, family='Arial'),
        xaxis=dict(
            title='📅 الشهر',
            tickformat='%b',
            dtick='M1',
            gridcolor='rgba(74,144,217,0.25)',
            showline=True, linecolor='#4A90D9', linewidth=2,
        ),
        yaxis=dict(
            title='📈 القراءة',
            gridcolor='rgba(74,144,217,0.25)',
            showline=True, linecolor='#4A90D9', linewidth=2,
            tickformat=',.0f',
        ),
        hovermode='x unified',
        barmode='group' if chart_mode == 'bar' else None,
        legend=dict(
            orientation='h', yanchor='bottom', y=1.02,
            xanchor='center', x=0.5,
            bgcolor='rgba(11,30,63,0.9)',
            bordercolor='#4A90D9', borderwidth=2,
            font=dict(size=14, color='#FFFFFF'),
            title='السنة',
        ),
        margin=dict(l=70, r=30, t=100, b=70),
        height=560,
        dragmode='pan',
        modebar=dict(
            orientation='v',
            bgcolor='rgba(11, 30, 63, 0.7)',
            color='#FFFFFF',
            activecolor='#F9CA24'
        ),
    )
    return fig

def yoy_summary_table(df, column_key, value_cols_meta):
    label = value_cols_meta[column_key]['label']
    d = df[['DATE_INTERNAL', column_key]].dropna().copy()
    d['year'] = d['DATE_INTERNAL'].dt.year

    rows = []
    for year, g in d.groupby('year'):
        s = g[column_key]
        rows.append({
            'السنة': int(year),
            'عدد القراءات': len(s),
            'المتوسط': s.mean(),
            'الإجمالي': s.sum(),
            'الأعلى': s.max(),
            'الأدنى': s.min(),
            'الانحراف المعياري': s.std(),
        })

    tbl = pd.DataFrame(rows).sort_values('السنة').reset_index(drop=True)

    if len(tbl) > 1:
        tbl['التغير % عن السابق'] = (
            tbl['المتوسط'].pct_change() * 100
        ).round(2)
    else:
        tbl['التغير % عن السابق'] = None

    return tbl, label

def render_tank_stats(df):
    valid_items = []
    for col, meta in VALUE_COLS.items():
        if col not in df.columns:
            continue
        series = df[col].dropna()
        if series.empty:
            continue
        valid_items.append((col, meta, series))

    if not valid_items:
        st.info("ℹ️ لا توجد بيانات كافية لعرض الإحصائيات في الفترة المحددة.")
        return

    stat_cols = st.columns(len(valid_items))
    for idx, (col, meta, series) in enumerate(valid_items):
        last_val = series.iloc[-1]
        prev_val = series.iloc[-2] if len(series) > 1 else last_val
        delta = last_val - prev_val
        total_sum = series.sum()

        if delta > 0:
            delta_color = '#AFFF00'; delta_icon = '▲'
        elif delta < 0:
            delta_color = '#FF6B6B'; delta_icon = '▼'
        else:
            delta_color = '#E8F4FD'; delta_icon = '●'

        with stat_cols[idx]:
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #0B1E3F 0%, #163A6B 100%); border-radius: 12px; padding: 20px 15px; border-right: 5px solid {meta['color']}; direction: rtl; text-align: center; min-height: 280px; box-shadow: 0 0 15px rgba(74, 144, 217, 0.2);">
                <div style="color: {meta['color']}; font-size: 18px; font-weight: bold; margin-bottom: 12px; padding-bottom: 8px; border-bottom: 1px solid #4A90D9;">
                    🛢️ خط {meta['label']}
                </div>
                <div style="color: #FFFFFF; font-size: 28px; font-weight: bold; margin: 10px 0;">
                    {last_val:,.2f}
                </div>
                <div style="color: #AFFF00; font-size: 14px; margin-bottom: 8px;">
                    ⏱️ آخر قراءة
                </div>
                <div style="color: {delta_color}; font-size: 16px; font-weight: bold; margin-bottom: 15px; background: rgba(0,0,0,0.2); border-radius: 6px; padding: 6px 10px; display: inline-block;">
                    {delta_icon} {abs(delta):,.2f} عن الأمس
                </div>
                <div style="color: #E8F4FD; font-size: 16px; line-height: 2; text-align: right; padding: 0 10px;">
                    📊 <b>المتوسط:</b> {series.mean():,.2f}<br>
                    📈 <b>الأعلى:</b> {series.max():,.2f}<br>
                    📉 <b>الأدنى:</b> {series.min():,.2f}
                </div>
            """, unsafe_allow_html=True)

            if col != 'COL_RES':
                st.markdown(f"""
                <div style="color: #FFFFFF; font-size: 20px; font-weight: bold; margin-top: 15px; background-color: #1E5A96; border-radius: 8px; padding: 8px;">
                    الإجمالي: <span style="color: {meta['color']}; font-size: 22px;">{total_sum:,.2f}</span>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
# ❓ نافذة المساعدة (Overlay) - الحل المضمون بـ components.html
# ═══════════════════════════════════════════════════════════
def render_help_overlay():
    """
    نافذة مساعدة تعمل بـ HTML/CSS/JS خالص.
    - CSS و HTML النافذة تُعرض عبر st.markdown.
    - تعريف دوال JS يتم عبر components.html لأن st.markdown يفلتر <script>.
    """
    # 1) CSS النافذة
    st.markdown("""
    <style>
        .help-overlay-bg {
            display: none;
            position: fixed;
            inset: 0;
            background: rgba(0, 0, 0, 0.65);
            z-index: 999999;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        .help-overlay-bg.open { display: flex; }

        .help-overlay-box {
            background: linear-gradient(135deg, #0B1E3F 0%, #163A6B 100%);
            border: 2px solid #4A90D9;
            border-radius: 18px;
            max-width: 850px;
            width: 100%;
            max-height: 85vh;
            overflow-y: auto;
            padding: 30px 35px;
            direction: rtl;
            text-align: right;
            font-family: Arial, sans-serif;
            box-shadow: 0 0 60px rgba(74, 144, 217, 0.5);
            position: relative;
            color: #E8F4FD;
        }
        .help-overlay-box h2 {
            color: #F9CA24;
            font-size: 26px;
            margin: 0 0 20px 0;
            border-bottom: 2px solid #4A90D9;
            padding-bottom: 12px;
        }
        .help-overlay-box h3 {
            color: #F9CA24;
            font-size: 19px;
            margin: 22px 0 8px 0;
            border-bottom: 1px solid #4A90D9;
            padding-bottom: 6px;
        }
        .help-overlay-box ul {
            list-style: none;
            padding-right: 0;
            margin: 8px 0;
        }
        .help-overlay-box ul li {
            color: #E8F4FD;
            font-size: 16px;
            line-height: 2;
            padding-right: 22px;
            position: relative;
        }
        .help-overlay-box ul li::before {
            content: "•";
            color: #F9CA24;
            font-weight: bold;
            position: absolute;
            right: 0;
            font-size: 20px;
        }
        .help-overlay-box b, .help-overlay-box strong { color: #AFFF00; }
        .help-overlay-box code {
            color: #AFFF00;
            background: rgba(0, 0, 0, 0.4);
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 14px;
        }

        .help-close-btn {
            position: absolute;
            top: 15px;
            left: 20px;
            background: #FF6B6B;
            color: #FFFFFF;
            border: none;
            width: 38px;
            height: 38px;
            border-radius: 50%;
            font-size: 20px;
            font-weight: bold;
            cursor: pointer;
            box-shadow: 0 4px 12px rgba(255, 107, 107, 0.5);
            transition: transform 0.2s;
        }
        .help-close-btn:hover { transform: scale(1.15); }

        .help-footer-btn {
            display: block;
            margin: 25px auto 0 auto;
            padding: 12px 40px;
            background: linear-gradient(135deg, #AFFF00 0%, #4A90D9 100%);
            color: #0B1E3F;
            font-weight: bold;
            font-size: 16px;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            box-shadow: 0 4px 15px rgba(175, 255, 0, 0.4);
            transition: transform 0.2s;
        }
        .help-footer-btn:hover { transform: scale(1.05); }

        .help-top-btn {
            cursor: pointer;
            background: #FFFFFF;
            border: 2px solid #4A90D9;
            border-radius: 8px;
            text-align: center;
            padding: 12px;
            font-weight: bold;
            color: #1A5276;
            font-family: Arial, sans-serif;
            box-shadow: 0 2px 8px rgba(74, 144, 217, 0.25);
            transition: all 0.2s;
            user-select: none;
        }
        .help-top-btn:hover {
            background: #4A90D9;
            color: #FFFFFF;
            transform: scale(1.03);
        }
    </style>
    """, unsafe_allow_html=True)

    # 2) تعريف دوال JS عبر components.html (لأن st.markdown يفلتر <script>)
    components.html("""
    <script>
        try {
            var parentWin = window.parent;
            parentWin.openHelp = function() {
                var bg = parentWin.document.getElementById('help-overlay-bg');
                if (bg) bg.classList.add('open');
            };
            parentWin.closeHelp = function() {
                var bg = parentWin.document.getElementById('help-overlay-bg');
                if (bg) bg.classList.remove('open');
            };
            setTimeout(function() {
                var bg = parentWin.document.getElementById('help-overlay-bg');
                if (bg) {
                    bg.addEventListener('click', function(e) {
                        if (e.target === bg) bg.classList.remove('open');
                    });
                }
                parentWin.document.addEventListener('keydown', function(e) {
                    if (e.key === 'Escape') {
                        var b = parentWin.document.getElementById('help-overlay-bg');
                        if (b) b.classList.remove('open');
                    }
                });
            }, 300);
        } catch(err) {
            console.error('Help script error:', err);
        }
    </script>
    """, height=0)

    # 3) HTML النافذة المنبثقة (مخفية افتراضياً)
    st.markdown("""
    <div class="help-overlay-bg" id="help-overlay-bg">
        <div class="help-overlay-box">
            <button class="help-close-btn" onclick="window.closeHelp()">✕</button>

            <h2>❓ دليل استخدام الصفحة</h2>

            <h3>📋 التقرير اليومي</h3>
            <ul>
                <li>يتم جلب التقرير تلقائياً من ملف <code>Daily_rep.pdf</code> وتحويله إلى صورة.</li>
                <li>استخدم زر <b>🔄 إعادة توليد التقرير</b> لتحديث الصورة يدوياً.</li>
                <li>استخدم شريط <b>🔍 حجم العرض</b> لتكبير/تصغير الصورة.</li>
                <li>يمكنك تحميل الصورة بصيغة PNG عبر زر <b>🖼️ تحميل الصورة</b>.</li>
            </ul>

            <h3>📊 قراءات الخطوط</h3>
            <ul>
                <li><b>🎨 نوع الرسم:</b> اختر بين خطي، خط فقط، أو أعمدة.</li>
                <li><b>📅 الفترة:</b> حدد نطاق التاريخ المطلوب عرضه.</li>
                <li><b>📊 إحصائيات:</b> فعّل/عطّل عرض بطاقات الإحصائيات السريعة.</li>
                <li><b>📋 جدول القراءات:</b> افتح القائمة لعرض الجدول وتحميله CSV/Excel.</li>
            </ul>

            <h3>📅 المقارنة السنوية (YoY)</h3>
            <ul>
                <li>اختر الخط من القائمة المنسدلة <b>🛢️ اختر الخط</b>.</li>
                <li>اختر نوع الرسم (خطي / أعمدة).</li>
                <li>يقارن القراءات عبر السنوات على نفس المحور الزمني (يناير → ديسمبر).</li>
                <li>يمكنك تحميل جدول الملخص السنوي بصيغة CSV.</li>
            </ul>

            <h3>📹 الكاميرا المباشرة</h3>
            <ul>
                <li>تظهر فقط للمستخدمين بصلاحية <b>مستوى 1</b>.</li>
                <li>يتم تحديث الصورة تلقائياً كل 10-20 ثانية.</li>
                <li>في السحابة يتم جلب الصورة من GitHub.</li>
            </ul>

            <h3>💡 نصائح عامة</h3>
            <ul>
                <li>استخدم <b>🖱️ عجلة الماوس</b> للتكبير/التصغير على الرسوم البيانية.</li>
                <li>اسحب الرسم البياني <b>بالماوس</b> للتنقل أفقياً.</li>
                <li>زر <b>📷</b> في شريط الأدوات يحفظ الرسم كصورة PNG.</li>
                <li>بعض الأزرار تتطلب صلاحيات معينة حسب مستوى حسابك.</li>
            </ul>

            <button class="help-footer-btn" onclick="window.closeHelp()">
                ✅ فهمت، إغلاق
            </button>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
# ❓ استدعاء نافذة المساعدة أولاً (قبل الأزرار)
# ═══════════════════════════════════════════════════════════
render_help_overlay()


# ═══════════════════════════════════════════════════════════
# 🎯 العنوان + الأزرار العلوية
# ═══════════════════════════════════════════════════════════
col_title, col_btns = st.columns([3, 1.4])

with col_title:
    st.markdown("""
    <h2 style='margin: 0; padding-top: 8px; font-family: Arial; font-size: 24px; color: #1A5276;'>
        📋 التقرير اليومي + 📹 المباشر
    </h2>
    """, unsafe_allow_html=True)

with col_btns:
    btn_col1, btn_col2 = st.columns([2.4, 1])
    with btn_col1:
        if st.button("🏠 العودة للرئيسية", use_container_width=True, type="primary", key="back_top"):
            st.switch_page("app_main.py")
    with btn_col2:
        st.markdown("""
        <div class="help-top-btn"
             onclick="window.openHelp()"
             title="دليل استخدام الصفحة">
            ❓ مساعدة
        </div>
        """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
# 🎯 بناء التبويبات بناءً على الصلاحيات
# ═══════════════════════════════════════════════════════════
can_view_camera = st.session_state.user_level in [1]

if can_view_camera:
    tab1, tab2 = st.tabs(["📋 التقرير اليومي", "📹 المباشر | لقطة كل 30 ثانية"])
else:
    tab1, = st.tabs(["📋 التقرير اليومي"])

with tab1:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #0B1E3F 0%, #163A6B 50%, #1E5A96 100%); border-radius: 22px; padding: 45px 50px; margin: 20px 0 30px 0; border: 2px solid #4A90D9; box-shadow: 0 0 25px rgba(74, 144, 217, 0.35), 0 0 70px rgba(74, 144, 217, 0.15), inset 0 0 50px rgba(74, 144, 217, 0.08); direction: rtl; text-align: center;">
        <h1 style="color: #F9CA24; font-size: 48px; margin: 0 0 25px 0; text-shadow: 2px 2px 10px rgba(0,0,0,0.5); font-weight: bold; font-family: Arial, sans-serif;">🌟 مشروع النهر الصناعى - المرحلة الأولى 🌟</h1>
        <h2 style="color: #FFFFFF; font-size: 38px; margin: 0 0 35px 0; text-shadow: 1px 1px 5px rgba(0,0,0,0.5); font-weight: bold; font-family: Arial, sans-serif;">📍 غرفة تحكم اجدابيا</h2>
        <p style="font-size: 28px; color: #E8F4FD; line-height: 2.3; margin: 0 auto; font-weight: 400; font-family: Arial, sans-serif; max-width: 1100px;">
            <strong style="color: #AFFF00; font-size: 32px;">بمشيئة الله وفضله</strong>
            في هذا المشروع الضخم
            <strong style="color: #F9CA24; font-size: 30px;">( مشروع النهر الصناعى - المرحلة الأولى )</strong>،
            " فأنا <strong style="color: #F9CA24; font-size: 30px;">( موقع خزان التجميع والموازنة - اجدابيا )</strong>
            <strong style="color: #AFFF00; font-size: 28px;">
            النقطة التي تتلاقى فيها كل الإمدادات، والعين التي ترى أول خيط من خلل في شبكة التوزيع.
            مكاني ليس مجرد موقع عمل، بل هو غرفة التحكم التي تبدأ منها رحلة استقرار المياه،
            وتنتهي إليها أي إشارة خطر.
            </strong>"
        </p>
        <p style="font-size: 26px; color: #FFFFFF; margin: 35px 0 0 0; font-style: italic; text-shadow: 1px 1px 4px rgba(0,0,0,0.4); font-family: Arial, sans-serif;"><strong> ❤️ مثلما يعكس نبض القلب صحة الجسد، تعكس قراءاتي صحة شبكة توزيع المياه بأكملها ❤️ </strong></p>
        <p style="text-align: left; color: #F9CA24; font-size: 24px; margin: 30px 0 0 0; font-weight: bold; font-family: Arial, sans-serif;">✍️ م. ناصر</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div style="background: rgba(74, 144, 217, 0.1); border-right: 4px solid #4A90D9; border-radius: 8px; padding: 12px 20px; margin-bottom: 15px; direction: rtl; font-family: Arial, sans-serif;">
        <span style="color: #4A90D9; font-size: 16px; font-weight: bold;">📡 المصدر:</span>
        <code style="color: #AFFF00; font-size: 15px; background: rgba(0,0,0,0.3); padding: 2px 8px; border-radius: 4px; margin-right: 10px;">{NETWORK_PDF_PATH}</code>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### 📋 التقرير اليومي - Daily_rep")

    current_img_path = None

    if is_local_network:
        if not os.path.exists(LOCAL_IMAGE_PATH) or (os.path.exists(NETWORK_PDF_PATH) and os.path.getmtime(NETWORK_PDF_PATH) > os.path.getmtime(LOCAL_IMAGE_PATH)):
            with st.spinner('🔄 تم اكتشاف تحديث جديد، جاري التحديث...'):
                ok, msg, img_path = convert_pdf_to_image()
                if ok:
                    current_img_path = img_path
        else:
            current_img_path = LOCAL_IMAGE_PATH
    else:
        with st.spinner('🔄 جاري جلب أحدث تقرير من السحابة...'):
            ok, msg, img_path = convert_pdf_to_image()
            if ok:
                current_img_path = img_path

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("🔄 إعادة توليد التقرير", use_container_width=True, type="primary"):
            with st.spinner('⏳ جاري التحويل...'):
                ok, msg, img_path = convert_pdf_to_image()
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with col2:
        if current_img_path and os.path.exists(current_img_path):
            mtime = datetime.fromtimestamp(os.path.getmtime(current_img_path))
            st.info(f"📅 آخر تحديث للصورة: {mtime.strftime('%Y-%m-%d %H:%M')}")

    st.markdown("---")

    if current_img_path and os.path.exists(current_img_path):
        try:
            img_width = st.slider("🔍 حجم العرض:", 600, 2500, 2200, 100, key="img_w")
            st.image(current_img_path, width=img_width)

            with open(current_img_path, "rb") as f:
                st.download_button(
                    "🖼️ تحميل الصورة PNG", data=f.read(),
                    file_name=f'Daily_rep_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png',
                    mime='image/png', use_container_width=True
                )
        except Exception as e:
            st.error(f"❌ حدث خطأ أثناء قراءة الصورة: {e}. جاري محاولة إعادة توليدها...")
            if os.path.exists(current_img_path):
                os.remove(current_img_path)
            convert_pdf_to_image()
            st.rerun()
    else:
        st.warning("⏳ جاري تحضير التقرير... اضغط زر إعادة التوليد")

    st.markdown("---")
    st.markdown("## 📊 قراءات الخطوط - 2026 فما بعد")

    df_tank, load_info = load_tank_data(MAINJOB_PATH, MAINJOB_SHEETS)

    if df_tank is None or df_tank.empty:
        st.warning(load_info)
    else:
        st.caption(load_info)

        with st.expander("🔍 فحص أعمدة الإكسل (للمراجعة فقط)"):
            try:
                _raw = pd.read_excel(MAINJOB_PATH, sheet_name=MAINJOB_SHEETS[0], header=None, nrows=8)
                st.write(f"**عدد الأعمدة:** {_raw.shape[1]}")
                st.dataframe(_raw, use_container_width=True)
                st.caption("تأكد من أرقام `index` في `VALUE_COLS` إن اختلف الترتيب.")
            except Exception as _e:
                st.info(f"تعذر قراءة الشيت للمراجعة: {_e}")

        ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([2, 2, 1])

        with ctrl_col1:
            chart_type_map = {'📈 خطي + نقاط': 'lines+markers', '📉 خط فقط': 'lines', '📊 أعمدة': 'bar'}
            selected_label = st.radio("🎨 نوع الرسم:", options=list(chart_type_map.keys()), index=0, horizontal=True, key="chart_type_selector")
            chart_type = chart_type_map[selected_label]

        with ctrl_col2:
            min_date = df_tank[DATE_COL].min().date()
            max_available_date = df_tank[DATE_COL].max().date()

            today = datetime.now().date()
            max_date = min(today, max_available_date)

            if today.day <= 7:
                default_start = date(today.year, today.month, 1)
            else:
                default_start = max_date - pd.Timedelta(days=30)
                if isinstance(default_start, pd.Timestamp):
                    default_start = default_start.date()

            default_start = max(min_date, default_start)

            if default_start > max_date:
                default_start = min_date

            date_range = st.date_input(
                "📅 الفترة:",
                value=(default_start, max_date),
                min_value=min_date,
                max_value=max_available_date,
                key="date_range_filter",
            )

        with ctrl_col3:
            st.write("")
            st.write("")
            show_stats = st.checkbox("📊 إحصائيات", value=True, key="show_stats_cb")

        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_date, end_date = date_range
            mask = (df_tank[DATE_COL].dt.date >= start_date) & (df_tank[DATE_COL].dt.date <= end_date)
            df_filtered = df_tank[mask].copy()
        else:
            df_filtered = df_tank.copy()
            start_date = df_tank[DATE_COL].min().date()
            end_date = df_tank[DATE_COL].max().date()

        if df_filtered.empty:
            st.warning("⚠️ لا توجد بيانات في الفترة المحددة")
        else:
            years = sorted(df_filtered[DATE_COL].dt.year.unique())
            year_label = " / ".join(str(y) for y in years)

            st.plotly_chart(
                plot_tank_data(df_filtered, chart_type, year_label),
                use_container_width=True,
                theme=None,
                config={'displayModeBar': True, 'scrollZoom': True, 'toImageButtonOptions': {'format': 'png', 'filename': f'tank_readings_{year_label.replace(" / ", "_")}_{datetime.now().strftime("%Y%m%d")}', 'height': 800, 'width': 1600, 'scale': 2}}
            )

            if show_stats:
                st.markdown("### 📈 إحصائيات سريعة لكل خط")
                render_tank_stats(df_filtered)

            st.markdown("---")
            with st.expander(f"📋 جدول قراءات الخطوط للفترة المختارة ({start_date} → {end_date}) — {len(df_filtered)} صف", expanded=False):
                table_df = df_filtered.copy()
                rename_map = {DATE_COL: 'اليوم'}
                for key, meta in VALUE_COLS.items():
                    if key in table_df.columns:
                        rename_map[key] = meta['label']
                table_df = table_df.rename(columns=rename_map)

                if 'اليوم' in table_df.columns:
                    table_df['اليوم'] = pd.to_datetime(table_df['اليوم']).dt.strftime('%Y-%m-%d')

                ordered_cols = ['اليوم'] + [m['label'] for m in VALUE_COLS.values() if m['label'] in table_df.columns]
                table_df = table_df[ordered_cols]

                st.dataframe(
                    table_df.style
                    .format({col: '{:,.2f}' for col in ordered_cols if col != 'اليوم'})
                    .set_properties(**{'text-align': 'center'})
                    .set_table_styles([dict(selector='th', props=[('text-align', 'center')])]),
                    use_container_width=True,
                    hide_index=True,
                    height=min(600, 40 + 35 * len(table_df)),
                )

                st.caption(f"📊 عدد الصفوف: {len(table_df)} — من {start_date} إلى {end_date}")

                dl_col1, dl_col2 = st.columns(2)
                with dl_col1:
                    csv_bytes = table_df.to_csv(index=False).encode('utf-8-sig')
                    st.download_button(
                        "⬇️ تحميل CSV",
                        data=csv_bytes,
                        file_name=f'tank_readings_{start_date}_{end_date}.csv',
                        mime='text/csv',
                        use_container_width=True,
                        key="dl_csv_table",
                    )
                with dl_col2:
                    try:
                        excel_buffer = BytesIO()
                        with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                            table_df.to_excel(writer, index=False, sheet_name='قراءات الخطوط')
                        st.download_button(
                            "⬇️ تحميل Excel",
                            data=excel_buffer.getvalue(),
                            file_name=f'tank_readings_{start_date}_{end_date}.xlsx',
                            mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                            use_container_width=True,
                            key="dl_xlsx_table",
                        )
                    except Exception as e:
                        st.info(f"ℹ️ تحميل Excel غير متاح الآن ({e}). استخدم CSV.")

        # ═══════════════════════════════════════════════════════════
        # 📅 المقارنة السنوية (Year-over-Year)
        # ═══════════════════════════════════════════════════════════
        st.markdown("---")
        st.markdown("## 📅 المقارنة السنوية (Year-over-Year)")
        st.caption("مقارنة قراءات نفس الخط عبر السنوات المختلفة على نفس المحور الزمني (يناير → ديسمبر).")

        yoy_col1, yoy_col2, yoy_col3 = st.columns([2, 2, 1])

        with yoy_col1:
            yoy_line = st.selectbox(
                "🛢️ اختر الخط:",
                options=list(VALUE_COLS.keys()),
                format_func=lambda k: VALUE_COLS[k]['label'],
                key="yoy_line_select",
            )

        with yoy_col2:
            yoy_mode_map = {
                '📈 خطي + نقاط': 'lines+markers',
                '📉 خط فقط': 'lines',
                '📊 أعمدة': 'bar',
            }
            yoy_mode_label = st.radio(
                "🎨 نوع الرسم:",
                options=list(yoy_mode_map.keys()),
                index=0,
                horizontal=True,
                key="yoy_chart_mode",
            )
            yoy_mode = yoy_mode_map[yoy_mode_label]

        with yoy_col3:
            st.write("")
            st.write("")
            show_yoy_table = st.checkbox(
                "📋 جدول المقارنة",
                value=True,
                key="yoy_show_table",
            )

        fig_yoy = plot_yoy(df_tank, yoy_line, VALUE_COLS, chart_mode=yoy_mode)
        st.plotly_chart(
            fig_yoy,
            use_container_width=True,
            theme=None,
            config={
                'displayModeBar': True,
                'scrollZoom': True,
                'toImageButtonOptions': {
                    'format': 'png',
                    'filename': f'yoy_{yoy_line}_{datetime.now().strftime("%Y%m%d")}',
                    'height': 800, 'width': 1600, 'scale': 2,
                },
            },
        )

        if show_yoy_table:
            yoy_tbl, yoy_label = yoy_summary_table(df_tank, yoy_line, VALUE_COLS)

            st.markdown(f"### 📊 ملخص سنوي — {yoy_label}")

            st.dataframe(
                yoy_tbl.style
                .format({
                    'المتوسط': '{:,.2f}',
                    'الإجمالي': '{:,.2f}',
                    'الأعلى': '{:,.2f}',
                    'الأدنى': '{:,.2f}',
                    'الانحراف المعياري': '{:,.2f}',
                    'التغير % عن السابق': '{:+.2f}%',
                }, na_rep='—')
                .set_properties(**{'text-align': 'center'})
                .set_table_styles([
                    dict(selector='th', props=[('text-align', 'center')])
                ]),
                use_container_width=True,
                hide_index=True,
            )

            csv_yoy = yoy_tbl.to_csv(index=False).encode('utf-8-sig')
            st.download_button(
                "⬇️ تحميل جدول المقارنة CSV",
                data=csv_yoy,
                file_name=f'yoy_{yoy_line}_{datetime.now().strftime("%Y%m%d")}.csv',
                mime='text/csv',
                key="dl_yoy_csv",
            )

if can_view_camera:
    with tab2:
        if is_local_network:
            import cv2
            st_autorefresh(interval=20000, key="local_camera_refresh")
            if os.path.exists(LOCAL_CAMERA_PATH):
                st.image(LOCAL_CAMERA_PATH, use_container_width=True)
            else:
                st.warning("⏳ لم يتم العثور على `live_camera.jpg` بعد.")
        else:
            st_autorefresh(interval=10000, key="camera_refresh")
            st.markdown("<h3 style='text-align: center;'>📹 الكاميرا المباشرة (سحابي)</h3>", unsafe_allow_html=True)

            GITHUB_TOKEN = st.secrets.get("GITHUB_TOKEN", "")

            if not GITHUB_TOKEN:
                st.error("❌ لم يتم العثور على GITHUB_TOKEN في إعدادات Streamlit Cloud.")
            else:
                API_URL = "https://api.github.com/repos/nasserab965-art/ajdabiya-control-system/contents/live_camera.jpg"
                headers = {
                    "Authorization": f"token {GITHUB_TOKEN}",
                    "Accept": "application/vnd.github.v3+json"
                }

                try:
                    response = requests.get(f"{API_URL}?t={int(time.time())}", headers=headers, timeout=10)

                    if response.status_code == 200:
                        file_data = response.json()
                        content_b64 = file_data.get("content")
                        if content_b64:
                            img_bytes = base64.b64decode(content_b64)
                            st.image(img_bytes, use_container_width=True)
                            st.success(f"🟢 متصل - آخر تحديث: {datetime.now().strftime('%H:%M:%S')}")
                    else:
                        st.warning(f"⚠️ فشل جلب الصورة. كود: {response.status_code}")
                except Exception as e:
                    st.error(f"❌ خطأ في الاتصال: {e}")

st.markdown("---")
st.markdown("## 📊 الفاقد فى كميات المياه بخزان اجدابيا= الداخل للخزان - (الخارج من الخزان + الزيادة فى المخزون +البخر)")
col1, col2, col3 = st.columns([1, 2, 1])
with col3:
    if st.button("🏠 العودة للرئيسية", use_container_width=True, type="primary", key="back_bottom"):
        st.switch_page("app_main.py")
