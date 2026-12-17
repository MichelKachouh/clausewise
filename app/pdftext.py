"""PDF to text that keeps Arabic in reading order.

Extractors return Arabic lines with numbers and punctuation in the wrong place, because the PDF
stores text as drawn. So we rebuild each line from the position of every word: right to left for
Arabic lines, with Latin/number runs kept left to right.
"""
import re
import unicodedata

import pymupdf

ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")


class PdfError(Exception):
    pass


def _is_rtl(word: str) -> bool:
    return bool(ARABIC.search(word))


def _order_line(words: list) -> str:
    """words: (x0, x1, text) tuples of one visual line."""
    rtl = sum(_is_rtl(w[2]) for w in words) * 2 > len(words)
    if not rtl:
        return " ".join(w[2] for w in sorted(words))
    ordered = sorted(words, key=lambda w: -w[1])  # right to left
    out, run = [], []
    for w in ordered + [None]:
        # a run of non-Arabic words (numbers, English) was read backwards: flip it back
        if w is not None and not _is_rtl(w[2]) and re.search(r"[\w]", w[2]):
            run.append(w)
            continue
        out.extend(reversed(run)); run = []
        if w is not None:
            out.append(w)
    return _tidy(" ".join(w[2] for w in out))


def _tidy(line: str) -> str:
    """Words come split at punctuation and accents; close the gaps again."""
    line = re.sub(r"\s+([.,،:;)\u064B-\u0652])", r"\1", line)
    return re.sub(r"\(\s+", "(", line)


def _page_text(page) -> str:
    words = page.get_text("words")  # (x0, y0, x1, y1, text, block, line, word)
    lines: list[list] = []
    for x0, y0, x1, y1, text, *_ in sorted(words, key=lambda w: (w[1] + w[3]) / 2):
        mid = (y0 + y1) / 2
        if lines and abs(mid - lines[-1][0]) < (y1 - y0) * 0.5:
            lines[-1][1].append((x0, x1, text))
        else:
            lines.append([mid, [(x0, x1, text)]])
    return "\n".join(_order_line(ws) for _, ws in lines)


def pdf_to_text(data: bytes) -> tuple[str, int]:
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        raise PdfError("Could not read this file as a PDF.")
    if doc.needs_pass and not doc.authenticate(""):
        raise PdfError("This PDF is password-protected.")
    text = "\n".join(_page_text(p) for p in doc)
    # NFKC turns Arabic "presentation form" glyphs that PDFs use back into normal letters.
    return unicodedata.normalize("NFKC", text).strip(), len(doc)
