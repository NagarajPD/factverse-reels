"""Automated queue runner: Google Sheets -> Per-Scene Synced Hybrid Reel -> Telegram."""

import argparse
import json
import os
import subprocess
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import WIDTH, HEIGHT, FPS
from voiceover import generate_voiceover
from sound_design import generate_soundtrack
from subtitles import write_ass_subtitles
from youtube_uploader import upload_to_youtube_shorts

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUT_DIR, exist_ok=True)


def _split_script_into_scenes(script: str, max_scenes: int = 6) -> list:
    raw = [s.strip() for s in script.replace("?", "?|").replace(".", ".|").replace("!", "!|").split("|") if s.strip()]
    if not raw:
        return [script]
    # Group sentences evenly into at most max_scenes beats
    if len(raw) <= max_scenes:
        return raw
    groups = []
    step = len(raw) / max_scenes
    for i in range(max_scenes):
        chunk = raw[int(i * step):int((i + 1) * step)]
        if chunk:
            groups.append(" ".join(chunk))
    return groups


def _gemini_search_query(beat: str, topic: str, theme: str) -> str:
    import requests
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
            prompt = (
                f"Give a 2-3 word stock photo search query for Pixabay that visually represents this documentary line: "
                f"'{beat}' (Topic: {topic}, Theme: {theme}). Reply with ONLY the 2-3 words, no punctuation."
            )
            r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=15)
            if r.status_code == 200:
                q = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                if q:
                    return q[:60]
        except Exception:
            pass
    return theme


def _fetch_ai_scene_image(prompt: str, out_jpg: str, fallback_query: str = "space", scene_idx: int = 0) -> None:
    import requests
    from PIL import Image

    pixabay_key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if pixabay_key:
        for q in [prompt[:80], fallback_query, "universe"]:
            try:
                r = requests.get(
                    "https://pixabay.com/api/",
                    params={
                        "key": pixabay_key,
                        "q": q,
                        "image_type": "photo",
                        "orientation": "vertical",
                        "safesearch": "true",
                        "per_page": 10,
                    },
                    timeout=20,
                )
                if r.status_code == 200:
                    hits = r.json().get("hits", [])
                    if hits:
                        img_url = hits[scene_idx % len(hits)]["largeImageURL"]
                        img_resp = requests.get(img_url, timeout=30)
                        if img_resp.status_code == 200 and len(img_resp.content) > 5000:
                            with open(out_jpg, "wb") as f:
                                f.write(img_resp.content)
                            return
            except Exception as exc:
                print(f"Pixabay fallback ({exc})")

    # Fallback dark gradient if key missing or request fails
    Image.new("RGB", (768, 1344), (8, 14, 30)).save(out_jpg, "JPEG")


