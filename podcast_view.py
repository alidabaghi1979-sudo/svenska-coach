"""بخش 🎙 پادکست: فید RSS پادکست‌های سوئدی ساده → انتخاب قسمت → پخش → متن (Gemini) + خلاصه + کلمه‌های مهم → Ordbank."""
import datetime
import hashlib
import io
import json
import re
import tempfile
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

import requests
import streamlit as st

import coach
import photo_view
import srs

FEEDS = {
    "Livet på lätt svenska (آرشیو)": "https://feed.pod.space/livetpalattsvenska",
    "8 Sidor – Nyheter på lätt svenska": "https://8sidor.se/kategori/lyssna/feed/",
    "Lätt svenska med Oskar": "https://feeds.megaphone.fm/SNAB8713968606",
    "Simple Swedish Podcast": "https://feed.podbean.com/arhus12/feed.xml",
}
MAX_EPISODES = 600
MAX_AUDIO_MB = 60
MAX_MIN = 45
INLINE_LIMIT = 15 * 1024 * 1024
_NS_IT = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"


def _dur_sec(s):
    s = (s or "").strip()
    if not s:
        return 0
    try:
        parts = [int(float(x)) for x in s.split(":")]
    except ValueError:
        return 0
    sec = 0
    for p in parts:
        sec = sec * 60 + p
    return sec


def parse_feed(xml_bytes, limit=MAX_EPISODES):
    """RSS → لیست dict(guid, title, date, audio, secs) جدیدترین‌ها اول. بدون وابستگی اضافه (فقط stdlib)."""
    root = ET.fromstring(xml_bytes)
    out = []
    for it in root.iter("item"):
        enc = it.find("enclosure")
        audio = enc.get("url") if enc is not None else None
        if not audio:
            continue
        try:
            d = parsedate_to_datetime(it.findtext("pubDate") or "").date()
        except Exception:
            d = None
        out.append({
            "guid": (it.findtext("guid") or audio).strip(),
            "title": (it.findtext("title") or "").strip(),
            "date": d,
            "audio": audio.strip(),
            "secs": _dur_sec(it.findtext(f"{_NS_IT}duration")),
        })
    out.sort(key=lambda e: e["date"] or datetime.date.min, reverse=True)
    return out[:limit]


