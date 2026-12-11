# How these editions were made

*Snowmoon* is by Vitalik Buterin and released under the GNU GPL v3. In his note on the license, he
asks that anyone who adapts the book also open-source the pipeline used to make the adaptation,
including AI prompts, scripts and task-specific harnesses. This file describes that pipeline for
the editions in this repository, including the print edition published by Bread Cooperative
Publishing.

## Tools

The editions were made with Claude Code, Anthropic's AI coding assistant, in sessions directed by
the publisher. All but one small commit in this repository were made through it, as the
`Co-Authored-By: Claude` lines in `git log` show. The work runs on ordinary open tools: Python (BeautifulSoup, Pillow,
pypdf, fontTools), WeasyPrint for the print PDF, and headless Chrome (Puppeteer) for capturing the
illustrations. The fonts are open-licensed and listed in [`scripts/fonts/`](scripts/fonts/README.md).

## What the AI assistant did

- Wrote every script in `scripts/`. The scripts, not the AI, produce the books: running them on the
  author's HTML in `source/` rebuilds every edition (see the README).
- Adapted the illustrations for black-and-white reading. The author's SVG drawings are captured
  and recolored by `shoot.js` and `eink.py`, and colors that carried meaning are redrawn as shapes.
  No image-generating model was used; every illustration is the author's drawing, processed by code.
- Added the editorial speaker labels in the black-and-white editions. `speakers.py` infers each
  speaker from the lines the author tags himself. On author-tagged lines held out for testing, it
  is right 98.6% of the time.
- Drafted the reader's guide (`guide.html`, from the summaries, character list and glossary in
  `scripts/guide_data/`).
- Typeset the print edition (`build_print.py`) and drew its cover (`build_cover.py`). The cover is
  drawn by code, using the vote ring from chapter 8.
- Drafted the back-cover text, which the publisher then edited (`scripts/cover_blurb.txt`).

## What it did not do

It did not write or change any of the novel. The words in every edition match the author's
original; for the print edition this is checked word for word against the black-and-white EPUB.
The only changes to the text are typographic: curly quotation marks and dashes in the print
edition. The speaker labels are set in small sans-serif capitals so they cannot be mistaken for
the author's words. The edition notes in the black-and-white books say so.

## Prompts

The instructions to the assistant were given in conversation, in plain language. For the print
edition they were, in order:

1. Lay out what is needed to self-publish a print-on-demand paperback.
2. Use a black-and-white interior on cream paper.
3. Make a cover template and a back-cover blurb.
4. Make the cover simpler, in two colors, using a symbol from the book's cryptography; choose the
   chapter 8 vote ring; use the publisher's edited blurb.
5. Set the publisher name and year; make the files ready to upload; add the license notices.

The working decisions behind each step (typesetting choices, image resolution, quote handling,
license wording) are recorded in the commit messages. The scripts carry comments explaining
them. The full conversation transcripts can be added to this repository on request.

## Rebuilding

The README lists the commands. In short, for the print edition:

```bash
pip install -r scripts/requirements.txt
python scripts/build_print.py snowmoon.epub print
python scripts/build_cover.py print/snowmoon-interior.pdf print
```
