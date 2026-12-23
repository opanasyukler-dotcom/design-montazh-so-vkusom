"""subs.py — phrase subtitles (ASS, 1080x1920) for the full archive clips from the ASR words, with hand fixes."""
import json, re, sys, os
ASR = os.path.join(os.path.dirname(__file__), 'asr')
FIX = {'веществ': 'веса', 'упирать': 'убирать', 'Субтитры': None}
MANUAL = {  # clip: (drop words before/inside these ranges, phrases to put there)
 '4558': ([(0, 10.5), (17.9, 33.9)], [(4.16, 5.8, 'Ой, мама, это я?!'), (18.0, 20.1, 'Никогда не было.'), (20.2, 23.0, 'Что такое?'),
          (24.6, 26.6, 'Дыхание перехватило?'), (26.7, 27.7, 'Да.'), (27.8, 30.1, 'Сзади можете поворачивать.'),
          (30.15, 33.3, 'Никогда не было, правда, талии и груди.')]),
 '4494': ([(0, 99)], []),
}
def phrases(n):
    W = [(a, b, w.strip()) for a, b, w in json.load(open(f'{ASR}/{n}.json'))]
    drop, man = MANUAL.get(n, ([], []))
    W = [w for w in W if not any(a <= w[0] < b for a, b in drop)]
    M = []
    for a, b, w in W:
        if M and (w[:1] in '-,' or M[-1][2].endswith('-')): M[-1] = (M[-1][0], b, M[-1][2] + w)
        else: M.append((a, b, w))
    W = M
    out, cur = [], []
    def flush():
        if cur: out.append((cur[0][0], cur[-1][1], ' '.join(w for _, _, w in cur))); cur.clear()
    for i, (a, b, w) in enumerate(W):
        k = re.sub(r'[^\wё-]', '', w.lower())
        for f, r in FIX.items():
            if k == f:
                if r is None: w = None
                else: w = w.replace(f, r)
        if w is None: continue
        ahead = any(re.search(r'[.?!…]$', x[2]) for x in W[i:i + 2]) and len(cur) < 10
        if cur and (a - cur[-1][1] > 0.7 or (len(cur) >= 8 and not ahead)): flush()
        cur.append((a, b, w))
        if re.search(r'[.?!…]$', w) or (re.search(r',$', w) and len(cur) >= 4): flush()
    flush()
    out = sorted(out + list(man))
    res = []; prev = '.'
    for i, (a, b, t) in enumerate(out):
        b = max(b + 0.25, a + 0.9)
        if i + 1 < len(out): b = min(b, out[i + 1][0] - 0.02)
        res.append((a, b, t[0].upper() + t[1:] if re.search(r'[.?!…]$', prev) or (i and a - out[i-1][1] > 0.7) else t)); prev = t
    return res
def ts(t): t = max(0, t); return f'{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}'
def ass(n, path):
    P = phrases(n)
    with open(path, 'w') as f:
        f.write('[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n[V4+ Styles]\n'
                'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
                'Style: S,Montserrat,40,&H00FFFFFF,&H00FFFFFF,&H50280C00,&H50280C00,0,0,0,0,100,100,0,0,3,14,0,2,120,120,380,1\n\n'
                '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n')
        for a, b, t in P: f.write(f'Dialogue: 0,{ts(a)},{ts(b)},S,,0,0,0,,{{\\fad(80,80)}}{t}\n')
    return P
if __name__ == '__main__':
    for n in sys.argv[1:]:
        P = ass(n, f'{os.path.dirname(__file__) or "."}/subs/{n}.ass')
        print(n, len(P)); [print(f'  {a:6.2f}-{b:6.2f} {t}') for a, b, t in P]
