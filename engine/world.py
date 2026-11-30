"""
한 프레임(고정 dt)을 진행시키는 곳  —  [실습 components/scene.py + 수정]

실습 scene.py에서 바뀐 점:
    1) 중력: 아래로만 당기던 simulate_gravity()를 행성 중력(engine/gravity.py)으로 교체.
       실습 코드는 중력에 질량을 곱하는 실수가 있었고, step()에서 주석 처리돼 꺼져 있었다.
    2) 순서: 중력(속도 갱신) → 이동(위치·각도 갱신) → 충돌 판정·응답 → 멈춤 판정.
       속도를 먼저 바꾸고, 그 새 속도로 위치를 옮긴다 (Euler 적분, LN04).
    3) 행성과 공을 구분해 저장 (행성은 움직이지 않고 중력을 만든다).
    4) [세션 2] 충돌 응답에 마찰·멈춤 처리(engine/friction.py의 ContactModel)를 연결.
       contact_model.enabled = False 이면 세션 1(수업 모델)과 똑같이 동작한다.
    5) [세션 3] obstacles: 중력은 없고 부딪히기만 하는 고정 물체(스테이지 3의 경사판).

충돌 판정·법선 충격량(engine/collision.py)은 실습 정답 코드를 그대로 쓴다.
"""
from engine.body import Body
from engine.collision import collide
from engine.friction import ContactModel
from engine.gravity import AIR_DRAG, Planet, air_drag_factor, gravity_acceleration


def is_frozen(body):
    """물리 계산에서 빼는 물체: 발사 전(held) 또는 멈춤 판정(sleeping)"""
    return getattr(body, "held", False) or getattr(body, "sleeping", False)


class World:
    def __init__(self, planets: list[Planet], bodies: list[Body], contact_model: ContactModel = None,
                 obstacles: list[Body] = None):
        self.planets = planets            # 움직이지 않는 행성들 (중력을 만든다)
        self.obstacles = obstacles or []  # 움직이지 않고 중력도 없는 판 (부딪히기만 한다)
        self.bodies = bodies              # 움직이는 물체들 (지금은 공 하나)
        self.contact_model = contact_model or ContactModel()
        self.contact_points = []          # 이번 프레임에 생긴 접점 (화면에 초록 점으로 표시)
        self.touching = set()             # 이번 스텝에 무언가에 닿아 있던 물체 (id)
        self.air_drag = True              # 대기 저항 켜기 (게임용 조정 2)

    def apply_gravity(self, dt):
        for body in self.bodies:
            if body.is_static or is_frozen(body):
                continue
            a = gravity_acceleration(body.center, self.planets)
            body.velocity = body.velocity + a * dt      # 질량을 곱하지 않는다 (실습 코드에서 고친 점)
            # [게임용 조정 2] 대기 저항: 중력권 안에서 공중에 뜬 공만 (engine/gravity.py)
            if self.air_drag and id(body) not in self.touching:
                k = AIR_DRAG * air_drag_factor(body.center, self.planets)
                body.velocity = body.velocity * max(0.0, 1.0 - k * dt)

    def update_position(self, dt):
        for body in self.bodies:
            if body.is_static or is_frozen(body):
                continue
            body.center = body.center + body.velocity * dt
            body.angle += body.angular_velocity * dt

    def handle_collisions(self):
        self.contact_points = []
        self.touching = set()
        everything = self.planets + self.obstacles + self.bodies
        for i in range(len(everything) - 1):
            for j in range(i + 1, len(everything)):
                a, b = everything[i], everything[j]
                if a.is_static and b.is_static:
                    continue                    # 행성끼리는 검사할 필요 없음
                if is_frozen(a) or is_frozen(b):
                    continue                    # 발사 전·멈춘 공은 충돌 계산 안 함
                # 실습 코드: SAT 판정 + 법선 충격량 응답  (+ 내 추가: 마찰·멈춤 처리)
                points = collide(a, b, contact_model=self.contact_model)
                if points:
                    self.contact_points.extend(p for p in points if p is not None)
                    self.touching.add(id(a))
                    self.touching.add(id(b))

    def update_sleep(self, dt):
        for body in self.bodies:
            if body.is_static or is_frozen(body):
                continue
            self.contact_model.update_sleep(body, dt, id(body) in self.touching)

    def step(self, dt):
        self.apply_gravity(dt)
        self.update_position(dt)
        self.handle_collisions()
        self.update_sleep(dt)
