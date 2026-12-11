"""Build the print-on-demand interior (6x9 in, black-and-white, cream paper) from the
black-and-white EPUB, and render it to PDF with WeasyPrint.

    python scripts/build_print.py snowmoon.epub print/

Writes print/interior.html (+ grayscale images) and print/snowmoon-interior.pdf.
The B&W EPUB already carries every print adaptation (black-on-white device screens,
grayscale-safe illustrations, chapter 4 key frames, glyph images, speaker labels),
so this script only re-typesets it as a book: mirrored margins, running heads,
chapters on right-hand pages, front matter, and the GPL at the back.

Publisher details live in PUB in book_meta.py; anything left in [brackets] is a placeholder
and the build prints a warning for it.
"""
import io, os, re, sys, zipfile, html
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"
EPUB, OUT = Path(sys.argv[1]), Path(sys.argv[2])
(OUT / "images").mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from book_meta import TITLE, AUTHOR, SOURCE_URL, REPO_URL, PUB

# Trim, margins (KDP: gutter >= 0.625 in for 301-500 pages), type
TRIM_W, TRIM_H = 6, 9
M_TOP, M_BOTTOM, M_INSIDE, M_OUTSIDE = 0.72, 0.78, 0.85, 0.6
TEXT_W_IN = TRIM_W - M_INSIDE - M_OUTSIDE
CAPTURE_SCALE = 3  # shoot.js / shoot_screens.js capture at deviceScaleFactor 3

z = zipfile.ZipFile(EPUB)
def xhtml(name):
    # HTML parser on purpose: the XML serializer writes empty <div/>s, which HTML reads as unclosed
    return BeautifulSoup(z.read(f"OEBPS/{name}").decode("utf-8"), "html.parser")

# ---------- images: grayscale, printed at their captured size, at least 300 dpi ----------
PRINT_DPI = 300
images = {Path(n).name: Image.open(io.BytesIO(z.read(n)))
          for n in z.namelist() if n.startswith("OEBPS/images/") and n.endswith(".png")}
print_width = {}  # base name -> widest printed width in inches

def fix_images(soup):
    for img in soup.find_all("img"):
        base = Path(img["src"]).name
        img["src"] = f"images/{base}"
        if "sym" in img.get("class", []):
            continue
        w_px = images[base].size[0]
        m = re.search(r"width:\s*(\d+)%", img.get("style", ""))
        # the EPUB's % of the text block, else the natural capture size; never wider than the text block
        w_in = TEXT_W_IN * int(m.group(1)) / 100 if m else w_px / CAPTURE_SCALE / 96
        w_in = min(w_in, TEXT_W_IN)
        img["style"] = f"width:{w_in:.3f}in"
        print_width[base] = max(w_in, print_width.get(base, 0))

def write_images():
    """Grayscale copies. Captures below 300 dpi at their printed size are enlarged smoothly
    (Lanczos) so the printer doesn't resample them with hard steps; this adds no detail."""
    upscaled = []
    for base, im in images.items():
        if base.startswith("sym-"):
            im.convert("LA").save(OUT / "images" / base, optimize=True)  # inline glyphs keep alpha
            continue
        im = im.convert("L")
        w_in = print_width.get(base)
        if w_in and im.size[0] / w_in < PRINT_DPI:
            new_w = round(w_in * PRINT_DPI)
            upscaled.append((base, round(im.size[0] / w_in)))
            im = im.resize((new_w, round(im.size[1] * new_w / im.size[0])), Image.LANCZOS)
        im.save(OUT / "images" / base, optimize=True, dpi=(PRINT_DPI, PRINT_DPI))
    return upscaled

# Typographic quotes and dashes for the prose. The in-story screens keep straight quotes,
# as device text. A quote opens after a space, an opening bracket or quote, or at the start
# of a block; otherwise it closes (or is an apostrophe).
BLOCKS = {"p", "li", "td", "th", "h1", "h2", "h3", "blockquote", "div", "section"}
OPENERS = set(" \t\n\u00a0([{\u201c\u2018")
def smart_typography(sec):
    prev, prev_block = " ", None
    for node in list(sec.find_all(string=True)):
        if node.find_parent(class_=["device-view", "dz-card", "who"]) or node.find_parent(["style", "script"]):
            continue
        block = node.find_parent(BLOCKS)
        if block is not prev_block:
            prev, prev_block = " ", block
        text = str(node)
        out = []
        for i, ch in enumerate(text):
            nxt = text[i + 1] if i + 1 < len(text) else ""
            if ch == "-" and prev == " " and nxt == " ":
                ch = "\u2013"  # spaced hyphen used as a dash (may follow an inline tag)
            elif ch == '"':
                ch = "\u201c" if prev in OPENERS else "\u201d"
            elif ch == "'":
                ch = "\u2018" if prev in OPENERS else "\u2019"
            out.append(ch)
            prev = ch
        new = "".join(out)
        if new != str(node):
            node.replace_with(new)

