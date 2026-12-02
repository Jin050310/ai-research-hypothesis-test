"""SRAM/DRAM 계층 읽기 지연 측정 스크립트.

설계: docs/03_실험설계.md
  - 데이터 크기 4KB ~ 256MB (4KB x sqrt(2)^k, k = 0..32)
  - 접근 패턴 random / sequential
  - 조건마다 10회 반복, 회차마다 조건 순서를 시드 고정으로 섞음
  - 측정값 1개마다 CSV에 바로 추가 저장

사용법:
  python scripts/measure.py --mode pilot   # 예비 실행 (data/pilot/)
  python scripts/measure.py --mode main    # 본 측정 (data/raw/)
"""
import argparse
import csv
import ctypes
import datetime as dt
import gc
import json
import math
import platform
import sys
import time
from pathlib import Path

import numpy as np

SEED = 2026
N_ACCESS = 4_000_000
BASE_BYTES = 4096
N_SIZES = 33                 # k = 0..32  -> 4KB .. 256MB
PATTERNS = ["random", "sequential"]
PIN_CPU = 2                  # 논리 CPU 2번에 고정
ROOT = Path(__file__).resolve().parent.parent

FIELDS = ["run_order", "timestamp", "rep", "size_index", "size_bytes", "n_elements",
          "pattern", "n_access", "elapsed_s", "ns_per_access", "checksum"]


def size_bytes(k: int) -> int:
    """k번째 크기(바이트). 8바이트 배수로 맞춘다."""
    b = round(BASE_BYTES * math.sqrt(2) ** k)
    return b - (b % 8)


def make_index(n: int, k: int, p: int) -> np.ndarray:
    """읽을 위치 목록. 같은 (k, p)면 항상 같은 목록이 나온다."""
    if PATTERNS[p] == "random":
        rng = np.random.default_rng([SEED, k, p])
        return rng.integers(0, n, N_ACCESS, dtype=np.int64)
    return np.arange(N_ACCESS, dtype=np.int64) % n


def pin_to_cpu(cpu: int) -> bool:
    """Windows에서 현재 프로세스를 논리 CPU 1개에 고정한다."""
    if sys.platform != "win32":
        return False
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    return bool(k32.SetProcessAffinityMask(ctypes.c_void_p(k32.GetCurrentProcess()),
                                           ctypes.c_size_t(1 << cpu)))


def measure_once(n: int, k: int, p: int) -> tuple[float, int]:
    a = np.arange(n, dtype=np.int64)
    idx = make_index(n, k, p)
    a[idx].sum()                          # 워밍업 (시간 재지 않음)
    gc.disable()
    t0 = time.perf_counter()
    s = a[idx].sum()
    elapsed = time.perf_counter() - t0
    gc.enable()
    return elapsed, int(s)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["pilot", "main"], required=True)
    args = ap.parse_args()

    if args.mode == "pilot":
        size_ks, reps, out_dir = list(range(0, N_SIZES, 4)), 2, ROOT / "data" / "pilot"
    else:
        size_ks, reps, out_dir = list(range(N_SIZES)), 10, ROOT / "data" / "raw"
    out_dir.mkdir(parents=True, exist_ok=True)

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = out_dir / f"{args.mode}_{stamp}.csv"
    meta_path = out_dir / f"{args.mode}_{stamp}.json"

    pinned = pin_to_cpu(PIN_CPU)
    conditions = [(k, p) for k in size_ks for p in range(len(PATTERNS))]
    order_rng = np.random.default_rng([SEED, 999])

    meta = {
        "mode": args.mode, "start": dt.datetime.now().isoformat(timespec="seconds"),
        "python": sys.version, "numpy": np.__version__, "platform": platform.platform(),
        "processor": platform.processor(), "seed": SEED, "n_access": N_ACCESS,
        "size_indices": size_ks, "reps": reps, "patterns": PATTERNS,
        "pinned_cpu": PIN_CPU if pinned else None,
        "expected_rows": len(conditions) * reps,
    }

    total = len(conditions) * reps
    run_order = 0
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for rep in range(1, reps + 1):
            for i in order_rng.permutation(len(conditions)):
                k, p = conditions[i]
                b = size_bytes(k)
                n = b // 8
                elapsed, checksum = measure_once(n, k, p)
                run_order += 1
                w.writerow({
                    "run_order": run_order,
                    "timestamp": dt.datetime.now().isoformat(timespec="milliseconds"),
                    "rep": rep, "size_index": k, "size_bytes": b, "n_elements": n,
                    "pattern": PATTERNS[p], "n_access": N_ACCESS,
                    "elapsed_s": f"{elapsed:.9f}",
                    "ns_per_access": f"{elapsed / N_ACCESS * 1e9:.4f}",
                    "checksum": checksum,
                })
                f.flush()
            print(f"rep {rep}/{reps} done ({run_order}/{total})", flush=True)

    meta["end"] = dt.datetime.now().isoformat(timespec="seconds")
    meta["rows_written"] = run_order
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"saved: {csv_path}")


if __name__ == "__main__":
    main()
