"""
스테이지 배치  —  [내 구현]

좌표계: 실습 코드와 같이 "물리 좌표는 y가 위로 증가", 화면에 그릴 때만 뒤집는다.
화면 크기 1000 x 700 기준.

스테이지마다 돌려주는 값
    planets   : 중력을 만드는 행성들 (움직이지 않는 원)
    obstacles : 중력은 없고 부딪히기만 하는 고정 물체 (스테이지 3의 경사판)
    start     : 공 출발 위치,  hole : 홀 위치(행성 표면),  hole_planet : 홀이 있는 행성

스테이지 1. 한 행성   — 착지 후 표면을 따라 구르다 멈춤 (마찰 끄면 영원히 미끄러짐)
스테이지 2. 두 행성   — 중력으로 휘는 궤도로 작은 행성에 착지 → 구름
스테이지 3. 경사판    — 얼음판(μ≈0)에서는 회전 없이 미끄러지고, 거친 판(μ 큼)에 닿는 순간
                        마찰이 회전을 걸어 '미끄럼 → 구름'으로 바뀐다
"""
import math
from components.vector import Vector2D
from engine.body import Circle, Rectangle
from engine.gravity import Planet

BALL_RADIUS = 8


def surface_point(planet: Planet, angle_deg: float, height: float = 0) -> Vector2D:
    """행성 중심에서 angle_deg 방향(0도=오른쪽, 90도=위)으로 표면 + height 위치."""
    a = math.radians(angle_deg)
    d = planet.radius + height
    return Vector2D(planet.center.x + d * math.cos(a), planet.center.y + d * math.sin(a))


def make_board(x1, y1, x2, y2, thickness, mu_s, mu_k, kind):
    """(x1,y1)→(x2,y2)를 윗면으로 하는 고정된 판(사각형). 판마다 마찰계수가 다르다."""
    length = math.hypot(x2 - x1, y2 - y1)
    angle = math.atan2(y2 - y1, x2 - x1)
    # 윗면 가운데에서 두께 절반만큼 '아래(판의 법선 반대)'로 내린 곳이 판의 중심
    nx, ny = -math.sin(angle), math.cos(angle)
    cx = (x1 + x2) / 2 - nx * thickness / 2
    cy = (y1 + y2) / 2 - ny * thickness / 2
    board = Rectangle(cx, cy, length, thickness, bounce=0.3, name=kind, is_static=True)
    board.angle = angle
    board.static_friction = mu_s
    board.dynamic_friction = mu_k
    board.kind = kind              # 그리기 색 구분용: "ice" / "rough"
    return board


def stage_1():
    """큰 행성 하나. 공은 꼭대기에서 출발, 홀은 정반대(맨 아래)."""
    planet = Planet(500, 350, radius=150, surface_gravity=400, bounce=0.5)
    return {
        "name": "1. 한 행성",
        "planets": [planet],
        "obstacles": [],
        "start": surface_point(planet, 90, BALL_RADIUS),   # 꼭대기 표면 위
        "hole": surface_point(planet, 270),                # 맨 아래 표면
        "hole_planet": planet,
    }


def stage_2():
    """두 행성. 왼쪽 큰 행성에서 쳐서 오른쪽 작은 행성의 홀로."""
    big = Planet(250, 300, radius=120, surface_gravity=380, bounce=0.5)
    small = Planet(760, 400, radius=80, surface_gravity=320, bounce=0.5)
    return {
        "name": "2. 두 행성",
        "planets": [big, small],
        "obstacles": [],
        "start": surface_point(big, 60, BALL_RADIUS),
        "hole": surface_point(small, 20),
        "hole_planet": small,
    }


def stage_3():
    """행성 위에 떠 있는 경사판 두 장: 왼쪽은 얼음(미끄러움), 오른쪽은 거친 판."""
    planet = Planet(500, 120, radius=170, surface_gravity=400, bounce=0.5)
    # 왼쪽 위에서 오른쪽 아래로 내려가는 경사 (얼음 → 거친 판이 이어짐)
    ice = make_board(250, 470, 500, 430, 14, mu_s=0.02, mu_k=0.01, kind="ice")
    rough = make_board(500, 430, 700, 398, 14, mu_s=0.9, mu_k=0.7, kind="rough")
    return {
        "name": "3. 경사판 (얼음 → 거친 판)",
        "planets": [planet],
        "obstacles": [ice, rough],
        "start": Vector2D(270, 470 - 3 + BALL_RADIUS),
        "hole": surface_point(planet, 25),
        "hole_planet": planet,
    }


STAGES = [stage_1, stage_2, stage_3]


def make_ball(position: Vector2D) -> Circle:
    ball = Circle(position.x, position.y, radius=BALL_RADIUS, mass=1, bounce=0.5, name="Ball")
    ball.held = True          # True인 동안은 물리 계산에서 빠진다 (발사 전 티 위에 올려둔 상태)
    return ball
