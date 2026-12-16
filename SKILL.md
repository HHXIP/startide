---
name: startide
description: 星潮（StarTide，作者 HHXIP）：多源热点采集 + 领域相关性打分 + hype 过滤 + 跨平台共振识别 + 热点变化对比 + 热点池 JSON 输出 + 选题/标题/大纲/多风格成稿的一体化技能。当用户想看热点、热搜、热榜、今日热点、热点简报、追踪热点、看某领域热点、做热点选题、起爆款标题、写热点文章/公众号稿/小红书稿、对比昨天/上次热点变化、导出热点池时使用。内置 15 个关注领域（AI/AIGC、网络安全、游戏、教育/学业、编程开发、科技数码、财经商业、汽车出行、影视娱乐、动漫二次元、体育、健康医疗、科学前沿、社会民生、旅游美食），数据覆盖抖音、知乎、百度、B站、掘金、少数派、IT之家、GitHub Trending、Hacker News、Product Hunt 共 10 个源。
---

# 星潮 StarTide（startide）

> 热点如潮，一网打尽。｜ 作者：HHXIP

采集与打分为确定性脚本（Python 3.9+ 标准库，无第三方依赖），你只负责按模式运行脚本并把结果整理给用户。

## 运行命令

`<skill目录>` 即本文件所在目录。四条命令任选其一，把 `<mode>` 换成 `brief` / `topics` / `pool` / `diff`。

PowerShell（Windows）：

```powershell
$env:PYTHONIOENCODING='utf-8'; python "<skill目录>\scripts\startide.py" <mode>
```

bash / zsh（macOS、Linux）：

```bash
PYTHONIOENCODING=utf-8 python "<skill目录>/scripts/startide.py" <mode>
```

- 不要 `cd` 到 skill 目录再跑相对路径；始终用上面的绝对路径写法
- 四个模式：`brief` 热点简报（默认）、`topics` 热点选题 JSON、`pool` 标准化热点池 JSON、`diff` 与上次快照对比
- 设 `PYTHONIOENCODING=utf-8` 是必须的，否则 Windows 下中文输出会乱码或抛 `UnicodeEncodeError`

通用参数：

- `--domains "AI/AIGC,网络安全"`：只统计指定领域（可选键名见 `config.json` 的 domains，共 15 个；不传则全部 15 个领域都算）
- `--sources douyin,zhihu,github_trending`：只抓指定源（源键名见 config.json 的 sources）
- `--no-hype-filter`：不过滤标题党/资料合集类帖
- `--no-save`：不写入快照（默认每次运行保存 `data/latest.json` 供 diff 用；只想看结果不想改快照时加）
- `brief` 另有 `--top N`（每平台全量榜单条数，默认 10，设 0 隐藏）、`--limit N`（每领域展示条数，默认 12）
- `topics` 另有 `--n N`（返回选题数，默认 5）

## 按用户意图选模式

| 用户说 | 模式 | 你要做的 |
|---|---|---|
| 看热点 / 今日热点 / 热点简报 / 某领域热点 | `brief` | 原样输出脚本 Markdown 作为简报主体；末尾补 ≤3 条基于结果的简短解读（不编造，链接复用输出里的） |
| 做选题 / 有什么值得写 / 爆款选题 | `topics` | 读 `references/content-playbook.md`，按「选题评级 + 3 标题 + 大纲 + 发布建议」输出 |
| 写稿 / 写热点文章 / 公众号稿 / 小红书稿 | `topics` → 成稿 | 读 `references/content-playbook.md`，按指定风格成稿；稿件存 `<skill目录>/drafts/YYYYMMDD-短标题.md`（目录不存在先建），对话里给出全文 |
| 对比昨天 / 有什么变化 / 新上了什么 | `diff` | 输出新增、明显上升、下降/掉榜的摘要 |
| 导出热点池 / 给别的流水线用 | `pool` | 运行后告诉用户生成的 JSON 文件路径及 total/matched 统计，不要贴整份 JSON |

`brief` 产出必须完整满足：头部统计行（`采集 N 个源 / M 条 · 领域命中 K 条`）保留；用户点名领域时只保留对应领域小节；未点名时列出所有有命中的领域小节（无命中的领域不必逐个列出，可在解读里说明今天该领域没有命中）；`各平台热榜` 小节应覆盖所有成功源，若有源缺失，在回答里如实说明。

## 失败处理

| 现象 | 处理 |
|---|---|
| 退出码 2，提示「未知领域」 | 从提示的可选键名里选；不确定就问用户或去掉 `--domains` 重跑 |
| `UnicodeEncodeError` / 中文乱码 | 确认命令前已设置 `PYTHONIOENCODING=utf-8`，按上面的 PowerShell / bash 写法重跑 |
| 脚本抛 traceback | 把报错最后 1-2 行告知用户，原样重试一次；仍失败就如实说明失败原因，不要用记忆里的旧热点冒充今天数据 |
| 输出「所有热榜源均拉取失败」 | 告知用户稍后重试；禁止编造热点 |
| 部分源失败 | 正常出简报，头部会列「失败源」，在解读里提一句即可 |
| `diff` 提示首次运行已存基线 | 告知用户这是第一次快照、下次才能对比；可先给一份 `brief` |
| 用户要的领域在 config 里没有 | 建议改为已有领域，或经用户同意后按「调整关注领域」加进 config.json |

## 打分与过滤口径（回答用户追问时用）

- 每条得分 = 60% 领域相关度（标题命中权重 1、摘要命中 0.3；英文关键词按词边界匹配，相关度经平滑饱和归一化，命中词越多分越高、不设硬上限）+ 25% 源内热度（排名与原始热度各半）+ 15% 跨平台共振（同一话题出现在 ≥2 个源时加分）
- `hype` 标记：标题含「教程/合集/学习路线/面试题/awesome/roadmap」等资料帖特征，默认从领域命中和选题中排除，但仍出现在全量榜单里
- 跨平台共振：标题字符二元组 Jaccard ≥ 0.42 且共享 ≥2 个二元组，跨源聚类

## 数据源与容错

- 已接入 10 源：抖音热点榜、知乎热榜、百度热搜、B站热门、掘金热榜、少数派 RSS、IT之家 RSS、GitHub Trending（每日）、Hacker News、Product Hunt
- 未接入：微博（反爬 403/432）、Reddit/LinuxDo（本机 403）、小红书/公众号/视频号（需登录态或有反爬）
- 单源失败不影响整体，简报头部会列出「失败源」；脚本对每个源内置重试 + 指数退避
- 抖音、知乎、B站、掘金走的是无 cookie/签名的网页版接口，属非官方通道，遇反爬升级可能返回空——这属已知风险：失败源会如实列出，必要时可用 `--sources` 单独重跑该源；不要为绕过反爬伪造签名或 cookie

## 调整关注领域

编辑 `<skill目录>/config.json`：`domains` 下每个领域是 `{"关键词": 权重}`（权重 1-5，专有名词给高权重）；`hype_patterns` / `hype_repo_patterns` 控制过滤词；`sources.<key>.enabled` 可开关源。用户提出新增关注方向时直接改这个文件并告知已生效。

## 输出红线

- 热榜标题、链接、热度一律以脚本输出为准，不加工、不杜撰、不替换链接
- 写稿时涉及数据/政策/版本号必须核实（热榜信息 + 必要时联网搜索），核实不了写「据报道」并附原链接
- 历史快照存于 `<skill目录>/data/`（`latest.json` + `history/` 最近 30 份 + `pool/` 热点池），可用于跨天复盘