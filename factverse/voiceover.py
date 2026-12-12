"""Deep male documentary voiceover generator using edge-tts with SAPI fallback."""

import asyncio
import json
import os
import subprocess
import time
import edge_tts

VOICE_NAME = "en-US-AndrewNeural"


async def _generate_edge_tts(text: str, out_mp3: str, words_json: str, voice: str = VOICE_NAME) -> None:
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate="-8%",
        pitch="-5Hz",
    )
    word_events = []
    with open(out_mp3, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                word_events.append({
                    "word": chunk["text"],
                    "start": start_s,
                    "end": start_s + dur_s,
                })
    with open(words_json, "w", encoding="utf-8") as wf:
        json.dump(word_events, wf, indent=2)


def generate_voiceover(text: str, out_wav: str) -> float:
    """Generate a deep male documentary voiceover WAV and return its duration in seconds."""
    os.makedirs(os.path.dirname(out_wav), exist_ok=True)
    raw_mp3 = out_wav.replace(".wav", "_raw.mp3")
    words_json = out_wav.replace(".wav", ".words.json")

    last_exc = None
    for attempt, voice in enumerate([VOICE_NAME, VOICE_NAME, "en-US-GuyNeural"]):
        try:
            asyncio.run(_generate_edge_tts(text, raw_mp3, words_json, voice=voice))
            last_exc = None
            break
        except Exception as exc:
            last_exc = exc
            print(f"edge-tts attempt {attempt + 1} failed ({exc}), retrying...")
            time.sleep(2)

    if last_exc is not None:
        raise RuntimeError(f"edge-tts failed after 3 attempts: {last_exc}")

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", raw_mp3,
            "-af", "equalizer=f=100:t=q:w=1.0:g=4.5,equalizer=f=240:t=q:w=1.0:g=2,equalizer=f=3500:t=q:w=1.2:g=2,aecho=0.8:0.88:18:0.12,loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ar", "44100", "-ac", "2", out_wav,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    probe = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", out_wav,
        ],
        text=True,
    ).strip()
    return float(probe)
