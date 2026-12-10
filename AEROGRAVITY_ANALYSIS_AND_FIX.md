# Aerogravity 성능 저하 원인 분석과 수정안

대상: `/Volumes/AI_Model_Daehyun/Aerogravity` (확장 `extensions/aerogravity-agent`)
근거 자료: `REPORT_FULL.md` 8절, `scripts/ab_test.py`, `runs/aerogravity*`, `runs/ab-*`
작성일: 2026-12-10
이 문서는 Aerogravity 개발 세션에서 작업 지시서로 쓰기 위한 것입니다. 분석 과정에서 Aerogravity 소스는 수정하지 않았습니다.

---

## 1. 요약 대신 먼저 확인할 사실

| 사실 | 값 | 출처 |
|---|---|---|
| Qwen3.8:27b 직접 호출 (18과제) | 0.944 | `headless-ollama` |
| 같은 모델, Aerogravity 원본 (thinking off) | 0.056 (T11만 1.00) | `aerogravity` |
| 같은 모델, Aerogravity 원본 (thinking low) | 0.022 | `aerogravity-think-low` |
| API로 앱 호출 조건 재현, `repeat_penalty` 1.3 | 0.00 (5과제) | `ab-sysfull-rp13` |
| API로 앱 호출 조건 재현, `repeat_penalty` 1.0 | 0.84 (5과제) | `ab-sysfull-rp10` |
| 앱 사본, `repeat_penalty` 1.0만 변경 | **0.76** (5과제, 원본 0.00) | `aerogravity-rp10` |

결론: 점수 하락의 주된 원인은 `ollamaProvider.ts`의 `repeat_penalty` 기본값 1.3입니다. 나머지 격차(0.76 대 1.00)는 thinking 설정과 temperature 미지정으로 추정되며, 아직 분리 검증하지 않았습니다.

---

## 2. 호출 조건 비교 (원인 후보의 출발점)

| 항목 | 직접 호출 (벤치) | Aerogravity |
|---|---|---|
| temperature | 0, seed 42 | 지정 안 함 |
| `repeat_penalty` | 기본(약 1.0) | **1.3** (코드에 고정) |
| `repeat_last_n` | 기본 | **256** (코드에 고정) |
| thinking | medium | off (설정 `aerogravity.ollama.qwenThinking`, 기본 off) |
| `num_ctx` | 32768 | 24576 (Qwen 최소 보장, 설정 `ollama.numCtx`) |
| 프롬프트 | 과제문만 | 시스템 프롬프트 약 16~19K자 + 스킬 카탈로그 + 규칙 파일 + 도구 스키마 10개 |
| 출력 방식 | 한 번에 전체 파일 | 네이티브 도구 호출(JSON 인자) |

---

## 3. 원인과 수정안

심각도: 높음 = 점수를 직접 무너뜨림이 실험으로 확인됨, 중간 = 코드와 정황으로 추정, 낮음 = 개선 여지.

### 3.1 [높음] `repeat_penalty` 1.3, `repeat_last_n` 256 고정

| 항목 | 내용 |
|---|---|
| 위치 | `extensions/aerogravity-agent/src/providers/ollamaProvider.ts` 약 153~154행 |
| 현재 코드 | `repeat_penalty: options.repeatPenalty ?? 1.3`, `repeat_last_n: options.repeatLastN ?? 256` |
| 현상 | 의미 없는 동의어·단어 나열 루프, 깨진·잘린 코드 저장, 빈 인자 도구 호출, Ollama HTTP 500 |
| 메커니즘(추정) | 최근 256토큰에 나온 토큰을 모두 억제하므로 코드·JSON·XML 도구 호출처럼 **정상적으로 반복되는 토큰**(들여쓰기, `self`, 따옴표, `</parameter>` 등)이 막힘. 모델은 다른 토큰을 찾아 동의어를 나열하거나 도구 호출 구조가 깨져 Ollama가 `qwen tool call parsing failed`로 500을 반환 |
| 실험 근거 | 1.3에서 5과제 전부 0점·HTTP 500 2건, 1.0에서 0.84(API 재현) / 0.76(실앱). 시스템 프롬프트 유무와 무관하게 1.3은 전부 0점 |
| 불확실한 점 | 이 값을 넣은 원래 이유가 코드·문서에 남아 있지 않음(`grep`으로 `repeat_penalty` 언급은 `ollamaProvider.ts`와 `ModelProvider.ts`의 타입 선언뿐). gemma4 계열의 반복 문제를 막으려는 것으로 추정되나 **확인 안 됨** |

