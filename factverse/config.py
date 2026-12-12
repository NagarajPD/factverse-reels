"""Brand configuration for FACTVERSE 2D animated Reels."""

WIDTH = 1080
HEIGHT = 1920
FPS = 30

# Brand Palette (RGB)
BG_BLACK = (6, 9, 19)
BG_NAVY = (12, 20, 42)
WHITE = (255, 255, 255)
GOLD = (255, 215, 0)
GOLD_SOFT = (245, 185, 66)
ELECTRIC_BLUE = (0, 180, 255)
DIM_GRAY = (140, 155, 180)
SUN_ORANGE = (255, 130, 30)

import os

# Typography (auto-detect Windows vs Linux/GitHub Actions)
if os.path.exists(r"C:\Windows\Fonts\arialbd.ttf"):
    FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
    FONT_REGULAR = r"C:\Windows\Fonts\arial.ttf"
else:
    FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
    FONT_REGULAR = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
