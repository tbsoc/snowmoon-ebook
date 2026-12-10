"""Build the paperback cover (full wrap: back, spine, front) for the print interior.

    python scripts/build_cover.py print/snowmoon-interior.pdf print/ [cream|white]

Reads the page count from the interior to size the spine (KDP paper thickness), then writes:
  print/cover-template.pdf  blank wrap with trim, bleed, safe-area, spine and barcode guides
  print/cover-draft.pdf     duotone draft cover (navy on cream, vote-ring moon), vector, fonts embedded
  print/cover-draft-guides.png / cover-front.png  previews (guides overlaid / front panel only)

IngramSpark uses a different paper thickness: generate its template from Ingram's cover
calculator and move the artwork onto it rather than reusing this file as-is.
"""
import os, sys, math, html
from pathlib import Path
from pypdf import PdfReader

INTERIOR, OUT = Path(sys.argv[1]), Path(sys.argv[2])
PAPER = sys.argv[3] if len(sys.argv) > 3 else "cream"
FONTS = Path(__file__).resolve().parent / "fonts"
def curly(t):
    """Typographic quotes, as in the interior: a quote opens after a space or at the start."""
    out, prev = [], " "
    for ch in t:
        if ch == '"':
            ch = "\u201c" if prev.isspace() or prev in "([" else "\u201d"
        elif ch == "'":
            ch = "\u2018" if prev.isspace() or prev in "([" else "\u2019"
        out.append(ch); prev = ch
    return "".join(out)

BLURB = curly((Path(__file__).resolve().parent / "cover_blurb.txt").read_text(encoding="utf-8").strip())

sys.path.insert(0, str(Path(__file__).resolve().parent))
from book_meta import TITLE, AUTHOR, PUB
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

# ---------- artwork: two inks, navy on cream ----------
PAPER, INK = "#efe9dc", "#1e2d4a"
TEXT_LEFT, TEXT_RIGHT = X_BACK + SAFE + 0.25, X_SPINE - SAFE - 0.25
BLURB_TOP = BLEED + 0.95
FRONT_CX = X_FRONT + TRIM_W / 2

# Chapter 8's acceptance vote, drawn the way the B&W edition draws it: filled = green, hollow = red.
# Here the ring doubles as the full moon.
VOTE_RING = [1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 0, 0, 1, 1, 0]

def ring(cx, cy, R, dot, stroke):
    out = []
    n = len(VOTE_RING)
    for i, filled in enumerate(VOTE_RING):
        a = 2 * math.pi * i / n - math.pi / 2
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        if filled:
            out.append(f'<circle cx="{x:.4f}" cy="{y:.4f}" r="{dot:.4f}" fill="{INK}"/>')
        else:
            out.append(f'<circle cx="{x:.4f}" cy="{y:.4f}" r="{dot - stroke / 2:.4f}" fill="none" '
                       f'stroke="{INK}" stroke-width="{stroke:.4f}"/>')
    return "\n".join(out)

def wrap(text, font_file, size, width):
    from PIL import ImageFont
    font = ImageFont.truetype(str(FONTS / font_file), 1000)
    lines, cur = [], ""
    for w in text.split():
        trial = f"{cur} {w}".strip()
        if font.getlength(trial) / 1000 * size > width and cur:
            lines.append(cur); cur = w
        else:
            cur = trial
    return lines + [cur]

def back_text():
    """Blurb paragraphs, then the last paragraph (author bio) in italic below a dot rule.
    Laid out as SVG lines: WeasyPrint's SVG has no text wrapping."""
    paras = BLURB.split("\n\n")
    blurb, bio = paras[:-1], paras[-1]
    size, lead, width = 0.152, 0.228, TEXT_RIGHT - TEXT_LEFT
    out, y = [], BLURB_TOP
    for k, para in enumerate(blurb):
        for ln in wrap(para, "EBGaramond-Regular.ttf", size, width):
            out.append(f'<text x="{TEXT_LEFT}" y="{y:.3f}" font-size="{size}">{html.escape(ln)}</text>')
            y += lead
        y += lead * 0.5
    # a short row of vote dots as the divider
    y += 0.02
    for i, filled in enumerate([1, 0, 1, 1, 0]):
        x = TEXT_LEFT + 0.04 + i * 0.13
        out.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="0.035" fill="{INK}"/>' if filled else
                   f'<circle cx="{x:.3f}" cy="{y:.3f}" r="0.03" fill="none" stroke="{INK}" stroke-width="0.012"/>')
    y += 0.33
    for ln in wrap(bio, "EBGaramond-Italic.ttf", size, width):
        out.append(f'<text x="{TEXT_LEFT}" y="{y:.3f}" font-size="{size}" font-style="italic">{html.escape(ln)}</text>')
        y += lead
    return "\n".join(out), y