수정안:
1. 기본값을 모델별로 분기합니다. Qwen 계열은 `repeat_penalty` 1.0(비활성) 또는 1.0~1.05, `repeat_last_n`은 Ollama 기본값에 맡깁니다.
2. gemma4는 기존 1.3을 유지하되, 아래 회귀 시험에서 영향이 없는지 확인한 뒤 조정합니다. 확인 전에는 gemma4 동작을 바꾸지 않습니다.
3. 설정을 노출합니다: `aerogravity.ollama.repeatPenalty`(number, 비우면 모델별 기본값), `aerogravity.ollama.repeatLastN`. 호출부는 이미 `options.repeatPenalty` 경로가 있으므로 설정 읽기만 추가하면 됩니다.
4. 코드에 값을 정한 이유를 주석으로 남깁니다.

수락 기준:
- 앱에서 Qwen 5과제(T05·T06·T08·T12·T14)가 평균 0.75 이상이고 HTTP 500이 0건.
- gemma4:26b와 gemma4:e4b에서 수정 전후 동일 과제 점수가 떨어지지 않음.

### 3.2 [중간] temperature 미지정

| 항목 | 내용 |
|---|---|
| 위치 | `ollamaProvider.ts`: `options.temperature !== undefined`일 때만 전송 |
| 현상 | 같은 과제도 실행마다 결과가 달라지고 퇴화에 빠질 확률이 올라감 (직접 호출은 temperature 0) |
| 근거 | 간접. 앱 사본(rp 1.0)과 API 재현(rp 1.0, temperature 미지정) 모두 T12가 0.50으로 동일. temperature를 단독으로 바꾼 실험은 **없음** |

수정안: 설정 `aerogravity.ollama.temperature`를 추가하고, 도구 호출 중심 흐름에서는 낮은 값(예: 0~0.3)을 기본으로 검토합니다. 기본값은 아래 실험 결과(4절 실험 B)를 보고 결정합니다. 모델 제작사 권장 샘플링이 따로 있으면 그것과 비교합니다.

### 3.3 [중간] thinking 기본값 off

| 항목 | 내용 |
|---|---|
| 위치 | `ollamaProvider.ts`의 `qwenThinkParam`, `package.json`의 `aerogravity.ollama.qwenThinking` (기본 off) |
| 현상 | 수리·논리 문제에서 오답(T06 7문항 중 4개 오답). 직접 호출은 medium thinking으로 만점 |
| 설정 이유 | 개발계획 기록상 긴 에이전트 프롬프트에서 "thinking만 하다 답변을 못 냄" 문제를 피하려고 off로 둠 |
| 중요한 주의 | thinking low를 측정한 결과(0.022)는 `repeat_penalty` 1.3 아래의 값이라 **thinking의 효과를 판단할 근거가 못 됨**. 1.0에서 다시 측정해야 함 |

수정안: `repeat_penalty`를 고친 뒤 off / low / medium을 같은 과제로 재측정합니다(4절 실험 C). thinking-only 종료("도구 호출을 만들지 못한 채 종료")가 다시 나오면 thinking 글자 상한(27b는 12,000자)과 함께 조정합니다.

### 3.4 [중간] 중단 후에도 Ollama 백엔드 생성이 계속됨

