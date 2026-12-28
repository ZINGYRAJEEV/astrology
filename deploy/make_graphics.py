"""Draw the app icons and the Play Store feature graphic (original artwork)."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BG, VIOLET, GOLD = "#0b0f19", "#a78bfa", "#fbbf24"


def emblem(size: int, scale: float) -> Image.Image:
    """North Indian chart square with a sun at the centre."""
    s = size * 4  # draw large, then downsample for smooth edges
    im = Image.new("RGB", (s, s), BG)
    d = ImageDraw.Draw(im)
    half, c, w = s * scale / 2, s / 2, max(4, int(s * scale * 0.035))
    a, b = c - half, c + half
    d.rectangle([a, a, b, b], outline=VIOLET, width=w)
    d.line([a, a, b, b], fill=VIOLET, width=w)
    d.line([a, b, b, a], fill=VIOLET, width=w)
    d.line([c, a, b, c, c, b, a, c, c, a], fill=VIOLET, width=w, joint="curve")
    r = half * 0.3
    d.ellipse([c - r, c - r, c + r, c + r], fill=GOLD, outline=BG, width=w)
    return im.resize((size, size), Image.LANCZOS)


def main() -> None:
    icons = HERE / "www" / "icons"
    emblem(192, 0.82).save(icons / "icon-192.png")
    emblem(512, 0.82).save(icons / "icon-512.png")
    emblem(512, 0.56).save(icons / "maskable-512.png")  # inside Android's safe zone

    banner = Image.new("RGB", (1024, 500), BG)
    banner.paste(emblem(400, 0.82), (60, 50))
    d = ImageDraw.Draw(banner)
    d.text((500, 180), "Jyotish Darshan", font=ImageFont.load_default(60), fill="#f1f5f9")
    d.text((502, 270), "Your Vedic birth chart, explained", font=ImageFont.load_default(28), fill=VIOLET)
    banner.save(HERE / "store" / "feature-graphic.png")


if __name__ == "__main__":
    main()
