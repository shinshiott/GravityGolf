"""
수치 비교 실험  —  [내 구현]  (기획서 「수치 비교 실험」)

같은 샷을 조건만 바꿔 화면 없이 자동으로 치고, 결과를 표와 그래프로 저장한다.
    샷      : 스테이지 1, 꼭대기에서 (180, 120) px/s 로 발사 (세션 1·2와 같은 샷)
    시간    : 최대 30초, 물리 dt = 1/360초 (게임과 같음)
    대기 저항: 끔 (접촉 모델만 비교. 중력은 게임과 같은 g R / r, 스테이지 1 행성 g = 285)

조건 (공과 행성에 같은 μ를 넣는다 → 곱의 제곱근으로 합쳐도 같은 값)
    A. 수업 모델(마찰 없음)          μs/μk = 0 / 0       (ContactModel.enabled = False)
    B. 마찰 약하게                  0.15 / 0.10
    C. 마찰 강하게                  0.6 / 0.4
    D. 마찰 강하게 + 멈춤 처리 끔     0.6 / 0.4           (ContactModel.rest_handling = False)

결과 파일 (results/ 폴더)
    experiment_table.md / .csv  : 조건별 표
    v_vs_omegaR.png            : 조건 C에서 중심 속도 v 와 ω×R — 두 선이 만나는 곳 = 미끄럼 → 구름 전환
    speed_by_condition.png     : 네 조건의 공 속도 변화 비교

실행:  python experiment.py      (matplotlib 이 없으면 표만 만든다)
"""
import csv
import os

from components.vector import Vector2D
from engine.friction import ContactModel
from engine.world import World
from game.stages import STAGES, make_ball

DT = 1 / 360
T_MAX = 30.0
SHOT = (180, 120)
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")

CONDITIONS = [
    # 이름,                         μs,   μk,   마찰 켬, 멈춤 처리
    ("A. 수업 모델 (마찰 없음)",        0.0,  0.0,  False, False),
    ("B. 마찰 약하게",                 0.15, 0.10, True,  True),
    ("C. 마찰 강하게",                 0.6,  0.4,  True,  True),
    ("D. 마찰 강하게 + 멈춤 처리 끔",   0.6,  0.4,  True,  False),
]


def run_condition(mu_s, mu_k, enabled, rest):
    stage = STAGES[0]()
    planet = stage["planets"][0]
    ball = make_ball(stage["start"])
    for body in (ball, planet):
        body.static_friction = mu_s
        body.dynamic_friction = mu_k
    model = ContactModel()
    model.enabled = enabled
    model.rest_handling = rest
    world = World(stage["planets"], [ball], model, stage["obstacles"])
    world.air_drag = False    # 접촉 모델(마찰·멈춤)만 비교하려고 대기 저항은 끈다 — 공중 감속이 섞이지 않게

    ball.held = False
    ball.velocity = Vector2D(*SHOT)

    t = 0.0
    landed_at = None          # 처음 표면에 닿은 시각
    roll_at = None            # 미끄럼이 끝나고 구르기 시작한 시각 (접점 미끄럼 속도 < 2 px/s)
    stop_at = None            # 멈춤(sleep) 판정 시각
    contact_starts = 0        # "떨어져 있다가 닿음" 횟수 = 튐·떨림(지터) 횟수
    was_touching = False
    distance = 0.0            # 착지 후 이동 거리
    max_speed_after_landing = 0.0
    samples = []              # (t, v, ω×R)

    while t < T_MAX:
        before = Vector2D(ball.center.x, ball.center.y)
        world.step(DT)
        t += DT
        touching = id(ball) in world.touching
        if touching and not was_touching:
            contact_starts += 1
            if landed_at is None:
                landed_at = t
        was_touching = touching
        speed = ball.velocity.magnitude()
        if landed_at is not None:
            distance += Vector2D.distance(before, ball.center)
            max_speed_after_landing = max(max_speed_after_landing, speed)
            if roll_at is None and enabled and touching and ball.slip_speed < 2:
                roll_at = t
        samples.append((t, speed, abs(ball.angular_velocity) * ball.radius))
        if ball.sleeping:
            stop_at = t
            break

    return {
        "landed": landed_at,
        "roll": roll_at,
        "stop": stop_at,
        "contacts": contact_starts,
        "distance": distance,
        "max_speed": max_speed_after_landing,
        "end_speed": ball.velocity.magnitude(),
        "samples": samples,
    }


