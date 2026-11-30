"""
그리기 도우미 — 배경·행성·공·깃발·입자 효과  —  [내 구현, 물리와 무관]

물리 계산(engine/)은 전혀 건드리지 않고 '보이는 것'만 담당한다.
무거운 그림(배경, 행성 음영)은 스테이지를 불러올 때 한 번만 그려 두고(캐시) 매 프레임 붙여 넣는다.
"""
import math
import random

import pygame

# 색 팔레트
SPACE_TOP = (8, 10, 26)
SPACE_BOTTOM = (28, 16, 52)
WHITE = (245, 245, 240)
GOLD = (255, 205, 70)
RED = (235, 70, 70)
GREEN = (90, 210, 120)
TEXT = (235, 238, 245)
MUTED = (150, 158, 180)
PANEL = (16, 20, 40, 190)

# 행성 색: (밝은 쪽, 어두운 쪽, 표면 테두리) — 표면 재질(마찰)마다 다르게
PLANET_STYLES = {
    "grass": ((120, 200, 140), (30, 80, 70), (150, 235, 150)),    # 잔디: 초록
    "ice":   ((225, 245, 255), (70, 125, 180), (210, 245, 255)),  # 얼음: 하늘색·흰색
    "sand":  ((245, 205, 130), (150, 90, 45), (255, 225, 160)),   # 모래: 주황·노랑
    "rock":  ((195, 195, 205), (65, 65, 80), (215, 215, 225)),    # 암석 달: 회색
}


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


