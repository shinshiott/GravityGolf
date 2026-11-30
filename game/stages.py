"""
스테이지 배치  —  [내 구현]

좌표계: 실습 코드와 같이 "물리 좌표는 y가 위로 증가", 화면에 그릴 때만 뒤집는다.
화면 크기 1000 x 700 기준.

세션 1에는 스테이지 1(큰 행성 하나)만 있다. 스테이지 2~3은 세션 3에서 추가한다.
"""
import math
from components.vector import Vector2D
from engine.body import Circle
from engine.gravity import Planet

BALL_RADIUS = 8


def surface_point(planet: Planet, angle_deg: float, height: float = 0) -> Vector2D:
    """행성 중심에서 angle_deg 방향(0도=오른쪽, 90도=위)으로 표면 + height 위치."""
    a = math.radians(angle_deg)
    d = planet.radius + height
    return Vector2D(planet.center.x + d * math.cos(a), planet.center.y + d * math.sin(a))


def stage_1():
    """큰 행성 하나. 공은 꼭대기에서 출발, 홀은 정반대(맨 아래)."""
    planet = Planet(500, 350, radius=150, surface_gravity=400, bounce=0.5)
    start = surface_point(planet, 90, BALL_RADIUS)        # 꼭대기 표면 위
    hole = surface_point(planet, 270)                     # 맨 아래 표면
    return {
        "name": "1. 한 행성",
        "planets": [planet],
        "start": start,
        "hole": hole,
        "hole_planet": planet,
    }


STAGES = [stage_1]


def make_ball(position: Vector2D) -> Circle:
    ball = Circle(position.x, position.y, radius=BALL_RADIUS, mass=1, bounce=0.5, name="Ball")
    ball.held = True          # True인 동안은 물리 계산에서 빠진다 (발사 전 티 위에 올려둔 상태)
    return ball
