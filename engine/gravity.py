"""
행성 중심을 향하는 중력  —  [내 구현, 수업 내용 응용]

실습 코드(Practice 05)의 중력은 "항상 아래(-y)로" 당기는 균일 중력이었다.
우주 골프에서는 공이 어디에 있든 '행성 중심 쪽'으로 끌려가야 하므로 새로 만들었다.

원리 (Math 04 그래디언트, LN05):
    행성이 만드는 퍼텐셜(위치 에너지 지형)   phi(r) = -GM / r
    가속도 = 퍼텐셜의 그래디언트에 마이너스  a = -grad(phi) = -(GM / r^2) * (r 방향)
    → "행성 중심 쪽으로, 거리의 제곱에 반비례하는 크기"

    행성이 여러 개면 각 행성이 당기는 가속도를 그냥 더한다(중첩).

실습 코드에서 고친 점:
    실습의 simulate_gravity()는 속도에 gravity * mass * dt 를 더했다.
    그런데 중력 '가속도'는 질량과 상관없이 같다(무거운 공이나 가벼운 공이나 똑같이 떨어진다).
    그래서 여기서는 질량을 곱하지 않고  속도 += 가속도 * dt  로 쓴다.
"""
from components.vector import Vector2D
from engine.body import Circle


class Planet(Circle):
    """움직이지 않는 원(행성). 표면 중력 크기로 GM 값을 정한다.

    surface_gravity : 행성 표면에서의 중력 가속도 (픽셀/초^2)
    GM = surface_gravity * radius^2   (표면에서 GM / R^2 = surface_gravity 가 되도록)
    """

    def __init__(self, x, y, radius, surface_gravity=400, bounce=0.5, name="Planet"):
        super().__init__(x, y, radius, mass=1, bounce=bounce, name=name, is_static=True)
        self.gm = surface_gravity * radius * radius


def gravity_acceleration(position: Vector2D, planets: list[Planet]) -> Vector2D:
    """position 위치에 있는 물체가 받는 중력 가속도 (모든 행성의 합)."""
    total = Vector2D(0, 0)
    for planet in planets:
        to_center = planet.center - position          # 물체 → 행성 중심 방향
        r = to_center.magnitude()
        # 행성 안쪽 깊숙이 들어가면 r이 0에 가까워져 값이 폭발한다.
        # 공은 표면에서 밀려나니 실제로는 거의 안 생기지만, 안전장치로 반지름 절반 아래는 자른다.
        r = max(r, planet.radius * 0.5)
        strength = planet.gm / (r * r)                # GM / r^2
        total = total + to_center.normalize() * strength
    return total
