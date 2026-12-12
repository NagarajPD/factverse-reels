# FACTVERSE Cloud Automation Setup Guide

## 1. Google Sheet Columns
Create a Google Sheet with these exact column headers in Row 1:
`id` | `topic` | `theme` | `script` | `scenes_json` | `status`

- **theme:** `space`, `ocean`, or `science`
- **status:** `PENDING` (or `REGENERATE` to re-make a video)

## 2. GitHub Secrets
Push this folder to a GitHub repository, then go to **Settings → Secrets and variables → Actions** and add:
1. `GOOGLE_SERVICE_ACCOUNT_JSON` — Full JSON contents of your Google Service Account key (share your Google Sheet with the service account email).
2. `GOOGLE_SHEET_ID` — The ID from your Google Sheet URL.
3. `TELEGRAM_BOT_TOKEN` — Token from `@BotFather` on Telegram.
4. `TELEGRAM_CHAT_ID` — Your Telegram user/chat ID (get it from `@userinfobot`).

## 3. How to Use from Your Phone
- Add new rows with `status = PENDING` in the Google Sheets app.
- Every day at **09:00 UTC** (or anytime you tap **Run workflow** in the GitHub mobile app), GitHub Actions renders the next `PENDING` video and sends it straight to your Telegram!
- If you want changes, edit the row in Google Sheets, set `status` back to `REGENERATE`, and run again.
