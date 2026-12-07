"""agebox 아이콘 생성: 튼튼한 타임캡슐 (건메탈 몸체 + 황동 띠 + 다이얼 자물쇠).
실행: python make_icon.py  →  assets/agebox.ico (16~256 여러 크기), assets/agebox.png (512)
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

S = 1024
OUT = Path(__file__).resolve().parent / "assets"


def vgrad(size, top, bottom):
    w, h = size
    g = Image.new("RGBA", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        g.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,))
    return g.resize((w, h))


def hgrad(size, stops):
    """stops: [(pos 0~1, (r,g,b)), ...] 좌→우 금속 광택."""
    w, h = size
    g = Image.new("RGBA", (w, 1))
    for x in range(w):
        t = x / max(1, w - 1)
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                k = (t - p0) / max(1e-6, p1 - p0)
                g.putpixel((x, 0), tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3)) + (255,))
                break
    return g.resize((w, h))


def mask_rr(size, box, r):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
    return m


def paste_grad(base, grad_img, box, r):
    m = mask_rr(base.size, box, r)
    layer = Image.new("RGBA", base.size)
    layer.paste(grad_img, (box[0], box[1]))
    base.paste(layer, (0, 0), m)


def build(simple=False) -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 바탕 타일: 깊은 남색 금고
    tile = (40, 40, S - 40, S - 40)
    paste_grad(img, vgrad((tile[2] - tile[0], tile[3] - tile[1]), (32, 42, 64), (12, 16, 28)), tile, 210)

    # 캡슐 그림자
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((300, 150, 744, 910), 222, fill=(0, 0, 0, 150))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(28)))

    # 캡슐 몸체: 건메탈
    body = (290, 120, 734, 880)
    gun = [(0, (58, 66, 80)), (0.22, (150, 160, 176)), (0.4, (96, 106, 122)), (0.8, (46, 52, 64)), (1, (30, 34, 44))]
    paste_grad(img, hgrad((body[2] - body[0], body[3] - body[1]), gun), body, 222)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(body, 222, outline=(18, 22, 30), width=10)

    # 황동 띠 (뚜껑 봉인선 위아래)
    brass = [(0, (120, 82, 26)), (0.22, (246, 206, 120)), (0.42, (204, 150, 62)), (0.8, (140, 96, 32)), (1, (98, 66, 20))]
    for y0 in (300, 640):
        band = (282, y0, 742, y0 + 84)
        paste_grad(img, hgrad((band[2] - band[0], band[3] - band[1]), brass), band, 18)
        d.rounded_rectangle(band, 18, outline=(70, 46, 12), width=8)
        if not simple:
            for x in (330, 694):  # 리벳
                d.ellipse((x - 16, y0 + 26, x + 16, y0 + 58), fill=(255, 232, 170), outline=(90, 60, 16), width=5)

    # 봉인선 (뚜껑 이음매)
    if not simple:
        d.line((300, 470, 724, 470), fill=(20, 24, 32), width=8)

    # 중앙 다이얼 자물쇠
    cx, cy, r = 512, 470, 118
    dial = Image.new("RGBA", (2 * r, 2 * r))
    dial.paste(hgrad((2 * r, 2 * r), brass), (0, 0))
    m = Image.new("L", (2 * r, 2 * r), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255)
    img.paste(dial, (cx - r, cy - r), m)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(70, 46, 12), width=10)
    d.ellipse((cx - 78, cy - 78, cx + 78, cy + 78), fill=(28, 32, 42), outline=(250, 220, 150), width=6)
    # 열쇠 구멍
    d.ellipse((cx - 26, cy - 46, cx + 26, cy + 6), fill=(246, 206, 120))
    d.polygon([(cx - 16, cy - 6), (cx + 16, cy - 6), (cx + 24, cy + 48), (cx - 24, cy + 48)], fill=(246, 206, 120))
    if not simple:
        for i in range(12):  # 다이얼 눈금
            import math
            a = i * math.pi / 6
            x1, y1 = cx + math.cos(a) * 96, cy + math.sin(a) * 96
            x2, y2 = cx + math.cos(a) * 108, cy + math.sin(a) * 108
            d.line((x1, y1, x2, y2), fill=(80, 54, 14), width=6)

    # 왼쪽 광택
    hl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(hl).rounded_rectangle((336, 180, 376, 820), 20, fill=(255, 255, 255, 46))
    img.alpha_composite(hl.filter(ImageFilter.GaussianBlur(6)))
    return img


def main():
    OUT.mkdir(exist_ok=True)
    full, simple = build(False), build(True)
    full.resize((512, 512), Image.LANCZOS).save(OUT / "agebox.png")
    sizes = [256, 128, 64, 48, 32, 24, 16]
    frames = [(simple if s <= 32 else full).resize((s, s), Image.LANCZOS) for s in sizes]
    frames[0].save(OUT / "agebox.ico", sizes=[(s, s) for s in sizes], append_images=frames[1:])
    print("saved", OUT / "agebox.ico")


if __name__ == "__main__":
    main()