# Inline font stacks from the original pages -> the embedded print fonts
MONO_RE = re.compile(r"font-family:\s*(?:'Courier New'[^;\"]*|monospace)")
def fix_fonts(markup):
    return MONO_RE.sub("font-family:'Snow Mono'", markup)

# ---------- chapters ----------
chapters = []
for n in range(1, 33):
    soup = xhtml(f"chapter-{n}.xhtml")
    sec = soup.find("section")
    fix_images(sec)
    smart_typography(sec)
    # line breaks the original puts around screens and figures add a blank line on paper
    for br in sec.find_all("br"):
        sib = br.find_next_sibling() or br.find_previous_sibling()
        if sib is not None and (("device-view" in sib.get("class", [])) or sib.name == "img"):
            br.decompose()
    # Watch screens: a rounded frame pulled out over the screen box by a negative margin.
    # On paper that is a double frame poking into the margin: keep only the watch frame.
    for dv in sec.select(".device-view"):
        inner = dv.find("div", recursive=False)
        if inner and re.search(r"margin:\s*-\d", inner.get("style", "")):
            inner["style"] = re.sub(r"margin:\s*-[^;]*;?", "", inner["style"])
            dv["class"] = dv.get("class", []) + ["watch"]
    for s in sec.select(".spk"):
        del s["style"]  # per-speaker screen colors; meaningless in B&W
    h1 = sec.find("h1")
    h1["id"] = f"chapter-{n}"
    dl = sec.select_one(".dateline.chapter-open .txt")
    place = dl.select_one(".place").get_text(strip=True) if dl else ""
    date = dl.select_one(".date").get_text(strip=True) if dl else ""
    body = fix_fonts(sec.decode_contents())
    chapters.append((n, h1.get_text(strip=True), place, date, body))

# ---------- front and back matter ----------
about = xhtml("about.xhtml").find("section")
# The author's own declaration is everything before the edition's licence paragraph
author_note = []
for el in about.find_all(["span", "p"], recursive=False):
    if el.name == "p" and "This edition reformats" in el.get_text():
        break
    author_note.append(str(el))
AUTHOR_NOTE = "\n".join(author_note).replace('class="decl-label"', 'class="label"')

LICENSE = (ROOT / "LICENSE.txt").read_text(encoding="utf-8")
def license_html(text):
    out, para = [], []
    def flush():
        if para:
            t = html.escape(" ".join(l.strip() for l in para))
            if re.fullmatch(r"\s*\d+\.\s.*", t) and len(t) < 80:
                out.append(f"<h3>{t}</h3>")
            elif t.isupper() or t in ("Preamble", "TERMS AND CONDITIONS", "END OF TERMS AND CONDITIONS"):
                out.append(f"<h3>{t}</h3>")
            else:
                out.append(f"<p>{t}</p>")
            para.clear()
    for line in text.splitlines():
        if line.strip():
            para.append(line)
        else:
            flush()
    flush()
    return "\n".join(out)

def ph(v):  # mark placeholders so they stand out in the proof
    return re.sub(r"\[([^\]]+)\]", r'<span class="placeholder">[\1]</span>', html.escape(v))

toc = "\n".join(
    f'<li><a href="#chapter-{n}"><span class="t">{html.escape(t)}</span>'
    f'<span class="dl">{html.escape(place)}</span></a></li>'
    for n, t, place, _, _ in chapters)

chapter_html = "\n".join(
    f'<section class="chapter" style="page:ch{n}">{body}</section>' for n, *_, body in chapters)

# One page group per chapter: running heads and folios on its pages, none on blanks,
# folio only on the opening page; the page count restarts at 1 with chapter 1.
CHAPTER_PAGE_CSS = "\n".join(
    f"@page ch{n}:left {{{{ @top-center {{{{ content: '{TITLE}'; }}}} @bottom-center {{{{ content: counter(page); }}}} }}}}\n"
    f"@page ch{n}:right {{{{ @top-center {{{{ content: string(chapter); }}}} @bottom-center {{{{ content: counter(page); }}}} }}}}\n"
    f"@page ch{n}:nth(1 of ch{n}) {{{{ @top-center {{{{ content: none; }}}}{' counter-reset: page 1;' if n == 1 else ''} }}}}\n"
    f"@page ch{n}:blank {{{{ @top-center {{{{ content: none; }}}} @bottom-center {{{{ content: none; }}}} }}}}"
    for n, *_ in chapters).replace("{{", "{").replace("}}", "}")