| 항목 | 내용 |
|---|---|
| 위치 | `AgentSession.ts`의 루프 감지·폭주 감지 중단 처리, `ollamaProvider.ts`의 스트림 처리 |
| 현상 | 앱이 퇴화 루프로 요청을 중단해도 Ollama가 수 분간 생성을 계속(T11 5분 50초). 다음 요청이 대기열에서 밀려 타임아웃·무효 결과(T07·T08) |
| 불확실한 점 | 코드 읽기상 스트림만 닫고 백엔드를 멈추지는 못하는 것으로 보였으나, `AbortController`가 HTTP 연결을 실제로 닫는지는 **실험으로 확인하지 않음** |

수정안: 중단 시 fetch의 `AbortController.abort()`로 연결을 끊는지 확인하고, 끊고도 Ollama가 생성을 이어가면 `/api/generate`(또는 `/api/chat`)에 `keep_alive: 0` 요청 등 서버 쪽 정리 방법을 검토합니다. 수정 후 "중단 직후 `ollama ps`와 서버 로그로 생성이 멈췄는지" 확인합니다.

### 3.5 [중간] 퇴화 감지가 정확 일치만 잡음

| 항목 | 내용 |
|---|---|
| 위치 | `AgentSession.ts`의 `hasRepetitionLoop` (주기 8~220자가 4회 이상 정확히 반복될 때만 감지) |
| 현상 | 동의어를 바꿔가며 나열하는 퇴화는 정확 일치가 아니라 감지되지 않고, 사용자는 오래 기다리게 됨 |

수정안: 고유 토큰 비율, 최근 N자의 압축률 등 근사 지표를 보조 감지로 추가합니다. 3.1을 고치면 발생 빈도가 크게 줄 것이므로 우선순위는 낮습니다.

### 3.6 [중간] Ollama 500(도구 호출 파싱 실패) 처리

| 항목 | 내용 |
|---|---|
| 현상 | 모델이 깨진 XML 도구 호출을 내면 Ollama가 500을 반환하고, 앱은 오류를 사용자에게 보이거나 폴백으로 넘어감 |
| 위치 | `ollamaProvider.ts`의 응답 오류 처리, `AgentSession.ts`의 오류 분기 |

수정안: 500 + 서버 메시지가 도구 호출 파싱 실패일 때 같은 요청을 1회 재시도하고(샘플링이 무작위이므로 성공 가능), 재시도도 실패하면 모델에 "도구 호출 형식 오류"를 알려 다시 쓰게 합니다. 오류 문구에 원인을 명시합니다.

### 3.7 [낮음] 문자열 인자 JSON 파싱 실패 시 빈 인자(`{}`)로 대체

| 항목 | 내용 |
|---|---|
| 위치 | `ollamaProvider.ts`: 도구 호출 인자가 문자열이고 `JSON.parse`가 실패하면 `{}` 사용 |
| 현상 | 빈 인자 도구 호출이 반복되고, `RepeatGuard`가 동일 호출로 보아 차단하다 3회 연속이면 중단 |

수정안: 실패를 `{}`로 숨기지 말고 도구 결과로 "인자 JSON 해석 실패, 다시 호출"을 모델에 돌려줍니다.

### 3.8 [낮음] 시스템 프롬프트와 매 턴 주입 컨텍스트

| 항목 | 내용 |
|---|---|
| 위치 | `ToolSpec.ts`의 시스템 프롬프트(약 6.9K자, 네이티브 모드 기준 재현값), `AgentPanelProvider.ts`의 규칙 파일·스킬 카탈로그 주입 |
| 현상 | "[0단계] 항상 먼저 `search_content`로 규칙 파일 찾기" 등 과제와 무관한 호출이 매번 발생(T08에서 `search_content("규칙 …")` 헛호출) |
| 실험 근거 | A/B에서 앱 프롬프트(rp 1.0)가 0.84이고, 프롬프트를 빼도(rp 1.3) 0점이라 **프롬프트 크기는 주된 원인이 아님**. 스킬 카탈로그와 규칙 파일(앱에서 약 +10K자)은 A/B에 포함하지 않았음 |