def fit_title(width, ls_em=0.14):
    """Font size (in) at which SNOWMOON, letter-spaced ls_em, spans `width` inches."""
    from PIL import ImageFont
    f = ImageFont.truetype(str(FONTS / "EBGaramond-Regular.ttf"), 1000)
    per_em = f.getlength("SNOWMOON") / 1000 + 8 * ls_em
    size = width / per_em
    return size, size * ls_em

TITLE_SIZE, TITLE_LS = fit_title(TRIM_W - 2 * SAFE - 0.7)

def text_len(text, font_file, size, ls):
    from PIL import ImageFont
    f = ImageFont.truetype(str(FONTS / font_file), 1000)
    return f.getlength(text) / 1000 * size + ls * (len(text) - 1)

def spine_text():
    """Spine lines placed along its length (inches from the top trim), measured with the real fonts."""
    t_size = min(0.27, SPINE * 0.36)
    lines = [(TITLE.upper(), "Snow Serif", "EBGaramond-Regular.ttf", t_size, 0.07),
             (AUTHOR.upper(), "Snow Sans", "Inter-Regular.otf", t_size * 0.5, 0.05)]
    imprint = PUB["publisher"]
    starts, y = [], 1.55
    for text, fam, file, size, ls in lines:
        starts.append(y)
        y += text_len(text, file, size, ls) + 0.5
    out = [(text, fam, size, ls, st) for (text, fam, file, size, ls), st in zip(lines, starts)]
    cx = X_SPINE + SPINE / 2
    foot = []
    if "[" not in imprint:
        # imprint set across the foot of the spine, one word per line, as publishers place their mark
        words = imprint.upper().split()
        size, ls, lead = 0.072, 0.02, 0.105
        widest = max(text_len(w, "Inter-Regular.otf", size, ls) for w in words)
        if widest > SPINE - 2 * SPINE_SAFE:
            print("warning: imprint is wider than the spine's safe area")
        y_last = BLEED + TRIM_H - SAFE - 0.02
        top = y_last - lead * (len(words) - 1)
        if top - size < BLEED + y + 0.1:
            print("warning: spine text does not fit above the imprint")
        foot = [f'<text x="{cx + ls / 2:.4f}" y="{top + i * lead:.4f}" font-family="Snow Sans" font-size="{size}" '
                f'letter-spacing="{ls}" text-anchor="middle" fill="{INK}">{html.escape(w)}</text>'
                for i, w in enumerate(words)]
    return "\n".join(foot + [
        f'<text transform="translate({cx:.4f},{BLEED + st:.4f}) rotate(90)" x="0" y="0" font-family="{fam}" '
        f'font-size="{size:.4f}" letter-spacing="{ls}" fill="{INK}" dominant-baseline="central">{html.escape(text)}</text>'
        for text, fam, size, ls, st in out])

def artwork():
    text, text_end = back_text()
    if text_end > BLEED + TRIM_H - BARCODE_INSET - BARCODE_H - 0.6:
        print("warning: back-cover text runs into the barcode/notice area; shorten cover_blurb.txt")
    notice_y = BLEED + TRIM_H - SAFE - 0.12
    return f"""
<rect width="{W}" height="{H}" fill="{PAPER}"/>

<!-- front -->
{ring(FRONT_CX, BLEED + 3.05, 1.6, 0.19, 0.05)}
<g font-family="Snow Serif" fill="{INK}" text-anchor="middle">
  <text x="{FRONT_CX + TITLE_LS / 2:.4f}" y="{BLEED + 5.95}" font-size="{TITLE_SIZE:.3f}" letter-spacing="{TITLE_LS:.3f}">SNOWMOON</text>
  <text x="{FRONT_CX}" y="{BLEED + 6.4}" font-size="0.2" font-style="italic">a novel</text>
</g>
<text x="{FRONT_CX + 0.03}" y="{BLEED + TRIM_H - 0.85}" font-family="Snow Sans" font-size="0.15" letter-spacing="0.06"
      text-anchor="middle" fill="{INK}">VITALIK BUTERIN</text>

<!-- spine: reads top to bottom: vote ring, title, author, imprint at the foot -->
{ring(X_SPINE + SPINE / 2, BLEED + 0.75, SPINE * 0.26, SPINE * 0.034, SPINE * 0.011)}
{spine_text()}

<!-- back -->
<g font-family="Snow Serif" fill="{INK}">
{text}
</g>
<g font-family="Snow Serif" font-size="0.115" font-style="italic" fill="{INK}">
  <text x="{TEXT_LEFT}" y="{notice_y - 0.17:.3f}">Snowmoon is free under the GNU General Public License v3.</text>
  <text x="{TEXT_LEFT}" y="{notice_y:.3f}">Read it online at vitalik.eth.limo/snowmoon</text>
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
