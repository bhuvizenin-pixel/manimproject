%%writefile heart_blood_flow.py
import numpy as np
from manim import *
from manim.utils.rate_functions import ease_out_sine, ease_out_cubic

# ---------------- Output: 1080x1920 vertical, 30 FPS ----------------
config.pixel_width = 1080
config.pixel_height = 1920
config.frame_rate = 30
config.frame_height = 8.0     # 1 unit = 240 px
config.frame_width = 4.5      # 8.0 * 1080 / 1920
config.background_color = "#0B1A33"

# ---------------- Palette ----------------
NAVY = "#0B1A33"
HEART_FILL = "#1F3D6E"
HEART_STROKE = "#5A84C2"
SEPTUM = "#8FB0E0"
RICH = "#E5484D"              # oxygen-rich (red)
RICH_PARTICLE = "#FF7A7A"
RICH_TEXT = "#FF6B6B"
POOR = "#3B82F6"              # oxygen-poor (blue)
POOR_PARTICLE = "#86BEFF"
POOR_TEXT = "#6DB0FF"

# ---------------- Layout: authored in 1080x1920 px, mapped to Manim units ----------------
SCALE = 1.12
HEART_PX = (540, 857)         # heart centre in the authored layout
DRAW_CY = 890                 # vertical balance after scaling


def P(x, y):
    xc = 540 + (x - 540) * SCALE
    yc = DRAW_CY + (y - HEART_PX[1]) * SCALE
    return np.array([(xc - 540) / 240, (960 - yc) / 240, 0.0])


HEART_C = P(540, HEART_PX[1])

# ---------------- Heart geometry (cubic Bézier, symmetric) ----------------
HEART_START = (540, 650)
HEART_SEGMENTS = [
    ((506, 600), (466, 570), (416, 572)),
    ((360, 575), (336, 622), (336, 690)),
    ((336, 800), (400, 900), (470, 990)),
    ((494, 1020), (516, 1076), (540, 1126)),
    ((564, 1076), (586, 1020), (610, 990)),
    ((680, 900), (744, 800), (744, 690)),
    ((744, 622), (720, 575), (664, 572)),
    ((614, 570), (574, 600), (540, 650)),
]
SEPTUM_PX = [(540, 652), (530, 752), (552, 852), (540, 952)]
AV_PX = [(376, 806), (456, 842), (624, 842), (704, 806)]


def cubic_points(start, segments):
    pts = [P(*start)]
    for c1, c2, end in segments:
        pts += [P(*c1), P(*c2), P(*end)]
    return pts


def heart_mobject():
    return VMobject().set_points(np.array(cubic_points(HEART_START, HEART_SEGMENTS)))


def line_mobject(px_points):
    return VMobject().set_points(np.array([P(*p) for p in px_points]))


# ---------------- Circuits (closed Catmull-Rom loops) ----------------
BLUE_CTRL = np.array(
    [(306, 640), (344, 524), (394, 488), (432, 690),
     (452, 880), (404, 966), (326, 932), (306, 800)],
    dtype=float,
)
RED_CTRL = BLUE_CTRL * np.array([-1.0, 1.0]) + np.array([1080.0, 0.0])


def closed_catmull_rom(ctrl, per_seg=60):
    n = len(ctrl)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = ctrl[(i - 1) % n], ctrl[i], ctrl[(i + 1) % n], ctrl[(i + 2) % n]
        for s in range(per_seg):
            t = s / per_seg
            t2, t3 = t * t, t * t * t
            out.append(0.5 * (2 * p1 + (p2 - p0) * t
                              + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (3 * p1 - p0 - 3 * p2 + p3) * t3))
    out.append(out[0])
    return out


def circuit_mobject(ctrl):
    pts = [P(x, y) for x, y in closed_catmull_rom(ctrl)]
    return VMobject().set_points_as_corners(np.array(pts))


# ---------------- Particles ----------------
LAP_SECONDS = 5.0
PARTICLES_PER_CIRCUIT = 6


def make_particle(clock, path, offset, color):
    dot = Dot(radius=0.04, color=color).set_stroke(color=NAVY, width=2)
    dot.add_updater(
        lambda m, p=path, o=offset: m.move_to(
            p.point_from_proportion((clock.get_value() / LAP_SECONDS + o) % 1.0)
        )
    )
    dot.update()
    return dot


