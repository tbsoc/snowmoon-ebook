"""Build the paperback cover (full wrap: back, spine, front) for the print interior.

    python scripts/build_cover.py print/snowmoon-interior.pdf print/ [cream|white]

Reads the page count from the interior to size the spine (KDP paper thickness), then writes:
  print/cover-template.pdf  blank wrap with trim, bleed, safe-area, spine and barcode guides
  print/cover-draft.pdf     type-led draft cover (vector, fonts embedded), ready for KDP
  print/cover-draft-guides.png / cover-front.png  previews (guides overlaid / front panel only)

IngramSpark uses a different paper thickness: generate its template from Ingram's cover
calculator and move the artwork onto it rather than reusing this file as-is.
"""
import os, sys, math, random, html
from pathlib import Path
from pypdf import PdfReader

INTERIOR, OUT = Path(sys.argv[1]), Path(sys.argv[2])
PAPER = sys.argv[3] if len(sys.argv) > 3 else "cream"
FONTS = Path(__file__).resolve().parent / "fonts"
BLURB = (Path(__file__).resolve().parent / "cover_blurb.txt").read_text(encoding="utf-8").strip()

TITLE, AUTHOR = "Snowmoon", "Vitalik Buterin"
TRIM_W, TRIM_H, BLEED = 6.0, 9.0, 0.125
CALIPER = {"cream": 0.0025, "white": 0.002252}[PAPER]  # KDP, inches per page (B&W)
SAFE = 0.25          # keep text this far inside the trim (KDP's minimum is 0.125 in)
SPINE_SAFE = 0.0625  # keep spine text this far from each fold
BARCODE_W, BARCODE_H, BARCODE_INSET = 2.0, 1.2, 0.25  # KDP places its barcode here on the back

pages = len(PdfReader(INTERIOR).pages)
SPINE = round(pages * CALIPER, 4)
W, H = BLEED + TRIM_W + SPINE + TRIM_W + BLEED, BLEED + TRIM_H + BLEED
X_BACK, X_SPINE = BLEED, BLEED + TRIM_W
X_FRONT = X_SPINE + SPINE
print(f"{pages} pages on {PAPER} paper: spine {SPINE:.4f} in, full cover {W:.4f} x {H:.4f} in")

def rel(p):
    return os.path.relpath(p, OUT).replace(os.sep, "/")

FONT_CSS = f"""
@font-face {{ font-family: 'Snow Serif'; src: url('{rel(FONTS / "EBGaramond-Regular.ttf")}'); }}
@font-face {{ font-family: 'Snow Serif'; src: url('{rel(FONTS / "EBGaramond-Italic.ttf")}'); font-style: italic; }}
@font-face {{ font-family: 'Snow Sans'; src: url('{rel(FONTS / "Inter-Regular.otf")}'); }}
"""

