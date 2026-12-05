#!/usr/bin/env python3
"""Build a local hybrid (dense + BM25) index over a folder of source documents.

  python corpus_build.py <corpus_dir_or_files...> --out <index_dir> [--embed bge-m3|minilm|none]
                         [--max-tokens 512] [--no-docling]

Accepts PDF, DOCX, HTML, MD, TXT. PDFs/DOCX/HTML go through Docling (heading- and
page-aware chunks) when it is installed, otherwise `pdftotext` / plain reads with a
paragraph chunker. Embedding is optional: `--embed none` gives a BM25-only index that still
supports exact-term retrieval and attribution checks.

Output in <index_dir>: chunks.jsonl, bm25.json, manifest.json, and embeddings.npy when an
embedder was used. Chunk ids are "<source-stem>#<n>"; cite them as [<stem>#<n>].

Dependencies: numpy (required); docling, sentence-transformers (optional). On this machine
they live in the know-expand project env: `uv run --project /path/to/know-expand python ...`.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

EMBEDDERS = {"bge-m3": "BAAI/bge-m3", "minilm": "sentence-transformers/all-MiniLM-L6-v2", "none": None}
DOCLING_SUFFIXES = {".pdf", ".docx", ".html", ".htm", ".pptx"}
TEXT_SUFFIXES = {".md", ".txt", ".rst", ".tex"}  # .tex added for the practicum LaTeX artifacts


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", text.lower())


def collect_files(inputs: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in inputs:
        p = Path(raw)
        if p.is_dir():
            files.extend(sorted(x for x in p.rglob("*") if x.suffix.lower() in DOCLING_SUFFIXES | TEXT_SUFFIXES))
        elif p.is_file():
            files.append(p)
        else:
            sys.exit(f"not found: {raw}")
    if not files:
        sys.exit("no PDF/DOCX/HTML/MD/TXT files found")
    return files


def chunk_with_docling(path: Path, max_tokens: int, embed_model: str | None) -> list[dict]:
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.chunking import HybridChunker

    opts = PdfPipelineOptions(do_ocr=False, do_table_structure=False)
    converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    tokenizer = None
    if embed_model:
        try:
            from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
            from transformers import AutoTokenizer
            tokenizer = HuggingFaceTokenizer(tokenizer=AutoTokenizer.from_pretrained(embed_model), max_tokens=max_tokens)
        except Exception:  # noqa: BLE001 — fall back to the chunker's default tokenizer
            tokenizer = None
    chunker = HybridChunker(tokenizer=tokenizer, merge_peers=True) if tokenizer else HybridChunker(max_tokens=max_tokens, merge_peers=True)
    doc = converter.convert(str(path)).document
    out = []
    for ch in chunker.chunk(doc):
        pages = sorted({prov.page_no for item in ch.meta.doc_items for prov in getattr(item, "prov", [])})
        out.append({
            "headings": list(ch.meta.headings or []),
            "pages": pages,
            "text": ch.text,
            "embed_text": chunker.contextualize(chunk=ch),
        })
    return out


def plain_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        if shutil.which("pdftotext"):
            return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout
        try:
            import pypdf
        except ImportError:
            sys.exit(f"{path}: no Docling, no `pdftotext` on PATH, no pypdf — install one of them (see requirements.txt)")
        return "\f".join((page.extract_text() or "") for page in pypdf.PdfReader(str(path)).pages)
    return path.read_text(errors="replace")


def chunk_plain(path: Path, max_tokens: int) -> list[dict]:
    """Paragraph chunker: merge paragraphs up to ~max_tokens words; track markdown headings and PDF pages."""
    text = plain_text(path)
    pages = text.split("\f") if path.suffix.lower() == ".pdf" else [text]
    chunks, buf, buf_pages, heading = [], [], set(), []
    def flush():
        if buf:
            body = "\n\n".join(buf).strip()
            chunks.append({"headings": list(heading), "pages": sorted(buf_pages), "text": body,
                           "embed_text": (" > ".join(heading) + "\n" if heading else "") + body})
            buf.clear(); buf_pages.clear()
    for page_no, page in enumerate(pages, start=1):
        for para in re.split(r"\n\s*\n", page):
            para = para.strip()
            if not para:
                continue
            first, _, rest = para.partition("\n")
            m = re.match(r"^(#{1,6})\s+(.*)", first)
            if m:  # heading line; any lines below it in the same block are body text
                flush()
                heading = [m.group(2).strip()]
                para = rest.strip()
                if not para:
                    continue
            if sum(len(p.split()) for p in buf) + len(para.split()) > max_tokens:
                flush()
            buf.append(para); buf_pages.add(page_no)
    flush()
    return chunks


def build_bm25(chunks: list[dict]) -> dict:
    docs = [Counter(tokenize(c["embed_text"])) for c in chunks]
    df: Counter = Counter()
    for d in docs:
        df.update(d.keys())
    return {"doc_tf": [dict(d) for d in docs], "doc_len": [sum(d.values()) for d in docs], "df": dict(df), "n_docs": len(docs)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--embed", default="bge-m3", choices=list(EMBEDDERS))
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--no-docling", action="store_true", help="force the plain-text chunker")
    a = ap.parse_args()

    embed_model = EMBEDDERS[a.embed]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    use_docling = not a.no_docling
    if use_docling:
        try:
            import docling  # noqa: F401
        except ImportError:
            print("docling not installed; using the plain-text chunker", file=sys.stderr)
            use_docling = False

    chunks: list[dict] = []
    sources: dict[str, str] = {}
    files = collect_files(a.inputs)
    stem_counts = Counter(p.stem for p in files)
    for path in files:
        # paper.pdf beside paper.md is common: colliding stems keep their extension.
        stem = path.name if stem_counts[path.stem] > 1 else path.stem
        if stem in sources:
            sys.exit(f"duplicate source name '{stem}' ({path} vs {sources[stem]}); rename one file")
        sources[stem] = str(path)
        t0 = time.time()
        parts = (chunk_with_docling(path, a.max_tokens, embed_model)
                 if use_docling and path.suffix.lower() in DOCLING_SUFFIXES else chunk_plain(path, a.max_tokens))
        for i, c in enumerate(parts):
            c.update({"chunk_id": f"{stem}#{i}", "source": stem, "source_path": str(path)})
            chunks.append(c)
        print(f"{stem}: {len(parts)} chunks in {time.time() - t0:.1f}s", flush=True)

    with open(out / "chunks.jsonl", "w") as f:
        for c in chunks:
            f.write(json.dumps(c) + "\n")
    with open(out / "bm25.json", "w") as f:
        json.dump(build_bm25(chunks), f)

    if embed_model:
        try:
            import numpy as np
            from sentence_transformers import SentenceTransformer
        except ImportError:
            print("numpy/sentence-transformers not installed: wrote a keyword-only index (dense search unavailable; "
                  "run scripts/setup.sh for the full stack)", file=sys.stderr)
            embed_model = None
    if embed_model:
        model = SentenceTransformer(embed_model)
        t0 = time.time()
        emb = model.encode([c["embed_text"] for c in chunks], batch_size=16, normalize_embeddings=True,
                           show_progress_bar=False, convert_to_numpy=True).astype(np.float32)
        np.save(out / "embeddings.npy", emb)
        print(f"embedded {emb.shape} in {time.time() - t0:.1f}s", flush=True)

    with open(out / "manifest.json", "w") as f:
        json.dump({"embed_model": embed_model, "max_tokens": a.max_tokens, "n_chunks": len(chunks),
                   "sources": sources, "built_at": time.strftime("%Y-%m-%dT%H:%M:%S")}, f, indent=2)
    print(f"index written to {out} ({len(chunks)} chunks, {len(sources)} sources)")


if __name__ == "__main__":
    main()
