"""
ظاهر اپ (مینیمال و مدرن) — یک‌جا اینجا تنظیم می‌شه و با apply() روی همه‌ی بخش‌ها اعمال می‌شه.
برای عوض کردن رنگ/فاصله فقط متغیرهای :root رو تغییر بده.
"""
import datetime

import streamlit as st

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Vazirmatn:wght@400;500;600;700&display=swap');

:root {
  --bg: #F6F7F9;
  --surface: #FFFFFF;
  --ink: #0F172A;
  --muted: #64748B;
  --line: #E6E9EF;
  --brand: #006AA7;
  --brand-soft: #E8F2F9;
  --accent: #FECC02;
  --ok: #16A34A;
  --radius: 16px;
  --shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 16px rgba(15,23,42,.05);
}

html, body, [class*="css"], .stApp, button, input, textarea, select {
  font-family: 'Inter', 'Vazirmatn', system-ui, -apple-system, 'Segoe UI', sans-serif !important;
}
.stApp { background: var(--bg); color: var(--ink); }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }

.block-container {
  max-width: 880px;
  padding-top: 1.6rem;
  padding-bottom: 5rem;
}

/* ---------- تیترها ---------- */
h1, h2, h3, h4 { letter-spacing: -0.01em; color: var(--ink); font-weight: 650; }
h2 { font-size: 1.45rem; margin-top: .4rem; }
h3 { font-size: 1.15rem; }
h4 { font-size: 1.02rem; color: var(--ink); }
[data-testid="stCaptionContainer"], .stCaption { color: var(--muted); }
hr { border-color: var(--line) !important; margin: 1.4rem 0 !important; }

/* ---------- هدر برنامه ---------- */
.sc-hero { display: flex; align-items: center; justify-content: space-between;
  gap: 12px; margin: 0 0 .9rem 0; }
.sc-brand { display: flex; align-items: center; gap: 12px; }
.sc-logo { width: 40px; height: 40px; border-radius: 12px; position: relative; overflow: hidden;
  background: var(--brand); box-shadow: var(--shadow); flex: none; }
.sc-logo::before { content: ""; position: absolute; left: 0; right: 0; top: 17px; height: 6px;
  background: var(--accent); }
.sc-logo::after { content: ""; position: absolute; top: 0; bottom: 0; left: 13px; width: 6px;
  background: var(--accent); }
.sc-title { font-size: 1.35rem; font-weight: 700; line-height: 1.1; color: var(--ink); }
.sc-sub { font-size: .8rem; color: var(--muted); margin-top: 2px; }
.sc-chip { display: inline-block; padding: 5px 12px; border-radius: 999px; font-size: .78rem;
  background: var(--surface); border: 1px solid var(--line); color: var(--muted); white-space: nowrap; }

/* ---------- ناوبری (نوار بخش‌ها) — هم نسخه‌ی جدید و هم قدیمی Streamlit ---------- */
div[role="radiogroup"] { gap: 6px !important; flex-wrap: wrap; }
div[role="radiogroup"] label, label[data-testid="stRadioOption"] {
  background: var(--surface); border: 1px solid var(--line); border-radius: 999px;
  padding: 7px 14px !important; margin: 0 !important; cursor: pointer;
  transition: all .15s ease; box-shadow: none; width: auto;
}
div[role="radiogroup"] label:hover { border-color: var(--brand); }
/* دایره‌ی رادیو را پنهان کن */
label[data-testid="stRadioOption"] > div > div:first-child,
div[role="radiogroup"] > label > div:first-child:not(:only-child) { display: none !important; }
div[role="radiogroup"] label p { font-size: .88rem; font-weight: 500; color: var(--muted); margin: 0; }
div[role="radiogroup"] label:has(input:checked), label[data-testid="stRadioOption"][data-selected="true"] {
  background: var(--brand) !important; border-color: var(--brand) !important;
  box-shadow: 0 4px 12px rgba(0,106,167,.28);
}
div[role="radiogroup"] label:has(input:checked) p,
label[data-testid="stRadioOption"][data-selected="true"] p { color: #fff !important; font-weight: 600; }

/* ---------- کارت‌ها ---------- */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"]) {
  border-radius: var(--radius);
}
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--surface);
  border-color: var(--line) !important;
  border-radius: var(--radius) !important;
  box-shadow: var(--shadow);
}
div[data-testid="stMetric"] {
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
  padding: 14px 16px; box-shadow: var(--shadow);
}
[data-testid="stExpander"] {
  background: var(--surface); border: 1px solid var(--line) !important;
  border-radius: var(--radius) !important; box-shadow: var(--shadow); overflow: hidden;
}
[data-testid="stExpander"] summary { padding: 12px 16px; font-weight: 550; }
[data-testid="stExpander"] summary:hover { color: var(--brand); }

