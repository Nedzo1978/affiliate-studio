import io
import json
import os
import re
import tempfile
import textwrap
from gtts import gTTS
import matplotlib.font_manager as fm
from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips
from PIL import Image, ImageDraw, ImageFont
import streamlit as st

st.set_page_config(page_title="Affiliate Slideshow Studio", page_icon="🎬", layout="wide")

FONT_FAMILIES = {
    "Modern Sans (DejaVu Sans)": "DejaVu Sans",
    "Klassisch & Seriös (DejaVu Serif)": "DejaVu Serif",
    "Tech / Code-Look (DejaVu Sans Mono)": "DejaVu Sans Mono",
}

THEMES = {
    "Midnight Gold (Finanzen & Online-Business)": {
        "bg1": (12, 16, 28), "bg2": (24, 34, 58), "accent": (245, 197, 66), "badge": (45, 38, 18), "text": (248, 250, 252)
    },
    "Cyber Emerald (KI-Tools & Produktivität)": {
        "bg1": (10, 24, 26), "bg2": (18, 48, 46), "accent": (52, 211, 153), "badge": (16, 48, 38), "text": (248, 250, 252)
    },
    "Royal Violet (Creator & Social Media)": {
        "bg1": (20, 14, 34), "bg2": (42, 24, 68), "accent": (192, 132, 252), "badge": (46, 24, 72), "text": (248, 250, 252)
    },
}

PRESETS = {
    "💰 Online Geld verdienen von zu Hause (seriös & mit KI)": [
        {"tag": "STOPP & SPEICHERN", "title": "3 seriöse Wege 2026 von zu Hause online dazuzuverdienen", "body": "Ohne Startkapital und ohne dein Gesicht vor der Kamera zu zeigen.", "voice": "Drei seriöse Wege, wie du dir 2026 von zu Hause aus online etwas dazuzuverdienen kannst. Ganz ohne Startkapital."},
        {"tag": "WEG #1 • AFFILIATE", "title": "Nischen-Empfehlungen mit KI-Videos", "body": "Du empfiehlst nützliche Software und verdienst 20 bis 40 Prozent Provision pro Abschluss.", "voice": "Erstens: Nischen-Empfehlungen mit kurzen K I Videos. Du empfiehlst nützliche Tools und verdienst Provision."},
        {"tag": "WEG #2 • DIGITALE GUIDES", "title": "Checklisten & Vorlagen verkaufen", "body": "Erstelle einmal eine praktische Vorlage mit KI und verkaufe sie vollautomatisch.", "voice": "Zweitens: Digitale Checklisten und Vorlagen. Einmal mit K I erstellen und immer wieder verkaufen."},
        {"tag": "WEG #3 • CONTENT-SERVICE", "title": "Kurzvideos für kleine Firmen bauen", "body": "Lokale Betriebe suchen dringend Hilfe für Reels und Shorts – du lieferst fertige Clips.", "voice": "Drittens: Kurzvideos für kleine Firmen erstellen. Viele Betriebe suchen genau diese Hilfe."},
        {"tag": "DEIN STARTPUNKT", "title": "Alle 3 kostenlosen Starter-Tools in der Bio", "body": "Sichere dir jetzt die kostenlose Übersicht über den Link in meinem Profil.", "voice": "Alle drei kostenlosen Starter-Tools findest du jetzt über den Link in meiner Bio. Speichere dir das Video!"},
    ],
    "⚡ KI-Tools für Arbeit & Alltag": [
        {"tag": "ZEITSPAR-HACK", "title": "3 kostenlose KI-Tools die dir täglich 2 Stunden sparen", "body": "Nummer 3 nutzt im Büro fast noch niemand.", "voice": "Drei kostenlose K I Tools, die dir jeden Tag zwei Stunden Arbeit sparen. Nummer drei kennt fast noch niemand."},
        {"tag": "TOOL #1 • DOKUMENTE", "title": "Lange PDFs in 10 Sekunden verstehen", "body": "Lade Verträge oder Skripte hoch und lass dir sofort die wichtigsten Punkte zeigen.", "voice": "Tool eins: Lange P D F Dateien in zehn Sekunden zusammenfassen und sofort die wichtigsten Punkte erkennen."},
        {"tag": "TOOL #2 • TEXTE & MAILS", "title": "Perfekte E-Mails auf Knopfdruck", "body": "Stichpunkte eingeben – fertig formulierte Antwort in Sekunden erhalten.", "voice": "Tool zwei: Aus drei kurzen Stichpunkten in Sekunden eine professionelle E-Mail schreiben lassen."},
        {"tag": "TOOL #3 • NOTIZEN", "title": "Sprachnotizen automatisch strukturieren", "body": "Einfach reinsprechen – die KI macht daraus eine saubere To-Do-Liste.", "voice": "Tool drei: Einfach deine Gedanken einsprechen und automatisch eine saubere Aufgabenliste erhalten."},
        {"tag": "KOSTENLOS TESTEN", "title": "Direktlinks zu allen 3 Tools in der Bio", "body": "Speichere dir dieses Video für später und teste alle Tools kostenlos.", "voice": "Die Links zu allen drei kostenlosen Tools findest du jetzt in meiner Bio. Speichere dir das Video!"},
    ],
}
def load_font(size, bold=False, family="DejaVu Sans"):
    query = f"{family}:weight=bold" if bold else family
    try:
        path = fm.findfont(query)
        if path and os.path.exists(path):
            return ImageFont.truetype(path, size)
    except Exception:
        pass
    return ImageFont.load_default()


