"""
Reels_liposculpt_soft — the liposculpt reel re-cut in the soft card style (after the client's reference):
one calm pastel backdrop with slow drifting clouds for the whole reel, a two-line headline at the top centre
(a short Montserrat line + an italic serif line in rose that comes in a beat later), every shot on a floating
rounded card with a soft shadow that breathes, and every cut made as a card flip — the old picture turns edge-on
and the new one turns out of it — instead of a hard cut.

The story, the voice, the captions, the zone rings, the inset cards and the collages are the ones of
tools/reel_liposculpt.py (imported); only the look around them changes.

usage: REEL_SRC=<dir as for reel_liposculpt.py>  REEL_OUT=<dir>  python3 tools/reel_liposculpt_soft.py [--preview t1,t2]
"""
import os, sys, subprocess
import numpy as np, cv2
from PIL import ImageFont

sys.path.insert(0, os.path.dirname(__file__))
_argv = sys.argv; sys.argv = sys.argv[:1]
import reel_liposculpt as R
sys.argv = _argv

W, H, FPS = R.W, R.H, R.FPS
NAME = "Reels_liposculpt_soft"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY, PINK, WHITE = R.NAVY, R.PINK, R.WHITE
ROSE = np.float32([168, 92, 92]) / 255                                  # the brand pink, deepened so it reads on the light backdrop

# ---------------- the scenes of the reel, without their old text layer (that is redrawn in the new style)
class _Off:
    y = 0; h = 0
    def draw(self, *a, **k): pass
for k_ in ("HA", "TA", "HB", "TB", "HC", "TC", "HE", "HG"): setattr(R, k_, _Off())
R.dark = lambda fr: np.asarray(fr, np.float32).copy()                  # no bottom shade: the text is no longer on the picture
R.flash = lambda fr, lt, d=0.12: fr                                     # the cuts are flips now
K = 1.25                                                                 # labels inside the card are drawn this much larger (the card is ~0.77 of the frame)
def pillx(fr, txt, x, y, p, tick_p=0.0, size=30):
    if p <= 0: return
    size = int(size * K); f = R.mont(size, 600); a = R.alpha_img(txt, f); s = R.eback(p); h = int(64 * K); w = a.shape[1] + int(86 * K)
    R.blend(fr, R.rrect(x, y, x + w * s, y + h * s, h / 2 * s), 0, 0, NAVY, 0.9 * min(1, p * 2))
    R.rrect_line(fr, x, y, x + w * s, y + h * s, h / 2 * s, PINK, 3, min(1, p * 2))
    if s > 0.9: R.blend(fr, a, x + (64 * K if tick_p > 0 else 43 * K), y + h / 2 - a.shape[0] / 2 + 2, WHITE, R.cl((p - 0.5) * 2))
    if s > 0.9 and tick_p > 0: R.path_draw(fr, [(x + 22 * K, y + h / 2), (x + 32 * K, y + h / 2 + 10 * K), (x + 48 * K, y + h / 2 - 11 * K)], tick_p, PINK, 6)
def tag(fr, txt, cx, y, p, size=26, anchor="c"):
    if p <= 0: return
    w = R.alpha_img(txt, R.mont(int(size * K), 600)).shape[1] + int(86 * K); k = {"c": 0.5, "l": 0.0, "r": 1.0}[anchor]
    pillx(fr, txt, cx - w * R.eback(p) * k, y, p, size=size)
def chip(fr, txt, x, y, op=1.0):
    a = R.alpha_img(txt, R.mont(int(30 * K), 600)); w, h = a.shape[1] + int(34 * K), int(58 * K)
    if x > W / 2: x = x - (w - (a.shape[1] + 34))                         # right-hand chips keep their right edge
    R.blend(fr, R.rrect(x, y, x + w, y + h, 14), 0, 0, NAVY, 0.85 * op); R.rrect_line(fr, x, y, x + w, y + h, 14, PINK, 3, op)
    R.blend(fr, a, x + w / 2 - a.shape[1] / 2, y + h / 2 - a.shape[0] / 2 + 2, WHITE, op)