class HeartBloodFlow(Scene):
    def construct(self):
        self.camera.background_color = NAVY

        # Shared clock drives all particles, so motion is continuous across every play and wait.
        clock = ValueTracker(0.0)
        clock.add_updater(lambda m, dt: m.increment_value(dt))
        self.add(clock)

        # Heart
        body = heart_mobject().set_stroke(width=0).set_fill(HEART_FILL, opacity=0.92)
        outline = heart_mobject().set_stroke(HEART_STROKE, width=5).set_fill(opacity=0)
        septum = line_mobject(SEPTUM_PX).set_stroke(SEPTUM, width=3, opacity=0.22)
        av_groove = line_mobject(AV_PX).set_stroke(SEPTUM, width=3, opacity=0.22)

        # Circuits: blue = oxygen-poor (viewer's left), red = oxygen-rich (viewer's right)
        poor_glow = circuit_mobject(BLUE_CTRL).set_stroke(POOR, width=22, opacity=0.16)
        rich_glow = circuit_mobject(RED_CTRL).set_stroke(RICH, width=22, opacity=0.16)
        poor_loop = circuit_mobject(BLUE_CTRL).set_stroke(POOR, width=7)
        rich_loop = circuit_mobject(RED_CTRL).set_stroke(RICH, width=7)

        # Particles (created now, faded in later)
        dots = [
            make_particle(clock, poor_loop, i / PARTICLES_PER_CIRCUIT, POOR_PARTICLE)
            for i in range(PARTICLES_PER_CIRCUIT)
        ] + [
            make_particle(clock, rich_loop, i / PARTICLES_PER_CIRCUIT, RICH_PARTICLE)
            for i in range(PARTICLES_PER_CIRCUIT)
        ]

        # Labels
        rich_label = Text("OXYGEN-RICH BLOOD", font="Inter", weight=BOLD, color=RICH_TEXT)
        rich_label.set_width(3.1).move_to([0, (960 - 1320) / 240, 0])
        poor_label = Text("OXYGEN-POOR BLOOD", font="Inter", weight=BOLD, color=POOR_TEXT)
        poor_label.set_width(3.1).move_to([0, (960 - 1410) / 240, 0])

        # 0.0–1.4 s: heart appears (outline draws, body rises, chamber lines fade in)
        self.play(
            Create(outline, run_time=1.4, rate_func=ease_out_sine),
            FadeIn(body, run_time=1.4, rate_func=ease_out_cubic),
            FadeIn(septum, av_groove, run_time=1.4, rate_func=ease_out_cubic),
        )

        # 1.4–3.8 s: circuits draw themselves, oxygen-poor first, oxygen-rich staggered
        self.play(
            Create(poor_glow, run_time=2.4, rate_func=ease_out_sine),
            Create(poor_loop, run_time=2.4, rate_func=ease_out_sine),
            Succession(
                Wait(0.4),
                AnimationGroup(
                    Create(rich_glow, run_time=2.0, rate_func=ease_out_sine),
                    Create(rich_loop, run_time=2.0, rate_func=ease_out_sine),
                ),
            ),
        )

        # 3.8–4.6 s: particles ignite along both circuits
        self.play(FadeIn(*dots, run_time=0.8, rate_func=ease_out_cubic))

        # 4.6–5.7 s: labels settle in, staggered
        self.play(
            FadeIn(rich_label, shift=UP * 0.15, run_time=0.9, rate_func=ease_out_cubic),
            Succession(
                Wait(0.2),
                FadeIn(poor_label, shift=UP * 0.15, run_time=0.9, rate_func=ease_out_cubic),
            ),
        )

        # 5.7–6.5 s: hold
        self.wait(0.8)

        # 6.5–7.5 s: lub-dub pulse (smooth in/out, no overshoot), scaled about the heart centre
        pulse_targets = [
            body, outline, septum, av_groove,
            poor_glow, rich_glow, poor_loop, rich_loop, *dots,
        ]
        for factor, duration in [(1.018, 0.3), (1 / 1.018, 0.3), (1.010, 0.2), (1 / 1.010, 0.2)]:
            self.play(
                *[m.animate.scale(factor, about_point=HEART_C) for m in pulse_targets],
                run_time=duration,
            )

        # 7.5–8.0 s: final composition holds
        self.wait(0.5)
