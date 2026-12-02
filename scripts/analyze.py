"""원자료 → 요약표, 경계별 판정표, 그래프(SVG).

판정 규칙 (docs/01_가설수립.md 7절, 측정 전에 확정):
  경계 C마다 C/2와 2C에 가장 가까운 크기를 고르고
  ratio = median(2C) / median(C/2) >= 1.2  그리고
  두 크기의 10회 측정 범위(min~max)가 겹치지 않으면 "뚜렷한 증가".

사용법:
  python scripts/analyze.py data/raw/main_20261202_092646.csv
결과는 results/ 폴더에 저장된다.
"""
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results"
THRESHOLD = 1.2
BOUNDARIES = {"L1 (48KB)": 48 * 1024, "L2 (512KB)": 512 * 1024, "L3 (16MB)": 16 * 1024 * 1024}
EXPECT = {"random": True, "sequential": False}   # 가설이 예측한 "뚜렷한 증가" 여부


def nearest(sizes: list[int], target: float) -> int:
    return min(sizes, key=lambda s: abs(math.log2(s) - math.log2(target)))


def human(b: int) -> str:
    if b >= 1024 ** 2:
        return f"{b / 1024 ** 2:.1f}MB"
    return f"{b / 1024:.1f}KB"


def summarize(d: pd.DataFrame) -> pd.DataFrame:
    s = (d.groupby(["pattern", "size_index", "size_bytes"])["ns_per_access"]
           .agg(n="count", median="median", min="min", max="max", mean="mean", std="std")
           .reset_index())
    s["cv_pct"] = s["std"] / s["mean"] * 100
    s["size_label"] = s["size_bytes"].map(human)
    # 바로 앞 크기 대비 증가 비율 (급증 위치 확인용)
    s["step_ratio"] = s.groupby("pattern")["median"].transform(lambda x: x / x.shift(1))
    return s


def judge(s: pd.DataFrame) -> pd.DataFrame:
    rows = []
    sizes = sorted(s["size_bytes"].unique())
    for pat in ["random", "sequential"]:
        sp = s[s["pattern"] == pat].set_index("size_bytes")
        for name, c in BOUNDARIES.items():
            lo, hi = nearest(sizes, c / 2), nearest(sizes, c * 2)
            a, b = sp.loc[lo], sp.loc[hi]
            ratio = b["median"] / a["median"]
            overlap = not (b["min"] > a["max"] or a["min"] > b["max"])
            clear = bool(ratio >= THRESHOLD and not overlap)
            rows.append({
                "pattern": pat, "boundary": name,
                "below_size": human(lo), "below_median_ns": round(a["median"], 3),
                "below_range_ns": f"{a['min']:.3f}~{a['max']:.3f}",
                "above_size": human(hi), "above_median_ns": round(b["median"], 3),
                "above_range_ns": f"{b['min']:.3f}~{b['max']:.3f}",
                "ratio": round(ratio, 3), "ranges_overlap": overlap,
                "clear_increase": clear,
                "hypothesis_predicts": EXPECT[pat],
                "supported": clear == EXPECT[pat],
            })
    return pd.DataFrame(rows)


