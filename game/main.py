"""
Gravity Golf — Pygame 화면, 입력, 골프 규칙  —  [내 구현]

조작
    마우스 드래그 : 공에서 뒤로 당겼다 놓으면 반대 방향으로 발사 (새총처럼)
    F            : 마찰 켜기/끄기 (끄면 수업 모델 = 영원히 미끄러짐)
    R            : 스테이지 다시 시작,  1 ~ 6 : 스테이지 선택,  N : 다음 스테이지
    M            : 효과음 켜기/끄기,  F11 : 전체 화면,  ESC : 타이틀로 (타이틀에서는 종료)

실습 main.py에서 고친 점
    실습 코드는 매 프레임 pygame.time.Clock()을 새로 만들어서 FPS 제한이 실제로 걸리지 않았다.
    여기서는 시계를 하나만 만들고, 화면은 초당 60번 그리되 물리는 한 화면당 6번(dt = 1/360초) 계산한다.
    → 컴퓨터 속도와 상관없이 같은 샷은 항상 같은 결과가 나온다.

세션 2: engine/friction.py 연결. 공이 '멈춤' 판정을 받아야 다음 샷 (마찰 OFF면 언제든 칠 수 있음).
세션 3: 홀인 판정(game/rules.py), 타수·벌타, 스테이지 1~3.
세션 3 피드백 반영: 스테이지 6개(얼음·모래·잔디·암석 행성, 소행성), 중력권 표시, 화면 밖 = OB,
               위에서 컵에 바로 떨어져도 홀인(game/rules.py).
세션 3 다듬기: 타이틀 화면, 파(PAR)와 결과창·스코어카드, 그래픽(game/visuals.py), 효과음(game/sound.py),
               파워 게이지, 착지 먼지·홀인 꽃가루. 물리(engine/)는 바꾸지 않았다.
"""
import math
import os
import sys

import pygame

from components.vector import Vector2D
from engine.friction import ContactModel
from engine.gravity import AIR_DRAG, air_drag_factor, gravity_acceleration
from engine.world import World
from game import visuals as vis
from game.rules import hole_kind, near_miss, track_air
from game.sound import Sounds
from game.stages import STAGES, make_ball

WIDTH, HEIGHT = 1000, 700
RENDER_FPS = 60
PHYSICS_HZ = 360
SUBSTEPS = PHYSICS_HZ // RENDER_FPS      # 한 화면당 물리 계산 6번
DT = 1 / PHYSICS_HZ

MAX_PULL = 160         # 이만큼 당기면 최대 파워 (픽셀)
MAX_SPEED = 420        # 최대 발사 속도 (픽셀/초)
POWER_CURVE = 1.6      # 파워 곡선: 약하게 당길 때는 섬세하게, 끝에서 세게 (속도 = 최대 × 비율^1.6)
POWER = MAX_SPEED / MAX_PULL   # (예전 직선 방식의 기울기 — 영상 도구 호환용)
PREVIEW_TIME = 0.9     # 조준할 때 미리 보여 주는 궤적 길이 (초)
OB_MARGIN = 60         # 공이 화면 밖으로 이만큼 나가면 OB (벌타 +1)
TRAIL_LENGTH = 240

PARS = [make()["par"] for make in STAGES]   # 스테이지별 기준 타수 (game/stages.py)
BG = vis.SPACE_TOP     # (영상 녹화 도구가 씀)


def to_screen(v):
    """물리 좌표(y 위로 증가) → 화면 좌표(y 아래로 증가)"""
    return (int(v[0]), int(HEIGHT - v[1]))


def to_world(p):
    return Vector2D(p[0], HEIGHT - p[1])


def load_font(size, bold=False):
    # exe(PyInstaller)에서도 확실히 되도록 윈도우 글꼴 파일을 먼저 직접 확인한다
    files = [r"C:\Windows\Fonts\malgunbd.ttf"] if bold else []
    files += [r"C:\Windows\Fonts\malgun.ttf", r"C:\Windows\Fonts\gulim.ttc"]
    for path in files:
        if os.path.exists(path):
            return pygame.font.Font(path, size)
    for name in ["malgungothic", "applesdgothicneo", "nanumgothic", "notosanscjkkr", "notosanscjkjp"]:
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