수정안: 규칙 파일 탐색을 "규칙 파일이 실제로 존재할 때만" 수행하도록 조건화하고, 불필요한 지시를 줄입니다. 효과가 작을 것이므로 3.1~3.3 이후에 합니다.

### 3.9 [낮음] 쓰기 가드와 승인 흐름

| 항목 | 내용 |
|---|---|
| 위치 | `WriteGuard.ts`(청크 목표 5000자, 하드 한도 6000자, 3회 연속 거부 시 중단), `FileTools.ts`(1,800자 이상 쓰기 승인) |
| 현상 | 이번 실험에서 5,473자 쓰기는 승인 후 정상 저장됨. 한도 때문에 실패한 사례는 확인하지 못함 |

수정안: 지금은 변경하지 않습니다. 벤치처럼 자동 실행 흐름에서는 승인 대기가 시간을 늘리므로, 측정용으로는 승인 정책을 명시하는 것으로 충분합니다.

---

## 4. 검증 실험 (수정 후 순서대로)

모든 실험은 같은 5과제(T05·T06·T08·T12·T14)로 시작하고, 개선이 확인되면 18과제로 넓힙니다. 도구는 이 저장소의 `scripts/`에 있습니다.

| 실험 | 변수 | 목적 |
|---|---|---|
| A | `repeat_penalty` 1.0 / 1.05 / 1.1 / 1.3 | 가장 좋은 값과 gemma4 영향 확인 |
| B | temperature 미지정 / 0 / 0.3 / 0.6 (A의 최적값 고정) | temperature의 단독 효과 |
| C | thinking off / low / medium (A·B 최적값 고정) | T06 격차와 "생각만 하다 종료" 재발 여부 |
| D | 최종 설정으로 18과제 전체 | 직접 호출 0.944와 비교 |
| E | 중단 시 백엔드 정지 확인 | 3.4 수정 검증 (`ollama ps`, 서버 로그) |

도구 사용법:
- API 재현(앱 없이, 빠름): `python3 scripts/ab_test.py T05 T08 T12 T14 T06` (조건은 스크립트 상단 `VARIANTS`를 수정). 앱의 시스템 프롬프트와 도구 스키마는 `scripts/data/aero_system_prompt.txt`, `aero_tools.json`에 추출돼 있음.
- 채점: `python3 scripts/grade.py <환경>/qwen38_27b/<과제>`.
- 실앱: `scripts/aero_open.sh`, `scripts/rec_next.sh`(환경 변수 `AERO_APP`, `AERO_ENV`, `AERO_TAG` 지원). 설치본과 같은 번들 ID를 쓰면 자동 조작이 원본으로 갈 수 있으므로 앱 사본은 번들 ID를 바꾸고 별도 `--user-data-dir`로 실행. 번들 이름(`CFBundleName`)은 바꾸면 Electron 헬퍼를 못 찾아 실행되지 않음.
- 알려진 조작 이슈: 새 창에서 에이전트 패널이 비어 보이면 보조 사이드바 토글을 껐다 켜면 렌더링됨. 에이전트 종료 판단은 Ollama 로그가 호출 종료 시에만 찍히므로 `aero_wait.py --quiet`를 충분히(40초 이상) 줘야 함.

수락 기준 (최종):
| 항목 | 기준 |
|---|---|
| 18과제 평균 | 0.85 이상 (직접 호출 0.944 대비) |
| HTTP 500 | 0건 |
| 의미 없는 단어 나열 루프 | 0건 |
| 중단 후 백엔드 생성 | 중단 10초 이내 정지 |
| gemma4:26b / e4b | 수정 전 대비 점수 하락 없음 |
| OpenRouter 경로 | 동작 변화 없음 |

---

## 5. 회귀 위험과 주의

