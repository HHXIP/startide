# 星潮 StarTide（startide）

> 热点如潮，一网打尽。｜ 作者：HHXIP
>
> English README: [README.en.md](README.en.md)

**一个跑在本地的多源热点雷达 Agent Skill**：一键聚合 10 个平台实时热榜，按你关注的领域做相关性打分，自动识别跨平台共振的话题，支持热点简报、选题推荐、热点池导出与跨天对比。纯 Python 3.9+ 标准库实现，**零第三方依赖**，可直接接入 Claude Code / Codex / 各类 AI Agent。

## 它能帮你做什么

- 🔍 **每天扫一遍全网热点**：抖音、知乎、百度、B站、掘金、少数派、IT之家、GitHub Trending、Hacker News、Product Hunt，一次拉齐。
- 🎯 **只看你关心的领域**：15 个领域内置关键词，自动给每条热点算相关度 × 热度排名，过滤掉标题党和资料合集帖。
- 🔥 **抓住真正在发酵的话题**：同一话题出现在 ≥2 个平台会被标记为「跨平台共振」，比单平台热搜更有判断价值。
- 📝 **从热点到选题**：直接输出 Top N 选题 JSON，配合内置内容手册可继续产出标题、大纲和成稿。
- 📊 **对比热点变化**：新增、明显上升、下降掉榜一目了然，适合做热点追踪和复盘。

## 功能模式

| 模式 | 作用 |
|---|---|
| `brief` | 热点简报：各平台热榜 + 领域命中条目（相关度 × 热度排序） |
| `topics` | 热点选题：Top N 选题 JSON，可对接内容手册产出标题 / 大纲 / 成稿 |
| `pool` | 热点池导出：标准化 JSON，供下游选题系统使用 |
| `diff` | 跨天对比：新增 / 明显上升 / 下降或掉榜 |

## 数据源（10 个）

抖音热点榜 · 知乎热榜 · 百度热搜 · B站热门 · 掘金热榜 · 少数派 · IT之家 · GitHub Trending · Hacker News · Product Hunt

## 关注领域（15 个）

AI/AIGC · 网络安全 · 游戏 · 教育/学业 · 编程开发 · 科技数码 · 财经商业 · 汽车出行 · 影视娱乐 · 动漫二次元 · 体育 · 健康医疗 · 科学前沿 · 社会民生 · 旅游美食

领域关键词在 `config.json` 的 `domains` 中配置，可自行增删领域、调整权重（1–5）与开关数据源。

## 快速开始

```powershell
# Windows PowerShell
$env:PYTHONIOENCODING='utf-8'; python "<本目录>\scripts\startide.py" brief
```

```bash
# macOS / Linux
PYTHONIOENCODING=utf-8 python "<本目录>/scripts/startide.py" brief
```

常用参数：

| 参数 | 说明 |
|---|---|
| `--domains "AI/AIGC,网络安全"` | 只统计指定领域（键名见 config.json） |
| `--sources douyin,zhihu` | 只抓指定源 |
| `--top N` / `--limit N` | brief：每平台榜单条数 / 每领域展示条数 |
| `--n N` | topics：返回选题数 |
| `--no-hype-filter` | 不过滤标题党 / 资料合集帖 |
| `--no-save` | 不写入快照（不影响 diff 基线） |

## 打分口径

每条得分 = 60% 领域相关度（标题命中权重 1、摘要 0.3，英文关键词按词边界匹配）+ 25% 源内热度 + 15% 跨平台共振（同一话题出现在 ≥2 个源）。

标题含「教程 / 合集 / 学习路线 / 面试题 / awesome」等资料帖特征的内容会被标记为 hype，默认从领域命中中排除（可用 `--no-hype-filter` 关闭）。

## 目录结构

```
startide/
├── SKILL.md                        # 技能说明书（供 AI Agent 按模式调用）
├── config.json                     # 领域关键词 / 过滤词 / 数据源开关
├── scripts/
│   └── startide.py                 # 主程序（标准库，无第三方依赖）
├── references/
│   └── content-playbook.md         # 选题评级 / 标题模板 / 大纲 / 成稿手册
└── data/                           # 运行时自动生成（快照与热点池，不入库）
```

## 适用场景

- 自媒体 / 公众号作者：每天快速找选题、追热点
- 开发者 / 科技博主：聚合 GitHub Trending、HN、Product Hunt 等技术风向
- 内容团队：把热点池 JSON 接入自有选题与排期系统
- AI Agent：作为技能被调用，自动完成热点采集 → 打分 → 选题的闭环

## 许可

MIT
