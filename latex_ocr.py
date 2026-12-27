"""Read images of highlighted text and print Markdown with $...$ math as JSON.

Run with the pix2text venv:  venv/bin/python latex_ocr.py IMAGE...
Output: {"IMAGE": "markdown", ...}
"""
import json
import logging
import os
import sys
import warnings

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)
os.environ.setdefault("TQDM_DISABLE", "1")


def main(paths):
    # keep library chatter off stdout, which carries the JSON
    real_stdout = sys.stdout
    sys.stdout = sys.stderr
    # pix2text/cnstd try a China-based mirror first, which hangs from here
    import cnstd.hf_downloader as d1
    import pix2text.hf_downloader as d2
    for mod in (d1, d2):
        mod.HuggingFaceDownloader._normalize_mirror_urls = staticmethod(
            lambda urls, _u=mod.OFFICIAL_HF_ENDPOINT: [_u])
    from pix2text import TextFormulaOCR

    # the installed onnxruntime is CPU-only; CPU takes a few seconds per image
    device = "cpu"
    p2t = TextFormulaOCR.from_config(total_configs={"languages": ("en",)}, device=device)
    out = {}
    for p in paths:
        try:
            md = p2t.recognize(p, resized_shape=768, return_text=True)
        except Exception as e:
            print(f"latex_ocr: {p}: {e}", file=sys.stderr)
            continue
        out[p] = " ".join(md.split()) if "$$" not in md else md.strip()
    sys.stdout = real_stdout
    json.dump(out, sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
