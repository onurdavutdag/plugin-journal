"""journalsunum_notmaddele.py — speaker notes as presenter-readable bullets.

Turns every speaker note that starts with "Konuşma" into the layout of
`journalsunum-r-yapi.md` §7:

    Konuşma                      18 pt bold
    • one sentence per line      18 pt, 6 pt after   (a "; " clause is its own bullet)
                                 empty line
    Kaynaklar                    12 pt bold
    N. madde: <source>           12 pt, one per bullet (from the note's "N. cümle:" lines)
    <other source lines kept>    12 pt (e.g. "Görsel: ...")

The wording is not changed; only split and laid out. A slide whose sentence count differs from
its "N. cümle:" source-line count is SKIPPED and listed (exit 1), never guessed — fix that note
by hand. A note already in bullets only gets the font sizes. Abbreviations that end with a period
inside a sentence ("ve ark.", "vd.", "Dr.", "Prof.", "Preop.", "Postop.") do not end a sentence.

Usage (dry run by default; --apply writes the file in place):
    uv run --with python-pptx==1.0.2 python journalsunum_notmaddele.py deck.pptx [--apply] [--json]

Exit: 0 every note handled · 1 some slides skipped (listed) · 2 unreadable file.
User rule 2026-11-28: "sunucu notlarını … madde madde yaz ve sunucu kolaylıkla okuyabilecek şekilde yaz".
"""
from __future__ import annotations

import argparse
import json
import re
import sys

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
SENT = re.compile(
    r"(?<!\bark\.)(?<!\bvd\.)(?<!\bDr\.)(?<!Prof\.)(?<!reop\.)(?<!stop\.)"
    r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9%(])"
)
SPEECH_PT, SOURCE_PT = 18, 12


def split_note(raw: str):
    speech, _, src = raw.partition("Kaynaklar")
    speech = re.sub(r"^\s*Konuşma\s*—?\s*", "", speech).strip()
    src = re.sub(r"^\s*—\s*", "", src)
    sentences = [s.strip() for s in SENT.split(speech) if s.strip()]
    by_num, extra = {}, []
    for line in (l.strip() for l in src.splitlines()):
        if not line:
            continue
        m = re.match(r"(\d+)\. cümle:\s*(.*)", line)
        if m:
            by_num[int(m.group(1))] = m.group(2)
        else:
            extra.append(line)
    bullets = []
    for i, s in enumerate(sentences, 1):
        parts = [p.strip() for p in s.split("; ") if p.strip()]
        for j, p in enumerate(parts):
            if j:
                p = p[0].upper() + p[1:]
            if not p.endswith((".", "!", "?", ":")):
                p += "."
            bullets.append((p, by_num.get(i, "")))
    ok = not by_num or len(by_num) == len(sentences)
    return bullets, extra, ok, len(sentences), len(by_num)


def write_lines(tf, lines):
    from pptx.util import Pt
    txBody = tf._txBody
    for p in txBody.findall(A + "p"):
        txBody.remove(p)
    for text, size, bold in lines:
        p = txBody.add_p()
        r = p.add_r()
        r.text = text
        rPr = r.get_or_add_rPr()
        rPr.set("sz", str(size * 100))
        if bold:
            rPr.set("b", "1")
    for p in tf.paragraphs:
        if p.text.startswith("• "):
            p.space_after = Pt(6)


def size_only(tf):
    in_sources = False
    for p in tf.paragraphs:
        if p.text.strip().startswith("Kaynaklar"):
            in_sources = True
        for r in p.runs:
            r.font.size = None
            r._r.get_or_add_rPr().set("sz", str((SOURCE_PT if in_sources else SPEECH_PT) * 100))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--apply", action="store_true", help="write the deck in place (default: dry run)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        from pptx import Presentation
        prs = Presentation(a.deck)
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        return 2
    rows, skipped = [], []
    for idx, slide in enumerate(prs.slides, 1):
        if not slide.has_notes_slide:
            continue
        bodies = [sh for sh in slide.notes_slide.shapes
                  if sh.has_text_frame and sh.text_frame.text.lstrip().startswith("Konuşma")]
        if not bodies:
            continue
        tf = bodies[0].text_frame
        if "\n• " in tf.text:
            rows.append({"slide": idx, "action": "sizes_only"})
            if a.apply:
                size_only(tf)
            continue
        bullets, extra, ok, n_sent, n_src = split_note(tf.text)
        row = {"slide": idx, "sentences": n_sent, "source_lines": n_src, "bullets": len(bullets)}
        if not ok:
            row["action"] = "skipped_count_mismatch"
            skipped.append(idx)
            rows.append(row)
            continue
        row["action"] = "bulleted"
        rows.append(row)
        if a.apply:
            lines = [("Konuşma", SPEECH_PT, True)] + [("• " + b, SPEECH_PT, False) for b, _ in bullets]
            lines += [("", SOURCE_PT, False), ("Kaynaklar", SOURCE_PT, True)]
            lines += [(f"{k}. madde: {s}", SOURCE_PT, False) for k, (_, s) in enumerate(bullets, 1) if s]
            lines += [(e, SOURCE_PT, False) for e in extra]
            write_lines(tf, lines)
    if a.apply:
        prs.save(a.deck)
    out = {"ok": not skipped, "applied": a.apply, "skipped": skipped, "slides": rows}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(r)
        print(f"{'applied' if a.apply else 'dry run'}: {len(rows)} notes, skipped {skipped or 'none'}")
    return 1 if skipped else 0


if __name__ == "__main__":
    sys.exit(main())
