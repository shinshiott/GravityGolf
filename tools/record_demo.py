"""
실행 영상 자동 녹화  —  [보조 도구, 게임 코드와 별개]

실제 게임(game/main.py 의 Game)을 화면 없이 돌리면서, 정해진 샷을 자동으로 치고
매 프레임을 ffmpeg 로 넘겨 mp4 를 만든다. 사람이 마우스로 친 것과 같은 코드 경로
(드래그 → launch_velocity → shoot)를 그대로 쓴다.

장면
    1) 스테이지 1, 마찰 OFF(수업 모델) — 착지 후 영원히 미끄러짐
    2) 같은 샷, 마찰 ON — 미끄럼 → 구름 → 멈춤
    3) 스테이지 1 홀인(조준 미리보기),  4) 스테이지 4 모래 위 홀,  5) 스테이지 3 얼음 위 다이렉트 홀인

실행:  python tools/record_demo.py  출력.mp4      (ffmpeg 필요)
"""
import os
import subprocess
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame                                     # noqa: E402
from components.vector import Vector2D           # noqa: E402
from game import main as gm                       # noqa: E402

FPS = 60


class Recorder:
    def __init__(self, out_path):
        self.game = gm.Game()
        self.caption_font = gm.load_font(24)
        self.title_font = gm.load_font(40)
        self.caption = ""
        self.proc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{gm.WIDTH}x{gm.HEIGHT}", "-r", str(FPS), "-i", "-",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", out_path],
            stdin=subprocess.PIPE)

    def frame(self, draw_game=True):
        g = self.game
        if draw_game:
            g.draw()          # 게임 화면 (타이틀·플레이·결과창 모두)
        if self.caption:
            bar = pygame.Surface((gm.WIDTH, 44), pygame.SRCALPHA)
            bar.fill((0, 0, 0, 190))
            g.screen.blit(bar, (0, gm.HEIGHT - 172))
            text = self.caption_font.render(self.caption, True, (255, 230, 120))
            g.screen.blit(text, ((gm.WIDTH - text.get_width()) // 2, gm.HEIGHT - 164))
        self.proc.stdin.write(pygame.image.tostring(g.screen, "RGB"))

    def title(self, lines, seconds):
        s = self.game.screen
        for _ in range(int(seconds * FPS)):
            s.fill(gm.BG)
            for i, (text, big) in enumerate(lines):
                f = self.title_font if big else self.caption_font
                img = f.render(text, True, (240, 240, 240) if big else (190, 190, 200))
                s.blit(img, ((gm.WIDTH - img.get_width()) // 2, 260 + i * 56))
            self.frame(draw_game=False)

    def play(self, seconds, stop_when_done=False):
        g = self.game
        for i in range(int(seconds * FPS)):
            g.update()
            self.frame()
            if stop_when_done and (g.holed or g.ball.sleeping) and i > 0:
                hold = 3.0 if g.holed else 1.5     # 홀인이면 결과창까지 보여준다
                for _ in range(int(hold * FPS)):
                    g.update()
                    self.frame()
                return

    def shoot(self, vx, vy, aim_seconds=0.8):
        """마우스 드래그를 흉내 낸다: 당기는 위치를 계산해 조준선을 보여 준 뒤 발사"""
        g = self.game
        start = gm.to_screen(g.ball.center)
        v = Vector2D(vx, vy)
        t = min(1.0, (v.magnitude() / gm.MAX_SPEED)) ** (1 / gm.POWER_CURVE)
        pull = v.normalize() * (gm.MAX_PULL * t)
        now = gm.to_screen(g.ball.center - pull)
        g.dragging, g.drag_start, g.drag_now = True, start, now
        for _ in range(int(aim_seconds * FPS)):
            self.frame()
        g.dragging = False
        g.shoot()
        g.ball.velocity = Vector2D(vx, vy)   # 화면 픽셀 반올림 오차 없이 정확히 같은 샷

    def close(self):
        self.proc.stdin.close()
        self.proc.wait()


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "demo.mp4"
    r = Recorder(out)
    g = r.game
    g.state = "title"
    r.caption = ""
    for _ in range(int(3.5 * FPS)):
        g.update()
        r.frame()

    g.load_stage(0)
    g.contact_model.enabled = False
    r.caption = "① 마찰 OFF (수업 모델): 착지 후 회전 없이 영원히 미끄러진다"
    r.shoot(180, 120)
    r.play(9)

    g.load_stage(0)
    g.contact_model.enabled = True
    r.caption = "② 같은 샷, 마찰 ON: 미끄럼 → 회전이 걸려 구름(v = ω×R) → 멈춤"
    r.shoot(180, 120)
    r.play(10, stop_when_done=True)

    g.load_stage(0)
    r.caption = "③ 조준하면 궤적이 미리 보인다 · 홀 위에서 느려지면 굴러 들어감"
    r.shoot(*SHOTS[0], aim_seconds=1.5)
    r.play(12, stop_when_done=True)

    g.load_stage(3)
    r.caption = "④ 모래(μ 0.9) 위 홀: 굴러가지 않으니 정확히 떨어뜨리거나 꽂아야"
    r.shoot(*SHOTS[1], aim_seconds=1.2)
    r.play(12, stop_when_done=True)

    g.load_stage(2)
    r.caption = "⑤ 얼음 위 홀: 굴리면 지나치기 쉽다 → 수직으로 꽂으면 다이렉트 홀인"
    r.shoot(*SHOTS[2], aim_seconds=1.2)
    r.play(12, stop_when_done=True)

    g.load_stage(4)
    r.caption = "⑥ 소행성 당구: 중력 없는 소행성에 여러 번 튕겨 건너편 홀로"
    r.shoot(*SHOTS[3], aim_seconds=1.2)
    r.play(10, stop_when_done=True)

    r.caption = ""
    r.title([("마찰이 있어야 공이 멈추고, 골프가 성립한다", True),
             ("github.com/shinshiott/GravityGolf", False)], 3)
    r.close()
    print("저장:", out)


# 화면 없이 미리 찾아 둔, 한 번에 홀인되는 샷 (속도 px/s, 각도 도)


def polar(speed, deg):
    import math
    return (speed * math.cos(math.radians(deg)), speed * math.sin(math.radians(deg)))


SHOTS = [polar(225, 0), polar(250, 32), polar(250, 168), polar(220, 52)]

if __name__ == "__main__":
    main()