def face(family, file, weight="normal", style="normal"):
    rel = os.path.relpath(FONTS / file, OUT).replace(os.sep, "/")  # keeps interior.html portable
    return (f"@font-face {{ font-family: '{family}'; src: url('{rel}'); "
            f"font-weight: {weight}; font-style: {style}; }}")

FONT_CSS = "\n".join([
    face("Snow Serif", "EBGaramond-Regular.ttf"),
    face("Snow Serif", "EBGaramond-Italic.ttf", style="italic"),
    face("Snow Serif", "EBGaramond-Bold.ttf", weight="bold"),
    face("Snow Serif", "EBGaramond-BoldItalic.ttf", weight="bold", style="italic"),
    face("Snow Mono", "JetBrainsMono-Regular.ttf"),
    face("Snow Mono", "JetBrainsMono-Italic.ttf", style="italic"),
    face("Snow Mono", "JetBrainsMono-Bold.ttf", weight="bold"),
    face("Snow Mono", "JetBrainsMono-BoldItalic.ttf", weight="bold", style="italic"),
    face("Snow Sans", "Inter-Regular.otf"),
    face("Snow Sans", "Inter-Bold.otf", weight="bold"),
    face("TeX Gyre Chorus", "texgyrechorus-mediumitalic.otf"),
    face("TeX Gyre Chorus", "texgyrechorus-mediumitalic.otf", style="italic"),
    face("TeX Gyre Chorus", "texgyrechorus-mediumitalic.otf", weight="bold"),
])

