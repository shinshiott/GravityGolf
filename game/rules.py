"""
골프 규칙 (홀인 판정)  —  [내 구현]

홀인은 "홀 바로 위에 있고 + 충분히 느릴 때"만 인정한다.
빠르게 지나가면 홀 위를 스쳐도 실패 → 공을 '멈추게' 하는 마찰이 있어야 홀인이 쉬워진다.
"""
from components.vector import Vector2D

HOLE_RADIUS = 12        # 공 중심이 홀 중심에서 이 거리(픽셀) 안에 들어와야 한다
HOLE_SPEED = 90         # 이보다 느릴 때만 홀인 (픽셀/초). 더 빠르면 홀을 넘어간다


def hole_target(stage, ball_radius):
    """홀에 들어간 공의 '중심' 위치 = 홀(표면) + 바깥 방향으로 공 반지름만큼"""
    hole = stage["hole"]
    out = (hole - stage["hole_planet"].center).normalize()
    return hole + out * ball_radius


def is_holed(ball, stage):
    if getattr(ball, "held", False):
        return False
    d = Vector2D.distance(ball.center, hole_target(stage, ball.radius))
    return d < HOLE_RADIUS and ball.velocity.magnitude() < HOLE_SPEED
