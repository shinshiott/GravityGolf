"""
골프 규칙 (홀인 판정)  —  [내 구현]

홀인은 두 종류이고 기준을 확실히 나눈다 (플레이 테스트 피드백 반영).
  ① 홀인 (굴러 들어감)
       최근 0.1초 안에 표면에 닿아 있던 공이, 컵 위(HOLE_RADIUS 안)를 HOLE_SPEED 보다 느리게 지날 때.
       빠르게 굴러가면 컵을 넘어간다 → "아깝다! 너무 빨라요" (얼음 위에서 특히 잘 생긴다)
  ② 다이렉트 홀인 (공중에서 바로 꽂힘)
       0.1초 넘게 공중에 떠 있던 공이, 컵 중심 가까이(DUNK_RADIUS 안)로
       행성 쪽을 향해(안쪽으로) 수직에서 DUNK_ANGLE 도 이내로 내리꽂힐 때만. 속도는 상관없다(세게 꽂아도 됨).
  "아깝다! 너무 빨라요"는 0.1초 넘게 표면을 '굴러' 온 공이 빠르게 컵을 지날 때만 띄운다
  (공중에서 떨어지다 컵 옆에 맞은 공에는 띄우지 않는다).
       → 컵 옆에 맞고 튀어 오르는 공(바깥으로 움직임)은 인정하지 않는다.
"""
import math

from components.vector import Vector2D

HOLE_RADIUS = 13        # ① 공 중심이 홀 중심에서 이 거리(픽셀) 안
HOLE_SPEED = 90         # ① 이보다 느려야 굴러 들어감 (픽셀/초)
DUNK_RADIUS = 12        # ② 컵 중심에서 이 거리 안으로 꽂혀야 함
DUNK_ANGLE = 35         # ② 수직(행성 중심 방향)에서 이 각도(도) 이내 (세게 쳐도 중력에 휘어 비스듬히 오므로)
AIR_STEPS = 36          # 0.1초 (물리 dt = 1/360) 넘게 안 닿았으면 '공중'


def hole_frame(stage):
    """홀 위치와 바깥(행성 중심 반대) 방향 단위 벡터"""
    hole = stage["hole"]
    out = (hole - stage["hole_planet"].center).normalize()
    return hole, out


def hole_target(stage, ball_radius):
    """홀에 들어간 공의 '중심' 위치 = 홀(표면) + 바깥 방향으로 공 반지름만큼"""
    hole, out = hole_frame(stage)
    return hole + out * ball_radius


def track_air(ball, world):
    """물리 한 스텝마다 부른다: 공이 몇 스텝째 아무것에도 안 닿았는지 센다"""
    if id(ball) in world.touching:
        ball.air_steps = 0
        ball.ground_steps = getattr(ball, "ground_steps", 0) + 1
    else:
        ball.air_steps = getattr(ball, "air_steps", 0) + 1
        if ball.air_steps > AIR_STEPS:
            ball.ground_steps = 0


def hole_kind(ball, stage):
    """홀인이면 "roll" 또는 "dunk", 아니면 None"""
    if getattr(ball, "held", False):
        return None
    d = Vector2D.distance(ball.center, hole_target(stage, ball.radius))
    if d >= HOLE_RADIUS:
        return None
    airborne = getattr(ball, "air_steps", 0) > AIR_STEPS
    v = ball.velocity
    if not airborne:
        return "roll" if v.magnitude() < HOLE_SPEED else None
    _, out = hole_frame(stage)
    inward = -v.dot(out)                       # 행성 쪽으로 내려가는 속도 (양수여야 함)
    tangent = (v - out * v.dot(out)).magnitude()
    if d < DUNK_RADIUS and inward > 0 and tangent <= inward * math.tan(math.radians(DUNK_ANGLE)):
        return "dunk"
    return None


def near_miss(ball, stage):
    """굴러서 컵 위를 지나갔지만 너무 빨라 실패한 순간이면 True"""
    if getattr(ball, "held", False) or getattr(ball, "ground_steps", 0) < AIR_STEPS:
        return False
    d = Vector2D.distance(ball.center, hole_target(stage, ball.radius))
    return d < HOLE_RADIUS and ball.velocity.magnitude() >= HOLE_SPEED


def is_holed(ball, stage):
    return hole_kind(ball, stage) is not None
