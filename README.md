# LLM 벤치마크: Sonnet 5.5 · Qwen3.8:27b · Nemotron 3 Ultra

작성자: 수성대학교 이대현

Claude Sonnet 5.5, Qwen3.8:27b(로컬), Nemotron 3 Ultra Free, Gemma4 26b(로컬)를 18개 과제로 비교하고, 같은 모델을 **직접 호출**했을 때와 **Aerogravity 앱 구조 안에서** 실행했을 때의 성능 차이를 분석한 실험 저장소입니다.

## 결과 한눈에 보기

| 모델 | 환경 | 평균 점수 | 평균 시간(s) |
|---|---|---|---|
| Sonnet 5.5 | 에이전트 (`claude -p`, 도구·코드 실행 가능) | 1.00 | 10.5 |
| Qwen3.8:27b | 로컬 Ollama, 텍스트 전용 | 0.94 | 262.9 |
| Nemotron 3 Ultra | OpenRouter 무료, 텍스트 전용 | 0.90 | 102.4 |

- 조건: 과제당 1회, temperature 0, 18과제, 숨김 데이터 기반 자동 채점.
- Sonnet은 코드를 실행하는 에이전트이고 나머지는 텍스트 전용이라, 점수 차이에 모델 지능과 도구 유무가 섞여 있습니다.

### Aerogravity 앱 구조 대 직접 호출 (18과제, 1회)

| 모델 | 직접 호출 | 앱 구조 | 비고 |
|---|---|---|---|
| Sonnet 5.5 (OpenRouter API) | 1.000 | 1.000 | 직접 호출은 순수 API로 새로 측정 |
| Nemotron 3 Ultra Free | 0.896 | 0.952 | |
| Gemma4 26b | 0.763 (thinking off) | 0.556 (현재 코드) → 0.825 (thinking off 적용) | thinking 기본값 직접 호출은 0.444 |
| Qwen3.8:27b | 0.944 (thinking medium) | 0.889 (헤드리스, thinking off) → 0.950 (헤드리스, thinking medium) | GUI 수정본 thinking off 0.760, 원본 앱 0.056 |

- 앱 구조 = Aerogravity의 실제 에이전트 코드를 `vscode` 스텁 위에서 실행하는 헤드리스 실행기(`scripts/aero_headless.cjs`). UI·웹뷰는 거치지 않아 실제 GUI와 절대 점수가 ±0.2 정도 다를 수 있으므로 상대 비교용입니다.
- Qwen: 앱의 `repeat_penalty` 1.3이 주된 원인이었고 1.0으로 바꾸면 0.056 → 0.760입니다. 나머지 격차는 앱이 thinking을 꺼 두는 것이 일부 원인입니다. 같은 헤드리스 조건 18과제에서 thinking off 0.889, medium 0.950(+0.06)이고 medium은 직접 호출 수준입니다(과제당 1회, 과제별로 방향이 갈림, medium은 시간이 최대 약 3배). GUI 0.760과 헤드리스 0.889의 차이는 측정 방식 차이로 보입니다. temperature는 주원인이 아닙니다. 상세: [APP_VS_DIRECT_GAP_ANALYSIS.md](APP_VS_DIRECT_GAP_ANALYSIS.md).
- Gemma4: 앱이 thinking을 켠 채 호출해 사고 폭주 차단 등으로 0.556입니다. thinking을 끄면 0.825입니다(수정안: [GEMMA4_FIX_HANDOFF.md](GEMMA4_FIX_HANDOFF.md)).
- API 모델(Sonnet, Nemotron)은 앱 구조가 점수를 떨어뜨리지 않았습니다.

## 문서

| 문서 | 내용 |
|---|---|
| [BENCHMARK_ONEPAGE.html](BENCHMARK_ONEPAGE.html) | 배포용 한 장 요약 (조건, 차트, 과제 개요) |
| [REPORT_FULL.md](REPORT_FULL.md) | 전체 평가 보고서 |
| [AEROGRAVITY_ANALYSIS_AND_FIX.md](AEROGRAVITY_ANALYSIS_AND_FIX.md) | Aerogravity 성능 저하 원인과 수정안 (Qwen) |
| [APP_VS_DIRECT_GAP_ANALYSIS.md](APP_VS_DIRECT_GAP_ANALYSIS.md) | Gemma4·Qwen 앱 구조 대 직접 호출 격차 원인 분석 |
| [GEMMA4_FIX_HANDOFF.md](GEMMA4_FIX_HANDOFF.md) | Gemma4 수정안 (thinking 제어) |
| [FINAL_REPORT.md](FINAL_REPORT.md) | 요약 보고서 |
| [COMPARE.md](COMPARE.md) | 직접 호출 대 Aerogravity 과제별 표 |
| [report.md](report.md), [results.csv](results.csv) | 환경·과제별 집계와 원자료 (헤드리스 앱 구조 실행은 미포함, `python3 scripts/grade.py <환경 ID>`로 재현. 과제별 점수: APP_VS_DIRECT_GAP_ANALYSIS.md 3.5절) |
| [ENVIRONMENT.md](ENVIRONMENT.md), [RUNBOOK.md](RUNBOOK.md), [rubric.md](rubric.md) | 측정 환경, 실행 절차, 채점 기준 |