# ---------------------------------------------------------------- 배경
def make_background(w, h, seed=7):
    rnd = random.Random(seed)
    surf = pygame.Surface((w, h))
    for y in range(h):
        pygame.draw.line(surf, lerp_color(SPACE_TOP, SPACE_BOTTOM, y / h), (0, y), (w, y))
    # 성운: 작은 그림에 반투명 원을 그린 뒤 크게 늘려 흐릿하게
    neb = pygame.Surface((w // 8, h // 8), pygame.SRCALPHA)
    for _ in range(7):
        color = rnd.choice([(90, 60, 170), (40, 90, 160), (150, 60, 120)])
        x, y = rnd.randint(0, w // 8), rnd.randint(0, h // 8)
        for r in range(rnd.randint(10, 22), 0, -2):
            pygame.draw.circle(neb, color + (6,), (x, y), r)
    surf.blit(pygame.transform.smoothscale(neb, (w, h)), (0, 0))
    stars = []
    for _ in range(220):
        x, y = rnd.randint(0, w - 1), rnd.randint(0, h - 1)
        b = rnd.randint(70, 200)
        surf.set_at((x, y), (b, b, min(255, b + 30)))
        if rnd.random() < 0.18:                       # 반짝이는 큰 별 (매 프레임 따로 그림)
            stars.append((x, y, rnd.uniform(0, math.tau), rnd.uniform(1.5, 3.5)))
    return surf, stars


def draw_twinkles(screen, stars, t):
    for x, y, phase, speed in stars:
        a = 0.5 + 0.5 * math.sin(t * speed + phase)
        b = int(150 + 105 * a)
        r = 1 if a < 0.7 else 2
        pygame.draw.circle(screen, (b, b, 255), (x, y), r)


# ---------------------------------------------------------------- 행성
def make_planet_surface(radius, material="grass", seed=0):
    """빛이 왼쪽 위에서 오는 공 모양 음영 + 대기 빛 + 표면 테두리 + 크레이터(얼음은 반짝임)"""
    if isinstance(material, int):
        material = list(PLANET_STYLES)[material % len(PLANET_STYLES)]
    light, dark, rim = PLANET_STYLES[material]
    glow = 26
    size = int(radius * 2 + glow * 2)
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    # 대기 빛 (바깥으로 갈수록 옅게)
    for i in range(glow, 0, -2):
        alpha = int(40 * (1 - i / glow) ** 2)
        pygame.draw.circle(surf, rim + (alpha,), (c, c), int(radius + i))
    # 몸통: 빛 방향으로 치우친 동심원을 겹쳐 그려 둥근 음영을 만든다
    steps = 40
    for i in range(steps):
        t = i / (steps - 1)
        r = radius * (1 - t * 0.92)
        off = radius * 0.35 * t
        pygame.draw.circle(surf, lerp_color(dark, light, t ** 0.8),
                           (int(c - off), int(c - off)), max(1, int(r)))
    # 크레이터 (몸통 안쪽에만)
    rnd = random.Random(seed)
    body = pygame.Surface((size, size), pygame.SRCALPHA)
    for _ in range(0 if material == "ice" else int(radius / 18)):
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(0, radius * 0.75)
        cr = rnd.uniform(radius * 0.05, radius * 0.13)
        x, y = c + d * math.cos(a), c + d * math.sin(a)
        pygame.draw.circle(body, (0, 0, 0, 38), (int(x), int(y)), int(cr))
        pygame.draw.circle(body, (255, 255, 255, 22), (int(x - cr * 0.25), int(y - cr * 0.25)), int(cr * 0.7))
    if material == "ice":                         # 얼음: 비스듬한 반짝임
        for k in range(3):
            a0 = 3.6 + k * 0.35
            pygame.draw.arc(body, (255, 255, 255, 90), (c - radius * 0.75, c - radius * 0.75,
                            radius * 1.5, radius * 1.5), a0, a0 + 0.5, 3)
    if material == "sand":                        # 모래: 작은 점
        for _ in range(int(radius * 1.5)):
            a = rnd.uniform(0, math.tau)
            d = rnd.uniform(0, radius * 0.95)
            pygame.draw.circle(body, (120, 70, 30, 60), (int(c + d * math.cos(a)), int(c + d * math.sin(a))), 1)
    surf.blit(body, (0, 0))
    # 표면 테두리
    pygame.draw.circle(surf, rim, (c, c), int(radius), 4)
    pygame.draw.circle(surf, lerp_color(rim, (255, 255, 255), 0.4), (c, c), int(radius) - 4, 1)
    return surf


# ---------------------------------------------------------------- 중력권
def make_field_overlay(w, h, planets, to_screen):
    """행성마다 중력권을 옅은 원 + 점선 테두리로. 이 원 밖에서는 중력이 0 (engine/gravity.py)"""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for p in planets:
        c = to_screen(p.center)
        rf = int(p.field_radius)
        _, _, rim = PLANET_STYLES.get(getattr(p, "material", "grass"), PLANET_STYLES["grass"])
        strength = min(1.0, getattr(p, "surface_gravity", 200) / 300)   # 센 행성일수록 진하게
        for i in range(8):
            rr = int(p.radius + (rf - p.radius) * (i + 1) / 8)
            pygame.draw.circle(surf, rim + (int(3 + 6 * strength),), c, rr)
        n = max(24, int(rf / 6))
        for k in range(n):
            if k % 2:
                continue
            a0, a1 = k / n * math.tau, (k + 1) / n * math.tau
            pygame.draw.line(surf, rim + (int(50 + 60 * strength),), (c[0] + rf * math.cos(a0), c[1] + rf * math.sin(a0)),
                             (c[0] + rf * math.cos(a1), c[1] + rf * math.sin(a1)), 1)
    return surf


def draw_asteroid(screen, pts):
    pygame.draw.polygon(screen, (105, 100, 110), pts)
    pygame.draw.polygon(screen, (60, 56, 66), pts, 3)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    pygame.draw.circle(screen, (80, 76, 88), (int(cx - 5), int(cy + 3)), 5)
    pygame.draw.circle(screen, (135, 130, 142), (int(cx + 6), int(cy - 6)), 3)


# ---------------------------------------------------------------- 판(예전 스테이지 3, 지금은 안 씀)
def draw_board(screen, pts, kind, font, label):
    if kind == "ice":
        pygame.draw.polygon(screen, (175, 225, 250), pts)
        pygame.draw.polygon(screen, (235, 250, 255), pts, 2)
        # 반짝이는 사선
        (x0, y0), (x1, y1) = pts[3], pts[2]
        for k in range(1, 6):
            t = k / 6
            x, y = lerp(x0, x1, t), lerp(y0, y1, t)
            pygame.draw.line(screen, (255, 255, 255), (x - 6, y + 4), (x + 4, y - 6), 2)
    else:
        pygame.draw.polygon(screen, (125, 85, 50), pts)
        (x0, y0), (x1, y1) = pts[3], pts[2]
        (x2, y2), (x3, y3) = pts[0], pts[1]
        for k in range(1, 18):                      # 거친 결 (나무·잔디 느낌)
            t = k / 18
            pygame.draw.line(screen, (95, 62, 35), (lerp(x0, x1, t), lerp(y0, y1, t)),
                             (lerp(x2, x3, t), lerp(y2, y3, t)), 2)
        pygame.draw.line(screen, (120, 200, 90), pts[3], pts[2], 4)   # 윗면 잔디
        pygame.draw.polygon(screen, (70, 45, 25), pts, 2)
    cx = sum(p[0] for p in pts) / 4
    cy = sum(p[1] for p in pts) / 4
    img = font.render(label, True, (235, 245, 255) if kind == "ice" else (240, 210, 160))
    screen.blit(img, (cx - img.get_width() / 2, cy + 16))


# ---------------------------------------------------------------- 공
def draw_ball(screen, pos, radius, angle):
    x, y = pos
    pygame.draw.circle(screen, (20, 20, 30), (x + 1, y + 2), radius)          # 그림자
    pygame.draw.circle(screen, (200, 200, 205), (x, y), radius)
    pygame.draw.circle(screen, (250, 250, 248), (x - 1, y - 1), radius - 2)
    pygame.draw.circle(screen, (255, 255, 255), (x - 3, y - 3), 2)            # 하이라이트
    # 회전 표시: 공에 찍힌 빨간 줄 (화면 y가 뒤집혀 있으므로 각도에 - )
    ex = x + math.cos(-angle) * (radius - 1)
    ey = y + math.sin(-angle) * (radius - 1)
    pygame.draw.line(screen, RED, (x, y), (ex, ey), 2)
    ox = x - math.cos(-angle) * (radius - 3)
    oy = y - math.sin(-angle) * (radius - 3)
    pygame.draw.circle(screen, (60, 90, 200), (int(ox), int(oy)), 2)


# ---------------------------------------------------------------- 홀·깃발
def draw_hole(screen, hole, out, t, to_screen):
    """hole: 표면 위 홀 위치(물리 좌표), out: 바깥 방향 단위 벡터"""
    side = (-out.y, out.x)
    hs = to_screen(hole)
    # 컵: 표면을 따라 납작한 검은 타원 (다각형으로 근사)
    pts = []
    for k in range(16):
        a = k / 16 * math.tau
        px = hole.x + side[0] * 12 * math.cos(a) + out.x * 4 * math.sin(a)
        py = hole.y + side[1] * 12 * math.cos(a) + out.y * 4 * math.sin(a)
        pts.append(to_screen((px, py)))
    pygame.draw.polygon(screen, (10, 10, 14), pts)
    # 깃대
    top = (hole.x + out.x * 48, hole.y + out.y * 48)
    pygame.draw.line(screen, (230, 230, 230), hs, to_screen(top), 2)
    # 펄럭이는 깃발
    flag = []
    for k in range(7):
        u = k / 6
        wave = math.sin(t * 6 - u * 4) * 3 * u
        px = top[0] + side[0] * 22 * u - out.x * wave + side[0] * wave * 0.2
        py = top[1] + side[1] * 22 * u - out.y * wave + side[1] * wave * 0.2
        flag.append(to_screen((px, py)))
    for k in range(6, -1, -1):
        u = k / 6
        wave = math.sin(t * 6 - u * 4) * 3 * u
        px = top[0] - out.x * 12 + side[0] * 22 * u - out.x * wave
        py = top[1] - out.y * 12 + side[1] * 22 * u - out.y * wave
        flag.append(to_screen((px, py)))
    pygame.draw.polygon(screen, RED, flag)


# ---------------------------------------------------------------- 입자
class Particles:
    def __init__(self):
        self.items = []          # [x, y, vx, vy, life, max_life, color, size, gravity]

    def burst(self, pos, count, color, speed=120, life=0.7, size=3, gravity=0.0, spread=None):
        for _ in range(count):
            a = random.uniform(0, math.tau)
            s = random.uniform(0.3, 1.0) * speed
            c = color if spread is None else random.choice(spread)
            self.items.append([pos[0], pos[1], math.cos(a) * s, math.sin(a) * s,
                               life, life, c, size, gravity])

    def update(self, dt):
        alive = []
        for p in self.items:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += p[8] * dt
            p[2] *= 0.97
            p[3] *= 0.97
            p[4] -= dt
            if p[4] > 0:
                alive.append(p)
        self.items = alive

    def draw(self, screen):
        for x, y, _, _, life, max_life, color, size, _ in self.items:
            r = max(1, int(size * life / max_life + 0.5))
            pygame.draw.circle(screen, color, (int(x), int(y)), r)


# ---------------------------------------------------------------- UI 조각
def panel(screen, rect, alpha=190, radius=12, border=None):
    surf = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    pygame.draw.rect(surf, (16, 20, 40, alpha), surf.get_rect(), border_radius=radius)
    if border:
        pygame.draw.rect(surf, border, surf.get_rect(), 2, border_radius=radius)
    screen.blit(surf, rect[:2])


def text(screen, font, s, pos, color=TEXT, anchor="topleft", shadow=True):
    img = font.render(s, True, color)
    r = img.get_rect(**{anchor: pos})
    if shadow:
        sh = font.render(s, True, (0, 0, 0))
        sh.set_alpha(140)
        screen.blit(sh, (r.x + 2, r.y + 2))
    screen.blit(img, r)
    return r


def bar(screen, rect, value, max_value, color):
    x, y, w, h = rect
    pygame.draw.rect(screen, (40, 46, 70), rect, border_radius=h // 2)
    fill = int(w * max(0.0, min(1.0, value / max_value)))
    if fill > 0:
        pygame.draw.rect(screen, color, (x, y, fill, h), border_radius=h // 2)


def power_color(t):
    if t < 0.5:
        return lerp_color(GREEN, GOLD, t * 2)
    return lerp_color(GOLD, RED, (t - 0.5) * 2)
