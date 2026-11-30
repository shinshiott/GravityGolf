"""
골프 규칙 (홀인 판정)  —  [내 구현]

홀인은 공 중심이 홀(컵) 위 HOLE_RADIUS 안에 들어왔을 때, 둘 중 하나면 인정한다.
  ① 굴러 들어감 : 공 속도가 HOLE_SPEED 보다 느릴 때 (빠르게 굴러 지나가면 컵을 넘어간다)
  ② 바로 떨어짐 : 표면을 따라가는 속도(접선 속도)가 DUNK_TANGENT 보다 작거나,
                  컵을 향해 떨어지는 속도(법선 성분)보다 작을 때 = 45°보다 가파르게 떨어질 때
                  → 높은 곳에서 컵에 딱 맞게 떨어지면 세게 떨어져도 들어간다 (사용자 피드백)
표면을 '따라' 빠르게 지나가는 공만 튕겨 나가게 하려는 것. 그래서 공을 멈추게 하는 마찰이 홀인을 돕는다.
"""
from components.vector import Vector2D

HOLE_RADIUS = 15        # 공 중심이 홀 중심에서 이 거리(픽셀) 안에 들어와야 한다
HOLE_SPEED = 90         # ① 이보다 느리면 굴러 들어감 (픽셀/초)
DUNK_TANGENT = 140      # ② 표면 방향 속도가 이보다 작으면 위에서 떨어져 들어감 (픽셀/초)


def hole_frame(stage):
    """홀 위치와 바깥(행성 중심 반대) 방향 단위 벡터"""
    hole = stage["hole"]
    out = (hole - stage["hole_planet"].center).normalize()
    return hole, out


def hole_target(stage, ball_radius):
    """홀에 들어간 공의 '중심' 위치 = 홀(표면) + 바깥 방향으로 공 반지름만큼"""
    hole, out = hole_frame(stage)
    return hole + out * ball_radius


def hole_kind(ball, stage):
    """홀인이면 "roll"(굴러 들어감) 또는 "dunk"(떨어져 들어감), 아니면 None"""
    if getattr(ball, "held", False):
        return None
    if Vector2D.distance(ball.center, hole_target(stage, ball.radius)) >= HOLE_RADIUS:
        return None
    v = ball.velocity
    if v.magnitude() < HOLE_SPEED:
        return "roll"
    _, out = hole_frame(stage)
    tangent = (v - out * v.dot(out)).magnitude()
    if tangent < DUNK_TANGENT or tangent < abs(v.dot(out)):
        return "dunk"
    return None


def is_holed(ball, stage):
    return hole_kind(ball, stage) is not None