def topic_to_english_kw(title_txt):
    t_low = title_txt.lower()
    if any(w in t_low for w in ("online", "hause", "arbeit", "mail", "pdf", "checklisten", "vorlagen")):
        return "laptop home office desk"
    if any(w in t_low for w in ("handy", "app", "video", "kanal", "shorts", "reels")):
        return "smartphone social media creator"
    if any(w in t_low for w in ("geld", "affiliate", "provision", "verkaufen", "finanzen", "wege")):
        return "digital business finance laptop"
    return "artificial intelligence technology"


@st.cache_data(show_spinner=False)
def fetch_stock_photo(kw, seed_idx, pexels_key="", pixabay_key=""):
    import urllib.parse
    import requests
    if pexels_key:
        try:
            r = requests.get(
                f"https://pexels.com{urllib.parse.quote(kw)}&per_page=8&orientation=landscape",
                headers={"Authorization": pexels_key},
                timeout=10,
            )
            if r.status_code == 200:
                photos = r.json().get("photos", [])
                if photos:
                    img_url = photos[seed_idx % len(photos)]["src"]["large"]
                    ir = requests.get(img_url, timeout=10)
                    if ir.status_code == 200:
                        return Image.open(io.BytesIO(ir.content)).convert("RGB").resize((940, 540))
        except Exception:
            pass
    if pixabay_key:
        try:
            r = requests.get(
                f"https://pixabay.com{urllib.parse.quote(pixabay_key)}&q={urllib.parse.quote(kw)}&image_type=photo&orientation=horizontal&per_page=8",
                timeout=10,
            )
            if r.status_code == 200:
                hits = r.json().get("hits", [])
                if hits:
                    img_url = hits[seed_idx % len(hits)]["webformatURL"]
                    ir = requests.get(img_url, timeout=10)
                    if ir.status_code == 200:
                        return Image.open(io.BytesIO(ir.content)).convert("RGB").resize((940, 540))
        except Exception:
            pass
    return None


def fetch_topic_image(title_txt, seed_idx=0, pexels_key="", pixabay_key="", custom_bytes=None):
    if custom_bytes:
        try:
            return Image.open(io.BytesIO(custom_bytes)).convert("RGB").resize((940, 540))
        except Exception:
            pass
    kw = topic_to_english_kw(title_txt)
    stock = fetch_stock_photo(kw, seed_idx, pexels_key, pixabay_key)
    if stock is not None:
        return stock
    fallback = Image.new("RGB", (940, 540), (18, 32, 52))
    d = ImageDraw.Draw(fallback)
    for i in range(0, 940, 40):
        d.line([(i, 0), (i, 540)], fill=(28, 48, 76), width=1)
    for j in range(0, 540, 40):
        d.line([(0, j), (940, j)], fill=(28, 48, 76), width=1)
    d.ellipse([580, -80, 1020, 360], fill=(35, 95, 90))
    d.ellipse([-120, 220, 360, 660], fill=(45, 70, 125))
    d.rounded_rectangle([90, 120, 850, 420], radius=28, fill=(22, 38, 62), outline=(245, 197, 66), width=3)
    short_lbl = (title_txt[:26] + "...") if len(title_txt) > 26 else title_txt
    d.text((130, 245), short_lbl.upper(), font=load_font(34, bold=True), fill=(245, 197, 66))
    return fallback
