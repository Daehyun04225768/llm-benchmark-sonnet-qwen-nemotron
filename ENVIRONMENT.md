# 실험 환경

## 측정 PC (자동 기록: `ENVIRONMENT.json`, 실험 직전 `python3 scripts/env_snapshot.py` 재실행)
| 항목 | 값 |
|---|---|
| 기기 | Mac mini (Apple M4 Pro) |
| CPU | 12코어 (성능 8 + 효율 4) |
| GPU | 16코어, Metal 4 |
| 메모리 | 64GB 통합메모리 |
| OS | macOS 26.7.1 |
| 저장소 | 외장 `/Volumes/AI_Model_Daehyun` 1.8TB (여유 1.5TB) |
| Python | 시스템 3.9.6 (채점·모델 코드 모두 이 버전 기준. 3.10+ 문법(`X \| Y`, `match`)은 실패할 수 있음) |

## 소프트웨어
| 항목 | 버전/상태 |
|---|---|
| Ollama | 0.40.19 (로컬 API `localhost:11434`) |
| LM Studio | 0.4.14 (설치됨, 엔진 비교용) |
| Aerogravity | 1.121.04183 |
| Claude 데스크탑 | 18.35363.2 |

## 모델
| 라벨 | 모델 | 실행 위치 | 비고 |
|---|---|---|---|
| sonnet55 | Claude Sonnet 5.5 (`claude-sonnet-5-5`) | Claude 데스크탑 Code / `claude -p` | 클라우드 |
| nemotron3 | Nemotron 3 Ultra Free | aerogravity(API) / 헤드리스 API | **정확한 모델 ID·제공자 확인 필요**, Free 티어 rate limit 가능 |
| qwen38_27b | `qwen3.8:27b-q4_K_M` (27.3B, Q4_K_M, 17GB, ctx 262144) | aerogravity / Ollama / LM Studio | 비전·툴·thinking 지원, thinking 기본 medium |
| (참고) gemma4:26b | 로컬에 설치됨 | — | 필요 시 대조군으로 추가 가능 |

## 로컬 모델 자원 메모
- Qwen 27B Q4_K_M ≈ 17GB → 64GB에서 여유 있음. 다른 대형 앱(LM Studio 동시 로드 등)은 실험 중 닫는다.
- 스모크 측정: decode ≈ **12.7 tok/s** (thinking low). 출력이 긴 과제는 수 분 걸린다.
- 로컬 모델은 **num_ctx 를 명시**한다(T07 긴 문서 ≈ 수만 토큰 → 헤드리스 기본 32768).
- 전원 연결·절전 방지 상태에서 측정한다 (`caffeinate -d` 권장). 과제 간 쿨다운은 불필요하나 연속 실행 시 발열로 속도가 변할 수 있어 `decode_tok_s` 를 함께 기록한다.

## aerogravity 환경 고려 (직접 확인해서 아래 칸을 채울 것)
- [ ] 모델 선택 UI/설정에서 Nemotron·Qwen 호출 경로: Qwen = 로컬 Ollama 연결인지 / Nemotron = 어떤 API 제공자인지
- [ ] 에이전트 도구 권한(파일 쓰기, 터미널 실행) — 켜져 있어야 에이전트형 비교가 성립
- [ ] 시스템 프롬프트·규칙(rules/skills) 주입 여부 → **꺼두거나 모든 모델에 동일 적용**
- [ ] 컨텍스트 길이 설정(Qwen num_ctx), thinking/reasoning 레벨, temperature 노출 여부
- [ ] 토큰 사용량·소요 시간을 UI에서 볼 수 있는지 (안 보이면 `mark.py` 의 시간만 사용, 토큰은 공란)
- [ ] 세션 초기화 방법(과제마다 새 대화/새 폴더)
- 기록 위치: 각 rep 의 `meta.json` 의 `note` (`mark.py end --note "..."`)

## 환경 간 공정성 원칙
- 같은 `prompt.md` + 같은 `input/` + 과제마다 새 세션, 반복 3회 권장(최소 1회).
- **에이전트 환경**(Claude Code, aerogravity): 도구(코드 실행) 사용 허용 → 도구 활용 능력까지 측정.
- **헤드리스 환경**(Ollama/API): 도구 없이 텍스트만 → 순수 모델 능력. 안내문(`HEADLESS_NOTE`)이 프롬프트에 자동 추가된다.
- 같은 모델을 에이전트/헤드리스 양쪽에서 돌리면 **하네스 효과**를 분리할 수 있다.
