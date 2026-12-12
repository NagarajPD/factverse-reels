// Free Cloudflare Worker: receives Telegram button taps and triggers GitHub Actions.
// Env vars needed in Cloudflare Worker:
//   GITHUB_TOKEN (fine-grained PAT with Actions: Read & Write on your repo)
//   GITHUB_REPO  (e.g. "NagarajPD/factverse-reels")
//   TELEGRAM_BOT_TOKEN

export default {
  async fetch(request, env) {
    if (request.method !== "POST") return new Response("OK");
    const update = await request.json();
    const cb = update.callback_query;
    if (!cb || !cb.data) return new Response("OK");

    const [action, rowIdx] = cb.data.split(":");
    const fileId = cb.message?.video?.file_id || "";

    // Acknowledge button tap immediately in Telegram
    await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/answerCallbackQuery`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        callback_query_id: cb.id,
        text: action === "approve" ? "Uploading to YouTube Shorts..." : "Regenerating video...",
      }),
    });

    // Trigger GitHub Actions repository_dispatch
    await fetch(`https://api.github.com/repos/${env.GITHUB_REPO}/dispatches`, {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${env.GITHUB_TOKEN}`,
        "Accept": "application/vnd.github+json",
        "User-Agent": "factverse-cf-worker",
      },
      body: JSON.stringify({
        event_type: "telegram_approval",
        client_payload: { action, row_idx: rowIdx, file_id: fileId },
      }),
    });

    return new Response("OK");
  },
};
