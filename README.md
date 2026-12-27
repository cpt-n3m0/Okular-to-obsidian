# okular-highlights

Turns the annotations you make in Okular into Markdown notes in the Obsidian vault.
Each note entry links back to its page in the PDF.

```
Okular (Ctrl+S) ──► PDF in ~/Enoch/Library changes
                         │  inotifywait (systemd user service)
                         ▼
                 okular-highlights ──► ~/Enoch/Annotations/Okular/<book>.md
                   │ PyMuPDF                ▲
                   ├─ green highlight ──► pix2text (local)  ─┘  LaTeX
                   └─ green rectangle ──► claude -p (Opus)  ─┘  transcription
```

## Daily use

1. Open a PDF from `~/Enoch/Library` (subfolders are fine) in Okular.
2. Annotate:

   | Annotation | Okular tool | Result in the note |
   |---|---|---|
   | Highlight (yellow or any non-green colour) | quick tool 1 | The highlighted text, followed by a page link |
   | **Green** highlight | quick tool 2 | The text read by pix2text, with math as LaTeX (`$…$`, `$$…$$`) |
   | Rectangle (purple or any non-green colour) | quick tool 8, "Area" | A PNG of the area, embedded as `![[…]]` |
   | **Green** rectangle | rectangle tool set to green | Claude's transcription (Markdown + LaTeX). **No image is saved.** |
   | Comment/note on any of the above | double-click the annotation | Added as a `> ` quote under the entry |

3. **Press Ctrl+S.** Okular writes the annotations into the PDF, and the note updates about 2 seconds later.
   Nothing happens until you save, because Okular has no "annotation added" signal.

To open the PDF at an entry's page, click its `page N` link in Obsidian.

## The note

Path: `~/Enoch/Annotations/Okular/<path relative to Library>.md`

```markdown
---
source: "[[Book.pdf]]"
tags: [okular-highlights]
---
# Book
[Open in Okular](okular:///Book.pdf?page=1)

<!-- okular-highlights:begin (generated, edits here are overwritten) -->
## Annotations (3)

Some highlighted sentence — [page 12 (p. x)](okular:///Book.pdf?page=12) ^hl-1a2b3c4d

> my comment

---
...
<!-- okular-highlights:end -->
```

- Only the text **between the two markers** is generated. It is rebuilt on every save, so keep your own writing above or below them.
- Entries are sorted by page, then by position on the page. `(p. x)` is shown only when the printed page label differs from the PDF page number.
- Every entry has a block ID (`^hl-…`, `^area-…`) that stays the same between saves, so `[[Book#^hl-1a2b3c4d]]` links keep working. A resized rectangle gets a new ID.
- Deleting an annotation in Okular and saving removes its entry and its image.
- A note is created only once a PDF has at least one annotation.
- Images are saved in `Annotations/Okular/_images/<book>/p<page>-<id>.png` at 200 dpi, without the rectangle's border.
- If Okular saved the highlighted text as the annotation's comment, that comment is hidden, so the text doesn't appear twice.

## Links: `okular:///Name.pdf?page=N`

- The note uses only the file name. `okular-url` looks for that name anywhere under `~/Enoch/Library`, first with exact case and then ignoring case. It also accepts absolute paths.
- If the file isn't found, a desktop notification says so.
- The handler is registered with `xdg-mime default okular-url.desktop x-scheme-handler/okular`.
- To test a link without opening anything: `OKULAR_URL_DRYRUN=1 okular-url 'okular:///Book.pdf?page=5'`

## Maths and transcription

**Green highlights** go through **pix2text**, which runs locally on the CPU, with no network access after the first run.
- Only the highlighted parts of the page are rendered, at 300 dpi, with everything else blanked out. pix2text returns Markdown with LaTeX.
- The first run downloads models into `~/.pix2text`, `~/.cnocr` and `~/.cnstd`. This once took about 19 minutes. After that each highlight takes about 10 s.

**Green rectangles** go through **Claude** (`claude -p`, model `claude-opus-5-5`), using your Claude Code login.
- Use them for things you can't select as text: equations embedded as images, figures, scanned pages.
- The area is rendered to a temporary PNG, which is deleted once it has been transcribed. Each area takes about 5 s and costs about $0.03.
- Claude runs with only the `Read` tool, no MCP servers and no saved session. Up to 3 areas are transcribed in parallel.
- Note: **this sends the image of the area to Anthropic.**

