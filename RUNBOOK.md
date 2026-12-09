# 실행 절차

## 0. 준비 (1회)
```bash
cd /Volumes/AI_Model_Daehyun/BanchMark_sonnet5.5_Qwen3.8_27b/scripts
python3 make_tasks.py          # tasks/ 생성 (이미 생성됨)
python3 env_snapshot.py        # PC·버전 기록
python3 make_reference.py && python3 grade.py reference/oracle   # 채점기 점검: 전부 1.00 이어야 함
```

## 실험 매트릭스
| 환경(env) | 모델 라벨 | 방식 | 하네스 |
|---|---|---|---|
| `claude-code` | sonnet55 | 수동 (이 Claude 데스크탑 Code) | 에이전트 |
| `aerogravity` | nemotron3, qwen38_27b | 수동 | 에이전트 |
| `headless-ollama` | qwen38_27b | 자동 | 텍스트만 |
| `headless-lmstudio` | qwen38_27b | 자동 (엔진 비교) | 텍스트만 |
| `headless-api` | nemotron3 | 자동 | 텍스트만 |
| `claude-cli` | sonnet55 | 자동 (`claude -p`) | 에이전트 (미검증) |

## A. 에이전트 환경 (Claude Code / aerogravity) — 수동
1. 작업 폴더 생성
   ```bash
   python3 prepare.py aerogravity qwen38_27b --reps 3
   ```
2. 과제×rep 마다: 새 세션을 열고 작업 폴더를 `runs/aerogravity/qwen38_27b/T01/rep1` 로 지정
3. 시작 직전 `python3 mark.py start <rep폴더>` → `prompt.md` 내용을 그대로 붙여넣기 (추가 설명 금지, 추가 질문에는 "알아서 판단" 으로 통일)
4. 끝나면 `python3 mark.py end <rep폴더> --tin <입력토큰> --tout <출력토큰> --turns <턴수> --note "메모"` (토큰은 UI에서 보이면 입력)
5. 에이전트가 `answer/` 에 파일을 만들었는지 확인 (없으면 응답에서 `### FILE:` 방식으로 받아 저장)

> Claude Code(sonnet55) 는 이 데스크탑 세션이 아니라 **과제당 새 세션**을 쓰고, 작업 폴더를 해당 rep 폴더로 한다. 모델이 Sonnet 5.5 인지 확인.

## B. 헤드리스 환경 — 자동
```bash
# Qwen (Ollama)  — think 레벨은 aerogravity 설정과 맞출 것
python3 run_headless.py --env headless-ollama --label qwen38_27b --backend ollama --model qwen3.8:27b-q4_K_M --reps 3 --think medium
# Qwen (LM Studio 엔진 비교)  — LM Studio 서버 시작 후, 모델 ID 는 LM Studio 에서 확인
python3 run_headless.py --env headless-lmstudio --label qwen38_27b --backend openai --base-url http://localhost:1234/v1 --model <ID> --reps 3
# Nemotron (API)  — 키는 환경변수로만 전달 (파일/채팅에 쓰지 말 것)
export OPENROUTER_API_KEY=...   # 제공자에 맞게
python3 run_headless.py --env headless-api --label nemotron3 --backend openai --base-url https://openrouter.ai/api/v1 --api-key-env OPENROUTER_API_KEY --model <모델ID> --reps 3
# Sonnet (claude -p, 에이전트형 · 구독 한도 소모)
python3 run_headless.py --env claude-cli --label sonnet55 --backend claude-cli --model claude-sonnet-5-5 --reps 3
```
- 일부 과제만: `--tasks T01,T06`  / 재실행: `--force`
- Qwen 출력은 길어 과제당 1~4분. 전체 11과제×3회 ≈ 1~2시간 (`caffeinate -d` 와 함께 실행 권장).

## C. 채점·집계
```bash
python3 grade.py            # 전체 rep 채점 → rep별 score.json
python3 aggregate.py        # results.csv + report.md
```
- T09(한국어 요약)는 자동 항목(형식·용어·숫자)만 채점. 품질은 `rubric.md` 로 별도 수동 평가(블라인드 권장).
- `reference/*`, `smoke/*` 는 점검용이므로 최종 보고서에서 제외하거나 `runs/` 에서 치운다.

## 주의
- 채점기는 모델이 쓴 코드를 **이 PC에서 실행**한다(타임아웃·`-I` 격리만 적용). 신뢰할 수 없는 환경이면 샌드박스에서 실행할 것.
- Free API는 속도·가용성이 변동한다 → `wall_s` 비교는 로컬/클라우드 간 직접 비교 대신 참고용으로만 해석.