def svg_plot(d: pd.DataFrame, s: pd.DataFrame, path: Path) -> None:
    """x: 데이터 크기(log2), y: ns/access. 점 = 개별 측정, 선 = 중앙값."""
    W, H, L, R, T, B = 820, 500, 70, 20, 40, 70
    xs = [math.log2(v) for v in s["size_bytes"]]
    x0, x1 = min(xs), max(xs)
    y1 = math.ceil(d["ns_per_access"].max() / 2) * 2
    px = lambda b: L + (math.log2(b) - x0) / (x1 - x0) * (W - L - R)
    py = lambda v: T + (1 - v / y1) * (H - T - B)
    col = {"random": "#c2410c", "sequential": "#1d4ed8"}
    lab = {"random": "무작위 (random)", "sequential": "순차 (sequential)"}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
           f'font-family="Malgun Gothic, sans-serif" font-size="12">',
           f'<rect width="{W}" height="{H}" fill="white"/>',
           f'<text x="{W/2}" y="22" text-anchor="middle" font-size="15" font-weight="bold">'
           f'데이터 크기에 따른 원소당 읽기 시간 (i7-11700, 조건당 10회)</text>']
    for v in range(0, int(y1) + 1, 2):  # y 격자
        out.append(f'<line x1="{L}" y1="{py(v):.1f}" x2="{W-R}" y2="{py(v):.1f}" stroke="#e5e7eb"/>')
        out.append(f'<text x="{L-8}" y="{py(v)+4:.1f}" text-anchor="end">{v}</text>')
    for e in range(12, 29, 2):  # x 눈금 4KB..256MB
        b = 2 ** e
        out.append(f'<line x1="{px(b):.1f}" y1="{H-B}" x2="{px(b):.1f}" y2="{H-B+5}" stroke="#111"/>')
        out.append(f'<text x="{px(b):.1f}" y="{H-B+20}" text-anchor="middle">{human(b).replace(".0", "")}</text>')
    for name, c in BOUNDARIES.items():  # 캐시 경계
        out.append(f'<line x1="{px(c):.1f}" y1="{T}" x2="{px(c):.1f}" y2="{H-B}" '
                   f'stroke="#6b7280" stroke-dasharray="5,4"/>')
        out.append(f'<text x="{px(c)+4:.1f}" y="{T+14}" fill="#374151">{name.split()[0]}</text>')
    for pat in ["random", "sequential"]:
        for _, r in d[d["pattern"] == pat].iterrows():
            out.append(f'<circle cx="{px(r.size_bytes):.1f}" cy="{py(r.ns_per_access):.1f}" r="2" '
                       f'fill="{col[pat]}" fill-opacity="0.35"/>')
        sp = s[s["pattern"] == pat]
        pts = " ".join(f"{px(b):.1f},{py(m):.1f}" for b, m in zip(sp["size_bytes"], sp["median"]))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col[pat]}" stroke-width="2"/>')
    out.append(f'<line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#111"/>')
    out.append(f'<line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#111"/>')
    out.append(f'<text x="{(L+W-R)/2}" y="{H-25}" text-anchor="middle">데이터 크기 (로그 눈금)</text>')
    out.append(f'<text x="18" y="{(T+H-B)/2}" text-anchor="middle" '
               f'transform="rotate(-90 18 {(T+H-B)/2})">원소당 읽기 시간 (ns)</text>')
    for i, pat in enumerate(["random", "sequential"]):
        y = T + 40 + i * 18
        out.append(f'<line x1="{L+15}" y1="{y}" x2="{L+40}" y2="{y}" stroke="{col[pat]}" stroke-width="2"/>')
        out.append(f'<text x="{L+46}" y="{y+4}">{lab[pat]} – 선: 중앙값, 점: 개별 측정</text>')
    out.append("</svg>")
    path.write_text("\n".join(out), encoding="utf-8")


def main() -> None:
    raw = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted((ROOT / "data" / "raw").glob("main_*.csv"))[-1]
    d = pd.read_csv(raw)
    OUT.mkdir(exist_ok=True)
    s = summarize(d)
    j = judge(s)
    s.round(4).to_csv(OUT / "summary.csv", index=False, encoding="utf-8-sig")
    j.to_csv(OUT / "judgment.csv", index=False, encoding="utf-8-sig")
    svg_plot(d, s, OUT / "latency.svg")

    pd.set_option("display.width", 200)
    print(f"raw: {raw}  rows={len(d)}\n")
    print(s.pivot(index="size_label", columns="pattern", values="median")
            .reindex(s[s.pattern == "random"]["size_label"]).round(2).to_string())
    print("\n" + j[["pattern", "boundary", "below_size", "below_median_ns", "above_size",
                    "above_median_ns", "ratio", "ranges_overlap", "clear_increase",
                    "supported"]].to_string(index=False))


if __name__ == "__main__":
    main()
