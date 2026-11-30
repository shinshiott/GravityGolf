"""
Gravity Golf — Pygame 화면, 입력, 골프 규칙  —  [내 구현]

조작
    마우스 드래그 : 공에서 뒤로 당겼다 놓으면 반대 방향으로 발사 (새총처럼)
    F            : 마찰 켜기/끄기 (끄면 수업 모델 = 세션 1처럼 영원히 미끄러짐)
    R            : 스테이지 다시 시작
    1 / 2 / 3    : 스테이지 선택,  N : 홀인 후 다음 스테이지
    ESC          : 종료

실습 main.py에서 고친 점
    실습 코드는 매 프레임 pygame.time.Clock()을 새로 만들어서 FPS 제한이 실제로 걸리지 않았다
    (컴퓨터가 빠를수록 시뮬레이션이 빨라짐). 여기서는 시계를 하나만 만들고,
    화면은 초당 60번 그리되 물리는 한 화면당 6번(= 초당 360번, dt = 1/360초)씩 계산한다.
    → 컴퓨터 속도와 상관없이 같은 샷은 항상 같은 결과가 나온다.

세션 2 상태
    engine/friction.py 의 마찰·구름·멈춤 처리가 연결됐다. 공이 '멈춤' 판정을 받아야 다음 샷을 칠 수 있다.
    F 로 마찰을 끄면 공이 멈추지 않으므로, 그때만 움직이는 중에도 칠 수 있게 했다(비교 시연용).

세션 3 추가
    홀인 판정(game/rules.py: 홀 바로 위 + 충분히 느릴 때만), 타수·벌타, 스테이지 1~3, 경사판 그리기.
"""
import math
import sys

import pygame

from components.vector import Vector2D
from engine.friction import ContactModel
from engine.world import World
from game.rules import is_holed
from game.stages import STAGES, make_ball

WIDTH, HEIGHT = 1000, 700
RENDER_FPS = 60
PHYSICS_HZ = 360
SUBSTEPS = PHYSICS_HZ // RENDER_FPS      # 한 화면당 물리 계산 6번
DT = 1 / PHYSICS_HZ

POWER = 3.0            # 드래그 1픽셀당 발사 속도 (픽셀/초)
MAX_SPEED = 480        # 최대 발사 속도. 이 행성의 탈출 속도(약 346)보다 커서 너무 세게 치면 날아가 버린다
OUT_DISTANCE = 1200    # 화면 중심에서 이만큼 멀어지면 화면 밖으로 나간 것으로 본다
TRAIL_LENGTH = 400

BG = (12, 14, 28)
PLANET = (70, 110, 160)
PLANET_EDGE = (120, 170, 220)
BALL = (245, 245, 245)
SPIN_LINE = (230, 60, 60)
TRAIL = (90, 90, 140)
AIM = (200, 200, 200)
CONTACT = (60, 220, 90)
TEXT = (230, 230, 230)
FLAG = (240, 200, 60)
ICE = (170, 225, 245)
ROUGH = (150, 105, 60)


def to_screen(v):
    """물리 좌표(y 위로 증가) → 화면 좌표(y 아래로 증가)"""
    return (int(v[0]), int(HEIGHT - v[1]))


def to_world(p):
    return Vector2D(p[0], HEIGHT - p[1])