# Drawn in inches inside a group scaled to points: WeasyPrint drops SVG gradients
# when the viewBox itself is in such small units.
def page(body_svg, extra_css=""):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"/><title>{TITLE} cover</title>
<style>{FONT_CSS}
@page {{ size: {W}in {H}in; margin: 0; }}
html, body {{ margin: 0; }}
svg {{ display: block; }}
{extra_css}</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}in" height="{H}in" viewBox="0 0 {W * 72} {H * 72}">
<g transform="scale(72)">{body_svg}</g>
</svg></body></html>"""

def guides(label=True):
    """Trim, bleed, safe area, spine folds, spine safe area, barcode box (inches)."""
    g = []
    t = lambda x, y, s, size=0.11, anchor="start", fill="#c00": g.append(
        f'<text x="{x}" y="{y}" font-family="Snow Sans" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{html.escape(s)}</text>')
    # bleed band (everything outside the trim is cut off)
    for x, y, w, h in ((0, 0, W, BLEED), (0, H - BLEED, W, BLEED), (0, BLEED, BLEED, TRIM_H), (W - BLEED, BLEED, BLEED, TRIM_H)):
        g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#e33" fill-opacity="0.35"/>')
    g.append(f'<rect x="{BLEED}" y="{BLEED}" width="{W - 2 * BLEED}" height="{TRIM_H}" fill="none" stroke="#c00" stroke-width="0.012"/>')
    # spine folds
    for x in (X_SPINE, X_FRONT):
        g.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{H}" stroke="#06c" stroke-width="0.012"/>')
    # safe areas
    for x0 in (X_BACK, X_FRONT):
        g.append(f'<rect x="{x0 + SAFE}" y="{BLEED + SAFE}" width="{TRIM_W - 2 * SAFE}" height="{TRIM_H - 2 * SAFE}" '
                 f'fill="none" stroke="#090" stroke-width="0.01" stroke-dasharray="0.08 0.05"/>')
    g.append(f'<rect x="{X_SPINE + SPINE_SAFE}" y="{BLEED + SAFE}" width="{SPINE - 2 * SPINE_SAFE}" height="{TRIM_H - 2 * SAFE}" '
             f'fill="none" stroke="#090" stroke-width="0.01" stroke-dasharray="0.08 0.05"/>')
    # barcode area, lower right of the back cover
    bx, by = X_SPINE - BARCODE_INSET - BARCODE_W, BLEED + TRIM_H - BARCODE_INSET - BARCODE_H
    g.append(f'<rect x="{bx}" y="{by}" width="{BARCODE_W}" height="{BARCODE_H}" fill="#fff" fill-opacity="0.85" '
             f'stroke="#f80" stroke-width="0.012"/>')
    if label:
        t(bx + BARCODE_W / 2, by + BARCODE_H / 2 - 0.05, "Barcode area", 0.13, "middle", "#c60")
        t(bx + BARCODE_W / 2, by + BARCODE_H / 2 + 0.13, f'{BARCODE_W}" x {BARCODE_H}" (KDP adds it)', 0.1, "middle", "#c60")
        t(X_BACK + TRIM_W / 2, BLEED + 0.6, "BACK COVER", 0.22, "middle", "#888")
        t(X_FRONT + TRIM_W / 2, BLEED + 0.6, "FRONT COVER", 0.22, "middle", "#888")
        t(X_BACK + TRIM_W / 2, BLEED + 0.85, f'{TRIM_W}" x {TRIM_H}" trim', 0.13, "middle", "#888")
        t(X_FRONT + TRIM_W / 2, BLEED + 0.85, f'{TRIM_W}" x {TRIM_H}" trim', 0.13, "middle", "#888")
        g.append(f'<text transform="translate({X_SPINE + SPINE / 2},{H / 2}) rotate(90)" font-family="Snow Sans" '
                 f'font-size="0.13" fill="#06c" text-anchor="middle" dominant-baseline="middle">'
                 f'SPINE {SPINE:.3f}" ({pages} pages, {PAPER})</text>')
        legend = [("#c00", f"Trim (red line). Red band = {BLEED}\" bleed, cut off: extend background art to the outer edge."),
                  ("#090", f"Safe area (green dashes): keep text {SAFE}\" inside the trim, {SPINE_SAFE}\" from each spine fold."),
                  ("#06c", "Spine folds (blue)."),
                  ("#c60", "Barcode area (orange): leave empty; KDP prints the ISBN barcode here.")]
        for i, (c, s) in enumerate(legend):
            t(X_BACK + SAFE + 0.05, BLEED + 1.4 + i * 0.22, s, 0.1, fill=c)
        t(X_BACK + SAFE + 0.05, BLEED + 1.4 + 4 * 0.22,
          f"Full cover {W:.3f}\" x {H:.3f}\" incl. bleed. Recheck with KDP's cover calculator if the page count changes.", 0.1, fill="#444")
    return "\n".join(g)

# ---------- artwork ----------
SKY_TOP, SKY_LOW, GROUND = "#0b1526", "#1c3150", "#dfe7ef"
MOON_CX, MOON_CY, MOON_R = X_FRONT + TRIM_W / 2, BLEED + 2.75, 1.05
TEXT_LEFT, TEXT_RIGHT = X_BACK + SAFE + 0.25, X_SPINE - SAFE - 0.25
BLURB_TOP = BLEED + 1.0

def snow(rng):
    """Deterministic snowfall: small dots, sparser and dimmer behind the back-cover text."""
    dots = []
    for _ in range(1400):
        x, y = rng.uniform(0, W), rng.uniform(0, H - 1.0)
        r = rng.choice([0.008, 0.011, 0.015, 0.02, 0.026])
        o = rng.uniform(0.25, 0.85)
        if TEXT_LEFT - 0.2 < x < TEXT_RIGHT + 0.2 and BLURB_TOP - 0.3 < y < BLEED + 6.6:
            if rng.random() < 0.65:
                continue
            o *= 0.45
        if (x - MOON_CX) ** 2 + (y - MOON_CY) ** 2 < (MOON_R + 0.03) ** 2:
            continue
        if X_SPINE < x < X_FRONT:
            continue  # spine lettering fills it
        # keep flakes off the front-cover lettering
        if abs(x - MOON_CX) < TRIM_W / 2 - SAFE and any(a < y - BLEED < b for a, b in ((4.72, 5.45), (5.95, 6.22), (6.75, 7.08))):
            continue
        dots.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r}" fill="#fff" fill-opacity="{o:.2f}"/>')
    return "\n".join(dots)

def ground():
    """Low snowy hills along the bottom of the whole wrap."""
    base = H - 1.05
    pts = []
    x = 0.0
    rng = random.Random(7)
    while x <= W + 0.5:
        pts.append((x, base + 0.18 * math.sin(x * 0.9) + 0.1 * math.sin(x * 2.3 + 1) + rng.uniform(-0.004, 0.004)))
        x += 0.06
    d = "M0 " + f"{H}" + "".join(f" L{px:.3f} {py:.3f}" for px, py in pts) + f" L{W} {H} Z"
    far = "M0 " + f"{H}" + "".join(f" L{px:.3f} {py - 0.32 + 0.12 * math.sin(px * 1.4 + 2):.3f}" for px, py in pts) + f" L{W} {H} Z"
    return (f'<path d="{far}" fill="#9fb2c8" fill-opacity="0.35"/>'
            f'<path d="{d}" fill="url(#groundGrad)"/>')

def blurb_paras():
    """Lay out the blurb as SVG text lines (WeasyPrint's SVG has no text wrapping)."""
    from PIL import ImageFont
    font = ImageFont.truetype(str(FONTS / "EBGaramond-Regular.ttf"), 1000)
    size, lead = 0.155, 0.235
    width = TEXT_RIGHT - TEXT_LEFT
    lines = []
    for para in BLURB.split("\n\n"):
        words, cur = para.split(), ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if font.getlength(trial) / 1000 * size > width and cur:
                lines.append(cur); cur = w
            else:
                cur = trial
        lines.append(cur)
        lines.append("")
    out, y = [], BLURB_TOP
    for ln in lines:
        if ln:
            out.append(f'<text x="{TEXT_LEFT}" y="{y:.3f}">{html.escape(ln)}</text>')
            y += lead
        else:
            y += lead * 0.55
    return "\n".join(out), y

def fit_title(width, ls_em=0.14):
    """Font size (in) at which SNOWMOON, letter-spaced ls_em, spans `width` inches."""
    from PIL import ImageFont
    f = ImageFont.truetype(str(FONTS / "EBGaramond-Regular.ttf"), 1000)
    per_em = f.getlength("SNOWMOON") / 1000 + 8 * ls_em
    size = width / per_em
    return size, size * ls_em

TITLE_SIZE, TITLE_LS = fit_title(TRIM_W - 2 * SAFE - 0.5)

def artwork():
    rng = random.Random(2026)
    blurb_svg, blurb_end = blurb_paras()
    spine_size = min(0.3, SPINE * 0.42)
    return f"""
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{SKY_TOP}"/><stop offset="0.75" stop-color="{SKY_LOW}"/><stop offset="1" stop-color="#2b4466"/>
  </linearGradient>
  <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#e9eef5" stop-opacity="0.55"/><stop offset="0.35" stop-color="#c9d6e6" stop-opacity="0.22"/>
    <stop offset="1" stop-color="#c9d6e6" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="moon" cx="0.42" cy="0.38" r="0.65">
    <stop offset="0" stop-color="#fbfaf6"/><stop offset="0.7" stop-color="#e6e7e6"/><stop offset="1" stop-color="#cfd5dc"/>
  </radialGradient>
  <linearGradient id="groundGrad" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{GROUND}"/><stop offset="1" stop-color="#b9c8d8"/>
  </linearGradient>
</defs>
<rect width="{W}" height="{H}" fill="url(#sky)"/>
<circle cx="{MOON_CX}" cy="{MOON_CY}" r="{MOON_R * 2.6}" fill="url(#glow)"/>
<circle cx="{MOON_CX}" cy="{MOON_CY}" r="{MOON_R}" fill="url(#moon)"/>
<g fill="#b8c2cc" fill-opacity="0.18">
  <circle cx="{MOON_CX - 0.32}" cy="{MOON_CY - 0.18}" r="0.2"/><circle cx="{MOON_CX + 0.28}" cy="{MOON_CY + 0.3}" r="0.13"/>
  <circle cx="{MOON_CX + 0.1}" cy="{MOON_CY - 0.45}" r="0.08"/><circle cx="{MOON_CX - 0.15}" cy="{MOON_CY + 0.48}" r="0.1"/>
</g>
{snow(rng)}
{ground()}

<!-- front -->
<g font-family="Snow Serif" fill="#f3f5f8" text-anchor="middle">
  <text x="{MOON_CX + TITLE_LS / 2}" y="{BLEED + 5.35}" font-size="{TITLE_SIZE:.3f}" letter-spacing="{TITLE_LS:.3f}">SNOWMOON</text>
  <line x1="{MOON_CX - 0.45}" y1="{BLEED + 5.72}" x2="{MOON_CX + 0.45}" y2="{BLEED + 5.72}" stroke="#f3f5f8" stroke-width="0.01" stroke-opacity="0.7"/>
  <text x="{MOON_CX}" y="{BLEED + 6.15}" font-size="0.21" font-style="italic" fill-opacity="0.9">a novel</text>
  <text x="{MOON_CX}" y="{BLEED + 7.0}" font-size="0.27" letter-spacing="0.09">VITALIK BUTERIN</text>
</g>

<!-- spine: reads top to bottom -->
<g transform="translate({X_SPINE + SPINE / 2},{BLEED + TRIM_H / 2}) rotate(90)" font-family="Snow Serif"
   text-anchor="middle" dominant-baseline="central">
  <text x="-1.75" y="0" font-size="{spine_size}" letter-spacing="0.08" fill="#f3f5f8">SNOWMOON</text>
  <text x="1.65" y="0" font-size="{spine_size * 0.62}" letter-spacing="0.07" fill="#f3f5f8">VITALIK BUTERIN</text>
</g>

<!-- back -->
<g font-family="Snow Serif" font-size="0.155" fill="#eef1f5">
{blurb_svg}
</g>
<line x1="{TEXT_LEFT}" y1="{blurb_end + 0.05}" x2="{TEXT_LEFT + 0.6}" y2="{blurb_end + 0.05}" stroke="#eef1f5" stroke-width="0.008" stroke-opacity="0.6"/>
<g font-family="Snow Serif" font-size="0.13" font-style="italic" fill="#dde3ea">
  <text x="{TEXT_LEFT}" y="{blurb_end + 0.35}">Snowmoon is free under the GNU General Public License v3.</text>
  <text x="{TEXT_LEFT}" y="{blurb_end + 0.55}">Read it online at vitalik.eth.limo/snowmoon</text>
</g>
"""

OUT.mkdir(parents=True, exist_ok=True)
from weasyprint import HTML
def render(name, svg):
    p = OUT / name
    (OUT / "cover-tmp.html").write_text(page(svg), encoding="utf-8")
    HTML(OUT / "cover-tmp.html", base_url=str(OUT) + "/").write_pdf(p)
    (OUT / "cover-tmp.html").unlink()
    return p

render("cover-template.pdf", f'<rect width="{W}" height="{H}" fill="#fff"/>' + guides())
draft = render("cover-draft.pdf", artwork())
guide_pdf = render("cover-guides-tmp.pdf", guides(label=False))

# previews: guides rendered alone (transparent) and laid over the draft
import subprocess
from PIL import Image
def png(pdf, dpi, stem, transparent=False):
    args = ["pdftocairo", "-png", "-singlefile", "-r", str(dpi)] + (["-transp"] if transparent else [])
    subprocess.run(args + [str(pdf), str(OUT / stem)], check=True)
    return Image.open(OUT / f"{stem}.png")
art = png(draft, 60, "cover-draft-guides").convert("RGBA")
over = png(guide_pdf, 60, "cover-guides-tmp", transparent=True).convert("RGBA")
Image.alpha_composite(art, over).convert("RGB").save(OUT / "cover-draft-guides.png", optimize=True)
guide_pdf.unlink(); (OUT / "cover-guides-tmp.png").unlink()
dpi = 150
full = png(draft, dpi, "cover-full")
front = full.crop((round(X_FRONT * dpi), round(BLEED * dpi), round((X_FRONT + TRIM_W) * dpi), round((BLEED + TRIM_H) * dpi)))
front.save(OUT / "cover-front.png", optimize=True)
(OUT / "cover-full.png").unlink()
print("wrote cover-template.pdf, cover-draft.pdf, cover-draft-guides.png, cover-front.png")
