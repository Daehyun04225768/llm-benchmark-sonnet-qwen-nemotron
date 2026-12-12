# Aerogravity 반영 인수인계 (수정 → 테스트 → git → aerogravity.app 버전 업)

작성 2026-12-12 · 대상: Aerogravity 개발 세션 · 이 저장소에서는 Aerogravity 원본·설치 앱을 수정하지 않았음
근거: `APP_VS_DIRECT_GAP_ANALYSIS.md`, `GEMMA4_FIX_HANDOFF.md`, Codex 자문(`M-next-steps`, PASS_WITH_FOLLOWUPS)

## 1. 판단
- 이 기본값 변경 작업은 Aerogravity 코드 수정이므로 **이 저장소가 아니라 개발 세션에서** 수행.
- 현재 **치명적(출시 차단) 문제는 확인되지 않음**. 아래는 개선 항목이며 개발 세션에서 수정·시험 후 반영.
- 단, Aerogravity 쪽 `250544c`(Qwen `repeat_penalty` 수정)는 2026-12-10 인수인계 기준 **로컬 커밋·미푸시** → 시작 전 `git status`/`git log origin/…`로 현재 상태 확인.

## 2. 수정 항목 (우선순위순)

| # | 항목 | 내용 | 근거 | 필수 |
|---|---|---|---|---|
| 1 | Gemma4 thinking 기본 off | `ollamaProvider.ts`의 `qwenThinkParam()`이 `qwen`만 대상 → Gemma4는 `think` 미지정(켜짐)으로 호출. Gemma4에 `think:false` 전송 | 앱 구조 18과제 0.556 → 0.825(복사본 측정, 1회) | 권장(필수에 가까움) |
| 2 | 모델별 thinking 설정 분리 | 설정 `ollama.qwenThinking` 하나를 공유하면 Qwen 기본을 올릴 때 Gemma4에도 전달됨. `ollama.thinking.qwen`/`gemma4` 또는 모델별 기본값 맵으로 분리. Gemma4는 `true/false`만(문자열 레벨 지원 미검증) | `GEMMA4_FIX_HANDOFF.md` 4-1 | 1과 함께 |
| 3 | **Qwen thinking 기본값을 medium으로** | 시험 목적(앱 구조를 직접 호출 이상으로)에 맞춰 Qwen 기본 `off` → `medium`, off는 설정으로 선택. 헤드리스 18과제 off 0.889 → medium 0.950(+0.06, 직접 호출 0.944 수준). **비용: 시간 최대 약 3배**(과제당 off 34~348 s, medium 42~964 s, T12 964 s). 과제별 방향이 갈림(T05는 medium 0.10, off 1.00). 1회 측정이므로 개발 세션에서 반복 측정으로 확인 후 확정 | `APP_VS_DIRECT_GAP_ANALYSIS.md` 3.5절 | 예(2와 함께, 같은 코드 영역) |
| 4 | 설정 설명 갱신 | `package.json` 설명에 Gemma4 포함, 모델별 권장값(Gemma4 off / Qwen medium 기본·off 선택, medium은 느리다는 안내 포함) 명시 | | 1·2와 함께 |
| 5 | `repeat_penalty` Gemma4 1.0 A/B | 현재 Gemma4에 1.3/256 적용 중. 효과 미검증 | 격차 분석 7절 | 아니오(후속) |
| 6 | 반복 호출 차단(RepeatGuard) | Qwen T15에서 검증용 재호출이 차단돼 점수 하락 사례. 완화 여부는 별도 검토 | 격차 분석 3.2절 | 아니오(후속) |

## 3. 테스트 (반영 전)
1. `tsc --noEmit` 통과.
2. 요청 본문 확인: Gemma4 → `think:false`, Qwen → 설정값(기본 medium, off로 바꾸면 `false`), 그 외 모델 → `think` 미전송. Qwen 기본 변경이 Gemma4에 전달되지 않는지 반드시 확인. (단위 수준 확인 + 가능하면 Ollama 로그)
3. **Qwen 확인(thinking medium 기본)**: 헤드리스 18과제 평균 0.95 근처(허용 하한 0.889), 과제당 시간(대부분 100~350 s, 최대 약 16분)과 타임아웃 여부 기록. 반복 2~3회로 T05(medium 0.10)·T07·T16·T18의 변동 확인. off로 바꿨을 때 0.889 근처로 돌아오는지도 확인(이 저장소 `scripts/aero_headless_run.py`, 수정본 `out` 디렉터리 **절대 경로**를 `--out`으로). GUI 점수(0.760)와 직접 비교 금지(측정 방식 차이 약 0.13).
4. Gemma4 18과제: 기대 0.8 전후, T02/T05/T10/T13/T14/T15가 1.0 (`GEMMA4_FIX_HANDOFF.md` 5절 명령). 편차 있어 2~3회 반복 권장.
5. API 모델(Sonnet, Nemotron) 영향 없음 확인(`think` 미전송이므로 요청 동일해야 함).
6. 실제 GUI에서 Gemma4·Qwen 각 2~3과제 스모크(승인창 포함). 대화/요약 품질 회귀 확인.
7. Codex 수동 검증(`codex-review-bridge`) 1회 → PASS 확인.

## 4. git → 앱 버전 업 (`Aerogravity_릴리스_배포_가이드.md` 따름)
1. `CHANGELOG.md` `[미출시]`에 변경·실측·알려진 한계 기록(Gemma4 thinking off 0.556 → 0.825 복사본 측정, Qwen 기본 medium 0.889 → 0.950과 시간 최대 약 3배, 모두 1회 측정, 한계 포함).
2. 앱 표시 버전 결정: 현재 최신 기록 `0.1.4-alpha`. 올릴 경우 **빌드 전에** `extensions/aerogravity-agent/package.json`의 `appVersion`을 올리고 커밋(예: `0.1.5-alpha`, 사용자 결정).
3. 커밋·푸시(사용자 승인 후) → CI 확인 → macOS/Windows 빌드 → 산출물 검증.
4. `release_to_r2.py` dry-run → 업로드(`--app-version <버전>`) → 업로드 검증 → `config.js`(`APP_VERSION`) 검토·커밋·푸시 → Pages 배포·다운로드 링크·새 앱 실행 확인.
5. **맨 마지막**에 `scripts/make_latest_json.py --version <버전> --notes "…"`로 `latest.json` 게시(이 시점부터 사용자 알림 시작).
6. 구버전 R2 정리는 모든 확인 후.

## 5. 이 저장소에서 남은 미해결 사항 (Aerogravity 반영과 별개)
- 헤드리스 승인 콜백이 요약 문구 정규식에 의존, rep 경계 코드 강제 없음(Codex P1). `--out` 상대 경로 처리(P2). 다음 헤드리스 실행 전에 고칠 것.
- 모든 점수는 과제당 1회 측정. 결정 전 반복 측정 권장.
