# Gravity Golf

행성 중력으로 휘어 치는 우주 골프 + 물리 엔진 기능: 마찰 충격량과 구름(스핀).
(경희대 SWCON211 게임프로그래밍입문 텀프로젝트)

## 실행
- `run_game.bat` 더블클릭 (pygame이 없으면 자동 설치)
- 또는 이 폴더에서 `python main.py`

## 조작
- 마우스 드래그: 당겼다 놓아 발사 (공이 멈췄을 때만)
- `F`: 마찰 켜기/끄기 (끄면 수업 모델 — 공이 멈추지 않고 영원히 미끄러짐)
- `R`: 다시 시작, `ESC`: 종료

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
| `game/stages.py` | 스테이지 배치 | 내 구현 |
| `reference/practice05_original/` | 수업 실습 정답 코드 원본 (비교용, 실행에 안 씀) | Practice 05 |

## 실습 코드에서 고친 점
1. 중력에 질량을 곱하던 것 → 가속도만 더함 (`engine/gravity.py`, `engine/world.py`)
2. 매 프레임 `Clock()`을 새로 만들어 FPS 제한이 안 걸리던 것 → 시계 하나, 화면 60FPS × 물리 6회 = dt 1/360초 고정 (`game/main.py`)