def score_name(strokes, par):
    if strokes == 1:
        return "홀인원!"
    d = strokes - par
    return {-3: "알바트로스!", -2: "이글!", -1: "버디!", 0: "파", 1: "보기", 2: "더블 보기"}.get(
        d, f"+{d}" if d > 0 else f"{d}")


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Gravity Golf")
        self.clock = pygame.time.Clock()          # 시계는 하나만 (실습 코드에서 고친 점)
        self.font = load_font(20)
        self.small = load_font(15)
        self.mid = load_font(26, bold=True)
        self.big = load_font(54, bold=True)
        self.huge = load_font(84, bold=True)
        self.sounds = Sounds()
        self.background, self.twinkles = vis.make_background(WIDTH, HEIGHT)
        self.contact_model = ContactModel()       # 마찰 스위치 — 스테이지를 다시 불러와도 유지
        self.scores = [None] * len(STAGES)        # 이번 코스에서 각 스테이지 타수
        self.best = [None] * len(STAGES)
        self.time = 0.0
        self.state = "title"                      # title / play / clear / course
        self.title_planet = vis.make_planet_surface(110, "grass", seed=3)
        self.load_stage(0)
        self.state = "title"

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
        self.particles = vis.Particles()
        self.popups = []                          # [글자, 화면 위치, 남은 시간, 색]
        self.air_time = 0.0
        self.clear_time = 0.0
        self.last_miss = -10.0
        self.intro_time = 3.0                     # 스테이지 시작 안내 표시 시간
        self.planet_images = [vis.make_planet_surface(p.radius, p.material, seed=index * 10 + k)
                              for k, p in enumerate(self.stage["planets"])]
        self.field_overlay = vis.make_field_overlay(WIDTH, HEIGHT, self.stage["planets"], to_screen)
        self.state = "play"

    # ---------- 입력 ----------
    def can_shoot(self):
        if self.holed or self.state != "play":
            return False
        if self.ball.held or self.ball.sleeping:
            return True
        return not self.contact_model.enabled     # 마찰 OFF(수업 모델)면 비교 시연을 위해 언제든

    def launch_velocity(self):
        pull = to_world(self.drag_start) - to_world(self.drag_now)
        length = pull.magnitude()
        if length < 1e-6:
            return Vector2D(0, 0)
        t = min(1.0, length / MAX_PULL)
        return pull.normalize() * (MAX_SPEED * t ** POWER_CURVE)

    def preview_path(self, v):
        """조준 미리보기: 게임과 똑같은 물리(중력·대기 저항·충돌·마찰)로 '유령 공'을 PREVIEW_TIME 초 굴려 본다.
        (예전에는 중력만 따로 계산해서, 행성 쪽으로 치는 샷은 첫 계산부터 '닿음'으로 끊겼다)"""
        key = (round(v.x, 1), round(v.y, 1))
        if getattr(self, "_preview_key", None) == key:
            return self._preview_pts
        ghost = make_ball(Vector2D(self.ball.center.x, self.ball.center.y))
        ghost.held = False
        ghost.velocity = Vector2D(v.x, v.y)
        model = ContactModel()
        model.enabled = self.contact_model.enabled
        model.rest_handling = self.contact_model.rest_handling
        ghost_world = World(self.world.planets, [ghost], model, self.world.obstacles)
        dt = 1 / 180
        pts = []
        for k in range(int(PREVIEW_TIME / dt)):
            ghost_world.step(dt)
            if k % 3 == 0:
                pts.append(to_screen(ghost.center))
            if ghost.sleeping:
                break
        self._preview_key, self._preview_pts = key, pts
        return pts

    def shoot(self):
        v = self.launch_velocity()
        if v.magnitude() < 5:
            return
        self.last_shot_pos = Vector2D(self.ball.center.x, self.ball.center.y)
        self.ball.held = False
        self.ball.sleeping = False
        self.ball.still_time = 0.0
        self.ball.velocity = v
        self.strokes += 1
        self.air_time = 0.0
        self.sounds.play("hit", v.magnitude() / MAX_SPEED + 0.3)

    def next_stage(self):
        if self.stage_index + 1 < len(STAGES):
            self.load_stage(self.stage_index + 1)
        else:
            self.state = "course"

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == "title":
                        return False
                    self.state = "title"
                    continue
                if event.key == pygame.K_m:
                    self.sounds.muted = not self.sounds.muted
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                if event.key == pygame.K_f:
                    # 마찰 켜기/끄기. 이미 멈춘 공은 그대로 두고, 다음 움직임부터 적용된다
                    self.contact_model.enabled = not self.contact_model.enabled
                    self.sounds.play("click")
                if pygame.K_1 <= event.key < pygame.K_1 + len(STAGES):
                    self.load_stage(event.key - pygame.K_1)
                if self.state == "title" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.scores = [None] * len(STAGES)
                    self.load_stage(0)
                elif event.key == pygame.K_r and self.state in ("play", "clear"):
                    self.load_stage(self.stage_index)
                elif event.key in (pygame.K_n, pygame.K_RETURN, pygame.K_SPACE) and self.state == "clear":
                    self.next_stage()
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE) and self.state == "course":
                    self.state = "title"
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == "title":
                    self.click_title(event.pos)
                    continue
                if self.state == "clear" and self.clear_time > 0.6:
                    self.next_stage()
                    continue
                if self.state == "course":
                    self.state = "title"
                    continue
                if self.can_shoot():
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

    def toggle_fullscreen(self):
        """F11: 전체 화면 (게임 화면 비율은 그대로 두고 모니터에 맞게 확대). 실패하면 창 모드 유지"""
        try:
            self.fullscreen = not getattr(self, "fullscreen", False)
            flags = (pygame.FULLSCREEN | pygame.SCALED) if self.fullscreen else 0
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
        except Exception:
            self.fullscreen = False
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT))

    def title_buttons(self):
        w, h, gap = 200, 74, 18
        x0 = WIDTH / 2 - (3 * w + 2 * gap) / 2
        return [pygame.Rect(int(x0 + (i % 3) * (w + gap)), 430 + (i // 3) * (h + gap), w, h)
                for i in range(len(STAGES))]

    def click_title(self, pos):
        for i, r in enumerate(self.title_buttons()):
            if r.collidepoint(pos):
                self.sounds.play("click")
                self.scores = [None] * len(STAGES)
                self.load_stage(i)
                return

    # ---------- 규칙 ----------
    def check_out_of_bounds(self):
        c = self.ball.center
        if c.x < -OB_MARGIN or c.x > WIDTH + OB_MARGIN or c.y < -OB_MARGIN or c.y > HEIGHT + OB_MARGIN:
            self.strokes += 1                       # 벌타 +1, 직전 샷 위치에서 다시
            self.ball = make_ball(self.last_shot_pos)
            self.world.bodies = [self.ball]
            self.trail = []
            self.sounds.play("ob")
            self.popups.append(["OB  +1타", (WIDTH / 2, HEIGHT / 2 - 60), 1.5, vis.RED])

    def check_hole(self):
        track_air(self.ball, self.world)
        kind = None if self.holed else hole_kind(self.ball, self.stage)
        if not kind and not self.holed and near_miss(self.ball, self.stage) and self.time - self.last_miss > 1.0:
            self.last_miss = self.time
            self.popups.append(["아깝다! 너무 빨라요", (WIDTH / 2, 150), 1.4, vis.GOLD])
        if kind:
            self.holed = True
            self.hole_text = "다이렉트 홀인!" if kind == "dunk" else "홀인!"
            self.ball.held = True                   # 홀에 들어간 공은 물리 계산에서 뺀다
            self.ball.velocity = Vector2D(0, 0)
            self.ball.angular_velocity = 0
            pos = to_screen(self.ball.center)
            self.particles.burst(pos, 90, None, speed=320, life=1.4, size=4, gravity=260,
                                 spread=[vis.GOLD, vis.RED, (120, 200, 255), vis.GREEN, vis.WHITE])
            self.sounds.play("hole")
            i = self.stage_index
            self.scores[i] = self.strokes
            if self.best[i] is None or self.strokes < self.best[i]:
                self.best[i] = self.strokes
            self.clear_time = 0.0

    # ---------- 진행 ----------
    def update(self):
        dt = 1 / RENDER_FPS
        self.time += dt
        self.particles.update(dt)
        if self.state == "play":
            self.intro_time = max(0.0, getattr(self, "intro_time", 0) - dt)
        for p in self.popups:
            p[2] -= dt
        self.popups = [p for p in self.popups if p[2] > 0]
        if self.state == "title":
            return
        if self.holed:
            self.clear_time += dt
            if self.state == "play" and self.clear_time > 1.2:
                self.state = "clear"
            return
        was_touching = id(self.ball) in self.world.touching
        speed_before = self.ball.velocity.magnitude()
        for _ in range(SUBSTEPS):
            self.world.step(DT)
            self.check_hole()
            if self.holed:
                break
        touching = id(self.ball) in self.world.touching
        if not self.ball.held:
            if touching:
                mat = getattr(self.surface_under_ball(), "material", "grass")
                if not was_touching and self.air_time > 0.15 and speed_before > 40:
                    color, mult = {"sand": ((215, 170, 100), 2.0), "ice": ((210, 245, 255), 1.0),
                                   "rock": ((170, 170, 180), 0.8)}.get(mat, ((150, 220, 140), 1.0))
                    for p in self.world.contact_points[:1]:
                        self.particles.burst(to_screen(p), int(min(40, speed_before / 8 * mult)), color,
                                             speed=min(180, speed_before * 0.5), life=0.6 * mult, size=3)
                    self.sounds.play("land", speed_before / 300)
                elif mat == "ice" and self.ball.velocity.magnitude() > 40 and int(self.time * 60) % 3 == 0:
                    for p in self.world.contact_points[:1]:   # 얼음 위를 미끄러지면 반짝이 꼬리
                        self.particles.burst(to_screen(p), 2, (230, 250, 255), speed=40, life=0.4, size=2)
                self.air_time = 0.0
            else:
                self.air_time += dt
            self.trail.append(to_screen(self.ball.center))
            self.trail = self.trail[-TRAIL_LENGTH:]
        self.check_out_of_bounds()

    def surface_under_ball(self):
        """공이 지금 닿아 있는 행성 (없으면 None)"""
        if id(self.ball) not in self.world.touching:
            return None
        best = min(self.world.planets, key=lambda p: Vector2D.distance(self.ball.center, p.center) - p.radius)
        if Vector2D.distance(self.ball.center, best.center) - best.radius < self.ball.radius + 3:
            return best
        return None

    def ball_state(self):
        b = self.ball
        if self.holed:
            return "홀인!"
        if b.held:
            return "공을 드래그해서 치세요"
        if b.sleeping:
            return "멈춤 — 다음 샷!"
        if id(b) not in self.world.touching:
            return "날아가는 중"
        if not self.contact_model.enabled:
            return "미끄러짐 (마찰 없음 → 멈추지 않음)"
        surf = self.surface_under_ball()
        name = {"ice": "얼음 위", "sand": "모래 위", "rock": "암석 위", "grass": "잔디 위"}.get(
            getattr(surf, "material", ""), "")
        prefix = f"{name}: " if name else ""
        if b.slip_speed > 2:
            if getattr(surf, "material", "") == "ice":
                return prefix + "마찰이 거의 없어 회전 없이 미끄러짐"
            return prefix + "미끄러짐 → 마찰이 회전을 거는 중"
        if getattr(surf, "material", "") == "sand":
            return prefix + "구름 저항이 커서 금방 멈춤"
        return prefix + "구름 (v = ω×R) → 서서히 멈추는 중"

    # ---------- 그리기 ----------
    def draw_world(self):
        s = self.screen
        s.blit(self.background, (0, 0))
        vis.draw_twinkles(s, self.twinkles, self.time)
        s.blit(self.field_overlay, (0, 0))
        for planet, img in zip(self.world.planets, self.planet_images):
            c = to_screen(planet.center)
            s.blit(img, (c[0] - img.get_width() // 2, c[1] - img.get_height() // 2))
            label = getattr(planet, "mu_label", "")
            if label and planet.material != "grass":
                vis.text(s, self.small, label, (c[0], c[1] - 9), (20, 24, 40), anchor="midtop", shadow=False)
        for rock in self.world.obstacles:
            vis.draw_asteroid(s, [to_screen(v) for v in rock.get_vertices()])
        hole = self.stage["hole"]
        out = (hole - self.stage["hole_planet"].center).normalize()
        vis.draw_hole(s, hole, out, self.time, to_screen)

        # 궤적: 오래된 점일수록 옅게
        n = len(self.trail)
        for i in range(0, n, 3):
            a = (i + 1) / n
            col = vis.lerp_color((40, 40, 80), (170, 190, 255), a)
            pygame.draw.circle(s, col, self.trail[i], 1 if a < 0.6 else 2)

        # 멈춰서 칠 수 있을 때 공 주위에 맥박 치는 고리
        bp = to_screen(self.ball.center)
        if self.can_shoot() and not self.dragging:
            r = int(self.ball.radius + 6 + 3 * math.sin(self.time * 5))
            pygame.draw.circle(s, vis.GOLD, bp, r, 2)

        if self.dragging and self.drag_start and self.drag_now:
            self.draw_aim(bp)
        if not self.holed:
            vis.draw_ball(s, bp, int(self.ball.radius), self.ball.angle)
        for p in self.world.contact_points:
            pygame.draw.circle(s, (90, 255, 140), to_screen(p), 2)
        self.particles.draw(s)

    def draw_aim(self, bp):
        s = self.screen
        v = self.launch_velocity()
        t = v.magnitude() / MAX_SPEED
        col = vis.power_color(t)
        pts = self.preview_path(v)
        for k, p in enumerate(pts):
            u = k / max(1, len(pts))
            pygame.draw.circle(s, vis.lerp_color(col, (60, 60, 90), u), p, max(1, int(4 - 2.5 * u)))
        # 당긴 고무줄
        pygame.draw.line(s, (200, 200, 220), bp, self.drag_now, 1)
        # 파워 게이지
        x, y = bp[0] - 40, bp[1] + 22
        vis.bar(s, (x, y, 80, 8), t, 1.0, col)
        vis.text(s, self.small, f"파워 {int(t * 100)}%", (bp[0], y + 12), col, anchor="midtop")

    def draw_hud(self):
        s = self.screen
        i = self.stage_index
        vis.panel(s, (12, 12, 300, 66))
        vis.text(s, self.mid, f"STAGE {i + 1}", (26, 18), vis.GOLD)
        vis.text(s, self.small, self.stage["name"].split(". ", 1)[-1], (140, 25), vis.MUTED)
        vis.text(s, self.font, f"PAR {PARS[i]}", (26, 47))
        vis.text(s, self.font, f"타수 {self.strokes}", (130, 47), vis.WHITE)

        on = self.contact_model.enabled
        label = "마찰 ON" if on else "마찰 OFF · 수업 모델"
        col = vis.GREEN if on else vis.RED
        img = self.font.render(label, True, (15, 15, 20))
        w = img.get_width() + 28
        pygame.draw.rect(s, col, (WIDTH - w - 14, 16, w, 32), border_radius=16)
        s.blit(img, (WIDTH - w - 14 + 14, 16 + (32 - img.get_height()) // 2))
        vis.text(s, self.small, "F 키로 바꾸기", (WIDTH - 16, 52), vis.MUTED, anchor="topright")

        # 물리 패널: 공 속도 v 와 ω×R 을 막대로 — 두 막대가 같아지면 '구름'
        x, y = 12, HEIGHT - 118
        vis.panel(s, (x, y, 360, 86))
        speed = self.ball.velocity.magnitude()
        spin = abs(self.ball.angular_velocity) * self.ball.radius
        top = 250
        vis.text(s, self.small, "공 속도 v", (x + 14, y + 10), vis.TEXT, shadow=False)
        vis.bar(s, (x + 110, y + 13, 170, 10), speed, top, (120, 180, 255))
        vis.text(s, self.small, f"{speed:5.0f}", (x + 340, y + 8), vis.MUTED, anchor="topright", shadow=False)
        vis.text(s, self.small, "회전 ω×R", (x + 14, y + 32), vis.TEXT, shadow=False)
        vis.bar(s, (x + 110, y + 35, 170, 10), spin, top, (255, 130, 110))
        vis.text(s, self.small, f"{spin:5.0f}", (x + 340, y + 30), vis.MUTED, anchor="topright", shadow=False)
        vis.text(s, self.small, self.ball_state(), (x + 14, y + 56), vis.GOLD, shadow=False)

        help_text = "드래그: 당겼다 놓기   F: 마찰   R: 다시   1~6: 스테이지   M: 소리   F11: 전체 화면   ESC: 타이틀"
        vis.text(s, self.small, help_text, (WIDTH - 12, HEIGHT - 22), (130, 135, 160), anchor="topright",
                 shadow=False)

        if getattr(self, "intro_time", 0) > 0 and self.stage.get("tip"):
            a = min(1.0, self.intro_time / 0.5)
            img = self.font.render(self.stage["tip"], True, vis.GOLD)
            w = img.get_width() + 40
            band = pygame.Surface((w, 44), pygame.SRCALPHA)
            band.fill((10, 12, 28, int(200 * a)))
            s.blit(band, ((WIDTH - w) // 2, 92))
            img.set_alpha(int(255 * a))
            s.blit(img, ((WIDTH - img.get_width()) // 2, 92 + (44 - img.get_height()) // 2))

        for msg, pos, life, col in self.popups:
            img = self.big.render(msg, True, col)
            img.set_alpha(int(255 * min(1.0, life)))
            s.blit(img, img.get_rect(center=(pos[0], pos[1] - (1.5 - life) * 30)))

        if self.holed and self.state == "play":
            k = min(1.0, self.clear_time / 0.3)
            scale = 0.5 + 0.7 * k - 0.2 * max(0.0, k - 0.8) * 5
            img = self.huge.render(getattr(self, "hole_text", "홀인!"), True, vis.GOLD)
            img = pygame.transform.rotozoom(img, 0, max(0.1, scale))
            s.blit(img, img.get_rect(center=(WIDTH / 2, HEIGHT / 2 - 40)))

    def draw_clear(self):
        s = self.screen
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        s.blit(shade, (0, 0))
        r = pygame.Rect(0, 0, 440, 280)
        r.center = (WIDTH // 2, HEIGHT // 2)
        vis.panel(s, r, alpha=230, radius=18, border=vis.GOLD)
        i = self.stage_index
        vis.text(s, self.mid, f"STAGE {i + 1} 클리어", (r.centerx, r.y + 26), vis.MUTED, anchor="midtop")
        vis.text(s, self.huge, score_name(self.strokes, PARS[i]), (r.centerx, r.y + 64), vis.GOLD,
                 anchor="midtop")
        vis.text(s, self.font, f"{self.strokes}타  (PAR {PARS[i]})", (r.centerx, r.y + 170), anchor="midtop")
        nxt = "다음 스테이지 ▶" if i + 1 < len(STAGES) else "스코어카드 보기 ▶"
        vis.text(s, self.font, f"클릭 / N : {nxt}      R : 다시", (r.centerx, r.y + 222), vis.GREEN,
                 anchor="midtop")

    def draw_course(self):
        s = self.screen
        s.blit(self.background, (0, 0))
        vis.draw_twinkles(s, self.twinkles, self.time)
        self.particles.draw(s)
        vis.text(s, self.big, "코스 완료!", (WIDTH / 2, 80), vis.GOLD, anchor="center")
        r = pygame.Rect(0, 0, 560, 90 + 40 * len(STAGES))
        r.center = (WIDTH // 2, 340)
        vis.panel(s, r, alpha=220, radius=18)
        cols = [r.x + 60, r.x + 220, r.x + 330, r.x + 450]
        for c, h in zip(cols, ["스테이지", "PAR", "타수", "결과"]):
            vis.text(s, self.font, h, (c, r.y + 24), vis.MUTED)
        total = 0
        for i in range(len(STAGES)):
            y = r.y + 64 + i * 40
            sc = self.scores[i]
            vis.text(s, self.font, STAGES[i]().get("name").split(" (")[0], (cols[0], y))
            vis.text(s, self.font, str(PARS[i]), (cols[1], y))
            vis.text(s, self.font, "-" if sc is None else str(sc), (cols[2], y), vis.WHITE)
            vis.text(s, self.font, "-" if sc is None else score_name(sc, PARS[i]), (cols[3], y), vis.GOLD)
            total += sc or 0
        par_total = sum(PARS)
        diff = total - par_total
        vis.text(s, self.mid, f"합계 {total}타  (PAR {par_total}, {diff:+d})", (WIDTH / 2, r.bottom + 40),
                 vis.WHITE, anchor="center")
        vis.text(s, self.font, "클릭 / Enter : 타이틀로", (WIDTH / 2, r.bottom + 90), vis.MUTED, anchor="center")
        if int(self.time * 3) % 2 == 0 and len(self.particles.items) < 60:
            self.particles.burst((WIDTH * (0.2 + 0.6 * (math.sin(self.time * 1.7) * 0.5 + 0.5)), 90), 20, None,
                                 speed=240, life=1.3, size=3, gravity=200,
                                 spread=[vis.GOLD, vis.RED, (120, 200, 255), vis.GREEN])

    def draw_title(self):
        s = self.screen
        s.blit(self.background, (0, 0))
        vis.draw_twinkles(s, self.twinkles, self.time)
        cx, cy = WIDTH // 2, 270
        img = self.title_planet
        s.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2 + 20))
        # 행성 주위를 도는 공
        a = self.time * 1.3
        bx, by = cx + math.cos(a) * 190, cy + 20 + math.sin(a) * 70
        for k in range(1, 18):
            aa = a - k * 0.06
            pygame.draw.circle(s, vis.lerp_color((40, 40, 90), (170, 190, 255), 1 - k / 18),
                               (int(cx + math.cos(aa) * 190), int(cy + 20 + math.sin(aa) * 70)), 2)
        vis.draw_ball(s, (int(bx), int(by)), 10, -a * 3)
        vis.text(s, self.huge, "GRAVITY GOLF", (cx, 110), vis.GOLD, anchor="center")
        vis.text(s, self.font, "행성의 중력으로 휘어 치고, 마찰로 굴러 멈추는 우주 골프", (cx, 170), vis.TEXT,
                 anchor="center")
        mouse = pygame.mouse.get_pos()
        for i, r in enumerate(self.title_buttons()):
            hover = r.collidepoint(mouse)
            vis.panel(s, r, alpha=230 if hover else 190, radius=14, border=vis.GOLD if hover else (70, 80, 120))
            vis.text(s, self.mid, f"STAGE {i + 1}", (r.centerx, r.y + 8), vis.GOLD, anchor="midtop")
            vis.text(s, self.small, STAGES[i]().get("name").split(". ", 1)[-1], (r.centerx, r.y + 38), vis.TEXT,
                     anchor="midtop")
            best = self.best[i]
            vis.text(s, self.small, f"PAR {PARS[i]}" + ("" if best is None else f"  ·  최고 {best}타"),
                     (r.centerx, r.y + 55), vis.MUTED, anchor="midtop")
        vis.text(s, self.font, "스테이지를 클릭하거나 Enter로 시작", (cx, 640), vis.MUTED, anchor="center")
        vis.text(s, self.small, "SWCON211 게임프로그래밍입문 텀프로젝트 · 신상용", (cx, 670), (110, 115, 140),
                 anchor="center")

    def draw(self):
        if self.state == "title":
            self.draw_title()
        elif self.state == "course":
            self.draw_course()
        else:
            self.draw_world()
            self.draw_hud()
            if self.state == "clear":
                self.draw_clear()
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