R.pillx, R.tag, R.chip = pillx, tag, chip
_np = R.nameplate
def nameplate(fr, t, t0=0.35, t1=2.75):
    big = np.zeros_like(fr); m = np.zeros(fr.shape[:2], np.float32)
    lay = fr.copy(); _np(lay, t, t0, t1)                                # drawn at its size, then enlarged about its corner
    d = np.abs(lay - fr).sum(2) > 1e-4
    if not d.any(): return
    M = np.float32([[K, 0, 80 - 80 * K], [0, K, 262 - 262 * K]])
    big = cv2.warpAffine(lay, M, (W, H), flags=cv2.INTER_LINEAR); m = cv2.warpAffine(d.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    fr[:] = fr * (1 - m) + big * m
R.nameplate = nameplate
_dl = R.done_list
def done_list(fr, p):
    lay = fr.copy(); _dl(lay, p); d = (np.abs(lay - fr).sum(2) > 1e-4).astype(np.float32)
    if not d.any(): return
    M = np.float32([[K, 0, W / 2 - K * W / 2], [0, K, 925 - K * 925]])
    big = cv2.warpAffine(lay, M, (W, H), flags=cv2.INTER_LINEAR); m = cv2.warpAffine(d, M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    fr[:] = fr * (1 - m) + big * m
R.done_list = done_list

def content(t):
    k = max(i for i, (s0, _) in enumerate(R.SCENES) if t >= s0)
    return np.asarray(R.SCENES[k][1](t), np.float32)

# ---------------- the backdrop: a pastel sky in the brand's colours, soft clouds drifting slowly
_y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
TOP, MID, BOT = np.float32([214, 222, 236]) / 255, np.float32([238, 226, 228]) / 255, np.float32([240, 206, 200]) / 255
BG = np.where(_y < 0.55, TOP + (MID - TOP) * (_y / 0.55), MID + (BOT - MID) * ((_y - 0.55) / 0.45)) * np.ones((1, W, 1), np.float32)
_rng = np.random.default_rng(7); CW, CH_ = W + 600, 900
_cl = np.zeros((CH_, CW), np.float32)
for _ in range(38):
    cx, cy = _rng.uniform(0, CW), _rng.uniform(120, CH_ - 60); rx, ry = _rng.uniform(90, 260), _rng.uniform(50, 120)
    cv2.ellipse(_cl, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, float(_rng.uniform(0.5, 1.0)), -1, cv2.LINE_AA)
CLOUD = cv2.GaussianBlur(_cl, (0, 0), 38); CLOUD /= CLOUD.max()
CLOUD_C = np.float32([247, 214, 206]) / 255
VEIL = np.clip(np.sin(np.linspace(0, np.pi, 320, dtype=np.float32)), 0, 1)[:, None, None] ** 1.5      # feathered top and bottom, no band edges
RAMP = np.clip(np.linspace(0, 840 / 260, 840, dtype=np.float32), 0, 1)[:, None, None] ** 2      # the low clouds fade in, no edge
def backdrop(t):
    fr = BG.copy(); dx = int(30 + 22 * t) % 600; c = CLOUD[:, dx:dx + W][..., None] * 0.95
    c = c[:CH_ - 60] * RAMP; fr[H - CH_ + 60:] = fr[H - CH_ + 60:] * (1 - c) + CLOUD_C * c
    c2 = CLOUD[200:520, (600 - dx) % 600:(600 - dx) % 600 + W][..., None] * 0.5   # a thin veil up top, drifting the other way
    fr[240:560] = fr[240:560] * (1 - c2 * VEIL) + np.float32([1, 1, 1]) * c2 * VEIL
    return fr

# ---------------- the card: the shot scaled into a rounded card with a soft shadow; it breathes, and flips on a cut
CX0, CY0, CWd, CHt = 123, 412, 834, 1482                              # 9:16, the picture never cropped
RAD = 34
_cm = R.rrect(0, 0, CWd - 1, CHt - 1, RAD)[:CHt, :CWd]
_sh = cv2.GaussianBlur(np.pad(_cm, 60), (0, 0), 26)
def card_img(fr): return cv2.resize(fr, (CWd, CHt), interpolation=cv2.INTER_AREA)
def put_card(canvas, img, t, ang=0.0):
    """ang: the flip angle (0 = facing us); the card turns about its vertical axis, its near edge a touch taller"""
    bob = 5 * np.sin(t * 1.3); sc = 1 + 0.006 * np.sin(t * 0.9)
    cx, cy = CX0 + CWd / 2, CY0 + CHt / 2 + bob; hw, hh = CWd / 2 * sc, CHt / 2 * sc
    c = np.cos(ang); s = np.sin(ang); kx = abs(c); dz = 0.07 * hh * s
    src = np.float32([[0, 0], [CWd, 0], [CWd, CHt], [0, CHt]])
    dst = np.float32([[cx - hw * kx, cy - hh - dz], [cx + hw * kx, cy - hh + dz], [cx + hw * kx, cy + hh - dz], [cx - hw * kx, cy + hh + dz]])
    if c < 0: dst = dst[[1, 0, 3, 2]]
    if kx < 0.02: return
    P = cv2.getPerspectiveTransform(src, dst)
    # shadow
    sp = np.float32([[60, 60], [CWd + 60, 60], [CWd + 60, CHt + 60], [60, CHt + 60]])
    Ps = cv2.getPerspectiveTransform(sp, dst + np.float32([0, 26]))
    shw = cv2.warpPerspective(_sh, Ps, (W, H), flags=cv2.INTER_LINEAR)
    canvas *= 1 - (shw * 0.28)[..., None]
    shade = 1 - 0.18 * (1 - kx)                                         # it darkens a little as it turns away
    im = cv2.warpPerspective(img * shade, P, (W, H), flags=cv2.INTER_LINEAR); m = cv2.warpPerspective(_cm, P, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    canvas[:] = canvas * (1 - m) + im * m

# cuts made as flips: scene starts and the cuts inside scenes
CUTS = sorted(set([R.T_A, R.T_B, R.T_C, R.T_E, R.T_G, R.T_K] + [R.T_B + u0 for u0, _ in R.REQ[1:]] + list(R.KT[1:])))
FD = 0.5
def card_at(t):
    for tc in CUTS:
        if tc - FD / 2 <= t < tc + FD / 2:
            p = (t - (tc - FD / 2)) / FD; ang = np.pi * R.eio(p)
            return (card_img(content(tc - 0.001)) if p < 0.5 else card_img(content(t))), ang
    return card_img(content(t)), 0.0

# ---------------- the headline: Montserrat line + italic serif line, top centre, kept over a whole section
SERIF = ImageFont.truetype(os.path.join(ROOT, "fonts", "CormorantGaramond-SemiBoldItalic.ttf"), 92)
HEADS = [(0.0, R.T_B, "Грудь уже оперировали,", "но история не закончилась."),
         (R.T_B, R.T_C, "Что мы решили", "скорректировать?"),
         (R.T_C, R.T_E, "Работали и с грудью,", "и с фигурой."),
         (R.T_E, R.T_G, "А с ягодицами", "был отдельный нюанс…"),
         (R.T_G, R.T_K, "Посмотрите, как изменился", "общий силуэт."),
         (R.T_K, R.DUR + 1, "Сверху — после,", "снизу — до.")]
def fit_font(txt, f0, maxw, mk):
    s = f0
    while mk(s).getlength(txt) > maxw and s > 30: s -= 2
    return mk(s)
def headline(fr, t):
    for t0, t1, a, b in HEADS:
        if not (t0 <= t < t1): continue
        fa = fit_font(a, 54, 900, lambda s: R.mont(s, 600)); fb = fit_font(b, 92, 930, lambda s: ImageFont.truetype(os.path.join(ROOT, "fonts", "CormorantGaramond-SemiBoldItalic.ttf"), s))
        ia, ib = R.alpha_img(a, fa), R.alpha_img(b, fb)
        out = R.cl((t1 - t) / 0.25) if t1 < R.DUR else 1.0
        pa = R.eo(R.cl((t - t0 - 0.05) / 0.35)) * out; pb = R.eo(R.cl((t - t0 - 0.4) / 0.45)) * out
        lift = 14 * (1 - out)
        R.blend(fr, ia, W / 2 - ia.shape[1] / 2, 246 + 12 * (1 - pa) - lift, NAVY, pa)
        R.blend(fr, ib, W / 2 - ib.shape[1] / 2, 296 + 16 * (1 - pb) - lift, ROSE, pb)

LOGO = R.logo_alpha(170)
def captions(fr, t):
    """the word-by-word subtitles, larger and in a soft glass pill so they read inside the card"""
    for i, ch in enumerate(R.CHUNKS):
        a = ch[0][3] - 0.06; o = min(ch[-1][4] + 0.25, R.CHUNKS[i + 1][0][3] - 0.06 if i + 1 < len(R.CHUNKS) and R.CHUNKS[i + 1][0][0] == ch[0][0] else ch[-1][4] + 0.25)
        if not (a <= t < o): continue
        f = R.mont(36, 600); cy = R.CAP_Y
        imgs = [R.alpha_img(w[2].upper().strip(",.?!"), f) for w in ch]; sp = 12; tw = sum(m.shape[1] for m in imgs) + sp * (len(imgs) - 1)
        p = R.eback((t - a) / 0.22); sc = 0.8 + 0.2 * p
        hw, hh = (tw / 2 + 26) * sc, 32 * sc
        R.blend(fr, R.rrect(W / 2 - hw, cy - hh, W / 2 + hw, cy + hh, 32 * sc), 0, 0, NAVY, 0.82 * min(1, p * 2))
        x = W / 2 - tw * sc / 2
        for m, w in zip(imgs, ch):
            on = w[3] - 0.03 <= t < w[4] + 0.05
            g_ = R.scaled(m, sc * (1.06 if on else 1.0)); R.blend(fr, g_, x + (m.shape[1] * sc - g_.shape[1]) / 2, cy - g_.shape[0] / 2, PINK if on else WHITE, min(1, p * 2))
            x += (m.shape[1] + sp) * sc
def render(t):
    fr = backdrop(t); img, ang = card_at(t); put_card(fr, img, t, ang)
    if ang == 0.0: captions(fr, t)
    headline(fr, t)
    if t < R.T_K: R.blend(fr, LOGO, W / 2 - LOGO.shape[1] / 2, 1560, WHITE, 0.85)
    return fr

R.CAP_Y = 1470
DUR = R.DUR
def sfx(put, U):
    """no typing (the headline is not typed any more): a soft whoosh on each card flip, the slider ratchet, the inset cards"""
    put(U["ratchet"], R.T_A + 0.45, 0.18)
    for tc in CUTS: put(U["whoosh"], tc - 0.2, 0.3)
    for u0, _ in R.REQ[1:]: put(U["card"], R.T_B + u0 + 0.1, 0.25)
R.SFX_HOOK = sfx
if __name__ == "__main__":
    print(f"duration {DUR:.2f}s; cuts", [round(c, 2) for c in CUTS])
    if "--preview" in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]:
            cv2.imwrite(os.path.join(R.WORK, f"soft_{t:05.2f}.jpg"), cv2.cvtColor(R.to8(render(t)), cv2.COLOR_RGB2BGR))
        sys.exit()
    R.build_audio(os.path.join(R.WORK, "mix.wav"))
    vid = os.path.join(R.WORK, "video_soft.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for i in range(int(round(DUR * FPS))): p.stdin.write(R.to8(render(i / FPS)).tobytes())
    p.stdin.close(); p.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", os.path.join(R.WORK, "mix.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    os.path.join(R.OUT, f"{NAME}.mp4")], check=True)
    print("done")
