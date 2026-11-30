"""
마찰 충격량 · 스핀과 구름 · 멈춤 처리  —  [내 기여 — 수업에는 없는 내용]

수업(LN07)의 충돌 응답은 "마찰이 없다(no friction)"고 가정한다.
그래서 충돌은 표면에 수직인 방향(법선 n)의 속도만 바꾸고,
표면을 따라가는 방향(접선 t)의 속도는 그대로 남는다 → 공이 행성 위를 영원히 미끄러진다.

이 파일이 더하는 세 가지 (기획서의 심화 ①②③)
    ① 마찰 충격량 (쿨롱 마찰)  : 접점이 미끄러지는 만큼 접선 방향으로 거꾸로 민다.
                                단, 누르는 힘(법선 충격량 j)보다 세게 잡을 수는 없다.
    ② 스핀과 구름              : 마찰은 공의 '가장자리(접점)'를 잡으므로 공을 돌린다.
                                실습 코드의 회전 계산(r x 충격량 / 관성 모멘트)을 그대로 쓴다.
                                접점 속도가 0이 되면 미끄럼이 끝나고 '구른다' (v = ω × 반지름).
    ③ 멈춤 처리                : 느린 충돌은 반발 0, 구름 저항, 일정 시간 거의 안 움직이면 정지(sleep).

연결 방법
    실습 파일 collision.py 의 response_with_rotation() 은 거의 그대로 두고,
    법선 충격량 j 를 다 계산한 뒤 이 파일의 ContactModel.apply_friction() 을 부른다.
    → "실습 코드 = 법선(n) 담당, 내 코드 = 접선(t)과 멈춤 담당" 으로 경계가 분명하다.
"""
import math

from components.vector import Vector2D


def combine_friction(a: float, b: float) -> float:
    """두 물체의 마찰계수를 하나로 합친다 (곱의 제곱근).
    한쪽이 0(얼음)이면 결과도 0 → 어느 한쪽이라도 미끄러우면 미끄럽다."""
    return math.sqrt(max(a, 0.0) * max(b, 0.0))