## 과제 (T01~T18)

| 구분 | 과제 |
|---|---|
| 기본 | T01 구간 병합, T02 버그 수정, T03 LRU 캐시, T04 매출 집계, T05 파일 정리, T06 수리·논리, T07 긴 문서 질의, T08 형식 제약, T09 한국어 요약, T10 로그 분석, T11 SQL |
| 어려운 과제 | T12 수식 계산기, T13 양쪽 정렬, T14 작업 계획, T15 가계부 집계, T16 인사 로그 추적, T17 논리 퍼즐, T18 윈도우 함수 SQL |

각 과제는 `tasks/T**/prompt.md`(프롬프트), `task.json`, 필요 시 `input/`으로 구성됩니다. 상세 개요는 한 장 요약 문서를 참고하세요.

## 저장소 구조

```
tasks/        과제 18개 (프롬프트, 입력 파일)
scripts/      실행·채점·집계 스크립트
  run_headless.py   직접 호출 실행 (ollama / API)
  grade.py          자동 채점
  aggregate.py      결과 집계 (report.md, results.csv)
  compare.py        직접 호출 대 Aerogravity 비교 (COMPARE.md)
  ab_test.py        Aerogravity 호출 조건을 Ollama API로 재현하는 A/B 실험
  aero_headless.cjs, aero_headless_run.py
                    Aerogravity 실제 에이전트 코드를 헤드리스로 실행 (앱 구조 측정)
  ab_test2.py       temperature A/B 실험
  manual_run.py, aero_open.sh, rec_next.sh, aero_wait.py
                    Aerogravity 앱 수동 실험 보조
  data/             앱 시스템 프롬프트·도구 스키마 추출본, 퍼즐 정답 데이터
runs/             실행 원본 (저장소에는 포함하지 않음, .gitignore)
```

## 재현 방법

실행 절차는 [RUNBOOK.md](RUNBOOK.md)에 있습니다. 기본 흐름은 아래와 같습니다.

```bash
cd scripts
python3 make_reference.py && python3 grade.py reference/oracle   # 채점기 점검 (전부 1.00이어야 함)
python3 prepare.py headless-ollama qwen38_27b --reps 1           # 작업 폴더 준비 (env, model)
python3 run_headless.py --help                                   # 직접 호출 실행 옵션
python3 grade.py                                                 # runs/ 아래 전체 채점
python3 aggregate.py                                             # report.md, results.csv 생성
```

`runs/`는 저장소에 포함되지 않으므로 위 명령으로 직접 만들어야 합니다. `aggregate.py`는 `runs/`의 `meta.json`을 읽으므로 실행 결과가 먼저 있어야 동작합니다.

요구 사항: Python 3.9 이상(채점은 3.9 기준이라 3.10+ 문법 코드는 실패할 수 있음), 로컬 모델은 Ollama, Nemotron·Sonnet은 OpenRouter API 키(환경 변수 `OPENROUTER_API_KEY`로 지정, 저장소에 포함하지 않음).

## 측정 환경

Mac mini (Apple M4 Pro, 64GB), macOS 26.7.1, Ollama 0.40.19, Aerogravity 1.121.04183. 자세한 내용은 [ENVIRONMENT.md](ENVIRONMENT.md)를 참고하세요.

## 주의 사항

- 과제당 1회 실행이라 분산이 반영되지 않았습니다. temperature 0.6 분산 측정은 17과제 × 3회로 별도 수행했습니다(T16 제외).
- Aerogravity 앱 구조 결과는 과제당 1회이고, 헤드리스 실행기 기준입니다(실제 GUI와 ±0.2 정도 차이 가능). 앱 사본(GUI) 검증은 Qwen에서만 18과제를 수행했습니다.
- 채점 코드와 데이터 생성기가 공개되어 있으므로, 이 과제를 비공개 시험으로 쓰기에는 적합하지 않습니다.
- 제출 코드를 채점 프로세스에서 직접 실행하므로, 신뢰할 수 없는 모델 출력은 격리된 환경에서 채점하세요.
