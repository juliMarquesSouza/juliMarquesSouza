"""Gera os cards de estatísticas (pixel art roxo, em português) a partir de dados públicos do GitHub."""
import json, os, re, urllib.request
from datetime import date, timedelta

USER = "juliMarquesSouza"
# Total real do perfil (inclui privadas). Deixe None para usar só as públicas.
CONTRIB_TOTAL = 645
MOBILE = ["React Native", "Expo", "React Navigation", "TypeScript", "APIs REST", "Lojas (Play/App Store)"]
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
BG, PANEL, DARK, M, P, L, W = "#111020", "#1a1830", "#211d3a", "#7c3aed", "#a78bfa", "#c4b5fd", "#ddd6fe"
LEVELS = ["#211d3a", "#4c1d95", "#6d28d9", "#8b5cf6", "#c4b5fd"]
FONT = "font-family:'Courier New',ui-monospace,monospace;font-weight:700"

def get(url, js=True):
    h = {"User-Agent": "profile-cards"}
    if js and os.environ.get("GITHUB_TOKEN"):
        h["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        d = r.read().decode()
    return json.loads(d) if js else d

def contributions():
    html = get(f"https://github.com/users/{USER}/contributions", js=False)
    cells = {m[1]: m[0] for m in re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[\d-]+)"', html)}
    tips = dict(re.findall(r'for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)', html))
    lvl = dict(re.findall(r'id="(contribution-day-component-[\d-]+)" data-level="(\d)"', html))
    days = {}
    for cid, d in cells.items():
        m = re.match(r"(\d+) contribution", tips.get(cid, ""))
        days[date.fromisoformat(d)] = (int(m[1]) if m else 0, int(lvl.get(cid, 0)))
    return dict(sorted(days.items()))

def streaks(days):
    best = cur = run = 0
    for c, _ in days.values():
        run = run + 1 if c else 0
        best = max(best, run)
    d = max(days)
    if not days[d][0]:
        d -= timedelta(days=1)
    while d in days and days[d][0]:
        cur += 1; d -= timedelta(days=1)
    return cur, best

def frame(w, h, title, body):
    border = (f'<rect x="8" y="0" width="{w-16}" height="4" fill="{M}"/><rect x="8" y="{h-4}" width="{w-16}" height="4" fill="{M}"/>'
              f'<rect x="0" y="8" width="4" height="{h-16}" fill="{M}"/><rect x="{w-4}" y="8" width="4" height="{h-16}" fill="{M}"/>'
              f'<rect x="4" y="4" width="4" height="4" fill="{M}"/><rect x="{w-8}" y="4" width="4" height="4" fill="{M}"/>'
              f'<rect x="4" y="{h-8}" width="4" height="4" fill="{M}"/><rect x="{w-8}" y="{h-8}" width="4" height="4" fill="{M}"/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">
<style>text{{{FONT}}} .b{{animation:bl 1s steps(1) infinite}} @keyframes bl{{50%{{opacity:0}}}}</style>
<rect x="4" y="4" width="{w-8}" height="{h-8}" fill="{PANEL}"/>{border}
<rect x="24" y="24" width="8" height="8" fill="{P}"/><rect x="32" y="20" width="8" height="8" fill="{L}"/>
<text x="50" y="32" fill="{L}" font-size="18">{title}</text>
<rect class="b" x="{50 + len(title) * 11 + 6}" y="18" width="9" height="16" fill="{P}"/>
{body}
</svg>"""

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

def stats_card(user, repos, days):
    total = CONTRIB_TOTAL or sum(c for c, _ in days.values())
    cur, best = streaks(days)
    stars = sum(r["stargazers_count"] for r in repos)
    items = [("Contribuições", total), ("Repositórios", user["public_repos"]),
             ("Sequência atual", f"{cur} dia{'s' if cur != 1 else ''}"), ("Maior sequência", f"{best} dia{'s' if best != 1 else ''}"),
             ("Estrelas", stars), ("Seguidores", user["followers"])]
    body = ""
    for i, (k, v) in enumerate(items):
        x = 30 + i * 150
        body += f'<rect x="{x}" y="58" width="6" height="6" fill="{M}"/><text x="{x+12}" y="65" fill="{P}" font-size="12">{k}</text>'
        body += f'<text x="{x+12}" y="90" fill="{W}" font-size="22">{v}</text>'
    ds = sorted(days)
    gx, gy = 58, 136
    last = None
    for i, d in enumerate(ds):
        col, row = i // 7, i % 7
        if d.day <= 7 and row == 0 and d.month != last:
            body += f'<text x="{gx + col*16}" y="{gy-8}" fill="{P}" font-size="11">{MESES[d.month-1]}</text>'; last = d.month
        body += f'<rect x="{gx + col*16}" y="{gy + row*16}" width="13" height="13" fill="{LEVELS[days[d][1]]}"/>'
    for r, n in ((1, "seg"), (3, "qua"), (5, "sex")):
        body += f'<text x="24" y="{gy + r*16 + 11}" fill="{P}" font-size="11">{n}</text>'
    lx = 900 - 30 - 5*16
    body += f'<text x="{lx-8}" y="268" fill="{P}" font-size="11" text-anchor="end">menos</text>'
    body += "".join(f'<rect x="{lx + i*16}" y="258" width="13" height="13" fill="{c}"/>' for i, c in enumerate(LEVELS))
    body += f'<text x="{lx+84}" y="268" fill="{P}" font-size="11">mais</text>'
    return frame(900 + 50, 290, "Estatísticas do GitHub", body)

def langs_card(repos):
    tot = {}
    for r in repos:
        for k, v in get(r["languages_url"]).items():
            tot[k] = tot.get(k, 0) + v
    top = sorted(tot.items(), key=lambda x: -x[1])[:6]
    s = sum(v for _, v in top) or 1
    cols = [W, L, P, "#8b5cf6", M, "#5b21b6"]
    body = ""
    for i, (k, v) in enumerate(top):
        x, y, pct = 30 + (i % 2) * 460, 60 + (i // 2) * 44, v / s * 100
        blocks = max(1, round(pct / 5))
        body += f'<text x="{x}" y="{y+10}" fill="{W}" font-size="13">{k}</text><text x="{x+418}" y="{y+10}" fill="{P}" font-size="13" text-anchor="end">{pct:.1f}%</text>'
        for b in range(20):
            body += f'<rect x="{x + b*21}" y="{y+18}" width="18" height="10" fill="{cols[i] if b < blocks else DARK}"/>'
    y0 = 60 + 3 * 44 + 14
    body += f'<rect x="30" y="{y0}" width="8" height="8" fill="{P}"/><rect x="38" y="{y0-4}" width="8" height="8" fill="{L}"/>'
    body += f'<text x="56" y="{y0+8}" fill="{L}" font-size="16">Stack mobile</text>'
    x = 30
    for t in MOBILE:
        w = len(t) * 8 + 24
        body += (f'<rect x="{x}" y="{y0+22}" width="{w}" height="28" fill="{DARK}"/>'
                 f'<rect x="{x}" y="{y0+22}" width="{w}" height="4" fill="{M}"/>'
                 f'<rect x="{x}" y="{y0+46}" width="{w}" height="4" fill="#4c1d95"/>'
                 f'<text x="{x+12}" y="{y0+42}" fill="{W}" font-size="13">{t}</text>')
        x += w + 10
    return frame(950, y0 + 76, "Linguagens mais usadas", body)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    user = get(f"https://api.github.com/users/{USER}")
    repos = [r for r in get(f"https://api.github.com/users/{USER}/repos?per_page=100") if not r["fork"]]
    days = contributions()
    open(os.path.join(OUT, "estatisticas.svg"), "w").write(stats_card(user, repos, days))
    open(os.path.join(OUT, "linguagens-mobile.svg"), "w").write(langs_card(repos))
    print("ok")
