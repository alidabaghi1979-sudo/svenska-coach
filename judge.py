"""تصحیح جواب آزاد (جمله‌ی سوئدی) با Gemini Decisions API؛ اگر SDK نسخه‌ی لازم را نداشت، با Gemini معمولی."""
import hashlib
import json
import re
import time

import streamlit as st

import coach

MEANING_OK = 0.70
GRAMMAR_OK = 1.5   # از ۰ تا ۲


def _via_decisions(fa, sv, answer):
    client = coach.get_gemini_client()
    if not hasattr(client, "decisions"):
        raise AttributeError("decisions")
    res = client.decisions.create(
        model="gemini-decision-1",
        input=(f"Persian prompt: {fa}\nReference Swedish: {sv}\nLearner's Swedish answer: {answer}"),
        questions={
            "meaning": {
                "type": "noul",
                "instructions": "Does the learner's Swedish answer express the same meaning as the Persian prompt "
                                "(the reference is only one possible translation; other correct wordings are fine)?",
                "criteria": {"true_description": "Same meaning.", "false_description": "Different or missing meaning."},
            },
            "grammar": {
                "type": "score",
                "instructions": "How correct is the learner's Swedish (grammar, word order, en/ett, verb forms, spelling)?",
                "criteria": [
                    "Clear errors that make it wrong or hard to understand.",
                    "Understandable with minor errors.",
                    "Correct and natural Swedish.",
                ],
            },
        },
    )
    a = res.answers
    return float(a["meaning"].noul), float(a["grammar"].score)


def _via_gemini(fa, sv, answer):
    from google.genai import types
    prompt = (
        f"جمله‌ی فارسی: {fa}\nترجمه‌ی مرجع: {sv}\nجواب زبان‌آموز: {answer}\n\n"
        "فقط JSON خام: {\"meaning\": عددی بین 0 و 1 (احتمال هم‌معنا بودن؛ ترجمه‌ی مرجع تنها یک نمونه است), "
        "\"grammar\": عددی بین 0 و 2 (0 غلط، 1 قابل‌فهم با اشتباه کوچک، 2 درست و طبیعی)}"
    )
    resp = coach.gemini_generate(
        coach.FALLBACK_MODEL, [prompt],  # مدل سبک‌تر = سریع‌تر
        types.GenerateContentConfig(response_mime_type="application/json", max_output_tokens=3000),
    )
    t = (resp.text or "").strip()
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        raise RuntimeError("Gemini جواب خالی داد؛ دوباره امتحان کن.")
    d = json.loads(m.group(0))
    return float(d["meaning"]), float(d["grammar"])


def judge(fa, sv, answer):
    """→ dict(verdict: ok|partial|wrong, meaning, grammar)."""
    try:
        m, g = _via_decisions(fa, sv, answer)
    except AttributeError:
        m, g = _via_gemini(fa, sv, answer)
    if m >= MEANING_OK and g >= GRAMMAR_OK:
        v = "ok"
    elif m >= MEANING_OK:
        v = "partial"
    else:
        v = "wrong"
    return {"verdict": v, "meaning": m, "grammar": g}


_MSG = {
    "ok": ("success", "✅ معنی و گرامر درست است."),
    "partial": ("warning", "🟡 معنی درست است ولی گرامر/املا اشکال کوچکی دارد."),
    "wrong": ("error", "❌ معنی با جمله‌ی فارسی نمی‌خواند."),
}


def show(res):
    kind, text = _MSG[res["verdict"]]
    getattr(st, kind)(text)
    if res.get("secs") is not None:
        st.caption(f"⏱ بررسی {res['secs']} ثانیه طول کشید")


def answer_box(idx, fa, sv):
    """کادر جواب (تایپی یا صوتی). اگر بررسی انجام شد، نتیجه را برمی‌گرداند و در session ذخیره می‌کند."""
    key = f"judge_{idx}"
    if key in st.session_state:
        return st.session_state[key]
    typed = None
    with st.form(key=f"judge_form_{idx}"):
        t = st.text_input("جوابت را بنویس (اختیاری):", key=f"judge_in_{idx}")
        if st.form_submit_button("🔎 بررسی کن"):
            typed = t.strip()
    audio = st.audio_input("یا بگو:", key=f"judge_audio_{idx}")
    if audio is not None and typed is None:
        raw = audio.getvalue()
        h = hashlib.sha1(raw).hexdigest()
        if st.session_state.get(f"judge_done_{idx}") != h:
            st.session_state[f"judge_done_{idx}"] = h
            try:
                with st.spinner("در حال شنیدن..."):
                    typed = coach.transcribe_audio(raw).strip()
            except Exception as e:
                st.error(f"تشخیص صدا شکست خورد: {e}")
    if typed:
        try:
            t0 = time.time()
            with st.spinner("..."):
                res = judge(fa, sv, typed)
            res["answer"] = typed
            res["secs"] = round(time.time() - t0, 1)
            st.session_state[key] = res
            return res
        except Exception as e:
            st.error(f"بررسی شکست خورد: {e}")
    return None