def fmt(x, unit="초"):
    return "—" if x is None else f"{x:.2f}{unit}"


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    results = []
    for name, mu_s, mu_k, enabled, rest in CONDITIONS:
        r = run_condition(mu_s, mu_k, enabled, rest)
        r.update(name=name, mu=f"{mu_s} / {mu_k}")
        results.append(r)

    header = ["조건", "μs / μk", "착지", "구르기 시작", "멈춤", "접촉 시작 횟수(튐·떨림)",
              "착지 후 이동 거리(px)", "착지 후 최고 속도(px/s)", "끝 속도(px/s)"]
    rows = []
    for r in results:
        rows.append([
            r["name"], r["mu"], fmt(r["landed"]), fmt(r["roll"]),
            fmt(r["stop"]) if r["stop"] else f"멈추지 않음 ({T_MAX:.0f}초)",
            str(r["contacts"]), f"{r['distance']:.0f}", f"{r['max_speed']:.1f}", f"{r['end_speed']:.1f}",
        ])

    with open(os.path.join(OUT_DIR, "experiment_table.csv"), "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([header] + rows)
    with open(os.path.join(OUT_DIR, "experiment_table.md"), "w", encoding="utf-8") as f:
        f.write(f"샷: 스테이지 1 꼭대기에서 {SHOT} px/s, 최대 {T_MAX:.0f}초, dt = 1/360초\n\n")
        f.write("| " + " | ".join(header) + " |\n|" + "---|" * len(header) + "\n")
        for row in rows:
            f.write("| " + " | ".join(row) + " |\n")
    for row in rows:
        print(" | ".join(row))

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib 이 없어 그래프는 건너뜀 (pip install matplotlib)")
        return
    import logging
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)   # 없는 글꼴 경고 숨김
    plt.rcParams["font.family"] = ["Malgun Gothic", "Noto Sans CJK JP", "Noto Sans CJK KR", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    # 그래프 1: 조건 C 의 v 와 ω×R
    c = results[2]
    ts = [s[0] for s in c["samples"]]
    fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
    ax.plot(ts, [s[1] for s in c["samples"]], label="중심 속도 v", color="#2a6fdb", lw=2)
    ax.plot(ts, [s[2] for s in c["samples"]], label="회전 × 반지름 (ω×R)", color="#e0533d", lw=2, ls="--")
    for x, label in ((c["landed"], "착지"), (c["roll"], "구르기 시작 (v = ω×R)"), (c["stop"], "멈춤")):
        if x:
            ax.axvline(x, color="#888", lw=0.8, ls=":")
            ax.text(x, ax.get_ylim()[1] * 0.95, " " + label, fontsize=8, color="#444", va="top")
    ax.set_xlabel("시간 (초)")
    ax.set_ylabel("px/s")
    ax.set_title("조건 C: 미끄럼 → 구름 → 멈춤")
    ax.legend(loc="center right", fontsize=8)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "v_vs_omegaR.png"))
    plt.close(fig)

    # 그래프 2: 네 조건의 속도
    fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
    colors = ["#888888", "#2a6fdb", "#1b9e5a", "#e0533d"]
    for r, color in zip(results, colors):
        ax.plot([s[0] for s in r["samples"]], [s[1] for s in r["samples"]], label=r["name"], color=color, lw=1.6)
    ax.set_xlabel("시간 (초)")
    ax.set_ylabel("공 속도 v (px/s)")
    ax.set_title("같은 샷, 조건별 공 속도")
    ax.set_xlim(0, 15)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "speed_by_condition.png"))
    plt.close(fig)
    print("그래프 저장:", OUT_DIR)


if __name__ == "__main__":
    main()
