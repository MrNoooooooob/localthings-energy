"""Render original LocalThings Energy wordmarks and README banner.
Uses the project's existing TV/bolt icon and DejaVu Sans. No external images.
Requires Pillow; no access to Home Assistant, network or private input.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "custom_components" / "localthings_energy" / "brand"
MEDIA = ROOT / "docs" / "media"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

def font(size, bold=True):
    return ImageFont.truetype(str(FONT_DIR / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)

icon = Image.open(BRAND / "icon@2x.png").convert("RGBA")
icon = icon.crop(icon.getbbox())

def wordmark(dark):
    # Draw at double resolution, then trim transparency to the actual subject.
    im = Image.new("RGBA", (2300, 660))
    d = ImageDraw.Draw(im)
    symbol = icon.resize((512, 512), Image.Resampling.LANCZOS)
    im.alpha_composite(symbol, (0, 74))
    primary = "#F2F7FC" if dark else "#101E2E"
    accent = "#3BE4B0" if dark else "#087E68"
    d.text((586, 110), "LocalThings", fill=primary, font=font(173), anchor="lt")
    d.text((586, 302), "Energy", fill=accent, font=font(196), anchor="lt")
    im = im.crop(im.getbbox())
    # HA brand guidance: shortest side 256–512 at 2x; choose 512.
    w = round(im.width * 512 / im.height)
    im = im.resize((w, 512), Image.Resampling.LANCZOS)
    # Force exact 2x pixel relationship without distorting the shape visibly.
    if im.width % 2:
        im = im.resize((im.width + 1, 512), Image.Resampling.LANCZOS)
    name = "dark_logo" if dark else "logo"
    im.save(BRAND / (name + "@2x.png"), optimize=True)
    im.resize((im.width // 2, 256), Image.Resampling.LANCZOS).save(BRAND / (name + ".png"), optimize=True)
    return im

def header(mark):
    # Solid high-contrast banner remains legible in either GitHub theme.
    im = Image.new("RGB", (1320, 360), "#101E2E")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 14, 1305, 345), radius=27, outline="#31485A", width=2)
    height = 216
    mark = mark.resize((round(mark.width*height/mark.height),height), Image.Resampling.LANCZOS)
    im.paste(mark, ((im.width-mark.width)//2, 38), mark)
    d.text((660, 300), "Local TV energy  /  Home Assistant", font=font(23, False),
           fill="#B7C7D6", anchor="mm")
    im.save(MEDIA / "brand-header.png", optimize=True)

if __name__ == "__main__":
    wordmark(False)
    dark = wordmark(True)
    header(dark)
