"""
스테이지 배치  —  [내 구현]

좌표계: 실습 코드와 같이 "물리 좌표는 y가 위로 증가", 화면에 그릴 때만 뒤집는다. 화면 1000 x 700.
모든 행성은 화면 안에 통째로 들어오게 놓는다 (공이 화면 밖에서 멈춰 못 치는 일이 없도록).

스테이지마다 돌려주는 값
    planets   : 중력을 만드는 행성들 (움직이지 않는 원, 행성마다 중력권·표면 재질이 있다)
    obstacles : 중력은 없고 부딪히기만 하는 소행성(고정된 다각형)
    start, hole, hole_planet, par, name

표면 재질 = 마찰계수 (이 프로젝트의 핵심 기능 '마찰'을 스테이지 요소로 쓴다)
    공과 행성의 μ는 곱의 제곱근으로 합쳐진다(engine/friction.py combine_friction).
    공은 μs 0.5 / μk 0.35 이므로, 행성 값은 "원하는 합성값^2 / 공의 값" 으로 넣는다.
        잔디  : 합성 0.5 / 0.35  (기본)
        얼음  : 합성 0.05 / 0.03 → 회전이 거의 안 걸려 오래 미끄러진다
        모래  : 합성 0.9 / 0.7   → 착지하자마자 붙잡혀 금방 구르고 멈춘다
        암석달: 합성 0.5 / 0.35, 작고 중력이 약하다
"""
import math
import random

from components.vector import Vector2D
from engine.body import Circle, Polygon
from engine.gravity import Planet

BALL_RADIUS = 8
BALL_MU = (0.5, 0.35)

MATERIALS = {
    #  이름      합성 μs, μk    화면 표시
    "grass": ((0.5, 0.35), "잔디"),
    "ice":   ((0.05, 0.03), "얼음"),
    "sand":  ((0.9, 0.7), "모래"),
    "rock":  ((0.5, 0.35), "암석"),
}


def make_planet(x, y, radius, gravity, material="grass", field=2.3):
    p = Planet(x, y, radius=radius, surface_gravity=gravity, bounce=0.5, field=field, material=material)
    (ms, mk), _ = MATERIALS[material]
    p.static_friction = ms * ms / BALL_MU[0]
    p.dynamic_friction = mk * mk / BALL_MU[1]
    p.mu_label = f"{MATERIALS[material][1]} μ {ms}"
    return p


def make_asteroid(x, y, size, seed):
    """소행성: 중력 없는 고정 다각형. 볼록해야 SAT 충돌 판정이 맞으므로 반지름 흔들림을 작게 둔다."""
    rnd = random.Random(seed)
    n = 7
    pts = []
    for k in range(n):
        a = k / n * math.tau + rnd.uniform(-0.12, 0.12)
        r = size * rnd.uniform(0.9, 1.0)
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    rock = Polygon(x, y, pts, bounce=0.6, name="Asteroid", is_static=True)
    rock.angle = rnd.uniform(0, math.tau)
    rock.kind = "asteroid"
    return rock


def surface_point(planet, angle_deg, height=0):
    """행성 중심에서 angle_deg 방향(0도=오른쪽, 90도=위)으로 표면 + height 위치."""
    a = math.radians(angle_deg)
    d = planet.radius + height
    return Vector2D(planet.center.x + d * math.cos(a), planet.center.y + d * math.sin(a))


def stage(name, par, planets, start, hole, obstacles=()):
    sp, sa = start
    hp, ha = hole
    return {
        "name": name, "par": par, "planets": planets, "obstacles": list(obstacles),
        "start": surface_point(planets[sp], sa, BALL_RADIUS),
        "hole": surface_point(planets[hp], ha), "hole_planet": planets[hp],
    }


def stage_1():
    """첫 홀: 큰 잔디 행성 하나. 꼭대기에서 출발, 홀은 정반대. (experiment.py가 이 스테이지를 쓴다)"""
    p = make_planet(500, 350, 150, 400, "grass", field=2.4)
    return stage("1. 첫 홀", 2, [p], (0, 90), (0, 270))


def stage_2():
    """달까지: 중력권 사이 빈 우주를 직선으로 건너 작은 달에 착지"""
    home = make_planet(250, 320, 110, 380, "grass", field=2.1)
    moon = make_planet(770, 420, 70, 360, "rock", field=3.0)
    return stage("2. 달까지", 3, [home, moon], (0, 60), (1, 100))


def stage_3():
    """얼음과 모래: 얼음 행성에선 공이 멈추지 않고 미끄러지고, 모래 행성은 공을 바로 붙잡는다"""
    ice = make_planet(270, 300, 125, 380, "ice", field=2.0)
    sand = make_planet(760, 330, 90, 380, "sand", field=2.3)
    return stage("3. 얼음과 모래", 3, [ice, sand], (0, 80), (1, 140))


def stage_4():
    """소행성대: 중력 없는 소행성 사이로 쳐서 건너편 행성에"""
    home = make_planet(190, 230, 100, 380, "grass", field=2.0)
    target = make_planet(810, 450, 80, 380, "sand", field=2.8)
    rocks = [make_asteroid(470, 360, 34, 1), make_asteroid(575, 245, 28, 2),
             make_asteroid(420, 535, 26, 3), make_asteroid(640, 470, 30, 4), make_asteroid(330, 430, 22, 5)]
    return stage("4. 소행성대", 3, [home, target], (0, 70), (1, 160), rocks)


def stage_5():
    """슬링샷: 가운데 큰 행성의 중력권을 돌아, 그 뒤에 숨은 홀로"""
    left = make_planet(130, 360, 65, 320, "rock", field=2.2)
    mid = make_planet(500, 350, 125, 420, "grass", field=1.9)
    right = make_planet(860, 350, 70, 380, "sand", field=2.9)
    return stage("5. 슬링샷", 4, [left, mid, right], (0, 90), (2, 20))


def stage_6():
    """은하 투어: 얼음·모래·잔디·암석달 + 소행성을 모두 지나 작은 달의 홀로"""
    start = make_planet(170, 500, 60, 340, "ice", field=2.2)
    sand = make_planet(430, 220, 85, 380, "sand", field=2.0)
    big = make_planet(720, 470, 100, 400, "grass", field=1.9)
    moon = make_planet(890, 170, 48, 300, "rock", field=2.4)
    rocks = [make_asteroid(310, 380, 28, 6), make_asteroid(600, 290, 24, 7), make_asteroid(560, 610, 22, 8)]
    return stage("6. 은하 투어", 4, [start, sand, big, moon], (0, 60), (3, 150), rocks)


STAGES = [stage_1, stage_2, stage_3, stage_4, stage_5, stage_6]


def make_ball(position: Vector2D) -> Circle:
    ball = Circle(position.x, position.y, radius=BALL_RADIUS, mass=1, bounce=0.5, name="Ball")
    ball.held = True          # True인 동안은 물리 계산에서 빠진다 (발사 전 티 위에 올려둔 상태)
    return ball