@st.cache_data(ttl=3600, show_spinner=False)
def load_episodes(feed_url):
    r = requests.get(feed_url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return parse_feed(r.content)


def _eid(ep):
    return hashlib.sha1(ep["guid"].encode("utf-8")).hexdigest()[:16]


# ---------------- صدا → متن ----------------
def download_audio(url):
    with requests.get(url, stream=True, timeout=60, headers={"User-Agent": "Mozilla/5.0"}) as r:
        r.raise_for_status()
        buf, size = io.BytesIO(), 0
        for chunk in r.iter_content(chunk_size=256 * 1024):
            size += len(chunk)
            if size > MAX_AUDIO_MB * 1024 * 1024:
                raise RuntimeError(f"فایل صدا از {MAX_AUDIO_MB} مگابایت بزرگ‌تر است.")
            buf.write(chunk)
    return buf.getvalue()


def transcribe(mp3):
    from google.genai import types
    client = coach.get_gemini_client()
    prompt = (
        "این یک پادکست سوئدی است. متن کامل و دقیق گفتار را به سوئدی بنویس، با علائم نگارشی درست "
        "و پاراگراف‌بندی (هر پاراگراف چند جمله). چیزی را خلاصه، ترجمه یا اضافه نکن؛ "
        "اگر گوینده‌ها عوض می‌شوند لازم نیست اسم بنویسی. فقط خودِ متن."
    )
    uploaded = None
    if len(mp3) <= INLINE_LIMIT:
        part = types.Part.from_bytes(data=mp3, mime_type="audio/mpeg")
    else:
        with tempfile.NamedTemporaryFile(suffix=".mp3") as tf:
            tf.write(mp3)
            tf.flush()
            uploaded = client.files.upload(file=tf.name, config={"mime_type": "audio/mpeg"})
        for _ in range(60):
            if getattr(getattr(uploaded, "state", None), "name", "ACTIVE") != "PROCESSING":
                break
            time.sleep(2)
            uploaded = client.files.get(name=uploaded.name)
        part = uploaded
    resp = coach.gemini_generate(
        coach.TRANSCRIBE_MODEL, [part, prompt],
        types.GenerateContentConfig(temperature=0, max_output_tokens=60000),
    )
    return (resp.text or "").strip()


def analyze_text(text):
    from google.genai import types
    n = photo_view.N_WORDS
    prompt = (
        "این متنِ یک پادکست سوئدیِ ساده است و کاربر فارسی‌زبانی در سطح A2-B1 سوئدی یاد می‌گیرد.\n"
        "۱) summary_fa: خلاصه‌ی فارسی در ۴ تا ۶ جمله.\n"
        f"۲) حدود {n} کلمه یا عبارت مفید و پرکاربرد برای یادگیری از همین متن (نه کلمه‌های خیلی ساده مثل och/är/en؛ نه اسم خاص).\n"
        "فقط یک JSON خام (بدون ```) با این ساختار:\n"
        '{"summary_fa": "...", "words": [{'
        '"word": "شکل استاندارد: اسم با en/ett و جمع در پرانتز، فعل با صرف در پرانتز مثل \'boka (bokar, bokade, bokat)\'", '
        '"translation_fa": "معنی کوتاه در همین متن", '
        '"word_class": "substantiv|verb|adjektiv|adverb|fras", '
        '"book_sv": "همان جمله‌ی متن که کلمه در آن است", "book_fa": "ترجمه‌ی همان جمله", '
        '"daily": [{"sv": "جمله‌ی ساده‌ی روزمره (خرید، کار، پزشک، اداره، خانه) با همین کلمه، سطح A2", "fa": "ترجمه"}, '
        '{"sv": "جمله‌ی روزمره‌ی دوم، متفاوت", "fa": "ترجمه"}]}]}\n\n'
        f"متن:\n{text[:30000]}"
    )
    resp = coach.gemini_generate(
        coach.TRANSCRIBE_MODEL, [prompt],
        types.GenerateContentConfig(response_mime_type="application/json", max_output_tokens=16000),
    )
    t = (resp.text or "").strip()
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        raise RuntimeError("پاسخ Gemini خوانا نبود؛ دوباره امتحان کن.")
    return json.loads(m.group(0))


# ---------------- ذخیره در شیت ----------------
def _load_saved(sh, eid):
    try:
        df = sh.read_tab("podcast")
    except Exception:
        return None
    if df.empty or "شناسه" not in df.columns:
        return None
    row = df[df["شناسه"].astype(str) == eid]
    if row.empty:
        return None
    r = row.iloc[-1]
    try:
        words = json.loads(str(r.get("واژه‌ها") or "[]"))
    except json.JSONDecodeError:
        words = []
    return {"text": str(r.get("متن", "")), "translation_fa": str(r.get("خلاصه_فارسی", "")), "words": words}


def _save(sh, eid, feed_name, ep, res):
    sh.append_row("podcast", [
        eid, str(datetime.date.today()), feed_name, ep["title"], ep["audio"],
        res["text"][:45000], res["translation_fa"][:5000],
        json.dumps(res["words"], ensure_ascii=False)[:45000],
    ])


def _done_ids(sh):
    """مجموعه‌ی شناسه‌ی قسمت‌هایی که «گوش دادم» تیک خورده‌اند."""
    try:
        df = sh.read_tab("podcast_done")
    except Exception:
        return set()
    if df.empty or "شناسه" not in df.columns:
        return set()
    return set(df["شناسه"].astype(str))


def _mark_done(sh, eid, feed_name, title, done):
    """تیک را می‌زند (done=True) یا برمی‌دارد (done=False)."""
    try:
        if done:
            sh.append_row("podcast_done", [eid, str(datetime.date.today()), feed_name, title])
            sh.read_tab.clear("podcast_done")
            sh.log_activity("پادکست گوش‌داده")
        else:
            df = sh.read_tab("podcast_done")
            sh.overwrite_tab("podcast_done", df[df["شناسه"].astype(str) != eid])
    except Exception as e:
        st.session_state["pod_done_err"] = f"ثبت تیک شکست خورد: {e}"


def _to_reader(text):
    st.session_state["lr_text"] = text
    st.session_state["main_nav"] = "read"


# ---------------- صفحه ----------------
def render(sh):
    st.subheader("🎙 پادکست‌های سوئدی ساده")
    st.caption("قسمت را انتخاب کن، گوش بده، و اگر خواستی متن + خلاصه + کلمه‌های مهمش را بساز و به کارت‌ها اضافه کن.")

    feed_name = st.selectbox("پادکست:", list(FEEDS.keys()), key="pod_feed")
    try:
        with st.spinner("..."):
            eps = load_episodes(FEEDS[feed_name])
    except Exception as e:
        st.error(f"خواندن فید شکست خورد: {e}")
        return
    if not eps:
        st.info("قسمتی پیدا نشد.")
        return

    done = _done_ids(sh)

    def _lbl(i):
        e = eps[i]
        mins = f" · {round(e['secs'] / 60)} دقیقه" if e["secs"] else ""
        mark = "✓ " if _eid(e) in done else ""
        return f"{mark}{e['title']} · {e['date'] or ''}{mins}"

    idx = st.selectbox("قسمت:", range(len(eps)), format_func=_lbl, key=f"pod_ep_{feed_name}")
    ep = eps[idx]
    eid = _eid(ep)
    st.audio(ep["audio"])

    if eid in done:
        c1, c2 = st.columns([3, 2])
        c1.success("✓ این قسمت را گوش داده‌ای")
        c2.button("↩️ برداشتن تیک", key="pod_undone", use_container_width=True,
                  on_click=_mark_done, args=(sh, eid, feed_name, ep["title"], False))
    else:
        st.button("✅ گوش دادم", key="pod_done", use_container_width=True,
                  on_click=_mark_done, args=(sh, eid, feed_name, ep["title"], True))
    if st.session_state.get("pod_done_err"):
        st.error(st.session_state.pop("pod_done_err"))

    # نتیجه‌ی قبلیِ همین قسمت؟
    if st.session_state.get("pod_eid") != eid:
        st.session_state.pop("pod_res", None)
        st.session_state["pod_eid"] = eid
        saved = _load_saved(sh, eid)
        if saved:
            st.session_state["pod_res"] = saved
            st.session_state["pod_n"] = st.session_state.get("pod_n", 0) + 1

    res = st.session_state.get("pod_res")
    if res is None:
        long_ep = ep["secs"] and ep["secs"] > MAX_MIN * 60
        if long_ep:
            st.warning(f"این قسمت بیش از {MAX_MIN} دقیقه است؛ برای پردازش بلند است.")
        st.caption("ساخت متن ۱ تا ۳ دقیقه طول می‌کشد (صدا دانلود و با Gemini نوشته می‌شود). صفحه را نبند.")
        if not long_ep and st.button("📝 متن، خلاصه و کلمه‌ها را بساز", key="pod_go", type="primary"):
            try:
                with st.status("در حال پردازش...", expanded=True) as stt:
                    stt.write("دانلود صدا...")
                    mp3 = download_audio(ep["audio"])
                    stt.write("نوشتن متن با Gemini...")
                    text = transcribe(mp3)
                    if len(text.split()) < 30:
                        raise RuntimeError("متن کافی استخراج نشد.")
                    stt.write("ساخت خلاصه و کلمه‌های مهم...")
                    a = analyze_text(text)
                    res = {"text": text, "translation_fa": str(a.get("summary_fa", "")), "words": a.get("words", [])}
                    try:
                        _save(sh, eid, feed_name, ep, res)
                    except Exception as e:  # ذخیره شکست بخورد هم نتیجه را نشان بده
                        st.warning(f"ذخیره در شیت نشد: {e}")
                    stt.update(label="آماده شد ✅", state="complete")
                st.session_state["pod_res"] = res
                st.session_state["pod_n"] = st.session_state.get("pod_n", 0) + 1
                st.rerun()
            except Exception as e:
                st.error(f"{e}")
        return

    st.markdown("**خلاصه‌ی فارسی**")
    st.markdown(f'<div dir="rtl" style="line-height:1.9">{res["translation_fa"]}</div>'.replace("\n", "<br>"),
                unsafe_allow_html=True)
    with st.expander("📜 متن سوئدی (ممکن است جاهایی اشتباه باشد)"):
        st.markdown(res["text"].replace("\n", "\n\n"))
    st.button("📚 این متن را به بخش خواندن بفرست (رنگ‌بندی)", key="pod_to_read",
              on_click=_to_reader, args=(res["text"],))

    try:
        ob = sh.read_tab("ordbank")
        recs = ob.to_dict("records") if not ob.empty else []
    except Exception as e:
        st.error(f"خواندن بانک کلمات شکست خورد: {e}")
        return
    photo_view.render_words(sh, recs, res, kp="pod", note=f"(از پادکست: {ep['title'][:60]})")
