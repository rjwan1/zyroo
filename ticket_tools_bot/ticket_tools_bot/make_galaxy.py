"""
يولّد خلفية مجرة (Galaxy) واقعية أكثر ومتحركة:
- assets/galaxy_banner.gif  : بانر عريض (يستخدم كخلفية كبيرة لروم التقييمات)
- assets/galaxy_icon.gif    : نسخة مربعة (تستخدم كـ thumbnail بباقي الرسائل)

شغّله: python make_galaxy.py
"""
import numpy as np
from PIL import Image
import random
import math

random.seed(7)
np.random.seed(7)

W, H = 700, 260
FRAMES = 24

cx, cy = W / 2, H / 2
y_idx, x_idx = np.mgrid[0:H, 0:W]
dx = x_idx - cx
dy = (y_idx - cy) * (W / H) * 0.55  # يبعّط المجرة قليلاً (شكل قرص) 
radius = np.sqrt(dx**2 + dy**2)
angle = np.arctan2(dy, dx)

max_r = radius.max()
radius_n = radius / max_r

# ألوان المجرة: كحلي غامق -> بنفسجي -> وردي/فوشي -> سماوي خفيف بالأطراف
COL_CORE = np.array([255, 235, 210])   # لب مضيء يميل للذهبي/أبيض
COL_MID1 = np.array([170, 70, 220])    # بنفسجي
COL_MID2 = np.array([90, 30, 160])     # بنفسجي غامق
COL_EDGE = np.array([10, 8, 35])       # كحلي أسود بالأطراف


def lerp(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + b * t


stars = []
for _ in range(160):
    stars.append({
        "x": random.uniform(0, W),
        "y": random.uniform(0, H),
        "r": random.uniform(0.4, 1.6),
        "phase": random.uniform(0, math.tau),
        "speed": random.uniform(0.5, 1.6),
    })

frames = []
for f in range(FRAMES):
    t = f / FRAMES
    rot = t * math.tau * 0.4  # دوران بطيء للمجرة

    spiral = np.sin(radius_n * 14 - angle * 2.6 + rot * 3) 
    spiral2 = np.sin(radius_n * 22 + angle * 1.4 - rot * 2)
    swirl = 0.6 * spiral + 0.4 * spiral2
    swirl_n = (swirl + 1) / 2  # 0..1

    # مزيج الألوان: من اللب للمنتصف حسب radius، معدّل بالـ swirl لعمل أذرع المجرة
    base = lerp(COL_CORE, COL_MID1, radius_n * 1.3)
    base = lerp(base, COL_MID2, np.clip(radius_n * 1.7 - 0.3, 0, 1))
    base = lerp(base, COL_EDGE, np.clip(radius_n * 1.15, 0, 1))

    arm_boost = np.clip(swirl_n - 0.55, 0, 1) * 90
    base[..., 0] += arm_boost * 0.5
    base[..., 1] += arm_boost * 0.15
    base[..., 2] += arm_boost * 0.6

    # توهج اللب
    core_glow = np.exp(-(radius_n * 4.2) ** 2) * 255
    base[..., 0] += core_glow * 0.55
    base[..., 1] += core_glow * 0.45
    base[..., 2] += core_glow * 0.35

    arr = np.clip(base, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB").convert("RGBA")

    px = img.load()
    for s in stars:
        twinkle = 0.5 + 0.5 * math.sin(s["phase"] + t * math.tau * s["speed"])
        alpha = int(90 + 165 * twinkle)
        r = max(1, round(s["r"] * (0.8 + 0.5 * twinkle)))
        sx, sy = int(s["x"]), int(s["y"])
        for ox in range(-r, r + 1):
            for oy in range(-r, r + 1):
                xx, yy = sx + ox, sy + oy
                if 0 <= xx < W and 0 <= yy < H and ox * ox + oy * oy <= r * r:
                    px[xx, yy] = (255, 255, 255, alpha)

    frames.append(img.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=220))

import os
os.makedirs("assets", exist_ok=True)
frames[0].save(
    "assets/galaxy_banner.gif",
    save_all=True,
    append_images=frames[1:],
    duration=80,
    loop=0,
    optimize=False,
)
print("تم إنشاء assets/galaxy_banner.gif")

# نسخة مربعة (كروب من المنتصف) لاستخدامها كـ thumbnail
icon_frames = []
side = H
left = (W - side) // 2
for fr in frames:
    fr_rgb = fr.convert("RGB")
    cropped = fr_rgb.crop((left, 0, left + side, side)).resize((160, 160))
    icon_frames.append(cropped.convert("P", palette=Image.ADAPTIVE, colors=200))

icon_frames[0].save(
    "assets/galaxy_icon.gif",
    save_all=True,
    append_images=icon_frames[1:],
    duration=80,
    loop=0,
    optimize=False,
)
print("تم إنشاء assets/galaxy_icon.gif")
