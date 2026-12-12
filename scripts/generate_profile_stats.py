import os, json, html, urllib.request
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

USER = "MohamedAlabsi"
TOKEN = os.environ["GITHUB_TOKEN"]
def request(url, payload=None, authenticated=True):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AppSite-profile-dashboard"}
    if authenticated:
        headers["Authorization"] = "Bearer " + TOKEN
    if payload is not None:
        headers["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(payload).encode() if payload is not None else None, headers=headers), timeout=30) as res:
        return json.load(res)

def graphql(query):
    result = request("https://api.github.com/graphql", {"query": query, "variables": {"login": USER}})
    if result.get("errors"):
        raise RuntimeError(str(result["errors"]))
    return result["data"]["user"]

data = graphql("""query($login:String!) {
  user(login:$login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}""")
calendar = data["contributionsCollection"]["contributionCalendar"]
days = sorted((d["date"], d["contributionCount"]) for w in calendar["weeks"] for d in w["contributionDays"])
active = sum(n > 0 for _, n in days)
longest = current = run = 0
for _, n in days:
    run = run + 1 if n > 0 else 0
    longest = max(longest, run)
for date, n in reversed(days[:-1] if days and days[-1][1] == 0 else days):
    if n == 0:
        break
    current += 1
repos = []
for page in range(1, 101):
    batch = request(f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}")
    repos.extend(r for r in batch if not r["private"] and not r["fork"])
    if len(batch) < 100:
        break
langs = Counter()
for repo in repos:
    langs.update(request(repo["languages_url"]))
stars = sum(r["stargazers_count"] for r in repos)
top = langs.most_common(5)
total = sum(langs.values())
colors = {"Dart":"#38bdf8","PHP":"#a5b4fc","JavaScript":"#facc15","TypeScript":"#60a5fa","HTML":"#fb923c","CSS":"#c084fc","Python":"#5eead4","Java":"#f59e0b","Kotlin":"#a78bfa","Swift":"#fb7185","C++":"#60a5fa","Shell":"#86efac"}
def esc(s): return html.escape(str(s))
def text(x,y,value,size=18,fill="#b0c3db",extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{esc(value)}</text>'
def card(x,y,w,h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="17" fill="#101e32" stroke="#314b68"/>'
def metric(x,y,w,label,value):
    return card(x,y,w,120)+text(x+23,y+33,label,18)+text(x+23,y+82,f"{value:,}",40,"#eaf4ff",'font-weight="700"')+f'<path d="M{x+23} {y+101}h{w-46}" stroke="url(#accent)" stroke-opacity=".45" stroke-width="2"/>'
parts = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="610" viewBox="0 0 1200 610" role="img" aria-labelledby="title desc">
<title id="title">AppSite developer activity dashboard</title><desc id="desc">GitHub contribution calendar, streaks, public repository statistics and language distribution.</desc>
<defs>
<linearGradient id="bg" x2="100%" y2="100%"><stop stop-color="#080f1c"/><stop offset="1" stop-color="#14263e"/></linearGradient>
<linearGradient id="accent"><stop stop-color="#7dd3fc"/><stop offset="1" stop-color="#5eead4"/></linearGradient>
<pattern id="grid" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M30 0H0V30" fill="none" stroke="#83c5ff" stroke-opacity=".045"/></pattern>
<style>text{font-family:Arial,Helvetica,sans-serif}.pulse{animation:pulse 3s ease-in-out infinite}.scan{animation:scan 7s linear infinite;stroke-dasharray:15 90}@keyframes pulse{0%,100%{opacity:.45}50%{opacity:1}}@keyframes scan{to{stroke-dashoffset:-210}}@media(prefers-reduced-motion:reduce){.pulse,.scan{animation:none}}</style>
</defs><rect x="1" y="1" width="1198" height="608" rx="24" fill="url(#bg)" stroke="#34506d"/><rect x="1" y="1" width="1198" height="608" rx="24" fill="url(#grid)"/>
<path d="M35 88H1165" stroke="#324a65"/><path d="M35 88H1165" stroke="url(#accent)" stroke-width="2" class="scan"/>
<circle cx="1146" cy="42" r="6" fill="#5eead4" class="pulse"/>''']
parts += [text(35,32,"APPSITE  /  ENGINEERING ACTIVITY",15,"#7dd3fc",'font-weight="700" letter-spacing="2"'),text(35,66,"GitHub activity dashboard",31,"#f5f8ff",'font-weight="700"'),text(1128,48,"DAILY SNAPSHOT",13,"#a0c5d8",'text-anchor="end" letter-spacing="1"')]
for x,label,val in [(35,"Contributions · last year",calendar["totalContributions"]),(321,"Active days · last year",active),(607,"Public repositories",len(repos)),(893,"Public repository stars",stars)]:
    parts.append(metric(x,108,272,label,val))
parts += [card(35,246,450,277),text(58,284,"Contribution streaks",24,"#eaf4ff",'font-weight="700"'),text(58,330,"Current streak",17),text(58,377,f"{current} days",37,"#7dd3fc",'font-weight="700"'),text(58,428,"Longest streak · last year",17),text(58,474,f"{longest} days",37,"#5eead4",'font-weight="700"')]
parts += [card(501,246,664,277),text(526,284,"Public repository languages",24,"#eaf4ff",'font-weight="700"')]
if top and total:
    for i,(name,count) in enumerate(top):
        y=317+i*40
        share=count/total
        col=colors.get(name,"#94a3b8")
        parts += [text(526,y,name,16),text(1138,y,f"{share:.1%}",16,"#dceafa",'text-anchor="end"'),f'<rect x="744" y="{y-12}" width="285" height="10" rx="5" fill="#24364c"/><rect x="744" y="{y-12}" width="{285*share:.2f}" height="10" rx="5" fill="{col}"/>']
else:
    parts.append(text(526,333,"No public language data available",18))
parts += [text(35,557,"Contribution counts reflect data visible to the workflow; language shares are public code bytes, not skill levels.",15,"#91aac3"),text(35,582,"Updated "+datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")+"  /  Source: GitHub API",14,"#91aac3"),'</svg>']
Path("dist").mkdir(exist_ok=True)
Path("dist/github-dashboard.svg").write_text("\n".join(parts),encoding="utf-8")