class ContactModel:
    """마찰과 멈춤 처리를 켜고 끄는 스위치 + 기준값 모음.

    enabled        : False면 수업 모델 그대로 (마찰 없음, 멈춤 처리 없음)  ← F 키
    rest_handling  : False면 마찰만 있고 멈춤 처리(③)는 끈다           ← 실험 D 조건
    """

    def __init__(self):
        self.enabled = True
        self.rest_handling = True

        # ③-1 느린 충돌은 반발 0: 이보다 느리게 부딪히면 튀지 않게 한다 (픽셀/초)
        #     중력 400px/s² 에서 한 물리 스텝(1/360초) 동안 붙는 속도는 약 1.1px/s.
        #     바닥에 놓인 공은 매 스텝 이 정도로 '부딪히므로', 그보다 넉넉히 크게 잡았다.
        self.rest_speed = 30.0
        # ③-2 구름 저항 계수 (잔디가 공을 붙잡는 정도). 클수록 빨리 멈춘다
        self.rolling_resistance = 0.15
        # ③-3 정지 판정: 공 속도와 회전(ω × 반지름)이 모두 이 값 아래로
        self.sleep_speed = 4.0
        #     이 시간 동안 이어지면 멈춘 것으로 친다 (초)
        self.sleep_time = 0.5

    # ---------------- ③-1 느린 충돌은 반발 0 ----------------
    def restitution(self, e: float, approach_speed: float) -> float:
        """반발계수 e를 그대로 쓸지, 0으로 바꿀지 정한다.
        approach_speed = 두 물체가 법선 방향으로 서로 다가오는 속도 (양수)."""
        if self.enabled and self.rest_handling and approach_speed < self.rest_speed:
            return 0.0          # 아주 느린 충돌 → 튀지 않고 붙는다 (제자리 떨림 제거)
        return e

    # ---------------- ①② 마찰 충격량 → 스핀과 구름 ----------------
    def apply_friction(self, body_1, body_2, normal: Vector2D, contact: Vector2D,
                       r_1: Vector2D, r_2: Vector2D, j: float):
        """법선 충격량 j 가 이미 적용된 '뒤'에 불린다.

        normal  : 실습 코드와 같은 방향 (body_1 → body_2)
        r_1/r_2 : 각 물체 중심 → 접점 벡터
        j       : 실습 코드가 계산한 법선 충격량의 크기 (누르는 힘)
        """
        if not self.enabled or j <= 0:
            return

        # (1) 접점에서의 상대 속도 = 중심 속도 + 회전 때문에 생기는 속도 (LN07: v_p = v + ω × r)
        #     법선 충격량을 반영한 '지금' 속도로 다시 계산한다.
        r_1_perp = Vector2D(-r_1.y, r_1.x)
        r_2_perp = Vector2D(-r_2.y, r_2.x)
        v_rel = (body_2.velocity + r_2_perp * body_2.angular_velocity) \
            - (body_1.velocity + r_1_perp * body_1.angular_velocity)

        # (2) 상대 속도에서 법선 성분을 빼면 '미끄러지는' 성분(접선)만 남는다
        v_tangent = v_rel - normal * v_rel.dot(normal)
        slip = v_tangent.magnitude()
        self._record_slip(body_1, body_2, slip)
        if slip < 1e-9:
            return                                   # 이미 미끄러지지 않음(구르는 중)
        t = v_tangent / slip                         # 미끄러지는 방향의 단위 벡터

        # (3) 미끄러짐을 '완전히' 멈추는 데 필요한 충격량 jt
        #     실습의 법선 충격량 식에서 n 자리에 t 를 넣고, 반발 항(1+e)을 뺀 모양
        inv_mass = 1 / body_1.mass + 1 / body_2.mass
        inv_inertia = (r_1_perp.dot(t) ** 2) / body_1.inertia + (r_2_perp.dot(t) ** 2) / body_2.inertia
        jt = -v_rel.dot(t) / (inv_mass + inv_inertia)

        # (4) 쿨롱 법칙: 마찰은 누르는 힘(j)에 비례하는 한도까지만 잡을 수 있다
        mu_s = combine_friction(body_1.static_friction, body_2.static_friction)
        mu_k = combine_friction(body_1.dynamic_friction, body_2.dynamic_friction)
        if abs(jt) <= mu_s * j:
            friction_j = jt                          # 정지 마찰: 미끄러짐을 완전히 멈춘다
        else:
            friction_j = -mu_k * j                   # 운동 마찰: 한도만큼만 잡고 계속 미끄러진다

        # (5) 적용 — 실습 코드와 똑같은 방식 (속도는 /질량, 회전은 r × 충격량 / 관성 모멘트)
        #     충격량이 공의 중심이 아니라 가장자리에 걸리므로 '공이 돌기 시작한다' (심화 ②)
        impulse = t * friction_j
        body_1.velocity -= impulse / body_1.mass
        body_1.angular_velocity -= r_1.cross(impulse) / body_1.inertia
        body_2.velocity += impulse / body_2.mass
        body_2.angular_velocity += r_2.cross(impulse) / body_2.inertia

        # (6) ③-2 구름 저항: 완벽히 구르는 공은 마찰로 에너지를 잃지 않아 영원히 구른다.
        #     그래서 닿아 있는 동안 회전을 '누르는 힘 j 에 비례해' 조금씩 줄인다.
        #     회전이 줄면 다음 스텝에 마찰이 중심 속도도 같이 맞춰 줄인다 → 결국 멈춘다.
        if self.rest_handling:
            # 표면 재질마다 구름 저항이 다르다 (모래는 크고 얼음은 작다) — 없으면 기본값
            rr = self.rolling_resistance
            for b in (body_1, body_2):
                if b.is_static and hasattr(b, "rolling_resistance"):
                    rr = b.rolling_resistance
            for body, r in ((body_1, r_1), (body_2, r_2)):
                if body.is_static or body.angular_velocity == 0:
                    continue
                radius = r.magnitude()
                drop = rr * j * radius / body.inertia
                w = body.angular_velocity
                body.angular_velocity = math.copysign(max(abs(w) - drop, 0.0), w)

    @staticmethod
    def _record_slip(body_1, body_2, slip):
        """화면 표시용: 이번 접촉에서 접점이 얼마나 미끄러졌는지 기록 (구름/미끄럼 구분)"""
        for body in (body_1, body_2):
            if not body.is_static:
                body.slip_speed = slip

    # ---------------- ③-3 정지(sleep) 판정 ----------------
    def update_sleep(self, body, dt: float, in_contact: bool):
        """한 물리 스텝이 끝날 때마다 부른다. 멈췄다고 판단하면 True."""
        if not (self.enabled and self.rest_handling):
            body.still_time = 0.0
            return False
        radius = getattr(body, "radius", 0)
        slow = (body.velocity.magnitude() < self.sleep_speed
                and abs(body.angular_velocity) * radius < self.sleep_speed)
        if in_contact and slow:
            body.still_time += dt
        else:
            body.still_time = 0.0                    # 공중에서 잠깐 느려지는 순간(최고점)은 제외
        if body.still_time >= self.sleep_time:
            body.velocity = Vector2D(0, 0)
            body.angular_velocity = 0.0
            body.sleeping = True                     # 이것이 "다음 샷" 신호
            return True
        return False
