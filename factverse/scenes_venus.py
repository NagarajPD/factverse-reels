"""2D vector-style motion graphics renderer for the FACTVERSE Venus Reel."""

import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from config import (
    WIDTH, HEIGHT, BG_BLACK, BG_NAVY, WHITE, GOLD, GOLD_SOFT,
    ELECTRIC_BLUE, DIM_GRAY, SUN_ORANGE, FONT_BOLD, FONT_REGULAR,
)


def _ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 3 * t * t - 2 * t * t * t


class VenusAnimator:
    def __init__(self, seed: int = 42):
        rng = np.random.default_rng(seed)
        # 3 parallax star layers: (x, y, radius, speed, brightness)
        self.stars = []
        for layer, count in [(0.3, 90), (0.7, 55), (1.4, 30)]:
            xs = rng.uniform(0, WIDTH, count)
            ys = rng.uniform(0, HEIGHT, count)
            rs = rng.uniform(1.0, 2.8 if layer > 1 else 1.8, count)
            bs = rng.integers(110, 255, count)
            for x, y, r, b in zip(xs, ys, rs, bs):
                self.stars.append((float(x), float(y), float(r), layer, int(b)))

        # Precompute vertical navy-to-black gradient once
        arr = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
        y_frac = np.linspace(0, 1, HEIGHT)[:, None, None]
        c_top = np.array(BG_NAVY, dtype=np.float32)
        c_bot = np.array(BG_BLACK, dtype=np.float32)
        arr[:] = (c_top * (1.0 - y_frac) + c_bot * y_frac).astype(np.uint8)
        self._bg_template = Image.fromarray(arr, "RGB")

        self.font_xl = ImageFont.truetype(FONT_BOLD, 84)
        self.font_lg = ImageFont.truetype(FONT_BOLD, 56)
        self.font_md = ImageFont.truetype(FONT_BOLD, 40)
        self.font_sm = ImageFont.truetype(FONT_REGULAR, 32)

    def _base_bg(self, t_global: float) -> Image.Image:
        img = self._bg_template.copy()
        draw = ImageDraw.Draw(img)

        for x, y, r, layer, b in self.stars:
            px = (x - t_global * 12 * layer) % WIDTH
            py = (y + t_global * 5 * layer) % HEIGHT
            twinkle = int(b * (0.75 + 0.25 * math.sin(t_global * 2.5 + x)))
            draw.ellipse([px - r, py - r, px + r, py + r], fill=(twinkle, twinkle, min(255, twinkle + 20)))
        return img

    def _draw_planet_venus(self, img: Image.Image, cx: float, cy: float, radius: int, rot_phase: float) -> None:
        # Fast layered atmospheric glow (no per-frame full-screen GaussianBlur)
        img_rgba = img.convert("RGBA")
        gd = ImageDraw.Draw(img_rgba)
        for mult, alpha in [(1.18, 22), (1.11, 38), (1.05, 55)]:
            r_g = radius * mult
            gd.ellipse([cx - r_g, cy - r_g, cx + r_g, cy + r_g], fill=(255, 195, 60, alpha))

        # Planet body + animated cloud bands clipped to circle
        size = radius * 2
        planet = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        pd = ImageDraw.Draw(planet)
        pd.ellipse([0, 0, size, size], fill=(225, 175, 75, 255))

        # Swirling horizontal cloud bands shifting with rot_phase
        for i in range(9):
            band_y = int((i + 0.5) * size / 9)
            band_h = max(8, size // 18)
            shift = math.sin(rot_phase * 2.0 + i * 0.9) * (size * 0.14)
            color = (245, 210, 120, 110) if i % 2 == 0 else (185, 125, 45, 95)
            pd.rounded_rectangle(
                [shift - size * 0.2, band_y - band_h, size * 1.2 + shift, band_y + band_h],
                radius=band_h,
                fill=color,
            )

        # Crescent shadow for 3D depth
        pd.ellipse([size * 0.25, -size * 0.1, size * 1.35, size * 1.1], fill=(12, 16, 30, 115))

        # Circular mask
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, size, size], fill=255)
        img_rgba.paste(planet, (int(cx - radius), int(cy - radius)), mask)

        # Crisp rim highlight
        draw = ImageDraw.Draw(img_rgba)
        draw.arc(
            [cx - radius, cy - radius, cx + radius, cy + radius],
            start=120, end=260, fill=(255, 240, 180, 200), width=4,
        )
        img.paste(img_rgba.convert("RGB"))

    def _draw_centered_text(self, draw: ImageDraw.ImageDraw, text: str, y: float, font, fill) -> None:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        draw.text(((WIDTH - tw) / 2, y), text, font=font, fill=fill)

    def render_scene_1_hook(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_bg(t_global)
        draw = ImageDraw.Draw(img)
        p = _ease_out(t_local / dur)

        # Venus rising from bottom
        cy = 1480 - 480 * p
        self._draw_planet_venus(img, WIDTH / 2, cy, 290, t_global * 0.3)

        # Animated kinetic badge (ring around Venus, text cleanly above)
        draw = ImageDraw.Draw(img)
        ring_r = 325 + 10 * math.sin(t_local * 4)
        draw.arc(
            [WIDTH / 2 - ring_r, cy - ring_r, WIDTH / 2 + ring_r, cy + ring_r],
            start=-90, end=-90 + 360 * p, fill=GOLD, width=7,
        )
        self._draw_centered_text(draw, "DAY  >  YEAR ?", 320, self.font_xl, WHITE)
        self._draw_centered_text(draw, "HOW IS THIS POSSIBLE?", 435, self.font_md, GOLD)
        return img

    def render_scene_2_intro(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_bg(t_global)
        p = _ease_out(min(1.0, t_local / 1.5))
        radius = int(260 + 50 * p)
        self._draw_planet_venus(img, WIDTH / 2, 860, radius, t_global * 0.35)

        draw = ImageDraw.Draw(img)
        # Animated callout line
        line_len = int(180 * p)
        draw.line([(WIDTH / 2 + 180, 620), (WIDTH / 2 + 180 + line_len, 500)], fill=ELECTRIC_BLUE, width=5)
        if p > 0.4:
            self._draw_centered_text(draw, "MEET VENUS", 340, self.font_xl, GOLD)
            self._draw_centered_text(draw, "EARTH'S MYSTERIOUS NEIGHBOR", 440, self.font_sm, WHITE)
        return img

    def render_scene_3_explanation(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_bg(t_global)
        draw = ImageDraw.Draw(img)
        p = _ease_in_out(t_local / dur)

        # Top section: 243-day Rotation
        self._draw_centered_text(draw, "1 ROTATION (1 DAY)", 210, self.font_md, WHITE)
        self._draw_planet_venus(img, WIDTH / 2, 460, 145, t_local * 0.15)
        draw = ImageDraw.Draw(img)

        # Progress bar for 243 days (fills slower)
        bar_w = 720
        bx0 = (WIDTH - bar_w) / 2
        draw.rounded_rectangle([bx0, 640, bx0 + bar_w, 680], radius=20, outline=DIM_GRAY, width=3)
        fill_rot = min(1.0, p)
        if bar_w * fill_rot >= 42:
            draw.rounded_rectangle([bx0, 640, bx0 + bar_w * fill_rot, 680], radius=20, fill=GOLD)
        days_rot = int(243 * fill_rot)
        self._draw_centered_text(draw, f"{days_rot} EARTH DAYS", 700, self.font_lg, GOLD)

        # Divider
        draw.line([(160, 820), (WIDTH - 160, 820)], fill=(40, 55, 90), width=3)

        # Bottom section: 225-day Orbit around Sun
        self._draw_centered_text(draw, "1 ORBIT (1 YEAR)", 880, self.font_md, WHITE)
        sun_cx, sun_cy = WIDTH / 2, 1140
        orb_rx, orb_ry = 260, 130
        draw.ellipse([sun_cx - orb_rx, sun_cy - orb_ry, sun_cx + orb_rx, sun_cy + orb_ry], outline=ELECTRIC_BLUE, width=4)
        # Sun
        draw.ellipse([sun_cx - 48, sun_cy - 48, sun_cx + 48, sun_cy + 48], fill=SUN_ORANGE)
        draw.ellipse([sun_cx - 32, sun_cy - 32, sun_cx + 32, sun_cy + 32], fill=GOLD)

        # Orbiting Venus
        ang = -math.pi / 2 + 2 * math.pi * min(1.0, p * 1.05)
        vx = sun_cx + orb_rx * math.cos(ang)
        vy = sun_cy + orb_ry * math.sin(ang)
        draw.ellipse([vx - 26, vy - 26, vx + 26, vy + 26], fill=GOLD_SOFT, outline=WHITE, width=2)

        # Progress bar for 225 days (finishes at 75% of scene!)
        draw.rounded_rectangle([bx0, 1330, bx0 + bar_w, 1370], radius=20, outline=DIM_GRAY, width=3)
        fill_orb = min(1.0, p / 0.75)
        if bar_w * fill_orb >= 42:
            draw.rounded_rectangle([bx0, 1330, bx0 + bar_w * fill_orb, 1370], radius=20, fill=ELECTRIC_BLUE)
        days_orb = int(225 * fill_orb)
        orb_label = f"{days_orb} EARTH DAYS" + ("  ✓ YEAR DONE!" if fill_orb >= 1.0 else "")
        self._draw_centered_text(draw, orb_label, 1390, self.font_lg, ELECTRIC_BLUE)
        return img

    def render_scene_4_reveal(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_bg(t_global)
        draw = ImageDraw.Draw(img)

        if t_local < dur * 0.48:
            # Part A: Retrograde rotation comparison
            self._draw_centered_text(draw, "VENUS SPINS BACKWARDS", 240, self.font_lg, GOLD)

            # Earth (left) - counter-clockwise
            ex, ey = 300, 740
            draw.ellipse([ex - 110, ey - 110, ex + 110, ey + 110], fill=(30, 110, 210), outline=ELECTRIC_BLUE, width=4)
            self._draw_centered_text(draw, "MOST PLANETS", 900, self.font_sm, ELECTRIC_BLUE)
            a1 = (t_local * 120) % 360
            draw.arc([ex - 155, ey - 155, ex + 155, ey + 155], start=a1, end=a1 + 220, fill=ELECTRIC_BLUE, width=8)

            # Venus (right) - clockwise (backwards)
            self._draw_planet_venus(img, 780, 740, 110, -t_local * 0.6)
            draw = ImageDraw.Draw(img)
            self._draw_centered_text(draw, "VENUS", 900, self.font_sm, GOLD)
            a2 = (-t_local * 120) % 360
            draw.arc([780 - 155, 740 - 155, 780 + 155, 740 + 155], start=a2, end=a2 + 220, fill=GOLD, width=8)
        else:
            # Part B: Illustrated Sunrise in the WEST
            p = _ease_out((t_local - dur * 0.48) / (dur * 0.52))
            # Warm amber sky glow
            sun_y = 1180 - 320 * p
            draw.ellipse([WIDTH / 2 - 220, sun_y - 220, WIDTH / 2 + 220, sun_y + 220], fill=(255, 160, 40))
            draw.ellipse([WIDTH / 2 - 150, sun_y - 150, WIDTH / 2 + 150, sun_y + 150], fill=GOLD)

            # Volcanic mountain horizon
            pts = [(0, 1920), (0, 1220), (220, 1080), (460, 1190), (720, 1040), (960, 1170), (1080, 1120), (1080, 1920)]
            draw.polygon(pts, fill=(18, 12, 22))
            draw.line(pts[1:-1], fill=GOLD_SOFT, width=4)

            self._draw_centered_text(draw, "SUNRISE IN THE", 320, self.font_md, WHITE)
            self._draw_centered_text(draw, "WEST", 385, self.font_xl, GOLD)
            self._draw_centered_text(draw, "[ W ]", 1240, self.font_md, GOLD)
        return img

    def render_scene_5_ending(self, t_local: float, dur: float, t_global: float) -> Image.Image:
        img = self._base_bg(t_global)
        p = _ease_out(min(1.0, t_local / 1.5))
        radius = int(260 - 90 * p)
        self._draw_planet_venus(img, WIDTH / 2, 620, radius, t_global * 0.25)

        draw = ImageDraw.Draw(img)
        self._draw_centered_text(draw, "FACTVERSE", 1020, self.font_xl, GOLD)
        self._draw_centered_text(draw, "FOLLOW FACTVERSE FOR MORE", 1150, self.font_md, WHITE)
        self._draw_centered_text(draw, "MIND-BLOWING FACTS.", 1210, self.font_md, ELECTRIC_BLUE)
        return img