def topic_to_english_kw(title_txt):
    t_low = title_txt.lower()
    if any(w in t_low for w in ("online", "hause", "arbeit", "mail", "pdf", "checklisten", "vorlagen")):
        return "laptop home office desk"
    if any(w in t_low for w in ("handy", "app", "video", "kanal", "shorts", "reels")):
        return "smartphone social media creator"
    if any(w in t_low for w in ("geld", "affiliate", "provision", "verkaufen", "finanzen", "wege")):
        return "digital business finance laptop"
    return "artificial intelligence technology"
def render_slide(slide, idx, total, theme, handle, font_fam="DejaVu Sans", title_sz=66, body_sz=46, use_bg_images=True, pexels_key="", pixabay_key=""):
    w, h = 1080, 1920
    img = Image.new("RGB", (w, h), theme["bg1"])
    draw = ImageDraw.Draw(img)
    c1, c2 = theme["bg1"], theme["bg2"]
    for y in range(h):
        ratio = y / h
        r = int(c1[0] * (1 - ratio) + c2[0] * ratio)
        g = int(c1[1] * (1 - ratio) + c2[1] * ratio)
        b = int(c1[2] * (1 - ratio) + c2[2] * ratio)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    bar_w = int((w - 160) / total)
    for i in range(total):
        x0 = 80 + i * (bar_w + 10)
        col = theme["accent"] if i <= idx else (70, 80, 100)
        draw.rounded_rectangle([x0, 75, x0 + bar_w - 10, 91], radius=8, fill=col)

    f_tag = load_font(36, bold=True, family=font_fam)
    f_title = load_font(title_sz, bold=True, family=font_fam)
    f_body = load_font(body_sz, bold=False, family=font_fam)
    f_foot = load_font(34, bold=True, family=font_fam)

    tag_txt = slide["tag"].upper()
    draw.rounded_rectangle([70, 165, 70 + min(len(tag_txt) * 26 + 70, 940), 245], radius=22, fill=theme["badge"], outline=theme["accent"], width=3)
    draw.text((105, 183), tag_txt, font=f_tag, fill=theme["accent"])

    bg = fetch_topic_image(slide["title"], idx, pexels_key, pixabay_key, slide.get("img_bytes")) if use_bg_images else None
    if bg is not None:
        mask = Image.new("L", (940, 540), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, 940, 540], radius=36, fill=255)
        img.paste(bg, (70, 285), mask)
        draw.rounded_rectangle([70, 285, 1010, 825], radius=36, outline=theme["accent"], width=4)
        card_top = 860
    else:
        card_top = 310

    draw.rounded_rectangle([70, card_top, w - 70, 1610], radius=40, fill=(15, 20, 35), outline=theme["accent"], width=4)

    title_wrap = max(12, int(1380 / max(title_sz, 30)))
    body_wrap = max(16, int(1380 / max(body_sz, 24)))

    y_cursor = card_top + 65
    for line in textwrap.wrap(slide["title"], width=title_wrap):
        draw.text((115, y_cursor), line, font=f_title, fill=theme["text"])
        y_cursor += int(title_sz * 1.24)

    draw.line([(115, y_cursor + 18), (380, y_cursor + 18)], fill=theme["accent"], width=6)
    y_cursor += 55

    for line in textwrap.wrap(slide["body"], width=body_wrap):
        draw.text((115, y_cursor), line, font=f_body, fill=(215, 222, 235))
        y_cursor += int(body_sz * 1.32)

    draw.text((115, 1525), f"SLIDE {idx + 1} / {total}", font=f_foot, fill=theme["accent"])
    if handle.strip():
        draw.text((75, 1750), handle.strip(), font=f_foot, fill=(180, 190, 210))
    return img
