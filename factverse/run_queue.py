"""Automated queue runner: Google Sheets -> 2D Reel Render -> Telegram Delivery."""

import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import WIDTH, HEIGHT, FPS
from voiceover import generate_voiceover
from sound_design import generate_soundtrack
from subtitles import write_ass_subtitles
from engine import GenericAnimator

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUT_DIR, exist_ok=True)


def render_from_row(row: dict) -> str:
    topic_id = str(row.get("id", "reel")).strip()
    topic = row.get("topic", "FACTVERSE Fact")
    theme = row.get("theme", "space")
    script = row["script"]
    scenes = json.loads(row["scenes_json"]) if isinstance(row.get("scenes_json"), str) else row.get("scenes_json", [])
    if not scenes:
        scenes = [
            {"type": "kinetic_hook", "title": topic.upper()[:22], "subtitle": "FACTVERSE"},
            {"type": "outro", "title": "FACTVERSE"},
        ]

    vo_wav = os.path.join(OUT_DIR, f"{topic_id}_vo.wav")
    sfx_wav = os.path.join(OUT_DIR, f"{topic_id}_sfx.wav")
    ass_path = os.path.join(OUT_DIR, f"{topic_id}_subs.ass")
    out_mp4 = os.path.join(OUT_DIR, f"{topic_id}_factverse.mp4")

    vo_dur = generate_voiceover(script, vo_wav)
    total_dur = max(30.0, vo_dur + 1.2)
    n_scenes = len(scenes)
    scene_dur = total_dur / n_scenes

    transitions = [i * scene_dur - 0.3 for i in range(1, n_scenes)]
    generate_soundtrack(total_dur, transitions, [0.2, total_dur * 0.5], sfx_wav)

    # Split script into even phrase cues for reliable subtitle display
    sentences = [s.strip() for s in script.replace("?", "?|").replace(".", ".|").replace("!", "!|").split("|") if s.strip()]
    cues = []
    if sentences:
        step = (total_dur - 0.5) / len(sentences)
        for i, sent in enumerate(sentences):
            cues.append((0.2 + i * step, 0.2 + (i + 1) * step - 0.05, sent))
    write_ass_subtitles(cues, ass_path)

    rel_ass = os.path.relpath(ass_path, os.getcwd()).replace("\\", "/")
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-i", vo_wav, "-i", sfx_wav,
        "-filter_complex", f"[0:v]ass={rel_ass}[vout];[1:a]volume=1.0[a1];[2:a]volume=0.55[a2];[a1][a2]amix=inputs=2:duration=longest[aout]",
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    anim = GenericAnimator(theme=theme)
    for f in range(int(total_dur * FPS)):
        t = f / FPS
        idx = min(n_scenes - 1, int(t / scene_dur))
        t_local = t - idx * scene_dur
        frame = anim.render_scene(scenes[idx], t_local, scene_dur, t)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed with exit code {proc.returncode}")
    return out_mp4


def send_telegram_video(mp4_path: str, caption: str) -> None:
    import requests
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    url = f"https://api.telegram.org/bot{token}/sendVideo"
    with open(mp4_path, "rb") as vf:
        resp = requests.post(url, data={"chat_id": chat_id, "caption": caption}, files={"video": vf}, timeout=120)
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
                print("Dry-run OK. Would render and send to Telegram.")
                return
            try:
                mp4_path = render_from_row(row)
                send_telegram_video(mp4_path, f"FACTVERSE Reel Ready: {row.get('topic')}")
                status_col = list(row.keys()).index("status") + 1
                sheet.update_cell(idx, status_col, "DONE")
                print(f"Row {idx} marked DONE and sent to Telegram.")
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
