# StarTide (startide)

> Ride the tide of what's trending. — Author: HHXIP

**A self-hosted multi-source trending radar Agent Skill.** It aggregates real-time hot lists from 10 platforms, scores entries against the topics you care about, detects cross-platform resonance, and outputs a briefing, topic picks, a standardized hot pool, and day-over-day comparisons. Built with the Python 3.9+ standard library only — **zero third-party dependencies** — and ready to plug into Claude Code, Codex, or any AI Agent.

## What it does for you

- 🔍 **Scan the whole web at once**: Douyin, Zhihu, Baidu, Bilibili, Juejin, sspai, ITHome, GitHub Trending, Hacker News, Product Hunt — pulled together in one run.
- 🎯 **Filter by your interests**: 15 built-in topic areas with keywords; each entry is ranked by relevance × heat, while clickbait and resource-list posts are filtered out.
- 🔥 **Catch what's really heating up**: topics appearing on ≥2 platforms are flagged as "cross-platform resonance", a stronger signal than any single-platform trending list.
- 📝 **From trend to topic pick**: returns Top N topic picks as JSON; the included content playbook can take it on to titles, outlines, and drafts.
- 📊 **Compare trend movement**: what's new, rising sharply, or dropping off — handy for tracking and post-mortems.

## Modes

| Mode | Purpose |
|---|---|
| `brief` | Trending briefing: platform hot lists + topic-area hits (relevance × heat) |
| `topics` | Topic picks: Top N topics as JSON, ready for the content playbook |
| `pool` | Hot pool export: standardized JSON for downstream topic systems |
| `diff` | Day-over-day compare: new / rising / dropping or off the list |

## Sources (10)

Douyin · Zhihu · Baidu · Bilibili · Juejin · sspai · ITHome · GitHub Trending · Hacker News · Product Hunt

## Topics (15)

AI/AIGC · Cybersecurity · Gaming · Education · Programming · Tech & Gadgets · Finance & Business · Auto · Film & TV · Anime & ACG · Sports · Health · Frontier Science · Society · Travel & Food

Keywords live in `config.json` under `domains`; add/remove areas, tune weights (1–5), and toggle sources freely.

## Quick start

```powershell
# Windows PowerShell
$env:PYTHONIOENCODING='utf-8'; python "<this-dir>\scripts\startide.py" brief
```

```bash
# macOS / Linux
PYTHONIOENCODING=utf-8 python "<this-dir>/scripts/startide.py" brief
```

Common flags:

| Flag | Description |
|---|---|
| `--domains "AI/AIGC,网络安全"` | Restrict to selected topics (keys in config.json) |
| `--sources douyin,zhihu` | Restrict to selected sources |
| `--top N` / `--limit N` | brief: entries per platform / hits per topic area |
| `--n N` | topics: number of returned picks |
| `--no-hype-filter` | Keep clickbait / resource-list posts |
| `--no-save` | Don't write a snapshot (diff baseline unaffected) |

## Scoring

Score = 60% topic relevance (title hit weight 1, summary 0.3; English keywords matched on word boundary) + 25% in-source heat + 15% cross-platform resonance (same topic on ≥2 sources).

Posts matching "tutorial / roundup / roadmap / interview questions / awesome" and similar resource-list traits are tagged as hype and excluded from topic hits by default (disable with `--no-hype-filter`).

## Layout

```
startide/
├── SKILL.md                        # Skill spec (how an Agent invokes each mode)
├── config.json                     # Topic keywords / filters / source toggles
├── scripts/
│   └── startide.py                 # Main program (stdlib only, no deps)
├── references/
│   └── content-playbook.md         # Topic rating / title templates / outline / draft guide
└── data/                           # Auto-generated at runtime (snapshots, hot pool; not committed)
```

## Use cases

- Writers / content creators: find topics and chase trends each day
- Developers / tech bloggers: aggregate signals from GitHub Trending, HN, Product Hunt
- Content teams: feed the hot-pool JSON into your own topic and scheduling system
- AI Agents: call this skill to close the loop from collection → scoring → topic picks

## License

MIT