def generate_ai_slides(topic, api_key):
    from google import genai
    client = genai.Client(api_key=api_key)
    prompt = (
        f"Erstelle ein deutsches 5-teiliges Kurzvideo-Skript (TikTok / Reels / Shorts) zum Thema: '{topic}'. "
        "Seriös, praxisnah, ohne übertriebene Versprechen. Antworte NUR als reines JSON-Array mit exakt 5 Objekten "
        "und den Schlüsseln: 'tag' (max 22 Zeichen), 'title' (max 58 Zeichen), 'body' (max 115 Zeichen), 'voice' (natürlicher gesprochener Satz auf Deutsch, max 160 Zeichen)."
    )
    resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    raw = re.sub(r"^```json|```$", "", resp.text.strip(), flags=re.MULTILINE).strip()
    return json.loads(raw)[:5]


def build_mp4(slides, theme, handle, font_fam, title_sz, body_sz, use_bg_images=True, pexels_key="", pixabay_key=""):
    with tempfile.TemporaryDirectory() as tmp:
        clips = []
        for idx, sl in enumerate(slides):
            img = render_slide(sl, idx, len(slides), theme, handle, font_fam, title_sz, body_sz, use_bg_images, pexels_key, pixabay_key)
            img_path = os.path.join(tmp, f"slide_{idx}.png")
            mp3_path = os.path.join(tmp, f"voice_{idx}.mp3")
            img.save(img_path)
            gTTS(text=sl["voice"], lang="de").save(mp3_path)
            audio = AudioFileClip(mp3_path)
            dur = max(audio.duration + 0.45, 3.2)
            clips.append(ImageClip(img_path).set_duration(dur).set_audio(audio))
        final = concatenate_videoclips(clips, method="compose")
        out_path = os.path.join(tmp, "video_9_16.mp4")
        final.write_videofile(out_path, fps=24, codec="libx264", audio_codec="aac", verbose=False, logger=None)
        for c in clips:
            c.close()
        final.close()
        with open(out_path, "rb") as f:
            return f.read()


st.title("🎬 Affiliate Slideshow Studio (9:16)")
st.caption("Kostenlose Faceless-Videos für TikTok, Instagram Reels & YouTube Shorts • 1080×1920 MP4")

with st.sidebar:
    st.header("🎨 Design & Schrift")
    preset_name = st.selectbox("Vorlage wählen", list(PRESETS.keys()))
    if st.button("📥 Vorlage laden", use_container_width=True):
        st.session_state["slides"] = [dict(x) for x in PRESETS[preset_name]]
    theme_name = st.selectbox("Farb-Design", list(THEMES.keys()))
    handle_txt = st.text_input("Dein Kanal-Name (unten im Video)", value="@dein.kanal")
    font_label = st.selectbox("Schriftart", list(FONT_FAMILIES.keys()))
    font_fam = FONT_FAMILIES[font_label]
    title_sz = st.slider("Titel-Schriftgröße (px)", 48, 95, 66, step=2)
    body_sz = st.slider("Text-Schriftgröße (px)", 34, 68, 46, step=2)
    use_bg_images = st.checkbox("🖼️ Themen-Bilder im Hintergrund", value=True)
    pexels_key = st.text_input("Pexels API-Key (kostenlos auf ://pexels.com)", value=st.secrets.get("PEXELS_API_KEY", ""), type="password")
    pixabay_key = st.text_input("Pixabay API-Key (optional)", value=st.secrets.get("PIXABAY_API_KEY", ""), type="password")
    st.divider()
    st.subheader("🤖 KI-Skript-Generator")
    gemini_key = st.text_input("Gemini API-Key (für KI-Skripte)", value=st.secrets.get("GEMINI_API_KEY", ""), type="password")
    custom_topic = st.text_input("Eigenes Video-Thema", placeholder="z. B. 3 Wege 2026 mit KI nebenbei zu starten")
    if st.button("✨ 5 Slides per KI schreiben", use_container_width=True):
        if not gemini_key:
            st.warning("Bitte hinterlege kurz deinen kostenlosen Gemini API-Key.")
        elif not custom_topic.strip():
            st.warning("Bitte gib oben ein Thema ein.")
        else:
            with st.spinner("Schreibe 5 virale Slides..."):
                try:
                    st.session_state["slides"] = generate_ai_slides(custom_topic.strip(), gemini_key.strip())
                    st.success("5 neue Slides erstellt!")
                except Exception as exc:
                    st.error(f"KI-Hinweis: {exc}")

