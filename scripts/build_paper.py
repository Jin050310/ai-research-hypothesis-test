"""paper/paper_src.html → paper/paper.html → paper/paper.pdf

채워 넣는 값:
  {{FIGURE}}       results/latency.svg (analyze.py 결과)
  {{AUTHOR}}       paper/author.txt
  {{AI_JUDGMENT}}  paper/ai_judgment.txt (AI와 나의 판단 3줄)
값이 비어 있거나 자리표시자가 남으면 빌드를 멈춘다.

사용법: python scripts/build_paper.py [--preview 출력폴더]
"""
import html
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def read_required(p: Path) -> str:
    t = p.read_text(encoding="utf-8").strip() if p.exists() else ""
    if not t:
        sys.exit(f"[중단] {p.relative_to(ROOT)} 이(가) 비어 있음")
    return t


def main() -> None:
    preview = None
    if "--preview" in sys.argv:
        preview = Path(sys.argv[sys.argv.index("--preview") + 1])
    src = (ROOT / "paper" / "paper_src.html").read_text(encoding="utf-8")
    svg = (ROOT / "results" / "latency.svg").read_text(encoding="utf-8")
    if preview:
        author, judg = "(미리보기)", "(미리보기)"
    else:
        author = html.escape(read_required(ROOT / "paper" / "author.txt"))
        lines = [l.strip() for l in read_required(ROOT / "paper" / "ai_judgment.txt").splitlines() if l.strip()]
        judg = "<b>AI와 나의 판단 3줄</b><br>" + "<br>".join(html.escape(l) for l in lines)
    out = src.replace("{{FIGURE}}", svg).replace("{{AUTHOR}}", author).replace("{{AI_JUDGMENT}}", judg)
    left = re.findall(r"\{\{[A-Z_]+\}\}", out)
    if left:
        sys.exit(f"[중단] 남은 자리표시자: {left}")
    out_dir = preview or (ROOT / "paper")
    out_dir.mkdir(parents=True, exist_ok=True)
    html_path, pdf_path = out_dir / "paper.html", out_dir / "paper.pdf"
    html_path.write_text(out, encoding="utf-8")
    subprocess.run([str(EDGE), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_path}", html_path.resolve().as_uri()],
                   check=True, timeout=120, capture_output=True)
    print(f"saved: {html_path}\nsaved: {pdf_path} ({pdf_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
