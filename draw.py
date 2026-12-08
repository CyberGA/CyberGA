# Draws every card of the CyberGA profile README into img/*.svg.
#   GH_TOKEN=... python draw.py      -> live numbers from the GitHub GraphQL API
#   python draw.py                   -> no token: sample numbers, stamped "SAMPLE DATA"
# A GitHub Action (.github/workflows/redraw.yml) runs it every night so the numbers stay current.
# Fonts (Space Grotesk, JetBrains Mono, both SIL Open Font License) are subset and embedded in each SVG,
# because GitHub blocks outside web fonts inside README images.
import base64, datetime as dt, io, json, os, random, re, urllib.request
from collections import defaultdict
from xml.sax.saxutils import escape as esc

# ── Edit me ─────────────────────────────────────────────────────────────────────────────────────
LOGIN = 'CyberGA'
NAME = 'Gbenga'
FULL = 'gbenga etomu'
TAGLINE = 'I build web apps, mobile apps and dApps.'
ROLES = [('frontend engineer', 1), ('flutter developer', 0), ('dApps & smart contracts', 0)]
BUTTONS = [  # file name, label, small grey text, highlighted
    ('btn-portfolio', 'Portfolio', '', 1),
    ('btn-linkedin', 'LinkedIn', '', 0),
    ('btn-email', 'Email', '', 0),
]
STACK = [  # group, dot colour, tools
    ('web3', 'v', ['Solidity', 'Ethers.js', 'Web3.js', 'Hardhat', 'Truffle', 'Ethereum', 'MetaMask']),
    ('frontend', 'c', ['TypeScript', 'JavaScript', 'React', 'Next.js', 'Tailwind CSS']),
    ('mobile', 'c', ['Flutter', 'Dart', 'Firebase']),
    ('also', 'd', ['Python', 'Rust', 'Git', 'Vercel']),
]
TERMINAL = [  # prompt, text, kind (p = command, b = bold answer, n = normal line)
    ('$', 'whoami', 'p'),
    ('', f'{FULL}  ·  aka {LOGIN}  ·  software engineer', 'b'),
    ('$', 'cat focus.txt', 'p'),
    ('→', 'dApps and smart contracts on Ethereum', 'n'),
    ('→', 'frontends with React, Next.js and TypeScript', 'n'),
    ('→', 'mobile apps with Flutter', 'n'),
    ('$', 'cat now.txt', 'p'),
    ('→', 'learning: data structures and algorithms', 'n'),
    ('→', 'open to: collaborating on blockchain projects', 'n'),
]
# ────────────────────────────────────────────────────────────────────────────────────────────────

BG, BORDER, CHIP, CHIPB = '#0a0e13', '#1f2a36', '#10171f', '#243140'
TXT, MUTED, DIM, ACC, ACC2 = '#e9eff6', '#8a97a8', '#566373', '#5bcdec', '#9d8cff'
DOTC = {'c': ACC, 'v': ACC2, 'd': DIM}
FONTS = {'SG': 'fonts/SpaceGrotesk.woff2', 'JB': 'fonts/JetBrainsMono.woff2'}
os.makedirs('img', exist_ok=True)

