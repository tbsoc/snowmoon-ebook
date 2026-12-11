# Snowmoon — Vitalik Buterin

Offline and e-reader editions of *Snowmoon*, a 32-chapter novel by Vitalik Buterin,
built from the author's published HTML at https://vitalik.eth.limo/snowmoon/.
The text is unchanged; only formatting and illustrations are adapted per edition.

*Snowmoon* is released by its author under the **GNU General Public License v3**
(see [`LICENSE.txt`](LICENSE.txt)). Everything in this repository is distributed under the
same license, including the build scripts. [`PROCESS.md`](PROCESS.md) describes how the editions were
made, including the AI assistance, as the author asks of adaptations.

## Editions

| File | What it is |
|---|---|
| [`snowmoon.epub`](snowmoon.epub) | EPUB 3 for **black-and-white e-ink** (Kobo Clara, Kindle Paperwhite, …) |
| [`snowmoon-color.epub`](snowmoon-color.epub) | EPUB 3 for **color e-ink** (Kobo Clara/Libra Colour, Kindle Colorsoft, …) |
| [`snowmoon.pdf`](snowmoon.pdf) | 6×9 in book layout with page numbers and chapter bookmarks |
| [`snowmoon-complete.html`](snowmoon-complete.html) | All chapters on one page, with linked contents and dark-mode toggle |
| [`html/`](html/index.html) | The author's original chapter pages, one per chapter, with a contents page |
| [`print/snowmoon-interior.pdf`](print/snowmoon-interior.pdf) | **Draft** print-on-demand interior: 6×9 in, B&W, cream paper (see [Print edition](#print-edition-draft)) |
| [`guide.html`](guide.html) | Interactive reader's guide: characters, world, themes, timeline, glossary, with each chapter's summary hidden behind click-to-reveal spoiler protection in the timeline. Built by `scripts/build_guide.py` from `scripts/guide_template.html` and `scripts/guide_data/` |

### Black-and-white EPUB

The original pages draw their in-story device screens as light text on dark navy, which
turns into gray-on-gray on e-ink. This edition:

- renders every screen as black text on white with a solid frame, and sets black text
  directly on all table cells so no reader can override it
- converts the 56 inline SVG illustrations to high-resolution PNGs: dark backgrounds are
  inverted to dark-on-white, labels are drawn in one dark ink with a white halo
- encodes meaning that was carried only by color as shape: chapter 8's vote ring
  (● green / ○ red, with a legend) and chapter 6's keeper cohorts (● this year,
  ○ last year, ◆ second-last year)
- replaces chapter 4's animation with key frames (generations 0–109, every 10th)
- renders screens with color emoji or form controls (chapters 1, 7, 20) as images
- swaps ✓, → and ≥ for inline glyph images, since Kobo's built-in fonts lack them
- adds table grid lines that Kobo's renderer honors (`border` attributes, not just CSS)
- adds small speaker labels (editorial, in sans-serif capitals) to dialogue in group conversations
  where the original relies on each character's color alone to show who is speaking. Speakers are
  inferred from the lines the author does tag; a color shared by two characters in a chapter is
  left unlabeled. On author-tagged lines held out for testing, the labels are right 98.6% of the
  time ([`scripts/speakers.py`](scripts/speakers.py))

### Color EPUB

Same structure, but keeps the original hues: each speaker's dialogue color, colored words
and labels in the screens, tinted screen backgrounds, chapter 8's green/red vote circles
and diagram colors. All colors are darkened in OKLab (hue preserved) so text keeps at least
a 5.6:1 contrast ratio against the page.

## Print edition (draft)

[`print/snowmoon-interior.pdf`](print/snowmoon-interior.pdf) is the interior for a print-on-demand
paperback: 6×9 in, black-and-white on cream paper, 404 pages (padded to an even count). It is built from the black-and-white
EPUB, so it carries the same adaptations (black-on-white screens, shape-coded diagrams, chapter 4
key frames, speaker labels), re-typeset as a book:

- EB Garamond 11.25 pt, mirrored margins (inside 0.85 in, outside 0.6 in; KDP asks for at least
  0.625 in inside at 301–500 pages), running heads (title on left pages, chapter on right), every
  chapter opening on a right-hand page, numbering from 1 at chapter 1
- front matter: half title, title page, copyright page (GPL notice, statement that this is an
  independent modified edition, links to the original and to this repository as the source),
  the author's "About this book" note, a note on this edition, contents with page numbers
- the full GPL v3 at the back, as the license requires for every copy
- typographic quotes and dashes in the prose (`"` → “ ”, `'` → ‘ ’, spaced ` - ` → ` – `);
  in-story screens keep straight quotes. The words are otherwise identical to the EPUB
- every font embedded ([`scripts/fonts/`](scripts/fonts/README.md)), all content grayscale.
  Illustrations are the EPUB's captures; those under 300 dpi at their printed size are enlarged
  smoothly to 300 dpi (no added detail)

Publisher, ISBN and edition year live in `scripts/book_meta.py`, shared by the interior and the cover.
The build lists any placeholder left.

**Cover size** (KDP, cream paper, 404 pages): spine 404 × 0.0025 in = 1.010 in; full wrap with
0.125 in bleed = 13.26 × 9.25 in. Re-check in KDP's cover calculator with the final page count,
and use IngramSpark's own template there (its paper is a different thickness).

### Cover

`scripts/build_cover.py` reads the interior's page count, sizes the spine for KDP paper, and writes:

| File | What it is |
|---|---|
| [`print/cover-template.pdf`](print/cover-template.pdf) | Blank full wrap at exact size with trim, bleed, safe-area, spine-fold and barcode-area guides, for a designer |
| [`print/cover-draft.pdf`](print/cover-draft.pdf) | Draft cover in two inks, navy on cream: chapter 8's vote ring drawn as the full moon, repeated small on the spine. Vector, fonts embedded, uploadable to KDP as is |
| [`print/cover-draft-guides.png`](print/cover-draft-guides.png) | Preview of the draft with the guides overlaid |
| [`print/cover-front.png`](print/cover-front.png) | Front panel only, 150 dpi, for listings and sharing |

The back-cover text is in [`scripts/cover_blurb.txt`](scripts/cover_blurb.txt) (paragraphs separated
by a blank line); it also works as the store description. The back cover leaves the lower right
empty for the barcode KDP adds.

```bash
pip install -r scripts/requirements.txt
python scripts/build_print.py snowmoon.epub print
python scripts/build_cover.py print/snowmoon-interior.pdf print   # add "white" for white paper
```

## Rebuilding

Requirements: Python 3.10+, Node 18+, and Google Chrome. Set `CHROME` to the browser
binary if it isn't at the default Windows path.

```bash
python -m venv .venv && .venv/bin/pip install -r scripts/requirements.txt
npm install --prefix scripts
```

The pipeline, from the repo root (`work/` holds intermediate images and is git-ignored):

```bash
# 1. HTML editions and print HTML
python scripts/build.py source .
# 2. Capture SVG illustrations, chapter 4's animation frames, and key-frame sheets
node scripts/shoot.js source/html work/shots
node scripts/frames.js source/html/chapter-4.html work/anim "$(python -c "print(','.join(f'{i*0.011+0.0055:.4f}' for i in range(1000)))")"
python scripts/dedupe_frames.py work/anim
python scripts/filmstrip.py work/anim work/shots
# 3. E-ink processing (gamma 2.2 for B&W, 1.4 for color) and symbol glyphs
python scripts/eink.py work/shots work/eink
python scripts/make_symbols.py work/eink   # optional 2nd arg: a font with ✓ → ≥
# 4. EPUB pass 1 marks screens to rasterize; capture them; pass 2 swaps them in
python scripts/build.py source . work/eink
node scripts/shoot_screens.js <unzipped snowmoon.epub>/OEBPS work/eink
python scripts/build.py source . work/eink
# 5. PDF
node scripts/render.js build/snowmoon-print.html snowmoon.pdf
```

For the color edition, run `eink.py` with gamma `1.4` into `work/eink_color`, copy in the
chapter 8 capture from `node scripts/shoot.js source/html work/shots_color color` and the
`sym-*.png` glyphs, then run the two `build.py` passes with a trailing `color` argument.

`scripts/audit.js <unzipped epub>/OEBPS` reports any rendered text that is light or
low-contrast.
