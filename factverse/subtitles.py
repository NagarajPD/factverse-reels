"""ASS subtitle generator for FACTVERSE Reels (bold white + gold highlights)."""

import json
import os


def _fmt_time(sec: float) -> str:
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def write_ass_subtitles(cues: list, out_ass: str) -> None:
    """Write an ASS file. Each cue is (start_s, end_s, text_with_ass_tags)."""
    os.makedirs(os.path.dirname(out_ass), exist_ok=True)
    header = """[Script Info]
Title: FACTVERSE Reel Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,70,&H00FFFFFF,&H0000D7FF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,4,2,2,90,90,290,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for start_s, end_s, text in cues:
        lines.append(
            f"Dialogue: 0,{_fmt_time(start_s)},{_fmt_time(end_s)},Default,,0,0,0,,{text}\n"
        )
    with open(out_ass, "w", encoding="utf-8") as f:
        f.writelines(lines)


def write_kinetic_ass_subtitles(phrase_cues: list, out_ass: str) -> None:
    """Write word-by-word kinetic pop ASS subtitles from (start_s, end_s, plain_text, gold_words_set)."""
    os.makedirs(os.path.dirname(out_ass), exist_ok=True)
    header = """[Script Info]
Title: FACTVERSE Kinetic Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,78,&H00FFFFFF,&H0000D7FF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,5,3,2,80,80,310,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for start_s, end_s, text, gold_words in phrase_cues:
        words = text.split()
        if not words:
            continue
        dur = max(0.2, end_s - start_s)
        step = dur / len(words)
        # Show 2-3 words at a time with a snappy scale-pop
        chunk_size = 3
        for i in range(0, len(words), chunk_size):
            chunk = words[i:i + chunk_size]
            c_start = start_s + i * step
            c_end = min(end_s, start_s + (i + len(chunk)) * step)
            styled = []
            for w in chunk:
                clean = w.strip(".,!?…—").lower()
                if clean in gold_words:
                    styled.append(r"{\c&H0000D7FF&}" + w + r"{\c&H00FFFFFF&}")
                else:
                    styled.append(w)
            pop_tag = r"{\fscx118\fscy118\t(0,90,\fscx100\fscy100)}"
            lines.append(
                f"Dialogue: 0,{_fmt_time(c_start)},{_fmt_time(c_end)},Default,,0,0,0,,{pop_tag}{' '.join(styled)}\n"
            )
    with open(out_ass, "w", encoding="utf-8") as f:
        f.writelines(lines)


def write_word_synced_ass_subtitles(words_json: str, gold_words: set, out_ass: str) -> None:
    """Write ASS subtitles synced to exact edge-tts WordBoundary timestamps."""
    os.makedirs(os.path.dirname(out_ass), exist_ok=True)
    with open(words_json, "r", encoding="utf-8") as f:
        events = json.load(f)

    header = """[Script Info]
Title: FACTVERSE Word-Synced Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,76,&H00FFFFFF,&H0000D7FF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,5,3,2,80,80,310,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    chunk_size = 3
    for i in range(0, len(events), chunk_size):
        chunk = events[i:i + chunk_size]
        c_start = chunk[0]["start"]
        c_end = chunk[-1]["end"] + 0.08
        styled = []
        for item in chunk:
            w = item["word"]
            if w.strip(".,!?…—").lower() in gold_words:
                styled.append(r"{\c&H0000D7FF&}" + w + r"{\c&H00FFFFFF&}")
            else:
                styled.append(w)
        lines.append(
            f"Dialogue: 0,{_fmt_time(c_start)},{_fmt_time(c_end)},Default,,0,0,0,,{' '.join(styled)}\n"
        )
    with open(out_ass, "w", encoding="utf-8") as f:
        f.writelines(lines)