def render_from_row(row: dict) -> str:
    topic_id = str(row.get("id", "reel")).strip()
    topic = row.get("topic", "FACTVERSE Fact")
    theme = row.get("theme", "space")
    script = row["script"]

    beats = _split_script_into_scenes(script, max_scenes=6)
    raw_queries = [q.strip() for q in str(row.get("scene_queries", "")).split(",") if q.strip()]
    raw_durs = [float(d.strip()) for d in str(row.get("scene_durations", "")).split(",") if d.strip()]

    scene_vos = []
    scene_imgs = []
    cues = []
    t_cursor = 0.0

    for i, beat in enumerate(beats):
        vo_path = os.path.join(OUT_DIR, f"{topic_id}_s{i}_vo.wav")
        img_path = os.path.join(OUT_DIR, f"{topic_id}_s{i}.jpg")
        vo_dur = generate_voiceover(beat, vo_path)
        dur = min(30.0, max(1.0, raw_durs[i])) if i < len(raw_durs) else vo_dur
        scene_vos.append((vo_path, dur))

        # Exact subtitle cue locked to this scene's duration
        cues.append((t_cursor + 0.05, t_cursor + dur - 0.05, beat))
        t_cursor += dur

        query = raw_queries[i] if i < len(raw_queries) else theme
        _fetch_ai_scene_image(query, img_path, fallback_query=theme, scene_idx=i)
        scene_imgs.append(img_path)

    total_dur = t_cursor
    full_vo = os.path.join(OUT_DIR, f"{topic_id}_full_vo.wav")
    sfx_wav = os.path.join(OUT_DIR, f"{topic_id}_sfx.wav")
    ass_path = os.path.join(OUT_DIR, f"{topic_id}_subs.ass")
    out_mp4 = os.path.join(OUT_DIR, f"{topic_id}_factverse.mp4")

    # Concatenate per-scene voiceovers
    vo_list = os.path.join(OUT_DIR, f"{topic_id}_vo_list.txt")
    with open(vo_list, "w", encoding="utf-8") as f:
        for vp, _ in scene_vos:
            f.write(f"file '{vp}'\n")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", vo_list, "-c", "copy", full_vo], check=True)

    # Soundtrack & subtitles
    transitions = []
    acc_t = 0.0
    for _, d in scene_vos[:-1]:
        acc_t += d
        transitions.append(max(0.0, acc_t - 0.3))
    generate_soundtrack(total_dur, transitions, [0.2, total_dur * 0.5], sfx_wav)
    write_ass_subtitles(cues, ass_path)

    # Render each scene with exact duration + Ken Burns, then concat
    rel_ass = os.path.relpath(ass_path, os.getcwd()).replace("\\", "/")
    cmd = ["ffmpeg", "-y"]
    filter_parts = []
    concat_inputs = ""
    for i, (img_p, (_, dur)) in enumerate(zip(scene_imgs, scene_vos)):
        frames = max(1, int(round(dur * FPS)))
        cmd += ["-i", img_p]
        zoom_expr = "min(zoom+0.0010,1.18)" if i % 2 == 0 else "1.18-0.0008*on"
        filter_parts.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS},setsar=1,setpts=PTS-STARTPTS[v{i}]"
        )
        concat_inputs += f"[v{i}]"

    n_v = len(scene_imgs)
    cmd += ["-i", full_vo, "-i", sfx_wav]
    filter_parts.append(f"{concat_inputs}concat=n={n_v}:v=1:a=0,ass={rel_ass}[vout]")
    filter_parts.append(f"[{n_v}:a]volume=1.0[a1];[{n_v+1}:a]volume=0.55[a2];[a1][a2]amix=inputs=2:duration=longest[aout]")

    cmd += [
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        out_mp4,
    ]
    subprocess.run(cmd, check=True)
    return out_mp4


def send_telegram_video(mp4_path: str, caption: str, row_idx: int) -> None:
    import requests
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    url = f"https://api.telegram.org/bot{token}/sendVideo"
    reply_markup = json.dumps({
        "inline_keyboard": [[
            {"text": "✅ Approve & Upload to YouTube", "callback_data": f"approve:{row_idx}"},
            {"text": "🔄 Reject & Regenerate", "callback_data": f"reject:{row_idx}"},
        ]]
    })
    with open(mp4_path, "rb") as vf:
        resp = requests.post(
            url,
            data={"chat_id": chat_id, "caption": caption, "reply_markup": reply_markup},
            files={"video": vf},
            timeout=120,
        )
    resp.raise_for_status()


def run_google_sheet_queue(dry_run: bool = False) -> None:
    import gspread
    from google.oauth2.service_account import Credentials

    creds_info = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
    creds = Credentials.from_service_account_info(creds_info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    gc = gspread.authorize(creds)
    sheet = gc.open_by_key(os.environ["GOOGLE_SHEET_ID"]).sheet1
    records = sheet.get_all_records()

    for idx, row in enumerate(records, start=2):
        status = str(row.get("status", "")).strip().upper()
        if status in ("PENDING", "REGENERATE"):
            print(f"Processing row {idx}: {row.get('topic')}")
            if dry_run:
                print("Dry-run OK.")
                return
            try:
                mp4_path = render_from_row(row)
                yt_id = upload_to_youtube_shorts(mp4_path, row.get("topic", "FACTVERSE Short"), row.get("script", ""), privacy_status="private")
                send_telegram_video(mp4_path, f"FACTVERSE Short uploaded (Private):\nhttps://youtube.com/shorts/{yt_id}", idx)
                status_col = list(row.keys()).index("status") + 1
                sheet.update_cell(idx, status_col, "UPLOADED")
                print(f"Row {idx} uploaded to YouTube (private) and sent to Telegram.")
            except Exception as exc:
                status_col = list(row.keys()).index("status") + 1
                sheet.update_cell(idx, status_col, "FAILED")
                raise exc
            return
    print("No PENDING or REGENERATE rows found.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run_google_sheet_queue(dry_run=args.dry_run)