CSS = f"""
{FONT_CSS}
@page {{
  size: {TRIM_W}in {TRIM_H}in;
  margin: {M_TOP}in {M_OUTSIDE}in {M_BOTTOM}in {M_INSIDE}in;
  @top-center {{ font: 7.5pt 'Snow Serif'; letter-spacing: .18em; text-transform: uppercase;
    vertical-align: bottom; padding-bottom: .22in; }}
  @bottom-center {{ font: 9pt 'Snow Serif'; vertical-align: top; padding-top: .2in; }}
}}
@page :left  {{ margin-left: {M_OUTSIDE}in; margin-right: {M_INSIDE}in; }}
@page :right {{ margin-left: {M_INSIDE}in; margin-right: {M_OUTSIDE}in; }}
{CHAPTER_PAGE_CSS}
@page back:left  {{ @top-center {{ content: "License"; }} @bottom-center {{ content: counter(page); }} }}
@page back:right {{ @top-center {{ content: "License"; }} @bottom-center {{ content: counter(page); }} }}
@page back:nth(1 of back) {{ @top-center {{ content: none; }} }}
@page back:blank {{ @top-center {{ content: none; }} @bottom-center {{ content: none; }} }}

html {{ font-family: 'Snow Serif', serif; font-size: 11.25pt; line-height: 1.36; color: #000; }}
body {{ margin: 0; }}
p {{ margin: 0; text-indent: 1.3em; text-align: justify; hyphens: auto; orphans: 2; widows: 2; }}
a {{ color: inherit; text-decoration: none; }}
em, i {{ font-style: italic; }}
.placeholder {{ background: #ddd; }}

/* front matter: no running heads or folios */
.front {{ page: front; }}
.half-title {{ break-before: right; padding-top: 2.1in; text-align: center; font-size: 1.6em;
  letter-spacing: .3em; text-transform: uppercase; }}
.title-page {{ break-before: right; text-align: center; padding-top: 1.7in; height: 5.6in; position: relative; }}
.title-page p {{ text-indent: 0; text-align: center; }}
.title-page h1 {{ font-weight: normal; font-size: 3em; letter-spacing: .22em; text-transform: uppercase; margin: 0 0 .5em; }}
.title-page .by {{ font-size: 1.35em; font-style: italic; }}
.title-page .imprint {{ position: absolute; bottom: 0; left: 0; right: 0; font-size: .85em;
  letter-spacing: .15em; text-transform: uppercase; }}
.copyright {{ break-before: left; font-size: 8.5pt; line-height: 1.4; padding-top: 2.6in; }}
.copyright p, .author-note p, .edition-note p {{ text-indent: 0; text-align: left; margin-bottom: .75em; hyphens: manual; }}
.copyright a {{ word-break: break-all; }}
.author-note {{ break-before: right; }}
.edition-note {{ break-before: avoid; }}
.edition-note h2 {{ margin-top: 2.2em; }}
.front h2 {{ font-weight: normal; font-size: 1.3em; letter-spacing: .12em; text-transform: uppercase;
  text-align: center; margin: 1.2in 0 1.4em; }}
.author-note .label {{ display: block; font-variant: small-caps; letter-spacing: .05em; margin-bottom: .3em; }}
.contents {{ break-before: right; }}
.contents ol {{ list-style: none; padding: 0; margin: 0; }}
.contents li {{ margin: 0 0 .32em; }}
.contents a {{ display: block; }}
.contents .dl {{ font-style: italic; font-size: .9em; margin-left: .6em; }}
.contents a::after {{ content: leader('. ') target-counter(attr(href url), page); }}

/* chapters */
.chapter {{ break-before: right; }}
.chapter h1 {{ string-set: chapter content(); font-weight: normal; font-size: 1.15em;
  letter-spacing: .3em; text-transform: uppercase; text-align: center; margin: 1.35in 0 .55em; }}
.dateline {{ text-align: center; margin: 0 0 2.2em; }}
.dateline .rule {{ display: none; }}
.dateline .txt {{ font-size: .82em; letter-spacing: .06em; }}
.dateline .place {{ font-style: italic; }}
.dateline .sep {{ margin: 0 .6em; }}
.dateline .date {{ font-variant: small-caps; letter-spacing: .1em; font-size: 1.05em; }}
.dateline.scene-break {{ margin: 1.3em 0 .9em; break-after: avoid; }}
.dateline.scene-break .txt {{ font-size: .72em; text-transform: uppercase; letter-spacing: .14em; }}
.dateline.scene-break::before {{ content: "*   *   *"; white-space: pre; display: block; margin-bottom: .2em; }}
h1 + .dateline + p, .dateline + p, hr + p, .noindent {{ text-indent: 0; }}
hr {{ border: none; height: 0; margin: .9em 0; break-after: avoid; }}
hr::after {{ content: "*   *   *"; display: block; text-align: center; white-space: pre; }}
blockquote {{ margin: .8em 1.4em; font-style: italic; }}
blockquote p {{ text-indent: 0; margin-bottom: .4em; }}
h2 {{ font-weight: normal; font-size: 1.15em; margin: 1.2em 0 .5em; }}
h3 {{ font-size: 1em; margin: .8em 0 .35em; }}

.device-view.watch {{ border: none; padding: 0; }}
.device-view.watch > div {{ border-width: 1.2pt !important; }}
code, pre, kbd, samp, tt {{ font-family: 'Snow Mono', monospace; font-size: .85em; }}
pre {{ white-space: pre-wrap; }}

/* in-story device screens */
.device-view {{ border: 1.2pt solid #000; padding: .55em .65em; margin: .9em 0; font-family: 'Snow Mono', monospace;
  font-size: 7.6pt; line-height: 1.35; break-inside: avoid; }}
.device-view p, td p, .device-view td, .device-view th {{ text-indent: 0; text-align: left; hyphens: manual; }}
.device-view p {{ margin: 0 0 .35em; }}
.device-view h3 {{ margin-top: 0; }}
.device-view table {{ border-collapse: collapse; margin: .3em auto; width: 100%; }}
.device-view th, .device-view td {{ padding: .25em .4em; vertical-align: top; border: .6pt solid #000; color: #000 !important; }}
.device-view th {{ background: #e4e4e4; }}
.device-view * {{ color: #000 !important; border-color: #000 !important; background-color: transparent; }}
.device-view th * {{ background-color: transparent; }}
table {{ border-collapse: collapse; }}
td, th {{ border: .6pt solid #000; padding: .25em .4em; }}
.btn {{ display: inline-block; border: .6pt solid #000; padding: .1em .6em; margin: .15em .2em .15em 0;
  font-family: 'Snow Sans', sans-serif; font-size: .85em; background: #eee; }}
.dz-card {{ break-inside: avoid; }}

img {{ display: block; margin: .7em auto; max-width: 100%; height: auto; break-inside: avoid; }}
img.sym {{ display: inline; height: 1.1em; width: auto; vertical-align: -0.2em; margin: 0; }}
img.screen {{ margin: .9em auto; }}
.keyframes img {{ margin: .35em auto; }}
.keyframes .kf {{ break-inside: avoid; }}
.device-view.has-keyframes {{ break-inside: auto; }}  /* three sheets are taller than a page: break between them */
.caption {{ text-indent: 0; text-align: center; font-style: italic; font-size: .88em; margin-top: .3em; }}
.who {{ font-family: 'Snow Sans', sans-serif; font-size: .62em; font-weight: bold; text-transform: uppercase;
  letter-spacing: .08em; margin-right: .35em; }}

/* back matter */
.license {{ page: back; break-before: right; font-size: 7.6pt; line-height: 1.32; }}
.license h2 {{ font-weight: normal; font-size: 1.6em; letter-spacing: .12em; text-transform: uppercase;
  text-align: center; margin: .6in 0 1.2em; }}
.license h3 {{ font-size: 1em; margin: .9em 0 .3em; break-after: avoid; }}
.license p {{ text-indent: 0; margin-bottom: .45em; }}
"""

