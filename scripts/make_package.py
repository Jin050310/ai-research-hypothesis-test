"""재현 패키지 ZIP 만들기.

사용법: python scripts/make_package.py [출력 ZIP 경로]
기본 출력: dist/ai-research-hypothesis-test_package.zip
"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCLUDE = ["README.md", "paper", "data", "scripts", "results", "docs"]
REQUIRED = [
    "README.md", "paper/paper.pdf", "paper/paper.html", "paper/author.txt", "paper/ai_judgment.txt",
    "data/raw/main_20261202_092646.csv", "data/raw/main_20261202_092646.json",
    "scripts/measure.py", "scripts/analyze.py", "scripts/cpu_cache_info.py",
    "results/judgment.csv", "results/summary.csv", "results/latency.svg",
]


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "ai-research-hypothesis-test_package.zip"
    missing = [r for r in REQUIRED if not (ROOT / r).exists()]
    if missing:
        sys.exit(f"[중단] 빠진 파일: {missing}")
    out.parent.mkdir(parents=True, exist_ok=True)
    files = []
    for item in INCLUDE:
        p = ROOT / item
        files += [p] if p.is_file() else sorted(f for f in p.rglob("*") if f.is_file() and "__pycache__" not in f.parts)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(ROOT).as_posix())
    print(f"saved: {out} ({len(files)} files, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
