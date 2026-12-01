"""Part 2a — Chunking.

Two strategies so you can *measure* the difference in the benchmark:

  fixed    - sliding window of N characters (the naive baseline, provided)
  heading  - one chunk per markdown section, prefixed with a breadcrumb
             "Page title > H2 > H3" so a chunk still makes sense out of context (you write it)

Every chunk is a dict:
    {"id": "graph-nexus-features-pdf-export#3", "slug": ..., "title": ..., "section": ...,
     "breadcrumb": "PDF Export > Dependencies", "text": "PDF Export > Dependencies\n\nNone. ..."}
"""
from __future__ import annotations

import re

from .crawl import load_pages

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_FENCE = re.compile(r"^```")


def fixed_chunks(page: dict, size: int = 1200, overlap: int = 200) -> list[dict]:
    """Naive baseline: cut the page body every `size` characters with `overlap`."""
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("require size > 0 and 0 <= overlap < size")
    body = page["markdown"]
    out, start, i = [], 0, 0
    while start < len(body):
        text = body[start:start + size]
        out.append(_chunk(page, i, page["title"], text))
        i += 1
        start += size - overlap
    return out


def heading_chunks(page: dict, max_chars: int = 2000) -> list[dict]:
    """One chunk per section, text prefixed with its breadcrumb.

    Rules:
      * A heading line (`## Foo`) starts a new section. Lines inside ``` code fences are
        never headings (code comments often start with '#').
      * The breadcrumb is the page title followed by the *current* H2/H3/... path, e.g.
        "Combos > Arrangements > Lens". The H1 is the page title, do not repeat it.
      * Skip sections whose body (without the breadcrumb) is empty.
      * If a section is longer than `max_chars`, split it on blank lines into pieces of at
        most ~max_chars, each piece keeping the same breadcrumb.
      * Chunk text = breadcrumb + "\\n\\n" + body. Use _chunk() to build the dict.
    """
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")
    chunks, path, lines = [], [], []
    in_code = False

    def flush():
        breadcrumb = " > ".join([page["title"]] + [text for _, text in path])
        # Blank lines inside a fenced block cannot be split points.
        blocks, block, fenced = [], [], False
        for line in lines:
            if _FENCE.match(line):
                fenced = not fenced
            if not line.strip() and not fenced:
                if block:
                    blocks.append("\n".join(block).strip())
                    block = []
            else:
                block.append(line)
        if block:
            blocks.append("\n".join(block).strip())
        pieces = []
        for block in blocks:
            # A long code block is atomic; plain paragraphs can be split at word boundaries.
            has_code = any(_FENCE.match(line) for line in block.splitlines())
            while len(block) > max_chars and not has_code:
                end = max(block.rfind(" ", 0, max_chars + 1), block.rfind("\n", 0, max_chars + 1))
                end = end if end > 0 else max_chars
                pieces.append(block[:end].strip())
                block = block[end:].lstrip()
            if block:
                pieces.append(block)
        body = ""
        for block in pieces:
            if body and len(body) + 2 + len(block) > max_chars:
                chunks.append(_chunk(page, len(chunks), breadcrumb, breadcrumb + "\n\n" + body))
                body = ""
            body = body + "\n\n" + block if body else block
        if body:
            chunks.append(_chunk(page, len(chunks), breadcrumb, breadcrumb + "\n\n" + body))

    for line in page["markdown"].splitlines():
        if _FENCE.match(line):
            in_code = not in_code
        heading = _HEADING.match(line) if not in_code else None
        if heading:
            flush()
            lines = []
            level, text = len(heading[1]), heading[2].strip()
            path = [(n, t) for n, t in path if n < level]
            if level > 1:
                path.append((level, text))
        else:
            lines.append(line)
    flush()
    return chunks


def _chunk(page: dict, i: int, breadcrumb: str, text: str) -> dict:
    return {"id": f"{page['slug']}#{i}", "slug": page["slug"], "title": page["title"],
            "section": page.get("section", ""), "breadcrumb": breadcrumb, "text": text}


def build_chunks(strategy: str = "heading", pages: list[dict] | None = None) -> list[dict]:
    pages = pages if pages is not None else load_pages()
    fn = heading_chunks if strategy == "heading" else fixed_chunks
    return [c for p in pages for c in fn(p)]


if __name__ == "__main__":
    for strategy in ("fixed", "heading"):
        chunks = build_chunks(strategy)
        sizes = sorted(len(c["text"]) for c in chunks)
        print(f"{strategy:8s} {len(chunks):5d} chunks, median {sizes[len(sizes) // 2]} chars, max {sizes[-1]}")
    sample = [c for c in build_chunks("heading") if c["slug"].endswith("pdf-export")][:3]
    for c in sample:
        print("\n---", c["id"], "|", c["breadcrumb"], "\n", c["text"][:300])