def load_font(size):
    # 한글이 나오는 글꼴을 순서대로 찾는다 (윈도우: 맑은 고딕)
    # exe(PyInstaller)에서도 확실히 되도록 윈도우 글꼴 파일 경로를 먼저 직접 확인한다
    import os
    for path in [r"C:\Windows\Fonts\malgun.ttf", r"C:\Windows\Fonts\gulim.ttc"]:
        if os.path.exists(path):
            return pygame.font.Font(path, size)
    for name in ["malgungothic", "applesdgothicneo", "nanumgothic", "notosanscjkkr"]:
        path = pygame.font.match_font(name)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Gravity Golf")
        self.clock = pygame.time.Clock()          # 시계는 하나만 (실습 코드에서 고친 점)
        self.font = load_font(20)
        self.small = load_font(15)
        self.stage_index = 0
        self.contact_model = ContactModel()       # 마찰 스위치 — 스테이지를 다시 불러와도 유지
        self.load_stage(0)

    # ---------- 스테이지 ----------
    def load_stage(self, index):
        self.stage_index = index
        self.stage = STAGES[index]()
        self.ball = make_ball(self.stage["start"])
        self.world = World(self.stage["planets"], [self.ball], self.contact_model,
                           self.stage["obstacles"])
        self.strokes = 0
        self.holed = False
        self.last_shot_pos = self.stage["start"]
        self.trail = []
        self.dragging = False
        self.drag_start = None
        self.drag_now = None

    # ---------- 입력 ----------
    def can_shoot(self):
        if self.holed:
            return False
        # 공이 티 위에 있거나(held) 멈춤 판정을 받았을 때(sleeping)만 칠 수 있다.
        if self.ball.held or self.ball.sleeping:
            return True
        # 마찰을 끈 수업 모델에서는 공이 영원히 멈추지 않으므로 비교 시연을 위해 언제든 허용
        return not self.contact_model.enabled

    def launch_velocity(self):
        # 새총처럼: 당긴 방향의 반대로 날아간다
        pull = to_world(self.drag_start) - to_world(self.drag_now)
        v = pull * POWER
        speed = v.magnitude()
        if speed > MAX_SPEED:
            v = v * (MAX_SPEED / speed)
        return v

    def shoot(self):
        v = self.launch_velocity()
        if v.magnitude() < 5:
            return                                  # 거의 안 당겼으면 무시
        self.last_shot_pos = Vector2D(self.ball.center.x, self.ball.center.y)
        self.ball.held = False
        self.ball.sleeping = False                  # 멈춤 상태를 풀고 다시 물리 계산에 넣는다
        self.ball.still_time = 0.0
        self.ball.velocity = v
        self.strokes += 1

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_r:
                    self.load_stage(self.stage_index)
                if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    self.load_stage(event.key - pygame.K_1)
                if event.key == pygame.K_n and self.holed:
                    self.load_stage((self.stage_index + 1) % len(STAGES))
                if event.key == pygame.K_f:
                    # 마찰 켜기/끄기. 이미 멈춘 공은 그대로 두고, 다음 움직임부터 적용된다
                    self.contact_model.enabled = not self.contact_model.enabled
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.can_shoot():
                self.dragging = True
                self.drag_start = event.pos
                self.drag_now = event.pos
            if event.type == pygame.MOUSEMOTION and self.dragging:
                self.drag_now = event.pos
            if event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.dragging:
                self.drag_now = event.pos
                self.dragging = False
                self.shoot()
        return True

    # ---------- 규칙 ----------
    def check_out_of_bounds(self):
        center = Vector2D(WIDTH / 2, HEIGHT / 2)
        if Vector2D.distance(self.ball.center, center) > OUT_DISTANCE:
            # 벌타 +1, 직전 샷 위치에서 다시
            self.strokes += 1
            self.ball = make_ball(self.last_shot_pos)
            self.world.bodies = [self.ball]
            self.trail = []

    # ---------- 진행 ----------
    def check_hole(self):
        if not self.holed and is_holed(self.ball, self.stage):
            self.holed = True
            self.ball.held = True                   # 홀에 들어간 공은 물리 계산에서 뺀다
            self.ball.velocity = Vector2D(0, 0)
            self.ball.angular_velocity = 0

    def update(self):
        for _ in range(SUBSTEPS):
            self.world.step(DT)
            self.check_hole()
            if self.holed:
                break
        if not self.ball.held:
            self.trail.append((self.ball.center.x, self.ball.center.y))
            self.trail = self.trail[-TRAIL_LENGTH:]
        self.check_out_of_bounds()

    def ball_state(self):
        """화면 표시용 공 상태: 미끄러짐 / 구름 / 공중 / 멈춤"""
        b = self.ball
        if self.holed:
            return f"홀인! {self.strokes}타 — N: 다음 스테이지, R: 다시"
        if b.held:
            return "발사 대기 — 드래그해서 치세요"
        if b.sleeping:
            return "멈춤 — 다음 샷 가능"
        if id(b) not in self.world.touching:
            return "날아가는 중"
        if not self.contact_model.enabled:
            return "미끄러짐 (마찰 없음 → 멈추지 않음)"
        if b.slip_speed > 2:
            return "미끄러짐 → 마찰이 회전을 거는 중"
        return "구름 (v = ω×R) → 구름 저항으로 느려지는 중"

    # ---------- 그리기 ----------
    def draw_dashed_line(self, start, end, color, dash=8):
        sx, sy = start
        ex, ey = end
        length = math.hypot(ex - sx, ey - sy)
        if length < 1:
            return
        steps = int(length // dash)
        for i in range(0, steps, 2):
            a = i / steps
            b = min((i + 1) / steps, 1)
            pygame.draw.line(self.screen, color,
                             (sx + (ex - sx) * a, sy + (ey - sy) * a),
                             (sx + (ex - sx) * b, sy + (ey - sy) * b), 2)

    def draw(self):
        s = self.screen
        s.fill(BG)

        for planet in self.world.planets:
            pygame.draw.circle(s, PLANET, to_screen(planet.center), int(planet.radius))
            pygame.draw.circle(s, PLANET_EDGE, to_screen(planet.center), int(planet.radius), 2)

        for board in self.world.obstacles:
            color = ICE if getattr(board, "kind", "") == "ice" else ROUGH
            pts = [to_screen(v) for v in board.get_vertices()]
            pygame.draw.polygon(s, color, pts)
            label = "얼음 μ≈0" if color == ICE else f"거친 판 μ={board.static_friction}"
            mid = board.center
            s.blit(self.small.render(label, True, color), to_screen(mid + Vector2D(-30, -22)))

        # 홀 (공이 홀 위에서 충분히 느려야 홀인 — game/rules.py)
        hole = self.stage["hole"]
        hp = self.stage["hole_planet"]
        out = (hole - hp.center).normalize()
        pygame.draw.circle(s, (0, 0, 0), to_screen(hole), 11)
        pygame.draw.line(s, FLAG, to_screen(hole), to_screen(hole + out * 40), 2)
        tip = hole + out * 40
        side = Vector2D(-out.y, out.x)
        pygame.draw.polygon(s, FLAG, [to_screen(tip), to_screen(tip - out * 12 + side * 16),
                                      to_screen(tip - out * 12)])

        if len(self.trail) > 1:
            pygame.draw.lines(s, TRAIL, False, [to_screen(p) for p in self.trail], 1)

        # 공 + 회전 표시선 (공이 돌면 빨간 선이 같이 돈다)
        c = self.ball.center
        r = self.ball.radius
        pygame.draw.circle(s, BALL, to_screen(c), r)
        edge = c + Vector2D(math.cos(self.ball.angle), math.sin(self.ball.angle)) * r
        pygame.draw.line(s, SPIN_LINE, to_screen(c), to_screen(edge), 2)

        for p in self.world.contact_points:
            pygame.draw.circle(s, CONTACT, to_screen(p), 3)

        if self.dragging and self.drag_start and self.drag_now:
            v = self.launch_velocity()
            end = c + v * 0.35
            self.draw_dashed_line(to_screen(c), to_screen(end), AIM)

        speed = self.ball.velocity.magnitude()
        spin_speed = abs(self.ball.angular_velocity) * self.ball.radius     # ω × 반지름
        if self.contact_model.enabled:
            friction_text = "마찰: 켜짐 (F로 끄기)"
        else:
            friction_text = "마찰: 꺼짐 — 수업 모델 (F로 켜기)"
        lines = [
            f"{self.stage['name']}    타수: {self.strokes}",
            friction_text,
            f"공 속도 v: {speed:6.1f} px/s    회전 × 반지름 (ω×R): {spin_speed:6.1f} px/s",
            f"상태: {self.ball_state()}",
        ]
        for i, text in enumerate(lines):
            s.blit(self.font.render(text, True, TEXT), (16, 12 + i * 26))
        help_text = "드래그: 당겼다 놓아 발사   F: 마찰 켜기/끄기   1~3: 스테이지   R: 다시 시작   ESC: 종료"
        s.blit(self.small.render(help_text, True, (160, 160, 170)), (16, HEIGHT - 26))

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(RENDER_FPS)
        pygame.quit()
        sys.exit()


def run():
    Game().run()


if __name__ == "__main__":
    run()
