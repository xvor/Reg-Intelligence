"""
scripts/download_corpus.py
Downloads the EU AI Act, NIST AI RMF, and India DPDP Act PDFs into the corpus/ directory.
Run this once before ingesting: python scripts/download_corpus.py
"""

import os
import urllib.request
from pathlib import Path

CORPUS_DIR = Path(__file__).parent.parent / "corpus"
CORPUS_DIR.mkdir(exist_ok=True)

CORPUS_URLS = [
    {
        "filename": "eu_ai_act.pdf",
        "url": "https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=OJ:L_202401689",
        "fallback": "https://artificialintelligenceact.eu/wp-content/uploads/2024/07/EU-AI-Act-EN.pdf",
        "label": "EU AI Act",
    },
    {
        "filename": "nist_ai_rmf.pdf",
        "url": "https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf",
        "fallback": None,
        "label": "NIST AI RMF",
    },
    {
        "filename": "india_dpdp_act.pdf",
        "url": "https://www.meity.gov.in/writereaddata/files/Digital%20Personal%20Data%20Protection%20Act%202023.pdf",
        "fallback": None,
        "label": "India DPDP Act 2023",
    },
]

def download(label: str, url: str, dest: Path, fallback: str = None) -> bool:
    if dest.exists():
        print(f"[corpus] {label} already exists, skipping.")
        return True
    print(f"[corpus] Downloading {label}...")
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
            f.write(r.read())
        print(f"[corpus]   ✅ Saved to {dest.name}")
        return True
    except Exception as e:
        print(f"[corpus]   ❌ Failed: {e}")
        if fallback:
            print(f"[corpus]   Trying fallback URL...")
            return download(label, fallback, dest)
        print(f"[corpus]   ⚠️  Please download {label} manually and place in corpus/ as {dest.name}")
        return False


if __name__ == "__main__":
    print(f"Downloading corpus PDFs to {CORPUS_DIR}\n")
    for item in CORPUS_URLS:
        dest = CORPUS_DIR / item["filename"]
        download(item["label"], item["url"], dest, item.get("fallback"))
    
    pdfs = list(CORPUS_DIR.glob("*.pdf"))
    print(f"\nCorpus ready: {len(pdfs)} PDF(s) in {CORPUS_DIR}")
    if len(pdfs) < 3:
        print("⚠️  Some PDFs may need to be downloaded manually due to access restrictions.")
        print("   Place them in the corpus/ folder with these exact filenames:")
        for item in CORPUS_URLS:
            print(f"   - {item['filename']}")
