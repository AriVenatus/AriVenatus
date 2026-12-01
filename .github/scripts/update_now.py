"""Render assets/repos.svg (most recently pushed public repos) and assets/stats.svg (GitHub stats) as terminal output."""
import json
import os
import textwrap
import urllib.request
from datetime import date

from make_cards import BLUE, FG, MINT, MUTED, pane, pipes

USER = 'AriVenatus'
HIDDEN = {USER, 'hash-broker-miner', 'Musik-Streaming-Plattform'}  # never listed
headers = {'Accept': 'application/vnd.github+json'}
if os.environ.get('GH_TOKEN'):
    headers['Authorization'] = f"Bearer {os.environ['GH_TOKEN']}"


def get(url, body=None):
    req = urllib.request.Request(url, headers=headers, data=body and json.dumps(body).encode())
    return json.load(urllib.request.urlopen(req))


# shortcut: one page of 100 repos, add pagination if the account ever passes that
public = [r for r in get(f'https://api.github.com/users/{USER}/repos?sort=pushed&per_page=100&type=owner')
          if r['name'] not in HIDDEN and not r['private']]
repos = public[:5]

rows = []
for r in repos:
    desc = textwrap.wrap(r['description'] or '', 52) or ['']  # 52 = what fits right of the name column
    rows.append([(r['pushed_at'][:10] + '  ', MUTED, False), (f"{r['name']:<26}  ", BLUE, True), (desc[0], FG, False)])
    rows += [[(' ' * 40, FG, False), (d, FG, False)] for d in desc[1:]]
rows.append([('# updated daily by a GitHub Action', MUTED, False)])
open('assets/repos.svg', 'w', encoding='utf-8').write(pane('ls -lt ~/repos | head -5', rows))

user = get(f'https://api.github.com/users/{USER}')
year = date.today().year
query = ('query($u: String!, $from: DateTime!) { user(login: $u) { contributionsCollection(from: $from) '
         '{ contributionCalendar { totalContributions } } } }')
contrib = get('https://api.github.com/graphql', {'query': query, 'variables': {'u': USER, 'from': f'{year}-01-01T00:00:00Z'}})
contrib = contrib['data']['user']['contributionsCollection']['contributionCalendar']['totalContributions']
langs = {}
for r in public:
    if not r['fork']:  # a fork's bytes are mostly upstream code
        for k, v in get(r['languages_url']).items():
            langs[k] = langs.get(k, 0) + v
top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
total = sum(langs.values()) or 1
stats = [('followers', str(user['followers'])),
         ('public repos', str(user['public_repos'])),
         ('total stars', str(sum(r['stargazers_count'] for r in public))),
         ('contributions', f'{contrib} in {year}')]
rows = [[(f'{k:<15}', MINT, False), (v, FG, False)] for k, v in stats]
shares = [f'{k.lower()} {v * 100 // total}%' for k, v in top if v * 100 // total]  # drop <1% noise
rows.append([(f"{'languages':<15}", MINT, False)] + pipes(' | '.join(shares)))
rows.append([('# updated daily by a GitHub Action', MUTED, False)])
open('assets/stats.svg', 'w', encoding='utf-8').write(pane('gh stats', rows))