/* ---------- دکمه‌ها ---------- */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
  border-radius: 12px; border: 1px solid var(--line); background: var(--surface); color: var(--ink);
  font-weight: 550; padding: .55rem 1rem; transition: all .15s ease; box-shadow: none;
}
.stButton > button:hover, .stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
  border-color: var(--brand); color: var(--brand); background: var(--brand-soft);
}
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"] {
  background: var(--brand); border-color: var(--brand); color: #fff;
  box-shadow: 0 4px 12px rgba(0,106,167,.25);
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
  background: #005a8e; border-color: #005a8e; color: #fff;
}
.stButton > button:disabled { opacity: .45; }

/* ---------- فیلدها ---------- */
.stTextInput input, .stTextArea textarea, .stNumberInput input,
div[data-baseweb="select"] > div, div[data-baseweb="input"] {
  border-radius: 12px !important; border-color: var(--line) !important; background: var(--surface) !important;
}
.stTextInput input:focus, .stTextArea textarea:focus { border-color: var(--brand) !important;
  box-shadow: 0 0 0 3px rgba(0,106,167,.15) !important; }

/* ---------- جدول، پیام‌ها، پیشرفت ---------- */
[data-testid="stDataFrame"], [data-testid="stTable"] { border-radius: 12px; overflow: hidden;
  border: 1px solid var(--line); }
div[data-testid="stAlert"] { border-radius: 14px; border: 1px solid var(--line); }
.stProgress > div > div > div > div { background: var(--brand); border-radius: 999px; }
.stProgress > div > div > div { background: var(--line); border-radius: 999px; }
audio { width: 100%; border-radius: 12px; }
[data-testid="stStatusWidget"] { border-radius: 14px; }

/* ---------- موبایل ---------- */
@media (max-width: 640px) {
  div[data-testid="stVerticalBlockBorderWrapper"] h3 { margin: 0; padding: 0; font-size: 1.05rem; }
  div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"] { gap: .35rem; }
  .block-container { padding-left: .9rem; padding-right: .9rem; padding-top: 1rem; }
  .sc-title { font-size: 1.15rem; }
  .sc-chip { display: none; }
  div[role="radiogroup"] > label { padding: 6px 11px !important; }
}
</style>
"""


def apply():
    """CSS سراسری رو یک‌بار در هر اجرا تزریق می‌کنه (بعد از set_page_config صدا بزن)."""
    st.markdown(_CSS, unsafe_allow_html=True)


def header(focus=""):
    """هدر برنامه: لوگو + اسم + تاریخ/فوکوس امروز (جایگزین st.title/st.caption قدیمی)."""
    today = datetime.date.today().strftime("%d %b %Y")
    chip = f'<span class="sc-chip">{today}</span>'
    sub = f"فوکوس امروز: {focus}" if focus else "مربی شخصی سوئدی"
    st.markdown(
        f'<div class="sc-hero"><div class="sc-brand"><div class="sc-logo"></div>'
        f'<div><div class="sc-title">Svenska Coach</div><div class="sc-sub">{sub}</div></div></div>'
        f'{chip}</div>',
        unsafe_allow_html=True,
    )
