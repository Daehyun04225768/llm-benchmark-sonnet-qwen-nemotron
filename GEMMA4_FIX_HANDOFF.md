# Gemma4 수정안 (Aerogravity 개발 세션 전달용)

작성: 수성대학교 이대현 · 대상: `extensions/aerogravity-agent` (브랜치 `codex/consent-staged-rollout` 기준)
측정 도구: `scripts/aero_headless.cjs` + `scripts/aero_headless_run.py` (실제 에이전트 코드, vscode 스텁), 채점 `scripts/grade.py`

## 1. 결론

- Gemma4 26b가 앱 안에서 **thinking 켜진 채** 호출되어 18과제 평균 **0.556**.
- thinking만 끄면 **0.825** (직접호출 thinking off 0.763보다 높음).
- 필수 수정은 **1건**(Gemma4 thinking 제어). 나머지는 선택/후속.
- 최신 반영(2026-12-12): Qwen은 반대로 thinking을 **켜야** 직접 호출 수준이 되는 것으로 측정됨(헤드리스 18과제 off 0.889, medium 0.950). 두 모델이 같은 설정값을 공유하면 안 되므로 4-1에 **모델별 설정 분리**를 추가함(상세: `APP_VS_DIRECT_GAP_ANALYSIS.md`).

## 2. 측정 결과 (18과제, 과제당 1회)

| 조건 | 평균 |
|---|---|
| 직접호출 (temp 0, seed 42, num_ctx 32768), thinking 기본 | 0.444 |
| 직접호출, thinking off | 0.763 |
| 앱 구조 (현재 코드, thinking 켜짐, rp 1.3/256) | 0.556 |
| **앱 구조 + Gemma4 thinking off** | **0.825** |

과제별 (앱 현재 → 수정):

| 과제 | 현재 | 수정 | 과제 | 현재 | 수정 |
|---|---|---|---|---|---|
| T01 | 1 | 1 | T10 | 0 | 1 |
| T02 | 0 | 1 | T11 | 1 | 1 |
| T03 | 1 | 1 | T12 | 0 | 0.25 |
| T04 | 1 | 1 | T13 | 0 | 1 |
| T05 | 0 | 1 | T14 | 0 | 1 |
| T06 | 1 | 1 | T15 | 0 | 1 |
| T07 | 1 | 0.8 | T16 | 1 | 0 |
| T08 | 1 | 1 | T17 | 1 | 1 |
| T09 | 0 | 0.6 | T18 | 1 | 0.2 |

## 3. 원인

- `ollamaProvider.ts`의 `qwenThinkParam()`이 `/qwen/`만 대상 → Gemma4는 `think` 미지정 = Ollama 기본(켜짐).
- 현재 동작의 실패 유형:
  - T02/T05/T09/T12: 앱의 "끝없이 재검토" 폭주 차단이 작동 → 파일 없음 → 0점.
  - T13: "생각만 하다가…" 에러.
  - T10/T14: `write_file` 호출 없이 코드를 본문 텍스트로만 출력 → 파일 없음 → 0점.
  - T15: 산출물은 있으나 채점 0.
- 직접호출에서도 thinking 기본값은 11/18 과제가 토큰 예산(32k)을 thinking에 소진(빈 응답). 앱 쪽 실패와 같은 thinking 과다라는 점은 일치하나, 과제별 인과는 1회 측정이라 확정하지 않음(thinking off로 점수가 오른 것은 확인).

## 4. 수정안

### 4-1. (필수) Gemma4 thinking 기본 off

`src/providers/ollamaProvider.ts`

```ts
function qwenThinkParam(model: string): { think?: boolean | string } {
  if (!/qwen|gemma4/i.test(model)) return {};
  const level = vscode.workspace.getConfiguration('aerogravity').get<string>('ollama.qwenThinking', 'off');
  return { think: level === 'off' ? false : level };
}
```