if "slides" not in st.session_state:
    st.session_state["slides"] = [dict(x) for x in PRESETS[preset_name]]

theme = THEMES[theme_name]
col_edit, col_prev = st.columns((1.35, 1.0))

with col_edit:
    st.subheader("📝 1. Texte, Bilder & Stimme anpassen")
    for i, sl in enumerate(st.session_state["slides"]):
        with st.expander(f"Slide {i+1}: {sl['title'][:42]}...", expanded=(i == 0)):
            sl["tag"] = st.text_input("Badge oben", value=sl["tag"], key=f"tag_{i}")
            sl["title"] = st.text_input("Haupttitel", value=sl["title"], key=f"title_{i}")
            sl["body"] = st.text_area("Untertitel / Erklärung", value=sl["body"], height=70, key=f"body_{i}")
            sl["voice"] = st.text_area("Gesprochener Text (KI-Stimme)", value=sl["voice"], height=70, key=f"voice_{i}")
            kw_raw = topic_to_english_kw(sl["title"]).strip()
            p_url = f"https://www.pexels.com/search/?q={kw_raw.replace(' ', '-')}"
            x_url = f"https://pixabay.com/images/search/laptop%20homeoffice%20desk/{kw_raw.replace(' ', '+')}/"
            st.markdown(
                f'<a href="{p_url}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:8px 14px;margin-right:8px;background:#1e293b;color:#f8fafc;border:1px solid #38bdf8;border-radius:8px;text-decoration:none;font-weight:600;">🔍 Pexels öffnen</a>'
                f'<a href="{x_url}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:8px 14px;background:#1e293b;color:#f8fafc;border:1px solid #34d399;border-radius:8px;text-decoration:none;font-weight:600;">🔍 Pixabay öffnen</a>',
                unsafe_allow_html=True,
            )
            up_img = st.file_uploader("Eigenes Bild für diese Slide (optional)", type=["png", "jpg", "jpeg"], key=f"up_{i}")
            if up_img is not None:
                sl["img_bytes"] = up_img.read()

with col_prev:
    st.subheader("📱 2. Live-Vorschau & MP4-Export")
    prev_idx = st.slider("Slide-Vorschau wählen", 1, len(st.session_state["slides"]), 1) - 1
    prev_img = render_slide(st.session_state["slides"][prev_idx], prev_idx, len(st.session_state["slides"]), theme, handle_txt, font_fam, title_sz, body_sz, use_bg_images, pexels_key.strip(), pixabay_key.strip())
    buf = io.BytesIO()
    prev_img.save(buf, format="PNG")
    st.image(buf.getvalue(), caption=f"Vorschau Slide {prev_idx+1} (1080×1920)", width=310)

    if st.button("🎬 Komplettes 9:16-Video (MP4) erstellen", type="primary", use_container_width=True):
        with st.spinner("Rendere 5 Slides + deutsche KI-Stimme (dauert ca. 10–15 Sek.)..."):
            st.session_state["mp4_bytes"] = build_mp4(st.session_state["slides"], theme, handle_txt, font_fam, title_sz, body_sz, use_bg_images, pexels_key.strip(), pixabay_key.strip())
        st.success("✅ Dein 9:16-Video ist fertig!")

    if "mp4_bytes" in st.session_state:
        st.video(st.session_state["mp4_bytes"])
        st.download_button(
            "⬇️ MP4-Video herunterladen (TikTok / Reels / Shorts)",
            data=st.session_state["mp4_bytes"],
            file_name="affiliate_short_9_16.mp4",
            mime="video/mp4",
            use_container_width=True,
        )
