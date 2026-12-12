"""Handle Telegram Approve / Reject button taps from GitHub Actions repository_dispatch."""

import json
import os
import sys
import requests
import gspread
from google.oauth2.service_account import Credentials

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from youtube_uploader import upload_to_youtube_shorts
from run_queue import run_google_sheet_queue


def _tg_send(text: str) -> None:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=30,
    )


def _download_telegram_file(file_id: str, out_mp4: str) -> None:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    r = requests.get(f"https://api.telegram.org/bot{token}/getFile", params={"file_id": file_id}, timeout=30)
    r.raise_for_status()
    file_path = r.json()["result"]["file_path"]
    dl = requests.get(f"https://api.telegram.org/file/bot{token}/{file_path}", timeout=120)
    dl.raise_for_status()
    with open(out_mp4, "wb") as f:
        f.write(dl.content)


def main() -> None:
    action = os.environ["APPROVAL_ACTION"]  # "approve" or "reject"
    row_idx = int(os.environ["ROW_IDX"])
    file_id = os.environ.get("TG_FILE_ID", "")

    creds_info = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
    creds = Credentials.from_service_account_info(creds_info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    gc = gspread.authorize(creds)
    sheet = gc.open_by_key(os.environ["GOOGLE_SHEET_ID"]).sheet1

    headers = sheet.row_values(1)
    status_col = headers.index("status") + 1
    row_vals = sheet.row_values(row_idx)
    row_dict = dict(zip(headers, row_vals))
    topic = row_dict.get("topic", "FACTVERSE Short")
    script = row_dict.get("script", "")

    if action == "approve":
        mp4_path = f"/tmp/approved_{row_idx}.mp4"
        _download_telegram_file(file_id, mp4_path)
        video_id = upload_to_youtube_shorts(mp4_path, topic, script, privacy_status="private")
        sheet.update_cell(row_idx, status_col, "UPLOADED")
        _tg_send(f"✅ Uploaded to YouTube Shorts!\nhttps://youtube.com/shorts/{video_id}")
    elif action == "reject":
        sheet.update_cell(row_idx, status_col, "REGENERATE")
        _tg_send(f"🔄 Regenerating '{topic}' now...")
        run_google_sheet_queue(dry_run=False)


if __name__ == "__main__":
    main()