| 위험 | 대응 |
|---|---|
| `repeat_penalty` 1.3이 gemma4의 반복 문제를 막고 있었을 수 있음 | 모델별로 분기해 Qwen만 먼저 바꾸고, gemma4는 실험 A에서 확인한 뒤에만 변경 |
| thinking을 올리면 "생각만 하다 종료"가 재발할 수 있음 | 3.3 실험 C에서 확인, 문제가 되면 thinking 글자 상한과 함께 조정 |
| temperature를 낮추면 도구 호출 반복(같은 호출 되풀이)이 늘 수 있음 | `RepeatGuard` 동작과 함께 실험 B에서 확인 |
| 사용자 설정 파일의 기존 값 | 새 설정은 "비우면 모델별 기본값"으로 두어 기존 사용자에게 영향 최소화 |
| 설치본 앱 | 개발 중 설치본을 직접 수정하지 말고 사본 또는 개발 빌드로 시험 |

---

## 6. 분석의 한계

- `repeat_penalty` 외 원인(temperature, thinking)은 코드와 정황 근거이며 단독 실험은 하지 않았습니다.
- 앱 사본 실험은 5과제 × 1회입니다. 나머지 13과제는 재측정하지 않았습니다.
- gemma4, Nemotron(OpenRouter 경로)에 대한 영향은 측정하지 않았습니다. `repeat_penalty`는 Ollama 경로에만 적용되므로 OpenRouter 경로는 영향이 없을 것으로 보이나 확인은 하지 않았습니다.
- 3.4(백엔드 정지), 3.6(500 처리)은 관찰된 증상과 코드 읽기에 근거하며 수정안의 효과는 검증 전입니다.
- 약 16~19K자 프롬프트 가운데 이번 A/B가 재현한 것은 시스템 프롬프트(약 6.9K자)와 도구 스키마이고, 스킬 카탈로그와 규칙 파일은 포함되지 않았습니다.

---

## 7. 개발 세션에 붙여넣을 지시문

```
Aerogravity 확장(extensions/aerogravity-agent)의 Qwen3.8:27b 성능 저하를 고친다.
근거 문서: /Volumes/AI_Model_Daehyun/BanchMark_sonnet5.5_Qwen3.8_27b/AEROGRAVITY_ANALYSIS_AND_FIX.md (먼저 전체를 읽을 것)

배경: 같은 모델이 직접 호출에서 0.944, 앱에서 0.056이었다. 앱의 repeat_penalty 기본값 1.3 한 값을 1.0으로 바꾼 사본이 5과제 평균 0.00 → 0.76이었다.

해야 할 일 (우선순위 순):
1. src/providers/ollamaProvider.ts: repeat_penalty / repeat_last_n 기본값을 모델별로 분기한다.
   Qwen 계열은 1.0(또는 1.0~1.05)으로 하고, gemma4는 지금 값을 유지한다.
   설정 aerogravity.ollama.repeatPenalty, aerogravity.ollama.repeatLastN, aerogravity.ollama.temperature 를 package.json에 추가하고
   비어 있으면 모델별 기본값을 쓴다. 값을 정한 이유를 주석으로 남긴다.
2. 중단 시 Ollama 백엔드 생성이 계속되는지 확인하고(AbortController가 연결을 닫는지), 계속되면 정리 방법을 구현한다.
3. Ollama 500(qwen tool call parsing failed)은 1회 재시도하고, 실패하면 원인을 명확히 안내한다.
4. 도구 인자 JSON 해석 실패를 {}로 숨기지 말고 모델에 오류로 돌려준다.
5. 문서의 4절 실험 A→E 순서로 효과를 검증하고 결과를 표로 보고한다.

지켜야 할 것:
- gemma4와 OpenRouter 경로의 동작은 회귀 시험 전에는 바꾸지 않는다.
- 설치본(/Applications/Aerogravity.app)을 직접 수정하지 않는다. 개발 빌드나 사본으로 시험한다.
- CHANGELOG.md와 Aerogravity_개발계획.md에 변경 이유와 결과를 기록한다.
- 커밋만 하고 push·배포는 내가 승인할 때까지 하지 않는다.
- 확인하지 않은 가설을 사실처럼 쓰지 않는다(특히 repeat_penalty 1.3의 도입 이유).
```
