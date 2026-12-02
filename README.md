# 재현 패키지: 메모리 반도체 계층(SRAM/DRAM)이 실제 칩의 읽기 지연에 드러나는 양상

데이터 크기와 접근 패턴에 따른 측정 연구 (과제 10). 작성일 2026-12-02.

## 폴더 구성

| 경로 | 내용 |
|---|---|
| `paper/paper.pdf` | 완성 논문 (제출본) |
| `paper/paper.html` | 논문 HTML (PDF 변환 원본) |
| `paper/paper_src.html`, `paper/author.txt`, `paper/ai_judgment.txt` | 논문 원본 템플릿과 채워 넣는 값 |
| `data/raw/main_20261202_092646.csv` | **원자료** (본 측정 660행, 측정 1회 = 1행, 읽기 전용) |
| `data/raw/main_20261202_092646.json` | 본 측정 실행 환경 기록 (버전, 시각, 설정값) |
| `data/pilot/` | 예비 실행 데이터 (판정에 쓰지 않음) |
| `scripts/cpu_cache_info.py` | 이 PC의 캐시 구성 확인 (Windows API) |
| `scripts/measure.py` | 측정 스크립트 (원자료 생성) |
| `scripts/analyze.py` | 분석: 요약표, 경계별 판정표, 그래프 |
| `scripts/build_paper.py` | 논문 HTML/PDF 생성 |
| `results/` | 분석 결과 (`summary.csv`, `judgment.csv`, `latency.svg`) |
| `docs/01~05_*.md` | 단계별 기록: 가설 수립, 선행연구 검증, 실험 설계, 결과 해석, AI와 나의 판단 |

## 필요 환경

- Windows 10/11 (캐시 확인과 CPU 고정에 Windows API 사용)
- Python 3.14 이상, `numpy`, `pandas` (`pip install numpy pandas`)
- 논문 PDF 재생성 시에만 Microsoft Edge 필요

공개 데이터는 쓰지 않았다. 모든 원자료는 `scripts/measure.py`로 직접 생성했다.

## 짧은 확인 방법 (제출한 원자료로 결과 다시 만들기, 수 초)

패키지 폴더에서 실행한다.

```
python scripts/analyze.py data/raw/main_20261202_092646.csv
```

확인할 것: 화면에 나오는 판정표의 `ratio` 값이 논문 표 2와 같아야 한다.
- 무작위: L1 1.009, L2 1.244, L3 2.088
- 순차: L1 0.986, L2 1.001, L3 0.982

`results/judgment.csv`와 `results/latency.svg`(논문 그림 1)가 다시 만들어진다.

## 처음부터 다시 측정하기

```
python scripts/cpu_cache_info.py            # 1) 캐시 구성 확인
python scripts/measure.py --mode pilot      # 2) 예비 실행 (수 초)
python scripts/measure.py --mode main       # 3) 본 측정 (약 35초)
python scripts/analyze.py                   # 4) 가장 최근 원자료로 분석
```

- 3번 전에는 브라우저·메신저 등 다른 프로그램을 모두 종료하고, 측정 중에는 PC를 쓰지 않는다.
- 새 원자료는 `data/raw/main_<날짜시각>.csv`로 따로 저장되어 제출한 원자료를 덮어쓰지 않는다.
- 다른 CPU에서는 캐시 용량이 달라 값이 다르게 나온다. 판정 경계(`analyze.py`의 `BOUNDARIES`)는 `cpu_cache_info.py` 결과에 맞춰 바꿔야 한다.

## 원자료 열 정의

`run_order`(실행 순서), `timestamp`(측정 시각), `rep`(회차 1~10), `size_index`(크기 번호 0~32), `size_bytes`(배열 크기, B), `n_elements`(원소 수), `pattern`(random/sequential), `n_access`(읽기 횟수 4,000,000), `elapsed_s`(측정 시간, s), `ns_per_access`(원소당 읽기 시간, ns), `checksum`(읽은 값의 합, 재현 확인용)