copyright_html = f"""
<p><em>{TITLE}</em><br/>by {AUTHOR}</p>
<p>Copyright &#169; {AUTHOR}. This book is free: you may copy it, change it and share it,
including for money, under the terms of the GNU General Public License, version&#160;3, printed
in full at the back of this book. It comes with no warranty.</p>
<p>This is an independently prepared print edition. It is not published by the author.
The words are unchanged from the author&#8217;s original, published at {SOURCE_URL}.
For this edition, quotation marks and dashes are set typographically, the illustrations and in-story screens have been redrawn in black and white,
color-only cues have been replaced with shapes and small speaker labels, and the animation in
chapter&#160;4 is shown as key frames.</p>
<p>This edition was modified from the author&#8217;s original in {PUB["modified"]} by {html.escape(PUB["publisher"])}.</p>
<p><em>Source.</em> The complete source for this edition (the author&#8217;s original text and the files and
scripts used to typeset and print it) is available free at {REPO_URL}. {html.escape(PUB["publisher"])} will
keep it available there, or provide it on request, to anyone who has a copy of this book, for at least
three years after this edition was last sold.</p>
<p>Set in EB Garamond, with JetBrains Mono, Inter and TeX Gyre Chorus.</p>
<p>Published by {ph(PUB["publisher"])}<br/>
{f'ISBN {ph(PUB["isbn"])}<br/>' if PUB["isbn"] else ""}
{ph(PUB["edition"])}</p>
"""

SPEAKER_NOTE = ""
for p in about.find_all("p"):
    if "speaker name" in p.get_text():
        SPEAKER_NOTE = str(p).replace("black-and-white screens", "the printed page")

doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/>
<title>{TITLE}</title><meta name="author" content="{AUTHOR}"/>
<style>{CSS}</style></head><body>
<div class="front">
<section class="half-title">{TITLE}</section>
<section class="title-page"><h1>{TITLE}</h1><p class="by">{AUTHOR}</p>
<p class="imprint">{ph(PUB["publisher"])}</p></section>
<section class="copyright">{copyright_html}</section>
<section class="author-note"><h2>About this book</h2>{AUTHOR_NOTE}</section>
<section class="edition-note"><h2>A note on this edition</h2>{SPEAKER_NOTE}</section>
<section class="contents"><h2>Contents</h2><ol>{toc}</ol></section>
</div>
{chapter_html}
<section class="license"><h2>License</h2>{license_html(LICENSE)}</section>
</body></html>"""

(OUT / "interior.html").write_text(doc, encoding="utf-8")

for k, v in PUB.items():
    if "[" in v:
        print(f"placeholder: {k} = {v}")
for base, dpi in write_images():
    print(f"enlarged to {PRINT_DPI} dpi: {base} (captured at {dpi} dpi for its printed size)")

from weasyprint import HTML
pdf_path = OUT / "snowmoon-interior.pdf"
HTML(OUT / "interior.html", base_url=str(OUT) + "/").write_pdf(pdf_path)
from pypdf import PdfReader, PdfWriter
reader = PdfReader(pdf_path)
if len(reader.pages) % 2:
    # printers bind in leaves: pad to an even count with a blank last page
    w = PdfWriter(clone_from=reader)
    w.add_blank_page(width=TRIM_W * 72, height=TRIM_H * 72)
    w.write(pdf_path)
pages = len(PdfReader(pdf_path).pages)
print(f"{pdf_path}: {pages} pages")
