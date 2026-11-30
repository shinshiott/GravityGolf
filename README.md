# Gravity Golf

행성 중력으로 휘어 치는 우주 골프 + 물리 엔진 기능: 마찰 충격량과 구름(스핀).
(경희대 SWCON211 게임프로그래밍입문 텀프로젝트)

## 실행
- `run_game.bat` 더블클릭 (pygame이 없으면 자동 설치)
- 또는 이 폴더에서 `python main.py`

## 조작
- 마우스 드래그: 당겼다 놓아 발사 (공이 멈췄을 때만)
- `F`: 마찰 켜기/끄기 (끄면 수업 모델 — 공이 멈추지 않고 영원히 미끄러짐)
- `1`~`6`: 스테이지 선택, `N`·클릭: 홀인 후 다음 스테이지, `R`: 다시 시작, `M`: 효과음 켜기/끄기, `ESC`: 타이틀로(타이틀에서는 종료)
- 타이틀 화면에서 스테이지 선택 → 스테이지마다 PAR, 클리어하면 결과(버디·파…), 6개를 끝내면 스코어카드

## 규칙
- 홀 바로 위에서 공이 느리거나(90 px/s 미만) 위에서 컵에 바로 떨어지면(표면 방향 속도 140 px/s 미만) 홀인. 표면을 따라 빠르게 지나가면 실패
- 화면 밖으로 나가면 벌타 +1, 직전 샷 위치에서 다시
- 스테이지 6개: 1 첫 홀 / 2 달까지 / 3 얼음과 모래 / 4 소행성대 / 5 슬링샷 / 6 은하 투어
- 행성 표면 재질 = 마찰계수: 잔디 0.5, 얼음 0.05, 모래 0.9, 암석 0.5. 점선 원 = 중력권(그 밖은 중력 0)

## 실험 · 제출물
- `python experiment.py` → `results/` 에 조건 A~D 표(`experiment_table.md`)와 그래프 2개
- `tools/record_demo.py` → 실행 영상 자동 녹화 (ffmpeg 필요) → `submission/GravityGolf_demo.mp4`
- `make_submission.bat` 더블클릭 → exe 빌드(PyInstaller) + 제출용 zip(`GravityGolf_2018102200.zip`)

## 폴더 구조
| 경로 | 내용 | 출처 |
|---|---|---|
| `components/vector.py` | 2D 벡터 | Practice 05 그대로 |
| `engine/body.py` | 강체(원·사각형·다각형), 질량, 관성 모멘트 | Practice 05 + 마찰계수·멈춤 상태 추가 |
| `engine/collision.py` | SAT 충돌 판정 + 법선 충격량 응답 | Practice 05 + 마찰 연결 3곳(`[내 추가]` 주석) |
| `engine/friction.py` | **마찰 충격량(쿨롱) · 스핀과 구름 · 멈춤 처리** | **내 기여 (수업에 없는 내용)** |
| `engine/gravity.py` | 행성 중심 방향 중력 | 내 구현 |
| `engine/world.py` | 한 프레임 진행 | Practice 05 scene.py + 수정 |
| `game/main.py` | 화면·입력·골프 규칙 | 내 구현 |
| `game/stages.py` | 스테이지 1~3 배치 (경사판 포함) | 내 구현 |
| `game/rules.py` | 홀인 판정 | 내 구현 |
| `game/visuals.py` | 배경·행성 음영·공·깃발·입자 효과 등 그리기 (물리와 무관) | 내 구현 |
| `game/sound.py` | 코드로 만든 효과음 (파일 없음) | 내 구현 |
| `experiment.py` | 조건 A~D 비교 실험 → 표·그래프 | 내 구현 |
| `tools/record_demo.py` | 실행 영상 자동 녹화 | 보조 도구 |

## 실습 코드에서 고친 점
1. 중력에 질량을 곱하던 것 → 가속도만 더함 (`engine/gravity.py`, `engine/world.py`)
2. 매 프레임 `Clock()`을 새로 만들어 FPS 제한이 안 걸리던 것 → 시계 하나, 화면 60FPS × 물리 6회 = dt 1/360초 고정 (`game/main.py`)
