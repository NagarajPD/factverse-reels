"""Generic data-driven 2D scene engine for FACTVERSE automated Reels."""

import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from config import (
    WIDTH, HEIGHT, BG_BLACK, BG_NAVY, WHITE, GOLD, GOLD_SOFT,
    ELECTRIC_BLUE, DIM_GRAY, SUN_ORANGE, FONT_BOLD, FONT_REGULAR,
)

THEMES = {
    "space": {"top": BG_NAVY, "bot": BG_BLACK, "accent": GOLD, "secondary": ELECTRIC_BLUE},
    "ocean": {"top": (4, 14, 34), "bot": (2, 5, 14), "accent": (0, 230, 255), "secondary": GOLD},
    "science": {"top": (14, 10, 32), "bot": (5, 4, 14), "accent": GOLD, "secondary": ELECTRIC_BLUE},
}


def _ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


class GenericAnimator:
    def __init__(self, theme: str = "space", seed: int = 42):
        self.theme = THEMES.get(theme, THEMES["space"])
        rng = np.random.default_rng(seed)
        self.particles = []
        for layer, count in [(0.35, 80), (0.8, 50), (1.5, 25)]:
            xs = rng.uniform(0, WIDTH, count)
            ys = rng.uniform(0, HEIGHT, count)
            rs = rng.uniform(1.2, 3.0 if layer > 1 else 2.0, count)
            for x, y, r in zip(xs, ys, rs):
                self.particles.append((float(x), float(y), float(r), layer))

        arr = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
        y_frac = np.linspace(0, 1, HEIGHT)[:, None, None]
        c_top = np.array(self.theme["top"], dtype=np.float32)
        c_bot = np.array(self.theme["bot"], dtype=np.float32)
        arr[:] = (c_top * (1.0 - y_frac) + c_bot * y_frac).astype(np.uint8)
        self._bg_template = Image.fromarray(arr, "RGB")

        self.font_xl = ImageFont.truetype(FONT_BOLD, 78)
        self.font_lg = ImageFont.truetype(FONT_BOLD, 54)
        self.font_md = ImageFont.truetype(FONT_BOLD, 40)
        self.font_sm = ImageFont.truetype(FONT_REGULAR, 32)

    def _base_bg(self, t_global: float) -> Image.Image:
        img = self._bg_template.copy()
        draw = ImageDraw.Draw(img)
        sec = self.theme["secondary"]
        for x, y, r, layer in self.particles:
            px = (x - t_global * 14 * layer) % WIDTH
            py = (y + t_global * 6 * layer) % HEIGHT
            b = int(130 + 90 * math.sin(t_global * 2.2 + x))
            draw.ellipse([px - r, py - r, px + r, py + r], fill=(min(255, sec[0] + b // 2), min(255, sec[1] + b // 2), 255))
        return img

    def _center_text(self, draw: ImageDraw.ImageDraw, text: str, y: float, font, fill) -> None:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        draw.text(((WIDTH - tw) / 2, y), text, font=font, fill=fill)

    def render_scene(self, scene_cfg: dict, t_local: float, dur: float, t_global: float) -> Image.Image:
        stype = scene_cfg.get("type", "kinetic_hook")
        title = scene_cfg.get("title", "FACTVERSE")
        subtitle = scene_cfg.get("subtitle", "")
        img = self._base_bg(t_global)
        draw = ImageDraw.Draw(img)
        p = _ease_out(t_local / max(0.1, dur))
        acc = self.theme["accent"]
        sec = self.theme["secondary"]

        if stype == "kinetic_hook":
            r = int(180 + 40 * p)
            draw.arc([WIDTH / 2 - r, 860 - r, WIDTH / 2 + r, 860 + r], start=-90, end=-90 + 360 * p, fill=acc, width=8)
            draw.ellipse([WIDTH / 2 - 120, 860 - 120, WIDTH / 2 + 120, 860 + 120], fill=(acc[0] // 4, acc[1] // 4, acc[2] // 4), outline=sec, width=4)
            self._center_text(draw, title, 340, self.font_xl, WHITE)
            if subtitle:
                self._center_text(draw, subtitle, 450, self.font_md, acc)

        elif stype == "comparison_bars":
            self._center_text(draw, title, 280, self.font_lg, WHITE)
            bar_w = 720
            bx0 = (WIDTH - bar_w) / 2
            for idx, (label, val_max, col, y0) in enumerate([
                (scene_cfg.get("bar1_label", "A"), scene_cfg.get("bar1_val", 100), acc, 600),
                (scene_cfg.get("bar2_label", "B"), scene_cfg.get("bar2_val", 80), sec, 950),
            ]):
                self._center_text(draw, label, y0 - 70, self.font_md, WHITE)
                draw.rounded_rectangle([bx0, y0, bx0 + bar_w, y0 + 44], radius=22, outline=DIM_GRAY, width=3)
                fill = min(1.0, p * (1.25 if idx == 1 else 1.0))
                if bar_w * fill >= 46:
                    draw.rounded_rectangle([bx0, y0, bx0 + bar_w * fill, y0 + 44], radius=22, fill=col)
                self._center_text(draw, str(int(val_max * fill)), y0 + 65, self.font_lg, col)

        elif stype == "life_cycle":
            self._center_text(draw, title, 280, self.font_lg, acc)
            labels = scene_cfg.get("stages", ["STAGE 1", "STAGE 2", "STAGE 3"])
            xs = [250, 540, 830]
            for idx, (sx, lbl) in enumerate(zip(xs, labels[:3])):
                active = p >= idx * 0.3
                col = sec if active else DIM_GRAY
                draw.ellipse([sx - 75, 760 - 75, sx + 75, 760 + 75], outline=col, width=5)
                bbox = draw.textbbox((0, 0), lbl, font=self.font_sm)
                draw.text((sx - (bbox[2] - bbox[0]) / 2, 865), lbl, font=self.font_sm, fill=col)
            if p > 0.25:
                draw.line([(335, 760), (455, 760)], fill=acc, width=6)
            if p > 0.55:
                draw.line([(625, 760), (745, 760)], fill=acc, width=6)

        else:  # outro or fallback
            self._center_text(draw, "FACTVERSE", 820, self.font_xl, acc)
            self._center_text(draw, "FOLLOW FACTVERSE FOR MORE", 940, self.font_md, WHITE)
            self._center_text(draw, "MIND-BLOWING FACTS.", 1000, self.font_md, sec)

        return img