HEAD = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{a}">
<style>
/*FONTS*/
.s{{font-family:'SG',-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}
.m{{font-family:'JB',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}
.up{{animation:up .7s cubic-bezier(.2,.8,.2,1) both}}
@keyframes up{{from{{opacity:0;transform:translateY(10px)}}}}
.fi{{animation:fi .5s ease both}}
@keyframes fi{{from{{opacity:0}}}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
<pattern id="hx" width="24.25" height="42" patternUnits="userSpaceOnUse"><path d="M12.12 0 24.25 7V21L12.12 28 0 21V7ZM12.12 28V42" fill="none" stroke="#1a2531" stroke-width="1"/></pattern>
<linearGradient id="fade" x1="0" x2="1"><stop offset=".35" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity=".9"/></linearGradient>
<mask id="hm"><rect width="100%" height="100%" fill="url(#fade)"/></mask>
</defs>
'''


def card(w, h):
    return (f'<rect width="{w}" height="{h}" rx="20" fill="{BG}"/>'
            f'<rect width="{w}" height="{h}" rx="20" fill="url(#hx)" mask="url(#hm)"/>'
            f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="19.5" fill="none" stroke="{BORDER}"/>')


def chip(x, y, text, hot=False, size=14, h=34, dot=None, delay=0.0):
    cw = len(text) * size * 0.6 + 30 + (14 if dot else 0)
    tx = x + 15 + (14 if dot else 0)
    d = f'<circle cx="{x+17}" cy="{y+h/2}" r="4" fill="{dot}"/>' if dot else ''
    return cw, (f'<g class="up" style="animation-delay:{delay:.2f}s"><rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{h}" rx="{h/2}" '
                f'fill="{CHIP}" stroke="{ACC if hot else CHIPB}"/>{d}<text x="{tx:.1f}" y="{y + h/2 + size*0.36:.1f}" class="m" '
                f'font-size="{size}" fill="{TXT}">{esc(text)}</text></g>')


def stamp(w, demo):
    return (f'<text x="{w-28}" y="34" class="m" font-size="12" font-weight="700" fill="#ff6b6b" text-anchor="end" '
            f'letter-spacing="2">SAMPLE DATA</text>') if demo else ''


def face(name, text):
    from fontTools import subset
    from fontTools.ttLib import TTFont
    f = TTFont(FONTS[name])
    s = subset.Subsetter(subset.Options(flavor='woff2', layout_features=['kern']))
    s.populate(text=text)
    s.subset(f)
    b = io.BytesIO()
    f.flavor = 'woff2'
    f.save(b)
    return "@font-face{font-family:'%s';src:url(data:font/woff2;base64,%s) format('woff2');font-weight:300 700}" % (
        name, base64.b64encode(b.getvalue()).decode())


def save(name, svg):
    text = ''.join(re.findall(r'>([^<>]+)<', re.sub(r'<style>.*?</style>', '', svg, flags=re.S)))
    text = re.sub(r'&(amp|lt|gt|quot|apos);', lambda m: {'amp': '&', 'lt': '<', 'gt': '>', 'quot': '"', 'apos': "'"}[m[1]], text) + ' 0123456789'
    try:
        used = {'SG': r'class="s[ "]', 'JB': r'class="m[ "]'}
        fonts = ''.join(face(n, text) for n in FONTS if re.search(used[n], svg))
    except ImportError:
        fonts = ''  # fontTools missing: falls back to system fonts
    svg = svg.replace('/*FONTS*/', fonts)
    open(f'img/{name}.svg', 'w').write(svg)
    print(f'img/{name}.svg', round(len(svg) / 1024), 'KB')


# ── Data ────────────────────────────────────────────────────────────────────────────────────────
def fetch(token):
    q = '''query($login:String!){user(login:$login){
      repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){totalCount
        nodes{languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
      contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''
    req = urllib.request.Request('https://api.github.com/graphql',
                                 json.dumps({'query': q, 'variables': {'login': LOGIN}}).encode(),
                                 {'Authorization': f'bearer {token}', 'User-Agent': 'profile-readme'})
    u = json.load(urllib.request.urlopen(req))['data']['user']
    days = [(d['date'], d['contributionCount']) for w in u['contributionsCollection']['contributionCalendar']['weeks']
            for d in w['contributionDays']]
    langs = defaultdict(lambda: [0, '#888888'])
    for r in u['repositories']['nodes']:
        for e in r['languages']['edges']:
            langs[e['node']['name']][0] += e['size']
            langs[e['node']['name']][1] = e['node']['color'] or '#888888'
    return days, u['repositories']['totalCount'], {k: tuple(v) for k, v in langs.items()}


def sample():
    rnd = random.Random(7)
    end = dt.date.today()
    start = end - dt.timedelta(days=364 + (end.weekday() + 1) % 7)
    days, d = [], start
    while d <= end:
        busy = rnd.random() < (0.35 if d.weekday() >= 5 else 0.7)
        days.append((d.isoformat(), rnd.choice([1, 2, 3, 4, 6, 9, 12]) if busy else 0))
        d += dt.timedelta(days=1)
    langs = {'TypeScript': (420, '#3178c6'), 'JavaScript': (260, '#f1e05a'), 'Solidity': (180, '#AA6746'),
             'Dart': (150, '#00B4AB'), 'CSS': (90, '#663399'), 'Python': (40, '#3572A5')}
    return days, 42, langs


def streaks(days):
    counts = [c for _, c in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:
        i -= 1  # nothing yet today does not break the streak
    cur = 0
    while i >= 0 and counts[i]:
        cur, i = cur + 1, i - 1
    return cur, longest


token = os.environ.get('GH_TOKEN')
DEMO = not token
days, repos, langs = sample() if DEMO else fetch(token)
total = sum(c for _, c in days)
cur, longest = streaks(days)

# ── Hero ────────────────────────────────────────────────────────────────────────────────────────
x, cs = 56, []
for i, (t, hot) in enumerate(ROLES):
    cw, g = chip(x, 214, t, hot, delay=.45 + i * .08)
    cs.append(g)
    x += cw + 10
blocks = []
for i in range(3):
    bx, last = 862 + i * 96, i == 2
    blocks.append(f'''<g class="up" style="animation-delay:{.35 + i*.15:.2f}s">
<rect x="{bx}" y="96" width="76" height="76" rx="14" fill="{ACC if last else CHIP}" stroke="{ACC if last else CHIPB}"{' class="pl"' if last else ''}/>
<text x="{bx+38}" y="128" class="m" font-size="12" fill="{BG if last else DIM}" text-anchor="middle">block</text>
<text x="{bx+38}" y="148" class="m" font-size="15" font-weight="700" fill="{BG if last else TXT}" text-anchor="middle">#{i+1:02d}</text></g>''')
    if i:
        blocks.append(f'<line x1="{bx-20}" y1="134" x2="{bx}" y2="134" stroke="{ACC}" stroke-width="2" stroke-dasharray="4 4" class="dash"/>')
save('hero', HEAD.format(w=1200, h=300, a=f"Hi, I'm {NAME} ({LOGIN}). {TAGLINE}",
     css='.dash{animation:dash 1.2s linear infinite}@keyframes dash{to{stroke-dashoffset:-16}}'
         '.pl{animation:pl 2.4s ease-in-out 1.2s infinite}@keyframes pl{50%{opacity:.75}}') + card(1200, 300) + f'''
<text x="56" y="74" class="m up" font-size="15" fill="{ACC}">// software engineer</text>
<text x="54" y="142" class="s up" font-size="66" font-weight="700" letter-spacing="-2" fill="{TXT}" style="animation-delay:.1s">Hi, I'm <tspan fill="{ACC}">{esc(NAME)}</tspan></text>
<text x="56" y="186" class="s up" font-size="23" fill="{MUTED}" style="animation-delay:.25s">{esc(TAGLINE)}</text>
{''.join(cs)}
{''.join(blocks)}
<text x="1092" y="212" class="m fi" font-size="15" fill="{MUTED}" text-anchor="end" style="animation-delay:.9s">aka <tspan fill="{TXT}" font-weight="700">{esc(LOGIN)}</tspan></text>
</svg>''')

# ── Link buttons ────────────────────────────────────────────────────────────────────────────────
for name, label, sub, hot in BUTTONS:
    bw = int(len(label) * 10.2 + (len(sub) * 8.4 + 14 if sub else 0) + 44)
    fg, bg, bd = (BG, ACC, ACC) if hot else (TXT, CHIP, CHIPB)
    subt = f'<tspan font-weight="400" fill="{MUTED}" font-size="14" dx="14">{esc(sub)}</tspan>' if sub else ''
    save(name, HEAD.format(w=bw, h=46, a=label, css='') + f'''<rect x="1" y="1" width="{bw-2}" height="44" rx="12" fill="{bg}" stroke="{bd}"/>
<text x="22" y="29" class="m" font-size="17" font-weight="700" fill="{fg}">{esc(label)}{subt}</text>
</svg>''')


# ── Shared numbers ──────────────────────────────────────────────────────────────────────────────
D = [(dt.date.fromisoformat(d), n) for d, n in days]
today = D[-1][0]
fmt = lambda n: f'{n:,}'
months = defaultdict(int)
for d, n in D:
    months[(d.year, d.month)] += n
full = {k: v for k, v in months.items() if k != (today.year, today.month)} or dict(months)
bk = max(full, key=full.get)
bd_day, bd_n = max(D, key=lambda t: t[1])
STAMP = f'redrawn every night · {today.day} {today.strftime("%b %Y")}'
def title(x, y, html, size=34):
    return f'<text x="{x}" y="{y}" class="s up" font-size="{size}" font-weight="700" letter-spacing="-1" fill="{TXT}">{html}</text>'

# ── Stats: three tiles, then streaks and languages ──────────────────────────────────────────────
tiles = [(fmt(total), ['contributions in', 'the last year'], 1),
         (fmt(full[bk]), ['my most productive month,', dt.date(bk[0], bk[1], 1).strftime('%B %Y')], 0),
         (fmt(bd_n), ['my record for a single day,', f'{bd_day.day} {bd_day.strftime("%b %Y")}'], 0)]
ts = []
for i, (big, small, hot) in enumerate(tiles):
    x = 48 + i * 376
    fg, sub, bg = (BG, '#0d4252', ACC) if hot else (TXT, MUTED, CHIP)
    ts.append(f'''<g class="up" style="animation-delay:{.15 + i*.1:.2f}s"><rect x="{x}" y="108" width="352" height="168" rx="16" fill="{bg}" stroke="{ACC if hot else BORDER}"/>
<text x="{x+22}" y="182" class="s" font-size="64" font-weight="700" letter-spacing="-2.4" fill="{fg}">{big}</text>
<text x="{x+22}" y="220" class="m" font-size="14" fill="{sub}">{small[0]}</text><text x="{x+22}" y="242" class="m" font-size="14" fill="{sub}">{small[1]}</text></g>''')
facts = [(str(cur), 'day streak now'), (str(longest), 'longest streak'), (str(repos), 'public repos')]
fx, fs = 48, []
for n, label in facts:
    fs.append(f'<text x="{fx}" y="324" class="m" font-size="15" fill="{MUTED}"><tspan fill="{TXT}" font-weight="700">{n}</tspan> {label}</text>')
    fx += int((len(n) + len(label) + 1) * 9 + 40)
top = sorted(langs.items(), key=lambda kv: -kv[1][0])
lsum = sum(v[0] for _, v in top) or 1
shown = [(k, v[0], v[1]) for k, v in top[:6]]
rest = lsum - sum(s for _, s, _ in shown)
if rest > 0:
    shown.append(('Other', rest, '#3a4553'))
bar, legend, x, lx = [], [], 48.0, 48
for k, s_, c in shown:
    wdt = 1104 * s_ / lsum
    bar.append(f'<rect x="{x:.1f}" y="352" width="{max(wdt-3, 1):.1f}" height="10" rx="3" fill="{c}"/>')
    x += wdt
    pct = f'{100*s_/lsum:.0f}%'
    legend.append(f'<circle cx="{lx+5}" cy="390" r="5" fill="{c}"/><text x="{lx+18}" y="395" class="m" font-size="14" fill="{TXT}">{esc(k)} <tspan fill="{MUTED}">{pct}</tspan></text>')
    lx += int((len(k) + len(pct) + 1) * 8.4 + 44)
save('stats', HEAD.format(w=1200, h=428, a=f'On GitHub: {tiles[0][0]} contributions in the last year, {tiles[1][0]} in my most productive month, {tiles[2][0]} on my best day. Current streak {cur} days, longest {longest}, {repos} public repositories.',
     css='.grow{transform-box:fill-box;transform-origin:left;animation:grow 1s cubic-bezier(.2,.8,.2,1) .5s both}@keyframes grow{from{transform:scaleX(0)}}')
     + card(1200, 428) + title(48, 72, 'On GitHub') + f'''
<text x="1152" y="70" class="m up" font-size="14" fill="{DIM}" text-anchor="end">{'<tspan fill="#ff6b6b" font-weight="700">SAMPLE DATA</tspan> · ' if DEMO else ''}{STAMP}</text>
{''.join(ts)}
<g class="fi" style="animation-delay:.5s">{''.join(fs)}</g>
<g class="grow">{''.join(bar)}</g>
<g class="fi" style="animation-delay:.9s">{''.join(legend)}</g>
</svg>''')

# ── Heatmap: the last 26 weeks, one numbered square per day ─────────────────────────────────────
weeks, wk = [], []
for d, n in D:
    if (d.weekday() + 1) % 7 == 0 and wk:
        weeks.append(wk)
        wk = []
    wk.append((d, n))
weeks.append(wk)
last = weeks[-26:]
vals = sorted(n for w_ in last for _, n in w_ if n)
cut = [vals[int(len(vals) * f)] for f in (.25, .5, .75)] if vals else [1, 2, 3]
SH = [('#12394a', '#9fdcef'), ('#1b6276', TXT), ('#2f96b0', BG), (ACC, BG)]
def shade(n):
    return ('#121a23', DIM) if not n else SH[sum(n > c for c in cut)]
cells, labels, seen = [], [], set()
for ci, w_ in enumerate(last):
    x = 48 + ci * 42.4
    for d, n in w_:
        if d.month not in seen and (d.day <= 7 or ci == 0):
            seen.add(d.month)
            labels.append(f'<text x="{x:.1f}" y="112" class="m" font-size="14" fill="{MUTED}">{d.strftime("%b")}</text>')
        y = 128 + ((d.weekday() + 1) % 7) * 42.4
        bg, fg = shade(n)
        num = (f'<text x="{x+19:.1f}" y="{y+24:.1f}" class="m" font-size="{12 if n < 100 else 11}" font-weight="600" fill="{fg}" '
               f'text-anchor="middle">{n}</text>') if n else ''
        cells.append(f'<g class="pop" style="animation-delay:{ci*.025:.3f}s"><rect x="{x:.1f}" y="{y:.1f}" width="38" height="38" rx="7" fill="{bg}"><title>{n} on {d}</title></rect>{num}</g>')
six = sum(n for w_ in last for _, n in w_)
lg = ''.join(f'<rect x="{1000 + k*22}" y="453" width="16" height="16" rx="4" fill="{c}"/>' for k, c in enumerate(['#121a23'] + [c for c, _ in SH]))
save('heatmap', HEAD.format(w=1200, h=490, a=f'{fmt(six)} contributions in the last 6 months, shown per day.',
     css='.pop{transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.34,1.56,.64,1) both}@keyframes pop{from{opacity:0;transform:scale(.4)}}')
     + card(1200, 490) + stamp(1200, DEMO) + title(48, 72, f'<tspan fill="{ACC}">{fmt(six)}</tspan><tspan font-size="22" font-weight="500" letter-spacing="0" dx="10">contributions in the last 6 months</tspan>') + f'''
{''.join(labels)}{''.join(cells)}
<text x="48" y="466" class="m" font-size="14" fill="{DIM}">contributions per day</text>
<text x="990" y="466" class="m" font-size="14" fill="{DIM}" text-anchor="end">less</text>{lg}<text x="1112" y="466" class="m" font-size="14" fill="{DIM}">more</text>
</svg>''')

# ── Months: the last 12 months as bars, best month in cyan ──────────────────────────────────────
keys = sorted(months)[-12:]
peak = max(months[k] for k in keys) or 1
bars = []
for i, k in enumerate(keys):
    n = months[k]
    h = max(3, 190 * n / peak)
    x, y = 48 + i * 92, 300 - h
    hot = k == bk
    bars.append(f'''<rect x="{x+12:.1f}" y="{y:.1f}" width="66" height="{h:.1f}" rx="6" fill="{ACC if hot else '#1c2733'}" class="bar" style="animation-delay:{.1 + i*.06:.2f}s"/>
<text x="{x+45:.1f}" y="{y-10:.1f}" class="m up" font-size="14" font-weight="600" fill="{ACC if hot else TXT}" text-anchor="middle" style="animation-delay:{.5 + i*.06:.2f}s">{fmt(n)}</text>
<text x="{x+45:.1f}" y="326" class="m" font-size="14" fill="{MUTED}" text-anchor="middle">{dt.date(k[0], k[1], 1).strftime("%b")}</text>'''
                + (f'<text x="{x+45:.1f}" y="346" class="m" font-size="12" fill="{DIM}" text-anchor="middle">so far</text>' if k == (today.year, today.month) else ''))
low = min(months[k] for k in keys if k in full) if any(k in full for k in keys) else 0
save('months', HEAD.format(w=1200, h=370, a=f'Contributions per month over the last 12 months, from {low} to {fmt(full[bk])}.',
     css='.bar{transform-box:fill-box;transform-origin:bottom;animation:gr .9s cubic-bezier(.2,.8,.2,1) both}@keyframes gr{from{transform:scaleY(0)}}')
     + card(1200, 370) + stamp(1200, DEMO) + title(48, 72, f'From {fmt(low)} to <tspan fill="{ACC}">{fmt(full[bk])}</tspan> a month') + f'''
<line x1="48" y1="300.5" x2="1152" y2="300.5" stroke="{BORDER}"/>
{''.join(bars)}
</svg>''')

# ── Stack ───────────────────────────────────────────────────────────────────────────────────────
rows, y = [], 108
for gi, (group, dc, tools) in enumerate(STACK):
    rows.append(f'<text x="48" y="{y+22}" class="m fi" font-size="14" fill="{MUTED}" style="animation-delay:{.1+gi*.1:.2f}s">{group}</text>')
    x = 168
    for ti, t in enumerate(tools):
        cw, g = chip(x, y, t, size=14, dot=DOTC[dc], delay=.15 + gi * .1 + ti * .03)
        rows.append(g)
        x += cw + 10
    y += 52
H = y + 28
save('stack', HEAD.format(w=1200, h=H, a='Tech stack: ' + '; '.join(f'{g}: ' + ', '.join(t) for g, _, t in STACK), css='')
     + card(1200, H) + title(48, 72, 'What I build with') + f'''
{''.join(rows)}
</svg>''')

# ── Terminal: a window inside the card, lines type out one by one ───────────────────────────────
y, out = 122, []
for i, (p, t, k) in enumerate(TERMINAL):
    if k == 'p' and i:
        y += 14
    d = .4 + i * .32
    pc = ACC if p == '$' else ACC2
    tc = TXT if k in 'pb' else '#c4ced9'
    fw = '700' if k in 'pb' else '400'
    out.append(f'<g class="ty" style="animation-delay:{d:.2f}s">' + (f'<text x="64" y="{y}" class="m" font-size="18" font-weight="700" fill="{pc}">{esc(p)}</text>' if p else '')
               + f'<text x="{90 if p else 64}" y="{y}" class="m" font-size="18" font-weight="{fw}" fill="{tc}">{esc(t)}</text></g>')
    y += 34
out.append(f'<g class="ty" style="animation-delay:{.4 + len(TERMINAL)*.32:.2f}s"><text x="64" y="{y + 6}" class="m" font-size="18" font-weight="700" fill="{ACC}">$</text>'
           f'<rect x="90" y="{y - 9}" width="11" height="20" fill="{ACC}" class="bl"/></g>')
H = y + 52
save('terminal', HEAD.format(w=1200, h=H + 20, a='whoami and what I am working on: ' + '; '.join(t for p, t, k in TERMINAL if k != 'p'),
     css='.ty{animation:ty .5s steps(18) both}@keyframes ty{from{clip-path:inset(0 100% 0 0)}}.bl{animation:bl 1.1s steps(1) infinite}@keyframes bl{50%{opacity:0}}')
     + card(1200, H + 20) + f'''
<rect x="24" y="24" width="1152" height="{H - 28}" rx="14" fill="#0d131a" stroke="{BORDER}"/>
<circle cx="50" cy="52" r="6" fill="#ff6b6b"/><circle cx="70" cy="52" r="6" fill="#2a3644"/><circle cx="90" cy="52" r="6" fill="{ACC}"/>
<text x="600" y="57" class="m" font-size="14" fill="{DIM}" text-anchor="middle">{esc(NAME.lower())}@{esc(LOGIN.lower())}: ~</text>
<line x1="24" y1="76" x2="1176" y2="76" stroke="{BORDER}"/>
{''.join(out)}
</svg>''')

print('sample data (no GH_TOKEN)' if DEMO else f'live data: {total} contributions, best month {full[bk]}, streak {cur}/{longest}, {repos} repos')