**Caching:** results are cached in `~/.cache/okular-highlights/latex.json`, keyed by annotation ID and geometry. Each annotation is transcribed once, and later saves are instant.
- To redo one, delete its key from the cache, or move or resize the annotation.
- If a transcription fails, the entry shows *(transcription pending, retried on next save)* and the next Ctrl+S tries again.

Any hue from about 70° to 170° counts as green (yellow-green to teal). Greys and very pale colours never count as green.

## Commands

```sh
okular-highlights extract PDF...   # rebuild the notes for these PDFs now
okular-highlights scan             # rebuild for every PDF in the Library (676 PDFs; not yet run)
okular-highlights watch            # what the service runs
```

```sh
systemctl --user status okular-highlights      # is it running?
journalctl --user -u okular-highlights -f      # live log ("updated …", errors)
systemctl --user restart okular-highlights     # after editing the script
```

## Files

Source lives in `~/Projects/okular-annotation/`; the installed paths are symlinks to it, so edit here (then restart the service).

To install on a fresh machine (paths assume user `cpt-n3m0` and the vault at `~/Enoch`):

```sh
cd ~/Projects/okular-annotation
ln -sf "$PWD/okular-highlights" "$PWD/okular-url" ~/.local/bin/
mkdir -p ~/.local/share/okular-highlights && ln -sf "$PWD/latex_ocr.py" ~/.local/share/okular-highlights/
ln -sf "$PWD/okular-url.desktop" ~/.local/share/applications/
xdg-mime default okular-url.desktop x-scheme-handler/okular
ln -sf "$PWD/okular-highlights.service" ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now okular-highlights
```

Plus: `pymupdf` and `inotify-tools` system-wide, Claude Code logged in, and the pix2text venv (`uv venv -p 3.12 ~/.local/share/okular-highlights/venv`, then `uv pip install -p ~/.local/share/okular-highlights/venv pix2text==1.1.7 rapidocr==3.9.0`).

| Path | What |
|---|---|
| `okular-highlights` (← `~/.local/bin/okular-highlights`) | Extractor and watcher (system Python + PyMuPDF) |
| `okular-url` (← `~/.local/bin/okular-url`) | `okular://` link handler |
| `latex_ocr.py` (← `~/.local/share/okular-highlights/latex_ocr.py`) | pix2text helper (paths in, JSON out) |
| `okular-url.desktop` (← `~/.local/share/applications/okular-url.desktop`) | Registers that handler |
| `okular-highlights.service` (← `~/.config/systemd/user/okular-highlights.service`) | Watcher service (enabled, `Restart=on-failure`); run `systemctl --user daemon-reload` after editing |
| `~/.local/share/okular-highlights/venv/` | uv venv for pix2text (Python 3.12) |
| `~/.cache/okular-highlights/` | `latex.json` cache, plus `tmp/` and `claude/` scratch dirs (emptied after each run) |
| `~/Enoch/Annotations/Okular/` | Generated notes and `_images/` |

Settings are constants at the top of `okular-highlights`:
- `LIBRARY`, `NOTES`
- `IMAGE_DPI`, `MATH_DPI`
- `MATH_COLOURS`
- `CLAUDE_MODEL`, `CLAUDE_PROMPT`, `CLAUDE_PARALLEL`
- `DEBOUNCE`

## Gotchas and fixes already applied

- **pix2text 1.1.7 needs `rapidocr==3.9.0`.** Version 3.10 removed `resolve_model_key`, so the import fails. The version is pinned in the venv.
- **Model downloads hang on hf-mirror.com.** `latex_ocr.py` patches `HuggingFaceDownloader._normalize_mirror_urls` in cnstd and pix2text so that they use huggingface.co only.
- **The default text OCR is Chinese.** The helper uses `TextFormulaOCR` with `languages=("en",)`, which also avoids downloading the layout model.
- **pix2text is forced onto the CPU.** Torch can see the GPU, but onnxruntime here is CPU-only.
- **Use `import pymupdf`, not `fitz`.** The `fitz` alias isn't installed.
- PyMuPDF's "Annot.rect" warnings are silenced.

## Not supported (yet)

- Ellipses, ink/freehand, and standalone sticky notes (only highlights and rectangles are read)
- Text extraction for non-green rectangles (they save an image only)
- Annotations that Okular keeps only in its own docdata store instead of saving them into the PDF; always save with Ctrl+S
