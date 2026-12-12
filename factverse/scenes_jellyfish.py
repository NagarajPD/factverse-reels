"""2D vector-style motion graphics renderer for the FACTVERSE Immortal Jellyfish Reel."""

import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from config import WIDTH, HEIGHT, WHITE, GOLD, ELECTRIC_BLUE, DIM_GRAY, FONT_BOLD, FONT_REGULAR

OCEAN_TOP = (4, 14, 34)
OCEAN_BOT = (2, 5, 14)
CYAN = (0, 230, 255)
CORAL = (255, 110, 80)
STRESS_RED = (255, 75, 75)


def _ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


class JellyfishAnimator:
    def __init__(self, seed: int = 77):
        rng = np.random.default_rng(seed)
        # 3 parallax bioluminescent particle/bubble layers
        self.particles = []
        for layer, count in [(0.4, 70), (0.9, 45), (1.6, 25)]:
            xs = rng.uniform(0, WIDTH, count)
            ys = rng.uniform(0, HEIGHT, count)
            rs = rng.uniform(1.5, 4.0 if layer > 1 else 2.5, count)
            for x, y, r in zip(xs, ys, rs):
                self.particles.append((float(x), float(y), float(r), layer))

        arr = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
        y_frac = np.linspace(0, 1, HEIGHT)[:, None, None]
        c_top = np.array(OCEAN_TOP, dtype=np.float32)
        c_bot = np.array(OCEAN_BOT, dtype=np.float32)
        arr[:] = (c_top * (1.0 - y_frac) + c_bot * y_frac).astype(np.uint8)
        self._bg_template = Image.fromarray(arr, "RGB")

        self.font_xl = ImageFont.truetype(FONT_BOLD, 76)
        self.font_lg = ImageFont.truetype(FONT_BOLD, 54)
        self.font_md = ImageFont.truetype(FONT_BOLD, 40)
        self.font_sm = ImageFont.truetype(FONT_REGULAR, 32)

    def _base_ocean(self, t_global: float) -> Image.Image:
        img = self._bg_template.copy()
        draw = ImageDraw.Draw(img)
        for x, y, r, layer in self.particles:
            px = (x + math.sin(t_global * 0.8 + y * 0.01) * 14 * layer) % WIDTH
            py = (y - t_global * 28 * layer) % HEIGHT
            glow = int(140 + 90 * math.sin(t_global * 2.0 + x))
            draw.ellipse([px - r, py - r, px + r, py + r], fill=(0, min(255, glow), 255))
        return img

    def _draw_centered_text(self, draw: ImageDraw.ImageDraw, text: str, y: float, font, fill) -> None:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        draw.text(((WIDTH - tw) / 2, y), text, font=font, fill=fill)

    def _draw_jellyfish(
        self, img: Image.Image, cx: float, cy: float, scale: float,
        t_global: float, bell_color=CYAN, core_color=CORAL, stress: float = 0.0
    ) -> None:
        img_rgba = img.convert("RGBA")
        d = ImageDraw.Draw(img_rgba)

        pulse = 1.0 + 0.08 * math.sin(t_global * 3.2) - 0.18 * stress
        rx = 130 * scale * pulse
        ry = 105 * scale * (2.0 - pulse)

        # Soft bioluminescent aura
        for mult, alpha in [(1.45, 18), (1.22, 35)]:
            d.ellipse(
                [cx - rx * mult, cy - ry * mult, cx + rx * mult, cy + ry * mult],
                fill=(bell_color[0], bell_color[1], bell_color[2], alpha),
            )

        # Fluid waving tentacles
        num_t = 9
        for i in range(num_t):
            frac = (i / (num_t - 1)) - 0.5
            tx0 = cx + frac * rx * 1.45
            ty0 = cy + ry * 0.35
            pts = [(tx0, ty0)]
            seg_len = 28 * scale
            for s in range(1, 9):
                wave = math.sin(t_global * 4.0 - s * 0.7 + i * 0.8) * (14 * scale)
                pts.append((tx0 + wave, ty0 + s * seg_len))
            d.line(pts, fill=(bell_color[0], bell_color[1], bell_color[2], 170), width=max(2, int(4 * scale)))

        # Transparent bell (dome)
        d.chord(
            [cx - rx, cy - ry, cx + rx, cy + ry],
            start=180, end=360,
            fill=(bell_color[0], bell_color[1], bell_color[2], 85),
            outline=(200, 250, 255, 220),
            width=max(2, int(4 * scale)),
        )
        # Glowing internal stomach/manubrium
        crx, cry = 26 * scale, 40 * scale
        d.ellipse(
            [cx - crx, cy - cry * 0.6, cx + crx, cy + cry * 0.6],
            fill=(core_color[0], core_color[1], core_color[2], 210),
        )
        img.paste(img_rgba.convert("RGB"))

    def render_scene_1_hook(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_ocean(t_global)
        p = _ease_out(t_local / dur)
        scale = 0.45 + 0.65 * p
        cy = 1150 - 220 * p
        self._draw_jellyfish(img, WIDTH / 2, cy, scale, t_global)
        draw = ImageDraw.Draw(img)
        self._draw_centered_text(draw, "REVERSE AGING?", 340, self.font_xl, WHITE)
        self._draw_centered_text(draw, "NATURE'S STRANGEST SECRET", 440, self.font_md, GOLD)
        return img

    def render_scene_2_intro(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_ocean(t_global)
        self._draw_jellyfish(img, WIDTH / 2, 840, 1.25, t_global)
        draw = ImageDraw.Draw(img)
        self._draw_centered_text(draw, "TURRITOPSIS DOHRNII", 330, self.font_lg, CYAN)
        self._draw_centered_text(draw, "THE IMMORTAL JELLYFISH", 405, self.font_md, GOLD)
        return img

    def render_scene_3_stress(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_ocean(t_global)
        p = min(1.0, t_local / dur)
        stress = 0.5 + 0.5 * math.sin(t_local * 6.0)
        self._draw_jellyfish(img, WIDTH / 2, 860, 1.15 - 0.2 * p, t_global, bell_color=STRESS_RED, core_color=GOLD, stress=stress)
        draw = ImageDraw.Draw(img)
        # Expanding stress rings
        r_ring = int(180 + (t_local * 140) % 240)
        draw.ellipse([WIDTH / 2 - r_ring, 860 - r_ring, WIDTH / 2 + r_ring, 860 + r_ring], outline=STRESS_RED, width=4)
        self._draw_centered_text(draw, "EXTREME STRESS / INJURY", 340, self.font_lg, STRESS_RED)
        return img

    def render_scene_4_reset(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_ocean(t_global)
        draw = ImageDraw.Draw(img)
        p = _ease_out(t_local / dur)
        self._draw_centered_text(draw, "LIFE-CYCLE REVERSAL", 260, self.font_lg, GOLD)

        # 3-stage diagram: Adult -> Cyst -> Polyp
        stages = [(270, 760, "ADULT"), (540, 760, "CYST"), (810, 760, "POLYP")]
        for idx, (sx, sy, label) in enumerate(stages):
            active = p >= idx * 0.3
            col = CYAN if active else DIM_GRAY
            r = 75 if idx != 1 else 55
            draw.ellipse([sx - r, sy - r, sx + r, sy + r], outline=col, width=5, fill=(10, 30, 60) if active else None)
            bbox = draw.textbbox((0, 0), label, font=self.font_sm)
            draw.text((sx - (bbox[2] - bbox[0]) / 2, sy + 105), label, font=self.font_sm, fill=col)

        # Connecting arrows
        if p > 0.25:
            draw.line([(360, 760), (470, 760)], fill=GOLD, width=6)
        if p > 0.55:
            draw.line([(610, 760), (720, 760)], fill=GOLD, width=6)
        return img

    def render_scene_5_science(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_ocean(t_global)
        draw = ImageDraw.Draw(img)
        p = _ease_out(t_local / dur)
        self._draw_centered_text(draw, "TRANSDIFFERENTIATION", 310, self.font_lg, CYAN)
        self._draw_centered_text(draw, "CELLULAR RESET", 385, self.font_md, GOLD)

        # Animated morphing cells
        for i in range(6):
            ang = i * math.pi / 3 + t_global * 0.6
            cx = WIDTH / 2 + math.cos(ang) * (180 * (1.0 - 0.3 * p))
            cy = 840 + math.sin(ang) * (180 * (1.0 - 0.3 * p))
            col = GOLD if (i + int(t_local * 2)) % 2 == 0 else CYAN
            draw.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], fill=col, outline=WHITE, width=3)
        return img

    def render_scene_6_ending(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_ocean(t_global)
        self._draw_jellyfish(img, WIDTH / 2, 560, 0.95, t_global)
        draw = ImageDraw.Draw(img)
        self._draw_centered_text(draw, "FACTVERSE", 1000, self.font_xl, GOLD)
        self._draw_centered_text(draw, "FOLLOW FACTVERSE FOR MORE", 1120, self.font_md, WHITE)
        self._draw_centered_text(draw, "MIND-BLOWING FACTS.", 1180, self.font_md, CYAN)
        return img
