"""
الصفحة 2: أرشيف القراءات 2030 → 2025
+ الحزمة السريعة: إحصائيات + تصفية + اكتمال + Overlay + شذوذ + Baseline
+ حزمة التحليل المتقدم: Heatmap + MA + Forecast + تفاصيل الشذوذ
+ نقل الخيارات إلى أعلى الصفحة الرئيسية
"""
import streamlit as st
import os
import sys
import pandas as pd
import numpy as np
import sqlite3
import plotly.graph_objects as go
import time
import io
import calendar
from datetime import datetime

# حماية الصفحة
if 'user_level' not in st.session_state or st.session_state.user_level == 0:
    st.error("⛔ غير مصرح لك بالدخول. يرجى تسجيل الدخول أولاً.")
    st.stop()

# صلاحية الأرشيف (1, 2, 4 فقط)
if st.session_state.user_level not in [1, 2, 4]:
    st.error("⛔ عذراً، حسابك لا يملك الصلاحية لعرض هذه الصفحة.")
    st.stop()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared import check_login, apply_common_css, back_to_home_button, load_table

st.set_page_config(page_title="أرشيف القراءات", page_icon="📈", layout="wide")

# ═══════════════════════════════════════════════════════════
# 🏠 زر العودة للرئيسية (أعلى الصفحة)
# ═══════════════════════════════════════════════════════════
col1, col2, col3 = st.columns([1, 2, 1])
with col3:
    if st.button("🏠 العودة للرئيسية", use_container_width=True, type="primary", key="back_top"):
        st.switch_page("app_main.py")

st.markdown("---")

if not st.session_state.get('logged_in', False):
    st.error("⚠️ يجب تسجيل الدخول أولاً")
    if st.button("🏠 العودة للرئيسية", type="primary", key="login_back"):
        st.switch_page("app_main.py")
    st.stop()

apply_common_css()
st.title("📈 أرشيف القراءات 2030 → 2025 م")