- 검증에 쓴 변경은 위 한 줄(정규식 `qwen` → `qwen|gemma4`)뿐.
- 권장 정리: 함수/설정명을 모델 비종속으로 일반화(예: `ollama.thinking`), `package.json` 설명에 Gemma4 포함.
- **모델별 설정 분리 필요(신규)**: 이 함수는 설정 `ollama.qwenThinking` 하나를 모델에 공통 적용한다. Qwen은 medium이 유리(0.889 → 0.950, 시간 최대 약 3배)하므로 Qwen 기본을 올리면 정규식을 넓힌 Gemma4에도 같은 값이 전달된다. Gemma4는 off 고정이 필요하므로 모델별 설정(예: `ollama.thinking.qwen`, `ollama.thinking.gemma4`) 또는 모델별 기본값 맵으로 분리할 것. 제안 형태(미측정, 구조만 제시):

```ts
const THINK_DEFAULT: Record<string, boolean | string> = { qwen: 'off', gemma4: 'off' }; // Qwen은 'medium' 후보
```

- 주의: Gemma4가 `"low"|"medium"|"xhigh"` 문자열 `think`를 지원하는지는 **미검증**. Gemma4는 `true/false`만 보내는 방식이 안전.
- 이 수정은 Gemma4 thinking을 쓰는 다른 경로(요약 등)에도 영향 → 요약 품질 회귀 확인 필요.

### 4-2. (선택) 후속 후보 — 모두 미검증

| 항목 | 증상 | 후보 |
|---|---|---|
| T16 0.0 | thinking off인데도 "생각만 하다가…" 에러 | 재현 반복 후 원인 확인(단발일 수 있음) |
| T12 0.25 / T18 0.2 / T09 0.6 | 로직·SQL 정확도 | 모델 한계 가능, 재측정으로 편차 확인 |
| repeat_penalty 1.3/256 | Gemma4에 계속 적용 중. Qwen에서는 이 값이 해로움이 확인됨 | Gemma4에서 1.0 A/B 후 결정 |
| 텍스트로만 코드 출력 | T10/T14 | thinking off 측정에서 두 과제 모두 1.0이 됨(1회 측정, 재발 시 프롬프트 보강) |

## 5. 검증 절차 (개발 세션에서 재현)

```bash
# 컴파일본(수정 적용) 지정해서 Gemma4 18과제
python3 scripts/aero_headless_run.py --env aerogravity-headless-gthink --label gemma4_26b \
  --model gemma4:26b --order ollama --tasks all --out <수정본 out 디렉터리의 절대 경로>
python3 scripts/grade.py aerogravity-headless-gthink   # 채점
```

- 기대: 평균 0.8 전후, T02/T05/T10/T13/T14/T15가 1.0.
- 회귀 확인: Qwen(헤드리스 18과제 thinking off 0.889 기준, GUI 0.760은 측정 방식이 달라 직접 비교 불가), 일반 대화/요약에서 Gemma4 응답 품질.

## 6. 한계

- 과제당 1회 측정 → 편차 있음(특히 T09/T12/T16/T18). 확정 전 2~3회 반복 권장.
- 헤드리스 실행기는 실제 에이전트 코드를 쓰지만 UI 승인창·웹뷰는 거치지 않음. Qwen 검증에서 GUI 대비 절대 점수 ±0.2 차이 → 상대 비교용.
- 위 수정은 복사본(`patched/aero-headless-gthink`)에서만 적용·측정. Aerogravity 원본 소스와 설치 앱은 수정하지 않음.
- 헤드리스 승인 콜백은 요약 문구 정규식에 의존하고 rep 경계를 코드로 강제하지 않음(Codex 검토 지적, 미수정). 측정값에는 영향이 없었으나 재현 시 유의.
- 모델 샘플링: 앱은 temperature 미지정(모델 기본), 직접호출은 temp 0 → 조건 차이 존재.

## 7. 참고

- 격차 원인 분석과 Qwen thinking 결과: `APP_VS_DIRECT_GAP_ANALYSIS.md`.
- Qwen 수정(repeat_penalty 1.0): `AEROGRAVITY_ANALYSIS_AND_FIX.md`, `FINAL_REPORT.md` 7-4.
- 원자료: `runs/aerogravity-headless/gemma4_26b`(현재), `runs/aerogravity-headless-gthink/gemma4_26b`(수정), `runs/headless-ollama{,-off}/gemma4_26b`(직접호출). `runs/`는 gitignore.
