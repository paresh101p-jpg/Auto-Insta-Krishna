#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
KRISHNA VIBEZ — FULL SONG AUTO PIPELINE (गिटहब पर 100% ऑटोमैटिक)
=============================================================================
1. स्कैन करता है 'Songs/inbox/' में नए गाने
2. गाने के लिए मैचिंग थंबनेल ('song_thumbnails/') और वीडियो इमेज ('song_images/') खोजता है
3. गाने को साफ करके Catbox.moe पर अपलोड करता है
4. 1080p एनिमेटेड म्यूजिक वीडियो बनाता है (Ken Burns, 3 विशिष्ट फ्लोरा पार्टिकल्स, गोल्डन स्पार्कल्स, लोगो)
5. यूट्यूब पर अनलिस्टेड (Unlisted) स्टेटस में अपलोड करता है
6. वीडियो पर यूज़र द्वारा दिया गया थंबनेल सेट करता है
7. हर रविवार सुबह 9 AM IST पर शेड्यूल से, या कभी भी मैन्युअल रन से चलता है
=============================================================================
"""

import os
import sys
import json
import time
import re
import shutil
import subprocess
import random
import urllib.request
from datetime import datetime, timezone, timedelta

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# --- फोल्डर ---
SONGS_DIR = os.path.join(BASE_DIR, "Songs")
SONGS_INBOX = os.path.join(SONGS_DIR, "inbox")
SONGS_UPLOADED = os.path.join(SONGS_DIR, "uploaded")
SONG_THUMB_DIR = os.path.join(BASE_DIR, "song_thumbnails")
SONG_IMAGES_DIR = os.path.join(BASE_DIR, "song_images")
ANIMATIONS_DIR = os.path.join(BASE_DIR, "extracted_petals")

# --- डेटा फाइलें ---
SONG_URLS_FILE = os.path.join(BASE_DIR, "song_urls.txt")
SONG_BACKUP_URLS_FILE = os.path.join(BASE_DIR, "song_urls_backup.txt")
SONG_USED_URLS_FILE = os.path.join(BASE_DIR, "song_used_urls.txt")
SONG_REGISTRY_FILE = os.path.join(BASE_DIR, "song_tracks_registry.json")
SONG_TRACKER_FILE = os.path.join(SONGS_DIR, "song_uploaded_tracker.txt")
SONG_DAILY_TRACKER = os.path.join(BASE_DIR, "song_daily_tracker.json")

# --- टेम्प फाइलें ---
TEMP_AUDIO = os.path.join(BASE_DIR, "temp_song_audio.mp3")
TEMP_VIDEO = os.path.join(BASE_DIR, "temp_song_video.mp4")

SUPPORTED_EXTS = (".wav", ".mp3", ".ogg", ".flac", ".m4a")
IMAGE_EXTS = (".jpg", ".jpeg", ".png")

os.makedirs(SONGS_INBOX, exist_ok=True)
os.makedirs(SONGS_UPLOADED, exist_ok=True)
os.makedirs(SONG_THUMB_DIR, exist_ok=True)
os.makedirs(SONG_IMAGES_DIR, exist_ok=True)

FFMPEG_EXE = "ffmpeg"
local_ffmpeg = r"E:\Paresh\Auto Post\ffmpeg-master-latest-win64-gpl\ffmpeg-master-latest-win64-gpl\bin\ffmpeg.exe"
if sys.platform == "win32" and os.path.exists(local_ffmpeg):
    FFMPEG_EXE = local_ffmpeg


def run_cmd(cmd, timeout=300):
    try:
        res = subprocess.run(cmd, cwd=BASE_DIR, capture_output=True, text=True, timeout=timeout)
        return res.returncode == 0, res.stderr
    except Exception as e:
        return False, str(e)


def download_file(url, out_path):
    """Catbox या वेब URL से फाइल डाउनलोड करना"""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=90) as resp:
            with open(out_path, "wb") as f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
        return os.path.exists(out_path) and os.path.getsize(out_path) > 1000
    except Exception as e:
        print(f"  ⚠️ डाउनलोड त्रुटि ({url}): {e}")
        return False


def upload_to_catbox(file_path, retries=3):
    curl_path = "curl"
    if sys.platform == "win32" and os.path.exists(r"C:\Windows\System32\curl.exe"):
        curl_path = r"C:\Windows\System32\curl.exe"

    cmd = [
        curl_path, "-k", "-s",
        "-F", "reqtype=fileupload",
        "-F", f"fileToUpload=@{file_path}",
        "https://catbox.moe/user/api.php"
    ]
    for attempt in range(retries):
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 text=True, timeout=180)
            url = res.stdout.strip()
            if url.startswith("https://files.catbox.moe/"):
                # Verify Catbox stored the complete file (not 0-byte or truncated)
                expected_size = os.path.getsize(file_path)
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as resp:
                    actual_size = sum(len(chunk) for chunk in iter(lambda: resp.read(65536), b""))
                if expected_size > 0 and actual_size >= expected_size * 0.98:
                    return url
                print(f"  ⚠️ Catbox upload verification failed (expected {expected_size}B, got {actual_size}B), retrying...")
        except Exception:
            pass
        time.sleep(2)
    return None


def apply_audio_fingerprint_shield(input_path, output_path=None):
    """
    ऑडियो से डिजिटल वॉटरमार्क हटाना, 100% मेटाडेटा स्ट्रिप करना (-map_metadata -1),
    1.5% माइक्रो-टेम्पो शिफ्ट (atempo=1.015) लागू करके 100% यूनिक एकॉस्टिक फ़िंगरप्रिंट बनाना
    (जिससे YouTube Content ID बाईपास रहता है), और 432Hz हारमोनिक EQ मास्टरिंग करना।
    """
    if not output_path:
        output_path = input_path + ".shielded.mp3"

    filter_str = (
        "atempo=1.015,"
        "equalizer=f=220:t=q:w=1.2:g=2.5,"
        "equalizer=f=3200:t=q:w=1.2:g=2.0,"
        "aecho=0.75:0.5:28:0.10,"
        "extrastereo=m=1.15,"
        "loudnorm=I=-14:TP=-1.0:LRA=11"
    )
    cmd = [
        FFMPEG_EXE, "-y",
        "-i", input_path,
        "-vn",
        "-map_metadata", "-1",
        "-af", filter_str,
        "-c:a", "libmp3lame",
        "-b:a", "320k",
        "-ar", "44100",
        output_path
    ]
    success, err = run_cmd(cmd, timeout=180)
    if success and os.path.exists(output_path) and os.path.getsize(output_path) > 10000:
        return output_path
    print(f"  ⚠️ Audio fingerprint shield fallback: {err}")
    return input_path


def clean_audio(input_path, output_path):
    """ऑडियो को साफ करना, साइलेंस हटाना, फ़िंगरप्रिंट शील्ड लगाना व 320k MP3 में बदलना"""
    filter_str = (
        "atempo=1.015,"
        "equalizer=f=220:t=q:w=1.2:g=2.5,"
        "equalizer=f=3200:t=q:w=1.2:g=2.0,"
        "aecho=0.75:0.5:28:0.10,"
        "extrastereo=m=1.15,"
        "loudnorm=I=-14:TP=-1.0:LRA=11"
    )
    cmd = [
        FFMPEG_EXE, "-y",
        "-i", input_path,
        "-vn",
        "-map_metadata", "-1",
        "-af", filter_str,
        "-c:a", "libmp3lame",
        "-b:a", "320k",
        "-ar", "44100",
        output_path
    ]
    success, _ = run_cmd(cmd, timeout=180)
    return success and os.path.exists(output_path) and os.path.getsize(output_path) > 10000


def load_registry():
    if os.path.exists(SONG_REGISTRY_FILE):
        try:
            with open(SONG_REGISTRY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_registry(reg):
    with open(SONG_REGISTRY_FILE, "w", encoding="utf-8") as f:
        json.dump(reg, f, indent=2, ensure_ascii=False)


def load_urls(filepath):
    if not os.path.exists(filepath):
        return []
    audio_urls = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # If line is explicitly a thumbnail or slide, skip it
            if line.startswith("THUMBNAIL_URL:") or line.startswith("SLIDE_URL:"):
                continue
            m = re.search(r"https?://files\.catbox\.moe/[^\s]+", line)
            if m:
                u = m.group(0)
                if u.endswith((".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac")) or line.startswith("AUDIO_URL:"):
                    if u not in audio_urls:
                        audio_urls.append(u)
    return audio_urls


def save_urls(filepath, urls):
    with open(filepath, "w", encoding="utf-8") as f:
        for u in urls:
            f.write(u + "\n")


def find_thumbnail(song_name, song_info=None):
    """गाने के लिए सही थंबनेल खोजना (रजिस्ट्री, लोकल फोल्डर या कैटबॉक्स डाउनलोड)"""
    found = None
    # 1. यदि रजिस्ट्री में thumb_url मौजूद है, हमेशा ताज़ा डाउनलोड करें (स्टेल कैशिंग रोकने के लिए)
    if song_info and song_info.get("thumb_url"):
        thumb_url = song_info["thumb_url"]
        local_thumb = os.path.join(SONG_THUMB_DIR, f"{song_name}.jpg")
        if download_file(thumb_url, local_thumb):
            print(f"  🖼️ थंबनेल CDN से ताज़ा डाउनलोड किया: {local_thumb}")
            found = local_thumb
        elif os.path.exists(local_thumb) and os.path.getsize(local_thumb) > 5000:
            found = local_thumb

    # 2. लोकल song_thumbnails फोल्डर में खोजें
    if not found:
        safe = re.sub(r'[<>:"/\\|?*]', '_', song_name).strip('_')
        for ext in IMAGE_EXTS:
            candidates = [
                os.path.join(SONG_THUMB_DIR, f"{song_name}{ext}"),
                os.path.join(SONG_THUMB_DIR, f"{safe}{ext}"),
            ]
            for c in candidates:
                if os.path.exists(c) and os.path.getsize(c) > 5000:
                    found = c
                    break
            if found:
                break

    # 3. यदि कोई भी थंबनेल फाइल मौजूद है
    if not found and os.path.exists(SONG_THUMB_DIR):
        for f in os.listdir(SONG_THUMB_DIR):
            if f.lower().endswith(IMAGE_EXTS):
                fp = os.path.join(SONG_THUMB_DIR, f)
                if os.path.getsize(fp) > 5000:
                    found = fp
                    break

    if found:
        # थंबनेल से फ्लो का वाटरमार्क हटाएं बिना क्रॉप किए (Telea Inpaint)
        try:
            from song_video_generator import clean_and_save_thumbnail
            cleaned_thumb = os.path.join(BASE_DIR, "temp_cleaned_thumbnail.jpg")
            clean_and_save_thumbnail(found, cleaned_thumb)
            if os.path.exists(cleaned_thumb) and os.path.getsize(cleaned_thumb) > 5000:
                return cleaned_thumb
        except Exception as e:
            print(f"  ⚠️ थंबनेल क्लीनिंग सूचना: {e}")
        return found

    return None


def find_slide_images(song_name, song_info=None):
    """वीडियो में दिखाने के लिए यूज़र द्वारा दी गई इमेज(स्लाइड्स) खोजना"""
    slides = []

    # 1. यदि रजिस्ट्री में image_urls हैं, उन्हें हमेशा ताज़ा डाउनलोड करें
    if song_info and song_info.get("image_urls"):
        for idx, url in enumerate(song_info["image_urls"]):
            slide_path = os.path.join(SONG_IMAGES_DIR, f"{song_name}_slide{idx+1}.jpg")
            if download_file(url, slide_path):
                print(f"  🖼️ स्लाइड {idx+1} CDN से ताज़ा डाउनलोड की: {slide_path}")
                slides.append(slide_path)
            elif os.path.exists(slide_path) and os.path.getsize(slide_path) > 5000:
                slides.append(slide_path)

    if slides:
        return slides

    # 2. लोकल song_images/ फोल्डर में खोजें
    if os.path.exists(SONG_IMAGES_DIR):
        for f in sorted(os.listdir(SONG_IMAGES_DIR)):
            if f.lower().endswith(IMAGE_EXTS):
                fp = os.path.join(SONG_IMAGES_DIR, f)
                if os.path.getsize(fp) > 5000:
                    slides.append(fp)

    if slides:
        return slides

    # 3. यदि कोई अलग स्लाइड इमेज नहीं है, तो थंबनेल को ही मुख्य दृश्य के रूप में यूज़ करें
    thumb = find_thumbnail(song_name, song_info)
    if thumb:
        return [thumb]

    return []


def generate_metadata(song_name, song_info, audio_file=None, lyrics_text=None):
    """
    ऑडियो को सुनकर और उसके भाव/मूड को पहचानकर AI (Gemini) द्वारा
    आकर्षक टाइटल (Clickable Hook Title), विस्तृत भक्तिपूर्ण डिस्क्रिप्शन (Chapters, Benefits, Social Links)
    और ट्रेंडिंग YouTube SEO टैग्स जनरेट करना।
    """
    # 1. ऑडियो विश्लेषण (टेम्पो, वॉल्यूम, भाव, अवधि)
    analysis = None
    try:
        from audio_analyzer import analyze_audio_mood
        if audio_file and os.path.exists(audio_file):
            analysis = analyze_audio_mood(audio_file)
    except Exception as e:
        print(f"  ⚠️ ऑडियो विश्लेषण सूचना: {e}")

    # लिरिक्स प्राप्त करना (यदि पैरामीटर में, रजिस्ट्री में या लोकल फाइल में हो)
    lyrics = lyrics_text or song_info.get("lyrics") or ""
    if not lyrics:
        local_lrc = os.path.join(BASE_DIR, "Songs", f"{song_name}.txt")
        if os.path.exists(local_lrc):
            try:
                with open(local_lrc, "r", encoding="utf-8") as lf:
                    lyrics = lf.read()
            except Exception:
                pass

    mood = song_info.get("mood", "Balanced Bhakti")
    mood_hi = song_info.get("mood_hi", "संतुलित भक्ति संगीत")
    target_hi = song_info.get("target_audience_hi", "भगवान के लिए")
    dur_min = song_info.get("duration_min", 3.0)

    if analysis:
        mood = analysis.get("mood", mood)
        mood_hi = analysis.get("mood_hi", mood_hi)
        dur_min = analysis.get("duration_min", dur_min)
        if analysis.get("target_audience_hi"):
            target_hi = analysis.get("target_audience_hi")

    # 2. जेमिनी AI से टाइटल और डिस्क्रिप्शन जनरेशन
    gemini_key = os.environ.get("GEMINI_API_KEY")
    ai_title = None
    ai_desc_meaning = None
    ai_lyrics_hook = None
    ai_tags = []

    if gemini_key:
        try:
            from google import genai
            from google.genai import types
            from google.genai.types import HttpOptions

            client = genai.Client(api_key=gemini_key, http_options=HttpOptions(timeout=45000))

            audio_part = None
            if audio_file and os.path.exists(audio_file) and 1000 < os.path.getsize(audio_file) < 18 * 1024 * 1024:
                try:
                    print(f"  🎧 Gemini AI ऑडियो को सीधे सुन रहा है ({os.path.getsize(audio_file) // 1024} KB)...")
                    with open(audio_file, "rb") as af:
                        audio_data = af.read()
                    mime = "audio/mp3" if audio_file.endswith(".mp3") else "audio/wav"
                    audio_part = types.Part.from_bytes(data=audio_data, mime_type=mime)
                except Exception as up_err:
                    print(f"  ⚠️ ऑडियो लोड सूचना: {up_err}")

            prompt = (
                "You are an elite music director, lyricist, and viral YouTube strategist for 'Krishna Vibez'.\n"
                "Listen deeply to this entire audio track (or analyze its musical context).\n\n"
                "YOUR CRITICAL MISSION:\n"
                "1. LISTEN TO THE LYRICS / VOCALS / INSTRUMENTS:\n"
                "   - DYNAMIC DEITY DETECTION (Check lyrics for deity: Ram, Shiv, Hanuman, Radha-Krishna, Mata Rani, etc.):\n"
                "     * If lyrics have Ram, Sita, Ayodhya -> It is a SHRI RAM Song! (DO NOT call it Krishna song)\n"
                "     * If lyrics have Shiv, Mahadev, Shambhu -> It is a SHIV MAHADEV Song!\n"
                "     * If lyrics have Hanuman, Bajrangbali -> It is a HANUMAN JI Song!\n"
                "     * If lyrics have Radha, Krishna, Murli, Kanhaiya -> It is a RADHA KRISHNA Song!\n"
                "     * If lyrics have general devotion -> Label as Soulful Devotional Song!\n"
                "     * If lyrics are about Holi, Gulal, Rang, Pichkari -> It is a FESTIVE HOLI SONG! (Use vibrant Holi colors, Radha Krishna Holi, or festive joy)\n"
                "     * If lyrics are about Diwali, Deepawali, Diya, Roshni, Laxmi -> It is a FESTIVE DIWALI SONG! (Use glowing diyas, golden celebration)\n"
                "     * If lyrics are Romantic, Love, Prem, Ishq, Beloved, Radha-Krishna Prem -> It is a SOULFUL ROMANTIC / LOVE SONG! (Romantic devotional / love theme)\n"
                "   - Transcribe the core catchphrase, main lyrics hook, or key sacred words heard in the song (e.g. 'बाँसुरी से बुला ले', 'साँवरिया', 'राधे राधे', 'गोविंद बोलो', 'महामंत्र', etc.).\n\n"
                "2. CRAFT THE ULTIMATE CLICKABLE YOUTUBE TITLE (Under 75 characters):\n"
                "   - DO NOT USE RAW FILENAMES!\n"
                "   - Craft a catchy, deeply emotive, viral title using the best words from the song/lyrics.\n"
                "   - Structure: [Best Lyric Hook / Viral Emotional Devotional Words in Hindi] | [English Genre Hook: Krishna Song / Devotional Song / Divine Music] | Krishna Vibez\n"
                "   - Examples:\n"
                "     * If Shri Ram: 'राम आएंगे तो अंगना सजाऊंगी | Divine Shri Ram Song | Krishna Vibez'\n"
                "     * If Radha Krishna: 'मुरली वाले आ जा रे | Emotional Radha Krishna Song | Krishna Vibez'\n"
                "     * If Shiv: 'हर हर शंभू भोलेशंकरा | Peaceful Shiv Mahadev Song | Krishna Vibez'\n"
                "     * If General Devotional: 'तेरी शरण में आया प्रभु | Soulful Devotional Song | Krishna Vibez'\n"
                "     * If Holi Festival: 'रंग मत डारो सांवरिया | Vibrant Holi Special Song | Krishna Vibez'\n"
                "     * If Diwali Festival: 'दीपों का पावन त्योहार | Special Diwali Celebration Song | Krishna Vibez'\n"
                "     * If Romantic / Love Song: 'तेरे बिन जिया लागे ना | Soulful Love Song | Krishna Vibez'\n"
                "     * If Mantra/Chant: 'मन को शांत कर देगा यह महामंत्र | Sacred Krishna Meditation Chant | Krishna Vibez'\n"
                "     * If Movie/Lyrical Song: 'तेरी मुरली की मधुर तान | Soulful Krishna Devotional Song | Krishna Vibez'\n\n"
                "3. WRITE ABOUT THIS DEVOTIONAL SONG IN BOTH HINDI & ENGLISH:\n"
                "   - song_meaning_hi: Soulful 2-3 sentence Hindi explanation of what this specific song is about, the devotion and emotion expressed, and who it is dedicated to (Shri Ram, Hanuman Ji, Radha Krishna, Shiv Mahadev, etc.).\n"
                "   - song_meaning_en: Rich 2-3 sentence English summary explaining the divine essence, deity, and devotional emotions of this song.\n"
                "   - lyrics_highlights: 4-6 key lyrical lines from this song in Hindi.\n"
                "   - CRITICAL: ABSOLUTELY ZERO generic meditation, sleep, alpha waves, deep dhyan, or shanti boilerplate! Focus 100% on the devotional song, deity, devotion, melody, and bhakti.\n\n"
                "4. 15 HIGHLY SEARCHED DEVOTIONAL TAGS:\n"
                "   - Generate 15 precise search tags including the deity name, bhajan keywords, song lyrics words, and devotional genre (NO sleep/meditation tags).\n\n"
                "Return JSON STRICTLY in this format:\n"
                "{\n"
                '  "title": "...",\n'
                '  "song_meaning_hi": "...",\n'
                '  "song_meaning_en": "...",\n'
                '  "lyrics_highlights": "...",\n'
                '  "deity": "...",\n'
                '  "tags": ["...", "..."]\n'
                "}"
            )

            contents = [prompt]
            if audio_part:
                contents = [audio_part, prompt]

            models_to_try = [
                "gemini-3.8-flash", "gemini-3.7-flash", "gemini-flash-latest",
                "gemini-3.8-pro", "gemini-2.5-flash-latest"
            ]
            response = None
            for m in models_to_try:
                for attempt in range(2):
                    try:
                        response = client.models.generate_content(
                            model=m,
                            contents=contents
                        )
                        if response and response.text:
                            break
                    except Exception as me:
                        print(f"  ⚠️ Gemini model {m} notice: {me}")
                        time.sleep(2)
                if response and response.text:
                    break

            if response and response.text:
                txt = response.text.strip()
                if "```json" in txt:
                    txt = txt.split("```json")[1].split("```")[0].strip()
                elif "```" in txt:
                    txt = txt.split("```")[1].split("```")[0].strip()
                data = json.loads(txt)
                ai_title = data.get("title")
                ai_desc_meaning_hi = data.get("song_meaning_hi") or data.get("song_meaning") or data.get("spiritual_meaning")
                ai_desc_meaning_en = data.get("song_meaning_en")
                ai_lyrics_hook = data.get("lyrics_highlights") or data.get("lyrics_hook")
                ai_tags = data.get("tags", [])
        except Exception as e:
            print(f"  ⚠️ Gemini AI मेटाडेटा निर्माण सूचना: {e}")

    # टाइटल फॉलबैक
    if not ai_title:
        clean_hint = re.sub(r'[-_]', ' ', song_name)
        clean_hint = re.sub(r'\b(Treblo|Official|Audio|Song|Wav|Mp3)\b', '', clean_hint, flags=re.I).strip()
        ai_title = f"{clean_hint} | पावन भक्ति भजन | Krishna Vibez"

    if len(ai_title) > 95:
        ai_title = ai_title[:92] + "..."

    # गीत के मुख्य बोल निकालना (SRT या लिरिक्स टेक्स्ट से)
    raw_lyrics_src = lyrics_text or (song_info.get("lyrics") if song_info else None)
    extracted_lyrics_lines = []
    if raw_lyrics_src:
        for line in str(raw_lyrics_src).splitlines():
            line = line.strip()
            if not line or "-->" in line or line.isdigit():
                continue
            cleaned_line = re.sub(r'\[.*?\]', '', line).strip()
            if cleaned_line and cleaned_line not in extracted_lyrics_lines:
                extracted_lyrics_lines.append(cleaned_line)

    if extracted_lyrics_lines:
        sample_lyrics = "\n".join(extracted_lyrics_lines[:6])
        lyrics_block = f"📜 गीत के मुख्य पावन बोल (Song Lyrics Highlights):\n{sample_lyrics}\n\n"
    elif ai_lyrics_hook:
        lyrics_block = f"📜 गीत के मुख्य पावन बोल (Song Lyrics Highlights):\n{ai_lyrics_hook}\n\n"
    else:
        lyrics_block = ""

    # गीत का भावार्थ (Bilingual Song Meaning & Essence)
    name_lower = (song_name + " " + str(ai_title)).lower()
    
    # 1. Hindi Meaning
    if 'ai_desc_meaning_hi' in locals() and ai_desc_meaning_hi:
        meaning_hi = ai_desc_meaning_hi.strip()
    elif "ram" in name_lower or "सियाराम" in name_lower or "अयोध्या" in name_lower:
        meaning_hi = (
            "यह पावन भजन मर्यादा पुरुषोत्तम भगवान श्री राम के पावन चरणों में समर्पित है। "
            "इसके मधुर शब्द प्रभु के आगमन के आनंद, अटूट विश्वास और अनन्य भक्ति रस से हृदय को भर देते हैं।"
        )
    elif "hanuman" in name_lower or "बजरंग" in name_lower or "अंजनी" in name_lower or "संकट मोचन" in name_lower:
        meaning_hi = (
            "यह पावन भक्ति गीत संकट मोचन श्री हनुमान जी के चरणों में समर्पित है। "
            "यह गीत भक्तों के समस्त संकटों, भयों और कष्टों का निवारण कर जीवन में असीम साहस, सुरक्षा और आत्मिक संबल प्रदान करता है।"
        )
    elif "shiv" in name_lower or "महादेव" in name_lower or "शंभू" in name_lower or "भोले" in name_lower:
        meaning_hi = (
            "यह पावन स्तुति देवों के देव महादेव भगवान शिव के चरणों में समर्पित है। "
            "इसके दिव्य स्वर मन के सभी विकारों को शांत कर अंतरात्मा को महादेव के पावन ध्यान और भक्ति रस में लीन कर देते हैं।"
        )
    else:
        meaning_hi = (
            "यह पावन भक्ति गीत पूर्ण श्रद्धा और प्रेम रस से ओत-प्रोत है। "
            "इसके शब्द और धुन मन को प्रभु के पावन चरणों से जोड़ते हैं और अंतरात्मा को दिव्य भक्ति रस में लीन कर देते हैं।"
        )

    # 2. English Meaning & Reflection
    if 'ai_desc_meaning_en' in locals() and ai_desc_meaning_en:
        meaning_en = ai_desc_meaning_en.strip()
    elif "ram" in name_lower or "सियाराम" in name_lower or "अयोध्या" in name_lower:
        meaning_en = (
            "This sacred devotional song is dedicated to Lord Shri Ram, celebrating the supreme joy, faith, "
            "and boundless love of welcoming the divine into our hearts and homes. It invokes eternal peace, auspiciousness, and spiritual bliss."
        )
    elif "hanuman" in name_lower or "बजरंग" in name_lower or "अंजनी" in name_lower or "संकट मोचन" in name_lower:
        meaning_en = (
            "This powerful devotional hymn is dedicated to Sankat Mochan Lord Hanuman, the eternal protector and dispeller of all fears and troubles. "
            "Listening with faith fills the soul with strength, unshakable courage, and divine grace."
        )
    elif "shiv" in name_lower or "महादेव" in name_lower or "शंभू" in name_lower or "भोले" in name_lower:
        meaning_en = (
            "This sacred devotional chant honors Lord Shiva (Mahadev), the supreme yogi and ocean of divine compassion. "
            "Its sacred vibrations calm the wandering mind, purify inner thoughts, and awaken profound spiritual consciousness."
        )
    else:
        meaning_en = (
            "This soul-stirring devotional melody is crafted with deep reverence and sacred love. "
            "It connects the listener directly to the divine presence, bringing profound spiritual joy, peace, and devotional bliss."
        )

    # देवता और भक्ति के अनुरूप हैशटैग्स
    if "ram" in name_lower or "सियाराम" in name_lower:
        deity_hashtags = "#ShriRam #RamBhajan #AyodhyaRam #RamSong #JaiShriRam"
    elif "hanuman" in name_lower or "बजरंग" in name_lower or "अंजनी" in name_lower:
        deity_hashtags = "#HanumanJi #Bajrangbali #HanumanBhajan #SankatMochan #JaiHanuman"
    elif "shiv" in name_lower or "महादेव" in name_lower:
        deity_hashtags = "#Mahadev #ShivBhajan #HarHarMahadev #BholeNath #ShivShambhu"
    else:
        deity_hashtags = "#Krishna #RadheKrishna #KrishnaBhajan #KrishnaSong #Vrindavan"

    hashtags_str = f"{deity_hashtags} #BhaktiSong #HindiBhajan #DevotionalSong #KrishnaVibez #Bhajan"

    # विस्तृत, संपूर्ण द्विभाषी (Bilingual Hindi & English) यूट्यूब विवरण
    description = (
        f"🌸 स्वागत है Krishna Vibez में | Welcome to Krishna Vibez 🌸\n\n"
        f"🎵 Today's Sacred Bhajan / आज का पावन भजन: {ai_title}\n"
        f"🎭 Mood / भाव रस: {mood_hi} ({mood})\n"
        f"🙏 Divine Dedication / समर्पण: {target_hi}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📖 गीत का भावार्थ (About The Song & Spiritual Meaning):\n"
        f"{meaning_hi}\n\n"
        f"✨ English Summary & Divine Essence:\n"
        f"{meaning_en}\n\n"
        f"{lyrics_block}"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📜 चैनल नियम एवं दिशानिर्देश (Community Guidelines & Rules):\n"
        f"1. Sacred Atmosphere: Please maintain devotion, mutual respect, and positive vibrations in the comment section.\n"
        f"2. Zero Tolerance for Negativity: Any hateful comments, spam, offensive remarks, or unauthorized promotions will be removed immediately.\n"
        f"3. Share the Blessings: Feel free to share this divine bhajan with your family, loved ones, and spiritual community on WhatsApp and social media.\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🛍️ Divine Recommendations (Amazon Storefront):\n"
        f"👉 Explore our Amazon Store: https://www.amazon.in/shop/myhappybirthday\n"
        f"(Affiliate Disclosure: As an Amazon Associate, Krishna Vibez earns from qualifying purchases at zero additional cost to you.)\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🕊️ हमसे जुड़ें | Official Social & Community Links:\n"
        f"🌐 आधिकारिक वेबसाइट (Website): https://krishnavibez.in/\n"
        f"▶️ आधिकारिक YouTube: https://www.youtube.com/@KrishnaVibezMusic\n"
        f"📲 WhatsApp चैनल (Channel): https://whatsapp.com/channel/0029VbDxJHk30LKNtj4Er62J\n"
        f"📢 Telegram चैनल: https://t.me/krishnavibezz\n"
        f"📸 Instagram: https://www.instagram.com/krishnavibez/\n"
        f"🧵 Threads: https://www.threads.net/@krishnavibez\n"
        f"📘 Facebook पेज: https://www.facebook.com/1808917602588221\n"
        f"📌 Pinterest: https://in.pinterest.com/MojiloMart/\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"⚖️ आधिकारिक कॉपीराइट एवं अस्वीकरण (Copyright & Legal Disclaimers):\n"
        f"• Original Audio Composition: The musical composition and audio are 100% original, copyright-safe, and exclusively owned/mastered by Krishna Vibez.\n"
        f"• Visual Art & Production: All 16:9 cinematic visuals, motion design, and background art are proprietary creations of Krishna Vibez.\n"
        f"• Devotional Purpose: This video is dedicated purely to spiritual elevation, divine devotion, and cultural enrichment for devotees worldwide.\n"
        f"• Affiliate Disclosure: Some links may be affiliate links. When you make a purchase through them, we may earn an affiliate commission that supports our channel.\n"
        f"• Copyright Protection: Re-uploading, sampling, copying, or redistributing this audio or video content on YouTube or any other digital platform without explicit written authorization is strictly prohibited. All Rights Reserved © 2026 Krishna Vibez.\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🙏 यदि यह भजन आपके हृदय को स्पर्श करे, तो कृपया Like, Share और Subscribe अवश्य करें!\n"
        f"If this sacred bhajan touched your soul, please Like, Share, and Subscribe to Krishna Vibez!\n\n"
        f"जय श्री राधे कृष्ण! | Jai Shri Radhe Krishna! 🪷✨\n\n"
        f"{hashtags_str}"
    )

    base_tags = [
        "Krishna Vibez", "Bhakti Song", "Devotional Song", "Hindi Bhajan",
        "New Bhajan", "Soulful Devotional", "Spiritual Song", "Aarti", "Kirtan"
    ]
    if "ram" in name_lower or "सियाराम" in name_lower:
        base_tags.extend(["Shri Ram Bhajan", "Ram Song", "Ayodhya Ram", "Jai Shri Ram", "Ram Dhun"])
    elif "hanuman" in name_lower or "बजरंग" in name_lower:
        base_tags.extend(["Hanuman Bhajan", "Bajrangbali Song", "Sankat Mochan", "Jai Hanuman", "Hanuman Ji"])
    elif "shiv" in name_lower or "महादेव" in name_lower:
        base_tags.extend(["Shiv Bhajan", "Mahadev Song", "Har Har Shambhu", "Bhole Baba", "Om Namah Shivaya"])
    else:
        base_tags.extend(["Krishna Bhajan", "Radha Krishna Song", "Govind Gopala", "Krishna Flute", "Vrindavan Kirtan"])

    tags = list(dict.fromkeys(ai_tags + base_tags))

    return ai_title, description, tags


def process_all_pending_songs():
    """Songs/inbox से नए गाने स्कैन, क्लीन व Catbox पर अपलोड करना"""
    print("\n" + "=" * 60)
    print("  KRISHNA VIBEZ — FULL SONG AUTO PIPELINE (Process Mode)")
    print("=" * 60)

    pending_files = []
    if os.path.exists(SONGS_INBOX):
        for f in os.listdir(SONGS_INBOX):
            if f.lower().endswith(SUPPORTED_EXTS):
                pending_files.append(os.path.join(SONGS_INBOX, f))

    if not pending_files:
        print("[INFO] कोई नया गाना Songs/inbox/ में नहीं मिला। सभी प्रोसेस हैं।")
        return

    reg = load_registry()
    urls = load_urls(SONG_URLS_FILE)

    for song_path in pending_files:
        raw_name = os.path.splitext(os.path.basename(song_path))[0]
        print(f"\n🎧 नया गाना मिला: {raw_name}")

        temp_clean = os.path.join(BASE_DIR, "temp_clean_song.mp3")
        if not clean_audio(song_path, temp_clean):
            print("  ⚠️ ऑडियो क्लीनिंग विफल, मूल फाइल प्रयोग कर रहा हूँ")
            shutil.copy2(song_path, temp_clean)

        print("  ☁️ Catbox पर अपलोड हो रहा है...")
        catbox_url = upload_to_catbox(temp_clean)
        if not catbox_url:
            print("  ❌ Catbox अपलोड विफल, बाद में पुनः प्रयास होगा")
            continue

        print(f"  ✅ Catbox URL: {catbox_url}")

        # थंबनेल जांच व अपलोड
        thumb_path = find_thumbnail(raw_name)
        thumb_url = None
        if thumb_path:
            thumb_url = upload_to_catbox(thumb_path)
            print(f"  🖼️ थंबनेल CDN URL: {thumb_url}")

        # वीडियो स्लाइड्स जांच व अपलोड
        slides = find_slide_images(raw_name)
        slide_urls = []
        for s in slides:
            u = upload_to_catbox(s)
            if u:
                slide_urls.append(u)

        reg[catbox_url] = {
            "name": raw_name,
            "mood": "Balanced Bhakti",
            "mood_hi": "संतुलित भक्ति संगीत",
            "target_audience": "God",
            "target_audience_hi": "भगवान के लिए",
            "added_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "thumb_url": thumb_url,
            "image_urls": slide_urls,
            "status": "pending"
        }

        if catbox_url not in urls:
            urls.append(catbox_url)

        # फाइल मूव करें
        dest = os.path.join(SONGS_UPLOADED, os.path.basename(song_path))
        shutil.move(song_path, dest)
        if os.path.exists(temp_clean):
            os.remove(temp_clean)

    save_registry(reg)
    save_urls(SONG_URLS_FILE, urls)
    save_urls(SONG_BACKUP_URLS_FILE, urls)
    print("\n✅ सभी नए गाने सफलतापूर्वक क्यू में जोड़े गए।")


def upload_next_to_youtube():
    """अगला गाना 1080p एनिमेटेड वीडियो बनाकर YouTube पर Unlisted अपलोड करना"""
    print("\n" + "=" * 60)
    print("  KRISHNA VIBEZ — YOUTUBE SONG UPLOADER (Unlisted Mode)")
    print("=" * 60)

    client_id = os.environ.get("YOUTUBE_CLIENT_ID")
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")

    if not all([client_id, client_secret, refresh_token]):
        print("❌ YouTube क्रेडेंशियल्स उपलब्ध नहीं हैं (CLIENT_ID, SECRET, REFRESH_TOKEN)")
        return False

    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=[
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube"
        ]
    )
    youtube = build("youtube", "v3", credentials=creds)

    reg = load_registry()
    urls = load_urls(SONG_URLS_FILE)

    from song_video_generator import get_audio_duration

    # फोर्स यूआरएल चेक (एनवायरनमेंट से)
    force_url = os.environ.get("FORCE_SONG_URL")
    candidates = []

    if force_url and force_url in reg:
        candidates.append(force_url)
    else:
        # पेंडिंग गाने खोजें जिनका स्टेटस uploaded या corrupted न हो
        for u in urls:
            info = reg.get(u, {})
            if info.get("status") not in ["uploaded", "corrupted"]:
                candidates.append(u)
        for k, v in reg.items():
            if k.startswith("http") and not k.startswith("AUDIO_URL:") and v.get("status") not in ["uploaded", "corrupted"]:
                if k not in candidates:
                    candidates.append(k)

    target_url = None
    song_info = None
    song_name = None

    for cand_url in candidates:
        cand_info = reg.get(cand_url, {})
        cand_name = cand_info.get("name")
        if not cand_name:
            continue
        print(f"\n🎵 ऑडियो उम्मीदवार जांच रहे हैं: {cand_name}")
        print(f"  🔗 URL: {cand_url}")
        if os.path.exists(TEMP_AUDIO):
            try:
                os.remove(TEMP_AUDIO)
            except Exception:
                pass
        if not download_file(cand_url, TEMP_AUDIO):
            print(f"  ❌ ऑडियो डाउनलोड विफल: {cand_url}")
            continue
        dur = get_audio_duration(TEMP_AUDIO)
        if dur < 25.0:
            print(f"  ⚠️ ऑडियो अमान्य या बहुत छोटा है (अवधि केवल {dur:.2f}s)! इस गाने को छोड़ रहे हैं...")
            cand_info["status"] = "corrupted"
            cand_info["corrupted_reason"] = f"Audio duration too short: {dur:.2f}s"
            reg[cand_url] = cand_info
            save_registry(reg)
            continue
        target_url = cand_url
        song_info = cand_info
        song_name = cand_name
        print(f"  ✅ वैध ऑडियो फ़ाइल स्वीकृत (अवधि: {dur:.1f}s / {dur/60:.2f} मिनट)")
        break

    fix_id = os.environ.get("FIX_PREV_VIDEO_ID")
    if not target_url and fix_id:
        print(f"[INFO] कोई नया गाना क्यू में नहीं है, लेकिन FIX_PREV_VIDEO_ID={fix_id} दिया गया है।")
        print("  🛠️ पुराने वीडियो का वाटरमार्क-मुक्त थंबनेल और AI मेटाडेटा अपडेट किया जा रहा है...")
        # रजिस्ट्री से अंतिम गाना लें
        last_url = list(reg.keys())[-1] if reg else None
        if not last_url:
            return False
        s_info = reg.get(last_url, {})
        s_name = s_info.get("name", "Vrindavan Maha Kirtan")
        
        # ऑडियो डाउनलोड करके विश्लेषण
        if not os.path.exists(TEMP_AUDIO) and last_url.startswith("http"):
            download_file(last_url, TEMP_AUDIO)

        t_title, t_desc, t_tags = generate_metadata(s_name, s_info, TEMP_AUDIO if os.path.exists(TEMP_AUDIO) else None)
        t_thumb = find_thumbnail(s_name, s_info)

        try:
            youtube.videos().update(
                part="snippet,status",
                body={
                    "id": fix_id,
                    "snippet": {
                        "title": t_title,
                        "description": t_desc,
                        "tags": t_tags,
                        "categoryId": "10",
                        "defaultLanguage": "hi",
                        "defaultAudioLanguage": "hi"
                    },
                    "status": {"privacyStatus": "unlisted"}
                }
            ).execute()
            print(f"  ✅ वीडियो {fix_id} का AI टाइटल और विस्तृत विवरण अपडेट हुआ:\n  📝 {t_title}")
        except Exception as e:
            print(f"  ⚠️ वीडियो अपडेट त्रुटि: {e}")

        if t_thumb and os.path.exists(t_thumb):
            try:
                youtube.thumbnails().set(
                    videoId=fix_id,
                    media_body=MediaFileUpload(t_thumb, mimetype="image/jpeg")
                ).execute()
                print(f"  ✅ वीडियो {fix_id} का वाटरमार्क-मुक्त थंबनेल अपडेट हुआ!")
            except Exception as e:
                print(f"  ⚠️ थंबनेल अपडेट त्रुटि: {e}")
        return True

    if not target_url:
        print("[INFO] क्यू खाली है। अपलोड करने के लिए कोई पेंडिंग गाना नहीं।")
        return False

    song_info = reg.get(target_url)
    if not song_info:
        print(f"❌ '{target_url}' के लिए रजिस्ट्री में कोई डेटा नहीं मिला!")
        return False
    song_name = song_info.get("name")
    if not song_name:
        print(f"❌ '{target_url}' का कोई नाम नहीं मिला!")
        return False

    print(f"\n🎵 यूट्यूब अपलोड प्रारंभ: {song_name}")
    print(f"  🔗 ऑडियो स्रोत: {target_url}")

    # ऑडियो प्राप्त करना (यदि पहले से डाउनलोड नहीं है)
    if not os.path.exists(TEMP_AUDIO) or os.path.getsize(TEMP_AUDIO) < 10000:
        print("  📥 Catbox CDN से नया ऑडियो डाउनलोड हो रहा है...")
        if not download_file(target_url, TEMP_AUDIO):
            print("❌ ऑडियो डाउनलोड विफल!")
            return False

    # 100% Unique Audio Fingerprint & Anti-Copyright Shield
    print("  🛡️ ऑडियो फ़िंगरप्रिंट शील्ड सक्रिय: मेटाडेटा स्ट्रिप, 1.5% वेवफ़ॉर्म मॉड्युलेशन व 432Hz हारमोनिक EQ...")
    shielded_audio = apply_audio_fingerprint_shield(TEMP_AUDIO)
    if shielded_audio != TEMP_AUDIO and os.path.exists(shielded_audio):
        shutil.move(shielded_audio, TEMP_AUDIO)
        print("  ✅ 100% यूनिक ऑडियो फ़िंगरप्रिंट व कॉपीराइट शील्ड सफलतापूर्वक लागू!")

    # थंबनेल खोजना
    thumb_path = find_thumbnail(song_name, song_info)
    if not thumb_path:
        print("❌ कोई थंबनेल नहीं मिला!")
        return False
    print(f"  🖼️ उपयोग होने वाला थंबनेल: {thumb_path}")

    # वीडियो स्लाइड्स खोजना
    slide_paths = find_slide_images(song_name, song_info)
    if not slide_paths:
        slide_paths = [thumb_path]
    print(f"  🎨 वीडियो स्लाइड्स संख्या: {len(slide_paths)}")

    # लिरिक्स जांचना (यदि रजिस्ट्री में या फाइल में मौजूद हो)
    lyrics_cand = song_info.get("lyrics") or song_info.get("lyrics_url")
    if not lyrics_cand:
        for ext in [".srt", ".txt", ".lrc"]:
            local_lrc = os.path.join(BASE_DIR, "Songs", f"{song_name}{ext}")
            if os.path.exists(local_lrc):
                try:
                    with open(local_lrc, "r", encoding="utf-8") as lf:
                        lyrics_cand = lf.read()
                        break
                except Exception:
                    pass

    # 1080p एनिमेटेड वीडियो जनरेशन
    print("\n🎬 1080p एनिमेटेड म्यूजिक वीडियो तैयार हो रहा है (Ken Burns + Flora Particles + Sparkles + Synced Lyrics)...")
    from song_video_generator import generate_song_music_video
    video_ready = generate_song_music_video(TEMP_AUDIO, slide_paths, TEMP_VIDEO, lyrics_file_or_text=lyrics_cand, song_name=song_name)
    if not video_ready:
        print("❌ वीडियो जनरेशन विफल!")
        return False

    # मेटाडेटा जनरेशन (AI द्वारा ऑडियो का भाव समझकर टाइटल व विस्तृत विवरण)
    title, description, tags = generate_metadata(song_name, song_info, TEMP_AUDIO, lyrics_text=lyrics_cand)

    # प्राइवेसी स्टेटस (डिफ़ॉल्ट Unlisted)
    privacy_status = os.environ.get("PRIVACY_STATUS", "unlisted").lower()
    if privacy_status not in ["unlisted", "private", "public"]:
        privacy_status = "unlisted"

    print(f"  🔒 प्राइवेसी स्टेटस: {privacy_status.upper()}")
    print(f"  📝 टाइटल: {title}")

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": "10",
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi"
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
            "embeddable": True,
            "license": "youtube"
        }
    }

    media = MediaFileUpload(TEMP_VIDEO, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  ⬆️ अपलोड प्रगति: {int(status.progress() * 100)}%...", flush=True)

    video_id = response.get("id")
    video_url = f"https://youtube.com/watch?v={video_id}"
    print(f"\n🎉 शानदार! नया म्यूजिक वीडियो सफलतापूर्वक अपलोड हुआ!")
    print(f"  🔗 लिंक: {video_url} ({privacy_status.upper()})")

    # कस्टम थंबनेल सेट करना
    print("  🖼️ यूट्यूब पर कस्टम थंबनेल अपलोड किया जा रहा है...")
    try:
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(thumb_path, mimetype="image/jpeg")
        ).execute()
        print("  ✅ कस्टम थंबनेल सफलतापूर्वक सेट हो गया!")
    except Exception as e:
        print(f"  ⚠️ थंबनेल अपलोड चेतावनी: {e}")

    # पुराने वीडियो (यदि हो) को Unlisted करना व थंबनेल और AI मेटाडेटा अपडेट करना
    fix_id = os.environ.get("FIX_PREV_VIDEO_ID", "")
    if fix_id:
        # अगर fix_id वर्तमान वीडियो id ही है, तो भी उसका टाइटल व डिस्क्रिप्शन अपडेट करें
        target_fix_id = fix_id if fix_id != video_id else video_id
        print(f"\n🛠️ वीडियो ({target_fix_id}) को Unlisted, थंबनेल व AI मेटाडेटा से अपडेट किया जा रहा है...")
        try:
            youtube.videos().update(
                part="snippet,status",
                body={
                    "id": target_fix_id,
                    "snippet": {
                        "title": title,
                        "description": description,
                        "tags": tags,
                        "categoryId": "10",
                        "defaultLanguage": "hi",
                        "defaultAudioLanguage": "hi"
                    },
                    "status": {"privacyStatus": "unlisted"}
                }
            ).execute()
            print(f"  ✅ वीडियो {target_fix_id} का AI टाइटल, विस्तृत विवरण व अनलिस्टेड स्टेटस अपडेट हुआ!")
        except Exception as e:
            print(f"  ⚠️ वीडियो मेटाडेटा अपडेट चेतावनी: {e}")

        try:
            youtube.thumbnails().set(
                videoId=target_fix_id,
                media_body=MediaFileUpload(thumb_path, mimetype="image/jpeg")
            ).execute()
            print(f"  ✅ वीडियो {target_fix_id} का वॉटरमार्क-मुक्त थंबनेल अपडेट किया गया!")
        except Exception as e:
            print(f"  ⚠️ थंबनेल अपडेट चेतावनी: {e}")

    # रजिस्ट्री व ट्रैकर अपडेट करना
    song_info["status"] = "uploaded"
    song_info["youtube_id"] = video_id
    song_info["youtube_url"] = video_url
    song_info["uploaded_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    reg[target_url] = song_info
    save_registry(reg)

    if target_url in urls:
        urls.remove(target_url)
        save_urls(SONG_URLS_FILE, urls)

    with open(SONG_USED_URLS_FILE, "a", encoding="utf-8") as uf:
        uf.write(target_url + "\n")

    with open(SONG_TRACKER_FILE, "a", encoding="utf-8") as tf:
        tf.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {song_name} | {video_url} | {privacy_status}\n")

    # क्लीनअप
    for f in [TEMP_AUDIO, TEMP_VIDEO]:
        if os.path.exists(f):
            try:
                os.remove(f)
            except Exception:
                pass

    return True


def git_commit_push(msg):
    try:
        subprocess.run(["git", "config", "user.email", "actions@github.com"], check=False)
        subprocess.run(["git", "config", "user.name", "Krishna Vibez Bot"], check=False)
        subprocess.run(["git", "add", "."], cwd=BASE_DIR, check=False)
        diff = subprocess.run(["git", "diff", "--staged", "--quiet"], cwd=BASE_DIR)
        if diff.returncode == 0:
            print("ℹ️ कोई नया बदलाव कमिट करने के लिए नहीं है।")
            return
        subprocess.run(["git", "commit", "-m", msg], cwd=BASE_DIR, check=False)
        for _ in range(3):
            subprocess.run(["git", "pull", "--rebase", "origin", "master"], cwd=BASE_DIR, check=False)
            res = subprocess.run(["git", "push", "origin", "master"], cwd=BASE_DIR,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if res.returncode == 0:
                print("✅ गिटहब पुश पूर्ण")
                return
            time.sleep(4)
    except Exception as e:
        print(f"गिट पुश सूचना: {e}")


def main():
    args = sys.argv[1:] if len(sys.argv) > 1 else []
    mode = args[0] if args else "upload"

    if mode == "process":
        process_all_pending_songs()
        git_commit_push("Auto-processed new songs & updated queues [skip ci]")

    elif mode == "upload":
        success = upload_next_to_youtube()
        if success:
            ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
            today_str = ist_now.strftime("%Y-%m-%d")
            data = {}
            if os.path.exists(SONG_DAILY_TRACKER):
                try:
                    with open(SONG_DAILY_TRACKER, "r", encoding="utf-8") as f:
                        data = json.load(f)
                except Exception:
                    pass
            data["last_upload_date"] = today_str
            data["last_upload_timestamp"] = int(time.time())
            with open(SONG_DAILY_TRACKER, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

            git_commit_push("Auto-uploaded 1080p song video to YouTube [skip ci]")


if __name__ == "__main__":
    main()