st.markdown("""
<style>
    h3 { font-size: 1.6rem !important; font-weight: bold !important; }
    div[data-baseweb="select"] > div { font-size: 18px !important; }
    .stCheckbox label span { font-size: 18px !important; font-weight: bold !important; }
    [data-testid="stSidebar"] h3 { font-size: 1.4rem !important; }
    button p { font-size: 16px !important; }
    .block-container { padding-left: 2rem !important; padding-right: 2rem !important; max-width: 95% !important; }

    .modebar-container .modebar-btn svg { width: 26px !important; height: 26px !important; }
    .modebar-container .modebar-btn { padding: 6px !important; }
    .modebar-group { padding: 4px !important; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# دوال المزامنة والفحص
# ─────────────────────────────────────────────────────────────
def sync_all_excel_to_db():
    excel_path = 'mainjob.xlsx'
    db_path = 'app_data.db'
    if not os.path.exists(excel_path):
        return False, f"❌ الملف غير موجود في المسار: {os.path.abspath(excel_path)}"
    try:
        all_sheets = pd.read_excel(excel_path, sheet_name=None)
    except Exception as e:
        return False, f"❌ خطأ في قراءة ملف الإكسل: {e}"

    conn = sqlite3.connect(db_path)
    updated = []
    for sheet_name, df in all_sheets.items():
        if df.empty or df.dropna(how='all').empty:
            continue
        df.columns = [str(c).strip() for c in df.columns]
        df = df.dropna(how='all').reset_index(drop=True)

        date_col = None
        for col in df.columns:
            if 'اليوم' in col or 'date' in col.lower() or 'تاريخ' in col:
                date_col = col
                break
        if not date_col:
            continue

        try:
            dates = pd.to_datetime(df[date_col], errors='coerce')
            valid_mask = dates.notna()
            if not valid_mask.any():
                continue
            df = df[valid_mask].copy()
            year = dates[valid_mask].dt.year.mode()[0]
            table_name = f"main_job_{year}" if year != 2025 else "main_job"
            df.to_sql(table_name, conn, if_exists='replace', index=False)
            updated.append(f"سنة {year} (جدول: {table_name} | {len(df)} صف)")
        except Exception:
            pass

    conn.close()
    if not updated:
        return False, "⚠️ لم يتم العثور على بيانات صالحة (تأكد من وجود عمود 'اليوم' وتواريخ صحيحة)."
    return True, "✅ تم التحديث:\n" + "\n".join(updated)


def df_to_excel_bytes(sheets: dict) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for sheet_name, sheet_df in sheets.items():
            sheet_df.to_excel(writer, sheet_name=str(sheet_name)[:31], index=False)
    buffer.seek(0)
    return buffer.getvalue()


def format_date_column(df, col_name):
    if col_name in df.columns:
        try:
            df[col_name] = pd.to_datetime(df[col_name], errors="coerce").dt.date
        except Exception:
            pass
    return df


# ═══════════════════════════════════════════════════════════
# 🧠 دوال التحليل الذكي (الحزمة السريعة)
# ═══════════════════════════════════════════════════════════
def get_date_col(df):
    for col in df.columns:
        if 'اليوم' in str(col) or 'تاريخ' in str(col) or 'date' in str(col).lower():
            return col
    return None


def filter_by_period(df, month=None, season=None):
    date_col = get_date_col(df)
    if not date_col:
        return df
    d = pd.to_datetime(df[date_col], errors='coerce')
    if month and month != "الكل":
        try:
            mask = d.dt.month == int(month)
            return df[mask].copy()
        except Exception:
            pass
    if season and season != "الكل":
        seasons = {
            "🌸 الربيع": [3, 4, 5],
            "☀️ الصيف": [6, 7, 8],
            "🍂 الخريف": [9, 10, 11],
            "❄️ الشتاء": [12, 1, 2],
        }
        if season in seasons:
            mask = d.dt.month.isin(seasons[season])
            return df[mask].copy()
    return df


def compute_completeness(df, year):
    date_col = get_date_col(df)
    if not date_col:
        return 0, 0, 0
    d = pd.to_datetime(df[date_col], errors='coerce').dropna()
    if d.empty:
        return 0, 0, 0
    total_days = 366 if calendar.isleap(year) else 365
    existing = d.dt.date.nunique()
    pct = (existing / total_days) * 100
    return existing, total_days, pct


def build_yearly_stats(years_data, y_cols):
    rows = []
    for year in sorted(years_data.keys()):
        df = years_data[year]
        existing, total, pct = compute_completeness(df, year)
        row = {
            'السنة': year,
            'صفوف': len(df),
            'أيام مسجلة': existing,
            'اكتمال %': round(pct, 1),
        }
        for col in y_cols:
            if col in df.columns:
                s = pd.to_numeric(df[col], errors='coerce').dropna()
                if not s.empty:
                    row[f'{col} (متوسط)'] = s.mean()
                    row[f'{col} (إجمالي)'] = s.sum()
        rows.append(row)
    return pd.DataFrame(rows)


def detect_anomaly_mask(series, z_thresh=3.0):
    s = pd.to_numeric(series, errors='coerce')
    if len(s.dropna()) < 5 or s.std() == 0:
        return pd.Series([False]*len(s), index=s.index)
    z = (s - s.mean()) / s.std()
    return abs(z) > z_thresh


def render_completeness_badge(existing, total, pct):
    if pct >= 95:   color, icon = "#2ca02c", "✅"
    elif pct >= 80: color, icon = "#f0ad4e", "🟡"
    else:           color, icon = "#d9534f", "🔴"
    return f"<span style='color:{color};font-weight:bold;'>{icon} {existing}/{total} ({pct:.0f}%)</span>"


# ═══════════════════════════════════════════════════════════
# 🔬 دوال التحليل المتقدم (الحزمة 5)
# ═══════════════════════════════════════════════════════════
def build_heatmap_data(df, col, date_col):
    if col not in df.columns or not date_col:
        return None
    d = df[[date_col, col]].copy()
    d[date_col] = pd.to_datetime(d[date_col], errors='coerce')
    d[col] = pd.to_numeric(d[col], errors='coerce')
    d = d.dropna()
    if d.empty:
        return None
    d['year'] = d[date_col].dt.year
    d['month'] = d[date_col].dt.month
    pivot = d.pivot_table(index='year', columns='month', values=col, aggfunc='mean')
    pivot = pivot.reindex(columns=range(1, 13))
    return pivot


def moving_average(series, window=7):
    return pd.to_numeric(series, errors='coerce').rolling(window=window, min_periods=1).mean()


def forecast_linear(series, days=30):
    s = pd.to_numeric(series, errors='coerce').dropna()
    if len(s) < 7:
        return None, None, None
    y = s.values
    x = np.arange(len(y))
    coef = np.polyfit(x, y, 1)
    poly = np.poly1d(coef)
    future_x = np.arange(len(y), len(y) + days)
    preds = poly(future_x)
    resid = y - poly(x)
    std = resid.std()
    return preds, std, coef


def anomaly_details(series, z_thresh=3.0):
    s = pd.to_numeric(series, errors='coerce')
    valid = s.dropna()
    if len(valid) < 5 or valid.std() == 0:
        return None
    z = (valid - valid.mean()) / valid.std()
    anomalies = valid[abs(z) > z_thresh]
    return {
        'count': len(anomalies),
        'mean': valid.mean(),
        'std': valid.std(),
        'min': valid.min(),
        'max': valid.max(),
        'anomaly_values': anomalies.tolist(),
        'z_scores': z[abs(z) > z_thresh].tolist(),
    }


# ─────────────────────────────────────────────────────────────
# الشريط الجانبي (إدارة البيانات فقط)
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ إدارة البيانات")

    if st.button("🔄 تحديث البيانات من الإكسل", use_container_width=True, type="primary"):
        with st.spinner("جاري المزامنة..."):
            success, msg = sync_all_excel_to_db()
            if success:
                st.success(msg)
                st.cache_data.clear()
                time.sleep(1.5)
                st.rerun()
            else:
                st.error(msg)

    st.markdown("---")

    if st.button("🔍 فحص قاعدة البيانات (2027)", use_container_width=True):
        try:
            conn = sqlite3.connect('app_data.db')
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [row[0] for row in cursor.fetchall()]
            if 'main_job_2027' in tables:
                df_check = pd.read_sql("SELECT * FROM main_job_2027", conn)
                st.success(f"✅ جدول 2027 موجود ويحتوي على {len(df_check)} صف.")
                st.write("**أول 5 أعمدة:**", df_check.columns.tolist()[:5])
            else:
                st.error("❌ جدول 2027 غير موجود بعد! اضغط على زر التحديث أولاً.")
                st.write("الجداول الموجودة:", tables)
            conn.close()
        except Exception as e:
            st.error(f"خطأ: {e}")

# ─────────────────────────────────────────────────────────────
# 1. تحميل البيانات
# ─────────────────────────────────────────────────────────────
YEAR_TABLES = {
    2025: "main_job",
    2026: "main_job_2026",
    2027: "main_job_2027",
    2028: "main_job_2028",
    2029: "main_job_2029",
    2030: "main_job_2030",
}
YEARS_DESC = sorted(YEAR_TABLES.keys(), reverse=True)

years_data = {}
for year, table_name in YEAR_TABLES.items():
    try:
        df = load_table(table_name)
        if df is not None and not df.empty:
            years_data[year] = df
    except Exception:
        pass

if not years_data:
    st.error("❌ لا توجد بيانات في أي عام! يرجى استخدام زر التحديث.")
    back_to_home_button()
    st.stop()

available_years = [y for y in YEARS_DESC if y in years_data]

# ─────────────────────────────────────────────────────────────
# 2. التحكم بالأعمدة
# ─────────────────────────────────────────────────────────────
st.markdown("---")
col1, col2 = st.columns([1, 3])

reference_year = available_years[0]
ref_df = years_data[reference_year]

common_all = [str(c) for c in ref_df.columns]
for y in available_years:
    for c in years_data[y].columns:
        if str(c) not in common_all:
            common_all.append(str(c))

ref_numeric = [str(c) for c in ref_df.select_dtypes(include=['number']).columns]
common_numeric = list(ref_numeric)
for y in available_years:
    for c in years_data[y].select_dtypes(include=['number']).columns:
        if str(c) not in common_numeric:
            common_numeric.append(str(c))

with col1:
    default_x_index = 0
    for i, col in enumerate(common_all):
        if 'اليوم' in col or 'تاريخ' in col or 'date' in col.lower():
            default_x_index = i
            break
    x_axis = st.selectbox("📌 العمود المحوري (X)", common_all, index=default_x_index, key="x_axis_multi")

with col2:
    y_cols = st.multiselect(
        "📊 الأعمدة المراد عرضها (Y)",
        common_numeric,
        default=common_numeric[:3] if len(common_numeric) >= 3 else common_numeric,
        key="y_cols_multi",
    )

# ═══════════════════════════════════════════════════════════
# 🎛️ خيارات العرض والتحليل (في الصفحة الرئيسية)
# ═══════════════════════════════════════════════════════════
with st.expander("🎛️ خيارات العرض والتحليل (اضغط للفتح)", expanded=False):
    
    # 1. طريقة العرض
    display_mode = st.radio(
        "طريقة العرض:",
        options=["📊 منفصل (لكل سنة)", "🔗 مقارنة موحّدة (Overlay)"],
        index=0,
        key="display_mode_radio",
        horizontal=True,
    )
    
    st.markdown("---")
    
    # 2. تصفية الفترة
    c1, c2, c3 = st.columns(3)
    with c1:
        month_filter = st.selectbox(
            "📅 الشهر:",
            options=["الكل"] + [str(i) for i in range(1, 13)],
            index=0,
            key="month_filter_select",
        )
    with c2:
        season_filter = st.selectbox(
            "🍂 الفصل:",
            options=["الكل", "🌸 الربيع", "☀️ الصيف", "🍂 الخريف", "❄️ الشتاء"],
            index=0,
            key="season_filter_select",
        )
    with c3:
        normalize_mode = st.checkbox(
            "📐 نسبة % من مرجعية",
            value=False,
            key="normalize_checkbox",
        )

    baseline_year = None
    if normalize_mode:
        baseline_year = st.selectbox(
            "السنة المرجعية (100%):",
            options=[2025, 2026, 2027, 2028, 2029, 2030],
            index=0,
            key="baseline_year_select",
        )
        
    st.markdown("---")
    
    # 3. التحليل المتقدم
    c4, c5, c6 = st.columns(3)
    with c4:
        enable_anomaly = st.checkbox(
            "⚠️ تمييز الشذوذ",
            value=False,
            key="anomaly_checkbox",
        )
    with c5:
        enable_ma = st.checkbox(
            "📈 المتوسط المتحرك (MA)",
            value=False,
            key="ma_checkbox",
        )
    with c6:
        show_heatmap = st.checkbox(
            "🔥 خريطة حرارية",
            value=False,
            key="heatmap_checkbox",
        )

    # إعدادات إضافية بناءً على الاختيارات
    col_extra1, col_extra2 = st.columns(2)
    with col_extra1:
        if enable_anomaly:
            anomaly_threshold = st.slider(
                "حد Z-Score للشذوذ:",
                min_value=1.5, max_value=5.0, value=3.0, step=0.1,
                key="anomaly_slider",
            )
        else:
            anomaly_threshold = 3.0
            
    with col_extra2:
        if enable_ma:
            ma_window = st.slider(
                "نافذة المتوسط المتحرك (أيام):",
                min_value=3, max_value=30, value=7, step=1,
                key="ma_window_slider",
            )
        else:
            ma_window = 7
            
    enable_forecast = st.checkbox(
        "🔮 إظهار التوقع (30 يوم قادمة) - يعمل في الوضع المنفصل فقط",
        value=False,
        key="forecast_checkbox",
    )

st.markdown("---")

# ─────────────────────────────────────────────────────────────
# 3. اختيار الأعوام
# ─────────────────────────────────────────────────────────────
st.markdown("**👁️ اختر الأعوام لعرضها:**")
year_cols = st.columns(len(available_years))
visible_years = []

current_year = datetime.now().year
default_selected_year = current_year if current_year in available_years else available_years[0]

for i, y in enumerate(available_years):
    with year_cols[i]:
        valid_rows = len(years_data[y].dropna(how='all'))
        is_checked = (y == default_selected_year)
        if st.checkbox(f"{y} ({valid_rows} صف)", value=is_checked, key=f"show_year_{y}"):
            visible_years.append(y)

# ═══════════════════════════════════════════════════════════
# 📊 جدول الإحصائيات الملخصة لكل سنة
# ═══════════════════════════════════════════════════════════
st.markdown("---")
st.markdown("### 📊 ملخص إحصائيات السنوات")

if y_cols and visible_years:
    stats_df = build_yearly_stats(
        {y: years_data[y] for y in visible_years},
        y_cols[:3] if len(y_cols) > 3 else y_cols,
    )

    if len(stats_df) > 1 and 'صفوف' in stats_df.columns:
        stats_df['تغير الصفوف %'] = stats_df['صفوف'].pct_change().mul(100).round(1)

    fmt_dict = {'اكتمال %': '{:.1f}%'}
    for c in stats_df.columns:
        if '(متوسط)' in c or '(إجمالي)' in c:
            fmt_dict[c] = '{:,.2f}'
    if 'تغير الصفوف %' in stats_df.columns:
        fmt_dict['تغير الصفوف %'] = '{:+.1f}%'

    st.dataframe(
        stats_df.style.format(fmt_dict, na_rep='—')
        .set_properties(**{'text-align': 'center'})
        .set_table_styles([dict(selector='th', props=[('text-align', 'center')])]),
        use_container_width=True,
        hide_index=True,
    )

    low_completeness = stats_df[stats_df['اكتمال %'] < 80]
    if not low_completeness.empty:
        st.warning(
            "⚠️ سنوات باكتمال منخفض (< 80%): "
            + ", ".join(low_completeness['السنة'].astype(str).tolist())
        )
else:
    st.info("👆 اختر الأعمدة والأعوام أولاً لعرض الإحصائيات.")

# ═══════════════════════════════════════════════════════════
# 🔥 خريطة حرارية (Heatmap) — سنوات × شهور
# ═══════════════════════════════════════════════════════════
if show_heatmap and y_cols and visible_years:
    st.markdown("---")
    
    heatmap_col = st.selectbox(
        "🔥 اختر العمود لعرض الخريطة الحرارية:",
        options=y_cols,
        index=0,
        key="heatmap_col_select"
    )
    
    st.markdown(f"### 🔥 خريطة حرارية — {heatmap_col}")

    all_dfs = []
    for y in visible_years:
        df = years_data[y]
        dcol = get_date_col(df)
        if dcol and heatmap_col in df.columns:
            all_dfs.append(df[[dcol, heatmap_col]].copy())

    if all_dfs:
        merged = pd.concat(all_dfs, ignore_index=True)
        dcol = merged.columns[0]
        pivot = build_heatmap_data(merged, heatmap_col, dcol)

        if pivot is not None and not pivot.empty:
            month_names = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
                           'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']

            z_min, z_max = float(pivot.min().min()), float(pivot.max().max())

            fig_heatmap = go.Figure(data=go.Heatmap(
                z=pivot.values,
                x=month_names,
                y=[str(y) for y in pivot.index],
                colorscale='RdYlGn_r',
                zmin=z_min,
                zmax=z_max,
                text=[[f"{v:,.0f}" if pd.notna(v) else "—" for v in row] for row in pivot.values],
                texttemplate="%{text}",
                textfont=dict(size=11, color='white'),
                hovertemplate="<b>%{y} — %{x}</b><br>القيمة: %{z:,.2f}<extra></extra>",
                colorbar=dict(title="القيمة", tickformat=',.0f'),
            ))

            fig_heatmap.update_layout(
                height=max(200, 80 + 50 * len(pivot.index)),
                title=dict(
                    text=f"🔥 متوسط {heatmap_col} — (سنوات × شهور)",
                    font=dict(size=16, color='#333'),
                    x=0.5,
                ),
                xaxis=dict(side='top', tickfont=dict(size=12)),
                yaxis=dict(tickfont=dict(size=13, weight='bold')),
                margin=dict(l=60, r=20, t=80, b=20),
            )

            st.plotly_chart(
                fig_heatmap,
                use_container_width=True,
                key="chart_heatmap",
                config={'displayModeBar': True, 'toImageButtonOptions': {'format': 'png', 'filename': 'Heatmap', 'scale': 2}}
            )

            with st.expander("📊 عرض القيم الرقمية للخريطة"):
                st.dataframe(
                    pivot.style.format("{:,.2f}", na_rep='—')
                    .background_gradient(cmap='RdYlGn_r', axis=None)
                    .set_properties(**{'text-align': 'center'})
                    .set_table_styles([dict(selector='th', props=[('text-align', 'center')])]),
                    use_container_width=True,
                )
        else:
            st.info("⚠️ لا توجد بيانات كافية لبناء الخريطة الحرارية.")

# ─────────────────────────────────────────────────────────────
# 4. إعدادات المحاور
# ─────────────────────────────────────────────────────────────
with st.expander("⚙️ إعدادات توضيح المحاور (Axes Settings)"):
    ax_col1, ax_col2 = st.columns(2)
    with ax_col1:
        custom_x_title = st.text_input("عنوان محور X", value="", placeholder="مثال: التاريخ")
    with ax_col2:
        custom_y_title = st.text_input("عنوان محور Y", value="القيمة", placeholder="مثال: الكمية (م³)")

    st.markdown("---")
    st.markdown("**تخصيص نطاق المحور Y (اختياري):**")
    range_col1, range_col2 = st.columns(2)

    y_min_global, y_max_global = float('inf'), float('-inf')
    for y in visible_years:
        for col in y_cols:
            if col in years_data[y].columns and not years_data[y][col].dropna().empty:
                y_min_global = min(y_min_global, years_data[y][col].min())
                y_max_global = max(y_max_global, years_data[y][col].max())

    if y_min_global == float('inf'): y_min_global = 0
    if y_max_global == float('-inf'): y_max_global = 100

    with range_col1:
        y_min_custom = st.number_input("الحد الأدنى للمحور Y", value=float(y_min_global), format="%.2f")
    with range_col2:
        y_max_custom = st.number_input("الحد الأعلى للمحور Y", value=float(y_max_global), format="%.2f")

    st.markdown("---")
    f_col1, f_col2, f_col3 = st.columns(3)
    with f_col1: tick_font = st.slider("حجم أرقام المحاور", 10, 24, 14)
    with f_col2: title_font = st.slider("حجم عناوين المحاور", 12, 28, 18)
    with f_col3: show_grid = st.checkbox("إظهار الشبكة", value=True)

if not y_cols:
    st.info("👆 اختر عمودًا واحدًا على الأقل للرسم.")
    back_to_home_button()
    st.stop()

if not visible_years:
    st.warning("⚠️ لم تختر أي عام للعرض.")
    back_to_home_button()
    st.stop()

# ─────────────────────────────────────────────────────────────
# 5. الرسم البياني
# ─────────────────────────────────────────────────────────────
st.markdown("---")

# تطبيق تصفية الفترة
filtered_years = {}
for y in visible_years:
    filtered_years[y] = filter_by_period(
        years_data[y],
        month=month_filter if month_filter != "الكل" else None,
        season=season_filter if season_filter != "الكل" else None,
    )

# التحقق من وجود بيانات بعد التصفية
has_any = False
for df in filtered_years.values():
    cols_present = [c for c in y_cols if c in df.columns]
    if cols_present and not df.dropna(how='all', subset=cols_present).empty:
        has_any = True
        break

if not has_any:
    st.warning("⚠️ لا توجد بيانات في الفترة المحددة.")
else:
    COLORS = ['#1f77b4', '#2ca02c', '#ff7f0e', '#9467bd', '#d62728', '#17becf', '#e377c2', '#8c564b']
    YEAR_COLORS = {
        2025: '#1f77b4', 2026: '#2ca02c', 2027: '#ff7f0e',
        2028: '#9467bd', 2029: '#d62728', 2030: '#17becf',
    }

    final_x_title = custom_x_title if custom_x_title.strip() else x_axis
    final_y_title = custom_y_title if custom_y_title.strip() else "القيمة"
    if normalize_mode:
        final_y_title = f"% من {baseline_year}"

    # ─────────────────────────────────────────────────────
    # 🅰️ وضع Overlay
    # ─────────────────────────────────────────────────────
    if display_mode == "🔗 مقارنة موحّدة (Overlay)":

        fig_overlay = go.Figure()

        # المتوسطات للـ normalize
        baselines = {}
        if normalize_mode and baseline_year:
            for col in y_cols:
                if baseline_year in filtered_years and col in filtered_years[baseline_year].columns:
                    v = pd.to_numeric(filtered_years[baseline_year][col], errors='coerce').mean()
                    baselines[col] = v if v and v != 0 else 1
                else:
                    baselines[col] = 1

        for y in sorted(filtered_years.keys()):
            df = filtered_years[y]
            date_col = get_date_col(df)
            if not date_col or df.empty:
                continue

            for i, col in enumerate(y_cols):
                if col not in df.columns:
                    continue

                y_vals = pd.to_numeric(df[col], errors='coerce')
                if normalize_mode:
                    base = baselines.get(col, 1)
                    y_vals = (y_vals / base) * 100

                trace_name = f"{col} — {y}"
                color = YEAR_COLORS.get(y, COLORS[i % len(COLORS)])
                dash = 'solid' if i == 0 else 'dash' if i == 1 else 'dot'

                fig_overlay.add_trace(go.Scatter(
                    x=df[date_col],
                    y=y_vals,
                    mode='lines+markers',
                    name=trace_name,
                    line=dict(color=color, width=2.5, dash=dash),
                    marker=dict(size=5, color=color),
                    hovertemplate=f"<b>{trace_name}</b><br>%{{x}}<br>%{{y:,.2f}}<extra></extra>",
                ))

                # المتوسط المتحرك (MA)
                if enable_ma:
                    ma_vals = moving_average(df[col], ma_window)
                    if normalize_mode:
                        ma_vals = (ma_vals / baselines.get(col, 1)) * 100
                    fig_overlay.add_trace(go.Scatter(
                        x=df[date_col],
                        y=ma_vals,
                        mode='lines',
                        name=f"MA({ma_window}) {col} — {y}",
                        line=dict(color=color, width=1.5, dash='longdash'),
                        hovertemplate=f"<b>MA({ma_window}) — {col} {y}</b><br>%{{x}}<br>%{{y:,.2f}}<extra></extra>",
                        showlegend=True,
                    ))

                if enable_anomaly:
                    mask = detect_anomaly_mask(df[col], anomaly_threshold)
                    if mask.any():
                        anomaly_df = df[mask]
                        anomaly_y = pd.to_numeric(anomaly_df[col], errors='coerce')
                        if normalize_mode:
                            anomaly_y = (anomaly_y / baselines.get(col, 1)) * 100
                        fig_overlay.add_trace(go.Scatter(
                            x=anomaly_df[date_col],
                            y=anomaly_y,
                            mode='markers',
                            name=f"⚠️ شذوذ {col} {y}",
                            marker=dict(size=12, color='red', symbol='x', line=dict(width=2, color='white')),
                            hovertemplate=f"<b>⚠️ شاذ</b><br>{col} — {y}<br>%{{x}}<br>%{{y:,.2f}}<extra></extra>",
                            showlegend=False,
                        ))

        fig_overlay.update_layout(
            height=550,
            hovermode='x unified',
            plot_bgcolor='rgba(250,250,252,1)',
            paper_bgcolor='rgba(255,255,255,1)',
            title=dict(text=f"🔗 مقارنة موحّدة — {len(filtered_years)} سنة", font=dict(size=18, color='#333'), x=0.5),
            xaxis_title=dict(text=final_x_title, font=dict(size=title_font, color='#333')),
            yaxis_title=dict(text=final_y_title, font=dict(size=title_font, color='#333')),
            legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="center", x=0.5),
            margin=dict(l=20, r=20, t=70, b=20),
            yaxis=dict(
                range=None if normalize_mode else [y_min_custom, y_max_custom],
                showgrid=show_grid,
                gridcolor='rgba(0,0,0,0.08)',
                tickfont=dict(size=tick_font, color='#444'),
            ),
            xaxis=dict(
                showgrid=show_grid,
                gridcolor='rgba(0,0,0,0.08)',
                tickfont=dict(size=tick_font, color='#444'),
            ),
        )

        st.plotly_chart(
            fig_overlay,
            use_container_width=True,
            key="chart_overlay",
            config={'displayModeBar': True, 'toImageButtonOptions': {'format': 'png', 'filename': 'Archive_Overlay', 'scale': 2}},
        )

    # ─────────────────────────────────────────────────────
    # 🅱️ وضع منفصل
    # ─────────────────────────────────────────────────────
    else:
        for y in sorted(filtered_years.keys()):
            df = filtered_years[y]
            date_col = get_date_col(df)
            if not date_col or df[[c for c in y_cols if c in df.columns]].dropna(how='all').empty:
                continue

            existing, total, pct = compute_completeness(df, y)
            badge = render_completeness_badge(existing, total, pct)

            st.markdown(
                f"<h2 style='font-size: 26px; color: {'#2ca02c' if y == default_selected_year else '#1f77b4'}; margin-bottom: 10px;'>"
                f"{'🟢' if y == default_selected_year else '🔵'} {y} — {badge}"
                f"</h2>",
                unsafe_allow_html=True
            )

            fig = go.Figure()

            for i, col in enumerate(y_cols):
                if col not in df.columns:
                    continue
                color = COLORS[i % len(COLORS)]
                y_vals = pd.to_numeric(df[col], errors='coerce')

                if normalize_mode and baseline_year:
                    ref_col = filtered_years.get(baseline_year)
                    base = 1
                    if ref_col is not None and col in ref_col.columns:
                        base_val = pd.to_numeric(ref_col[col], errors='coerce').mean()
                        if base_val and base_val != 0:
                            base = base_val
                    y_vals = (y_vals / base) * 100

                fig.add_trace(go.Scatter(
                    x=df[date_col],
                    y=y_vals,
                    mode='lines+markers',
                    name=f"{col} ({y})",
                    line=dict(color=color, width=3, shape='spline'),
                    marker=dict(size=7, color=color, line=dict(width=1, color='white')),
                    fill='tozeroy',
                    fillcolor=f'rgba({int(color[1:3], 16)}, {int(color[3:5], 16)}, {int(color[5:7], 16)}, 0.1)',
                    hovertemplate="<b>%{y:,.2f}</b><br>%{x}<extra></extra>",
                ))

                # المتوسط المتحرك (MA)
                if enable_ma:
                    ma_vals = moving_average(df[col], ma_window)
                    if normalize_mode and baseline_year:
                        ref_col = filtered_years.get(baseline_year)
                        base = 1
                        if ref_col is not None and col in ref_col.columns:
                            base_val = pd.to_numeric(ref_col[col], errors='coerce').mean()
                            if base_val and base_val != 0:
                                base = base_val
                        ma_vals = (ma_vals / base) * 100
                    fig.add_trace(go.Scatter(
                        x=df[date_col],
                        y=ma_vals,
                        mode='lines',
                        name=f"MA({ma_window}) {col}",
                        line=dict(color=color, width=2, dash='longdash'),
                        hovertemplate=f"<b>MA({ma_window}) — {col}</b><br>%{{x}}<br>%{{y:,.2f}}<extra></extra>",
                        showlegend=True,
                    ))

                if enable_anomaly:
                    mask = detect_anomaly_mask(df[col], anomaly_threshold)
                    if mask.any():
                        adf = df[mask]
                        av = pd.to_numeric(adf[col], errors='coerce')
                        if normalize_mode and baseline_year:
                            ref_col = filtered_years.get(baseline_year)
                            base = 1
                            if ref_col is not None and col in ref_col.columns:
                                base_val = pd.to_numeric(ref_col[col], errors='coerce').mean()
                                if base_val and base_val != 0:
                                    base = base_val
                            av = (av / base) * 100
                        fig.add_trace(go.Scatter(
                            x=adf[date_col],
                            y=av,
                            mode='markers',
                            name=f"⚠️ {col}",
                            marker=dict(size=12, color='red', symbol='x', line=dict(width=2, color='white')),
                            hovertemplate=f"<b>⚠️ قراءة شاذة</b><br>{col}<br>%{{x}}<br>%{{y:,.2f}}<extra></extra>",
                            showlegend=False,
                        ))

            # التوقع (Forecast)
            if enable_forecast and len(filtered_years) == 1 and len(y_cols) >= 1:
                try:
                    col = y_cols[0]
                    if col in df.columns:
                        preds, std, coef = forecast_linear(df[col], days=30)
                        if preds is not None:
                            last_date = pd.to_datetime(df[date_col]).max()
                            if pd.notna(last_date):
                                future_dates = pd.date_range(
                                    start=last_date + pd.Timedelta(days=1),
                                    periods=30, freq='D'
                                )
                                fig.add_trace(go.Scatter(
                                    x=future_dates,
                                    y=preds,
                                    mode='lines+markers',
                                    name=f"توقع {col}",
                                    line=dict(color='#9b59b6', width=2.5, dash='dot'),
                                    marker=dict(size=6, symbol='diamond', color='#9b59b6'),
                                    hovertemplate=f"<b>🔮 توقع</b><br>%{{x|%Y-%m-%d}}<br>%{{y:,.2f}}<extra></extra>",
                                ))
                                # نطاق الثقة
                                upper = preds + 1.96 * std
                                lower = preds - 1.96 * std
                                fig.add_trace(go.Scatter(
                                    x=list(future_dates) + list(future_dates[::-1]),
                                    y=list(upper) + list(lower[::-1]),
                                    fill='toself',
                                    fillcolor='rgba(155, 89, 182, 0.15)',
                                    line=dict(color='rgba(255,255,255,0)'),
                                    name='نطاق الثقة 95%',
                                    hoverinfo='skip',
                                    showlegend=True,
                                ))
                                st.caption(f"🔮 التوقع: {preds[-1]:,.0f} ± {std*1.96:,.0f} بعد 30 يوماً")
                except Exception as e:
                    st.caption(f"⚠️ تعذر حساب التوقع: {e}")

            fig.update_layout(
                height=450,
                hovermode='x unified',
                plot_bgcolor='rgba(250,250,252,1)',
                paper_bgcolor='rgba(255,255,255,1)',
                xaxis_title=dict(text=final_x_title, font=dict(size=title_font, color='#333')),
                yaxis_title=dict(text=final_y_title, font=dict(size=title_font, color='#333')),
                legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="center", x=0.5),
                margin=dict(l=20, r=20, t=50, b=20),
                yaxis=dict(
                    range=None if normalize_mode else [y_min_custom, y_max_custom],
                    showgrid=show_grid,
                    gridcolor='rgba(0,0,0,0.08)',
                    tickfont=dict(size=tick_font, color='#444'),
                    tickformat=',.0f' if not normalize_mode else '.0f',
                ),
                xaxis=dict(
                    showgrid=show_grid,
                    gridcolor='rgba(0,0,0,0.08)',
                    tickfont=dict(size=tick_font, color='#444'),
                    showspikes=True, spikemode="across", spikesnap="cursor",
                ),
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                key=f"chart_year_{y}",
                config={'displayModeBar': True, 'toImageButtonOptions': {'format': 'png', 'filename': f'Archive_{y}', 'scale': 2}}
            )

            if enable_anomaly:
                total_anomalies = 0
                for col in y_cols:
                    if col in df.columns:
                        total_anomalies += int(detect_anomaly_mask(df[col], anomaly_threshold).sum())
                if total_anomalies > 0:
                    st.caption(f"⚠️ {total_anomalies} قراءة شاذة في {y}")

                # تفاصيل الشذوذ الإحصائية
                anomaly_rows = []
                for col in y_cols:
                    if col in df.columns:
                        details = anomaly_details(df[col], anomaly_threshold)
                        if details and details['count'] > 0:
                            anomaly_rows.append({
                                'العمود': col,
                                'عدد الشذوذ': details['count'],
                                'المتوسط': f"{details['mean']:,.2f}",
                                'الانحراف': f"{details['std']:,.2f}",
                                'القيم الشاذة': ', '.join(f"{v:,.0f}" for v in details['anomaly_values'][:5]),
                            })

                if anomaly_rows:
                    st.markdown(f"##### 📊 تفاصيل الشذوذ — {y}")
                    st.dataframe(
                        pd.DataFrame(anomaly_rows),
                        use_container_width=True,
                        hide_index=True,
                    )

# ═══════════════════════════════════════════════════════════
# 📋 جدول القراءات المختارة + تحميل CSV/Excel (مخفي افتراضياً)
# ═══════════════════════════════════════════════════════════
st.markdown("---")

with st.expander("📋 عرض/إخفاء جدول القراءات المختارة وتحميل البيانات", expanded=False):
    
    export_sheets = {}
    any_table = False

    for y in sorted(filtered_years.keys()):
        df = filtered_years[y]
        cols_present = [c for c in y_cols if c in df.columns]
        if not cols_present:
            continue

        date_col = get_date_col(df)
        if date_col:
            show_df = df[[date_col] + cols_present].copy()
        else:
            show_df = df[cols_present].copy()

        show_df = show_df.dropna(how="all", subset=cols_present)
        if show_df.empty:
            continue

        if date_col:
            show_df = format_date_column(show_df, date_col)

        any_table = True
        export_sheets[str(y)] = show_df

        st.markdown(f"### 🔵 {y} — {len(show_df)} صف")
        st.dataframe(
            show_df,
            use_container_width=True,
            height=min(400, 40 + 35 * len(show_df)),
            hide_index=True,
        )

    if any_table:
        st.markdown("---")
        dl_col1, dl_col2, _ = st.columns([1, 1, 2])
        with dl_col1:
            first_year = list(export_sheets.keys())[0]
            st.download_button(
                f"⬇️ تحميل CSV ({first_year})",
                data=export_sheets[first_year].to_csv(index=False).encode("utf-8-sig"),
                file_name=f"archive_{first_year}_{datetime.now():%Y%m%d_%H%M}.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_csv_separate",
            )
        with dl_col2:
            st.download_button(
                "⬇️ تحميل Excel (كل الأعوام)",
                data=df_to_excel_bytes(export_sheets),
                file_name=f"archive_readings_{datetime.now():%Y%m%d_%H%M}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="dl_xlsx_separate",
            )
    else:
        st.info("لا توجد بيانات لعرضها في الجداول.")

# ═══════════════════════════════════════════════════════════
# 🏠 زر العودة للرئيسية (أسفل الصفحة)
# ═══════════════════════════════════════════════════════════
st.markdown("---")
col1, col2, col3 = st.columns([1, 2, 1])
with col3:
    if st.button("🏠 العودة للرئيسية", use_container_width=True, type="primary", key="back_bottom"):
        st.switch_page("app_main.py")
