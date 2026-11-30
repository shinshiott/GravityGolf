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
        잔디  : 합성 0.5 / 0.35, 반발 0.45, 구름 저항 0.15 (기본)
        얼음  : 합성 0.1 / 0.08, 반발 0.55, 구름 저항 0.06 → 회전이 안 걸려 멀리 미끄러진다
        모래  : 합성 0.9 / 0.7, 반발 0.1, 구름 저항 0.9   → 털썩 떨어져 바로 멈춘다
        암석  : 합성 0.5 / 0.35, 반발 0.7                  → 통통 튄다
"""
import math
import random

from components.vector import Vector2D
from engine.body import Circle, Polygon
from engine.gravity import Planet

BALL_RADIUS = 8
BALL_MU = (0.5, 0.35)

MATERIALS = {
    #  이름      합성 μs, μk     반발   구름 저항   화면 표시
    "grass": ((0.5, 0.35),   0.45,  0.15,      "잔디"),
    "ice":   ((0.1, 0.08),   0.55,  0.06,      "얼음"),
    "sand":  ((0.9, 0.7),    0.10,  0.9,       "모래"),
    "rock":  ((0.5, 0.35),   0.70,  0.15,      "암석"),
}


def make_planet(x, y, radius, material="grass"):
    """행성 크기 = 힘: 표면 중력과 중력권 크기를 반지름 하나로 정한다 (클수록 세고 넓다).
         표면 중력 g = 1.5 R + 60      (R 100 → 210 px/s^2)
         중력권 반지름 = 2 R + 50       (R 100 → 250 px)
    공의 반발계수는 0으로 두므로(make_ball) 튀는 정도는 행성 재질의 반발계수가 정한다
    (실습 collision.py 가 두 물체 중 큰 값을 쓰기 때문)."""
    (ms, mk), bounce, rolling, name = MATERIALS[material]
    p = Planet(x, y, radius=radius, surface_gravity=1.5 * radius + 60, bounce=bounce,
               material=material, field_radius=2 * radius + 50)
    p.static_friction = ms * ms / BALL_MU[0]
    p.dynamic_friction = mk * mk / BALL_MU[1]
    p.rolling_resistance = rolling
    p.mu_label = f"{name} μ {ms}"
    return p


def make_asteroid(x, y, size, seed, bounce=0.6):
    """소행성: 중력 없는 고정 다각형. 볼록해야 SAT 충돌 판정이 맞으므로 반지름 흔들림을 작게 둔다."""
    rnd = random.Random(seed)
    n = 7
    pts = []
    for k in range(n):
        a = k / n * math.tau + rnd.uniform(-0.12, 0.12)
        r = size * rnd.uniform(0.9, 1.0)
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    rock = Polygon(x, y, pts, bounce=bounce, name="Asteroid", is_static=True)
    rock.angle = rnd.uniform(0, math.tau)
    rock.kind = "asteroid"
    return rock


def surface_point(planet, angle_deg, height=0):
    """행성 중심에서 angle_deg 방향(0도=오른쪽, 90도=위)으로 표면 + height 위치."""
    a = math.radians(angle_deg)
    d = planet.radius + height
    return Vector2D(planet.center.x + d * math.cos(a), planet.center.y + d * math.sin(a))


def stage(name, par, planets, start, hole, obstacles=(), tip=""):
    sp, sa = start
    hp, ha = hole
    return {
        "name": name, "par": par, "tip": tip, "planets": planets, "obstacles": list(obstacles),
        "start": surface_point(planets[sp], sa, BALL_RADIUS),
        "hole": surface_point(planets[hp], ha), "hole_planet": planets[hp],
    }


def stage_1():
    """첫 홀: 큰 잔디 행성 하나. 꼭대기에서 출발, 홀은 정반대. (experiment.py가 이 스테이지를 쓴다)"""
    p = make_planet(500, 350, 150, "grass")
    return stage("1. 첫 홀", 2, [p], (0, 90), (0, 270),
                 tip="공이 멈춰야 다음 샷 · F로 마찰을 끄면 수업 모델 — 공이 영원히 멈추지 않는다")


def stage_2():
    """달까지: 중력권 사이 빈 우주를 직선으로 건너 작은 달에 착지"""
    home = make_planet(250, 320, 110, "grass")
    moon = make_planet(770, 420, 70, "rock")
    return stage("2. 달까지", 3, [home, moon], (0, 60), (1, 100),
                 tip="점선 원 = 중력권 · 밖에서는 직진, 안에 들어오면 휘고 느려진다")


def stage_3():
    """얼음과 모래: 잔디 → 모래 → 얼음을 차례로 건너며 세 표면의 마찰을 모두 겪는다.
    모래는 착지한 공을 바로 붙잡아 디딤돌이 되고, 얼음은 마찰이 작아 빠르면 홀을 미끄러져 지나친다."""
    home = make_planet(140, 350, 60, "grass")
    sand = make_planet(450, 330, 80, "sand")
    ice = make_planet(800, 360, 115, "ice")
    return stage("3. 얼음과 모래", 3, [home, sand, ice], (0, 90), (2, 150),
                 tip="잔디 → 모래(공을 바로 붙잡음) → 얼음(미끄러짐) 순서로 건너가라 — 빠르면 얼음 위 홀을 지나친다")


def stage_4():
    """소행성대: 중력 없는 소행성 사이로 쳐서 건너편 행성에"""
    home = make_planet(190, 230, 100, "grass")
    target = make_planet(770, 440, 95, "sand")
    rocks = [make_asteroid(470, 330, 30, 1), make_asteroid(560, 210, 26, 2),
             make_asteroid(430, 520, 24, 3), make_asteroid(330, 440, 22, 5)]
    return stage("4. 소행성 당구", 3, [home, target], (0, 70), (1, 160), rocks,
                 tip="소행성은 중력 없이 튕긴다 · 모래 위 홀은 공이 구르지 않는다 — 정확히 떨어뜨리거나 튕겨 넣어라")


def stage_5():
    """슬링샷: 가운데 큰 행성의 중력권을 돌아, 그 뒤에 숨은 홀로"""
    left = make_planet(130, 360, 65, "rock")
    mid = make_planet(500, 350, 125, "grass")
    right = make_planet(860, 350, 82, "sand")
    rocks = [make_asteroid(462, 588, 22, 41), make_asteroid(712, 548, 31, 42), make_asteroid(648, 158, 19, 43),
             make_asteroid(296, 572, 17, 44), make_asteroid(352, 124, 28, 45), make_asteroid(571, 92, 14, 46)]
    return stage("5. 슬링샷", 4, [left, mid, right], (0, 90), (2, 20), rocks,
                 tip="큰 행성일수록 중력이 세다 — 가운데 행성의 중력으로 휘어 돌아가라")


def stage_6():
    """은하 투어: 얼음·모래·잔디·암석달 + 소행성을 모두 지나 작은 달의 홀로"""
    start = make_planet(170, 500, 60, "ice")
    sand = make_planet(430, 220, 85, "sand")
    big = make_planet(720, 470, 100, "grass")
    moon = make_planet(890, 170, 48, "rock")
    rocks = [make_asteroid(310, 380, 28, 6), make_asteroid(600, 290, 24, 7), make_asteroid(560, 610, 22, 8),
             make_asteroid(800, 320, 26, 9), make_asteroid(760, 80, 24, 10), make_asteroid(640, 170, 22, 16),
             make_asteroid(300, 120, 26, 17), make_asteroid(930, 420, 22, 18)]
    return stage("6. 은하 투어", 5, [start, sand, big, moon], (0, 60), (3, 150), rocks,
                 tip="최종 스테이지 — 지금까지의 모든 요소를 종합했다")


def stage_bank():
    """소행성 당구: 크기가 제각각인 소행성(중력 없음, 반발 0.85)이 흩어진 들판. 여러 번 튕겨서 모래 행성의 홀로.
    (헤드리스 탐색에서 한 번에 들어간 샷은 소행성에 여러 번 맞고 들어간 샷)"""
    home = make_planet(150, 180, 80, "grass")
    target = make_planet(850, 520, 70, "sand")
    field = [(340, 320, 42), (480, 240, 34), (520, 430, 46), (660, 360, 36), (700, 200, 30),
             (380, 520, 30), (600, 600, 32), (250, 560, 28)]
    rocks = [make_asteroid(x, y, r, 30 + i, bounce=0.85) for i, (x, y, r) in enumerate(field)]
    return stage("4. 소행성 당구", 4, [home, target], (0, 45), (1, 200), rocks,
                 tip="소행성은 중력이 없고 잘 튕긴다 — 몇 번 튕겨서 건너편 모래 홀로")


# 스테이지마다 새 요소를 하나씩 소개하고 난이도가 오른다 (6개, 타이틀 3 x 2):
#   1 마찰·멈춤 → 2 중력권 → 3 얼음 → 4 소행성(당구)·모래 → 5 여러 행성 + 소행성 방해 → 6 전부 (최종)
#   소행성이 소개된 4번 이후로는 계속 소행성이 지름길을 막는다
STAGES = [stage_1, stage_2, stage_3, stage_bank, stage_5, stage_6]   # stage_4(예전 소행성대)는 쓰지 않음 (예비)


def make_ball(position: Vector2D) -> Circle:
    ball = Circle(position.x, position.y, radius=BALL_RADIUS, mass=1, bounce=0.0, name="Ball")
    ball.held = True          # True인 동안은 물리 계산에서 빠진다 (발사 전 티 위에 올려둔 상태)
    return ball
