# -*- coding: utf-8 -*-
"""StarTide (startide): 星潮 —— 多源热点聚合 + 领域打分 + hype 过滤 + 快照对比
作者: HHXIP
用法:
  python startide.py brief  [--domains AI/AIGC,网络安全] [--top 10] [--limit 12]
  python startide.py pool   [--domains ...]            # 输出标准化 JSON 热点池
  python startide.py topics [--n 5] [--domains ...]    # 输出 Top 选题（JSON）
  python startide.py diff                               # 与上次快照对比
通用参数: --no-hype-filter  --sources douyin,zhihu  --no-save
依赖: Python 3.9+ 标准库，无第三方包
"""
import argparse, hashlib, html, json, math, os, re, sys, time, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
HIST = os.path.join(DATA, "history")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/125 Safari/537.36")


def http_get(url, headers=None, timeout=12, retries=3):
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        h.update(headers)
    last = None
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(0.8 * (i + 1))  # 指数退避，脆弱源被限流时给对方冷却时间
    raise last


def http_json(url, headers=None, timeout=12, retries=2):
    raw = http_get(url, headers=headers, timeout=timeout, retries=retries)
    return json.loads(raw.decode("utf-8", "ignore"))


def strip_tags(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def trim(s, n=140):
    s = strip_tags(s)
    return s if len(s) <= n else s[:n] + "…"


def mk(source, title, url, heat=None, heat_label="", summary="", published=""):
    title = strip_tags(title)
    if not title:
        return None
    return {"source": source, "title": title, "url": url or "", "heat": heat,
            "heat_label": heat_label, "summary": trim(summary), "published": published}


# ---------------- 数据源 ----------------
def f_douyin():
    u = ("https://www.douyin.com/aweme/v1/web/hot/search/list/?source=6&pc_client_type=1"
         "&version_code=170400&device_platform=web&aid=6383")
    d = http_json(u, headers={"Referer": "https://www.douyin.com/"})
    out = []
    for it in (d.get("data") or {}).get("word_list") or []:
        out.append(mk("抖音", it.get("word", ""), "https://www.douyin.com/search/" +
                      urllib.parse.quote(it.get("word", "")), it.get("hot_value") or None))
    return out


def f_zhihu():
    d = http_json("https://api.zhihu.com/topstory/hot-list?limit=30",
                  headers={"Referer": "https://www.zhihu.com/hot"})
    out = []
    for it in d.get("data") or []:
        t = it.get("target") or {}
        url = (t.get("url") or "").replace("api.zhihu.com/questions", "www.zhihu.com/question")
        out.append(mk("知乎", t.get("title", ""), url, None, it.get("detail_text", ""),
                      t.get("excerpt", "")))
    return out


def f_baidu():
    d = http_json("https://top.baidu.com/api/board?platform=wise&tab=realtime",
                  headers={"Referer": "https://www.baidu.com/"})
    out = []
    for card in (d.get("data") or {}).get("cards") or []:
        for grp in card.get("content") or []:
            for it in grp.get("content") or []:
                if it.get("word") and not it.get("isTop"):
                    out.append(mk("百度", it["word"], it.get("url", ""), it.get("hotScore")))
    return out


def f_bilibili():
    d = http_json("https://api.bilibili.com/x/web-interface/popular",
                  headers={"Referer": "https://www.bilibili.com/"})
    out = []
    for it in (d.get("data") or {}).get("list") or []:
        v = (it.get("stat") or {}).get("view")
        out.append(mk("B站", it.get("title", ""), "https://www.bilibili.com/video/" + (it.get("bvid") or ""),
                      v, ("%.1f万播放" % (v / 10000.0)) if v else "", it.get("desc", "")))
    return out


def f_juejin():
    d = http_json("https://api.juejin.cn/content_api/v1/content/article_rank?category_id=1&type=hot",
                  headers={"Referer": "https://juejin.cn/"})
    out = []
    for it in d.get("data") or []:
        c = it.get("content") or {}
        cid = c.get("content_id")
        out.append(mk("掘金", c.get("title", ""), "https://juejin.cn/post/%s" % cid if cid else "",
                      (it.get("content_counter") or {}).get("hot_rank") or None,
                      "", c.get("brief_content", "")))
    return out


def parse_rss(raw, source, limit=20):
    out = []
    try:
        root = ET.fromstring(raw)
    except Exception:
        return out
    for it in root.iter("item"):
        g = lambda k: (it.findtext(k) or "")
        out.append(mk(source, g("title"), g("link"), None, "", g("description"), g("pubDate")))
        if len(out) >= limit:
            break
    return out


def f_sspai():
    return parse_rss(http_get("https://sspai.com/feed"), "少数派", 15)


def f_ithome():
    return parse_rss(http_get("https://www.ithome.com/rss/"), "IT之家", 15)


def f_github_trending():
    raw = http_get("https://github.com/trending?since=daily", headers={"Accept": "text/html"})
    page = raw.decode("utf-8", "ignore")
    out = []
    for blk in re.findall(r'<article class="Box-row">(.*?)</article>', page, re.S):
        m = re.search(r'<h2[^>]*>\s*<a[^>]*href="/([^"]+)"', blk)
        if not m:
            continue
        repo = re.sub(r"/stargazers$", "", m.group(1)).strip("/")
        desc = re.search(r"<p[^>]*>(.*?)</p>", blk, re.S)
        st = re.search(r"([\d,]+)\s*stars today", blk)
        st_num = int(st.group(1).replace(",", "")) if st else None
        out.append(mk("GitHub", repo, "https://github.com/" + repo, st_num,
                      (st.group(1) + " stars today") if st else "",
                      strip_tags(desc.group(1)) if desc else ""))
    return out


def f_hackernews():
    ids = http_json("https://hacker-news.firebaseio.com/v0/topstories.json")[:18]
    out = []
    for i in ids:
        try:
            it = http_json("https://hacker-news.firebaseio.com/v0/item/%s.json" % i, timeout=8)
        except Exception:
            continue
        if not it or it.get("type") != "story":
            continue
        url = it.get("url") or "https://news.ycombinator.com/item?id=%s" % i
        ts = it.get("time")
        published = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else ""
        row = mk("HackerNews", it.get("title", ""), url, it.get("score"),
                 "%s points · %s comments" % (it.get("score"), it.get("descendants", 0)),
                 "", published)
        if row:
            row["discussion"] = "https://news.ycombinator.com/item?id=%s" % i
        out.append(row)
    return out


def f_producthunt():
    raw = http_get("https://www.producthunt.com/feed")
    out = []
    try:
        root = ET.fromstring(raw)
    except Exception:
        return out
    for e in root.iter():
        if not e.tag.endswith("entry"):
            continue
        title = e.findtext("{http://www.w3.org/2005/Atom}title") or ""
        link = ""
        for l in e.iter():
            if l.tag.endswith("link"):
                link = l.attrib.get("href", "")
                break
        summary = ""
        for c in e:
            if c.tag.endswith("content") or c.tag.endswith("summary"):
                summary = c.text or summary
        out.append(mk("ProductHunt", title, link, None, "", summary))
        if len(out) >= 12:
            break
    return out


FETCHERS = {
    "douyin": f_douyin, "zhihu": f_zhihu, "baidu": f_baidu, "bilibili": f_bilibili,
    "juejin": f_juejin, "sspai": f_sspai, "ithome": f_ithome,
    "github_trending": f_github_trending, "hackernews": f_hackernews, "producthunt": f_producthunt,
}


# ---------------- 打分与聚类 ----------------
def load_cfg():
    with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
        return json.load(f)


def collect(cfg, only=None):
    items, ok_src, fail_src = [], [], []
    for key, fn in FETCHERS.items():
        sc = cfg.get("sources", {}).get(key, {})
        if not sc.get("enabled", True):
            continue
        if only and key not in only:
            continue
        try:
            got = [x for x in fn() if x]
            if got:
                for i, it in enumerate(got):
                    it["src_key"] = key
                    it["rank"] = i + 1
                items.extend(got)
                ok_src.append({"key": key, "name": sc.get("name", key)})
            else:
                fail_src.append(sc.get("name", key))
        except Exception as e:
            fail_src.append(sc.get("name", key))
    # 按源内热度计算 heat_norm (0-1)
    by_src = {}
    for it in items:
        by_src.setdefault(it["source"], []).append(it)
    for src, lst in by_src.items():
        n = max(1, len(lst))
        heats = [x["heat"] for x in lst if isinstance(x["heat"], (int, float)) and x["heat"] > 0]
        hmin, hmax = (min(heats), max(heats)) if heats else (0, 0)
        for x in lst:
            rank_s = 1.0 - (x["rank"] - 1) / float(n)
            if isinstance(x["heat"], (int, float)) and x["heat"] > 0 and hmax > hmin:
                raw_s = (x["heat"] - hmin) / float(hmax - hmin)
            else:
                raw_s = rank_s
            x["heat_norm"] = round(0.5 * raw_s + 0.5 * rank_s, 3)
    # 领域相关性 + hype
    hype_pat = cfg.get("hype_patterns", [])
    hype_repo = cfg.get("hype_repo_patterns", [])
    for it in items:
        title_l = it["title"].lower()
        desc_l = it.get("summary", "").lower()
        rel, hits, doms = 0.0, [], []
        for dom, dv in cfg.get("domains", {}).items():
            dhit, title_hit = [], False
            for kw, w in dv.get("keywords", {}).items():
                t_hit = kw_hit(kw, title_l)
                d_hit = kw_hit(kw, desc_l)
                if t_hit:
                    rel += w
                    dhit.append(kw)
                    title_hit = True
                elif d_hit:
                    rel += 0.3 * w
                    dhit.append(kw)
            if dhit and (title_hit or rel >= 3):
                doms.append(dom)
                hits.extend(dhit)
        it["domains"] = doms
        it["keywords"] = list(dict.fromkeys(hits))
        it["relevance"] = round(rel, 2)
        flags = [p for p in hype_pat if p.lower() in title_l]
        if it["source"] == "GitHub" and any(p in it["title"].lower() for p in hype_repo):
            flags.append("hype-repo")
        it["hype"] = bool(flags)
        it["hype_reason"] = flags[:2]
        it["id"] = hashlib.md5((it["source"] + "|" + it["title"]).encode("utf-8")).hexdigest()[:10]
    return items, ok_src, fail_src


def bigrams(t):
    t = re.sub(r"[^\w\u4e00-\u9fff]", "", t.lower())
    return {t[i:i + 2] for i in range(len(t) - 1)} or {t}


def cluster_items(items):
    """标题 bigram Jaccard 相似度聚类，识别跨平台同一热点"""
    parent = list(range(len(items)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    grams = [bigrams(x["title"]) for x in items]
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i]["source"] == items[j]["source"]:
                continue
            a, b = grams[i], grams[j]
            inter = len(a & b)
            if inter >= 2 and inter / float(len(a | b)) >= 0.42:
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj
    groups = {}
    for i, it in enumerate(items):
        groups.setdefault(find(i), []).append(it)
    for gid, (_, members) in enumerate(groups.items(), 1):
        srcs = sorted({m["source"] for m in members})
        for m in members:
            m["cluster"] = gid
            m["cluster_sources"] = srcs
            m["cluster_size"] = len(srcs)
    return items


def kw_hit(kw, text):
    """纯英文/数字关键词按词边界匹配，避免 AI 命中 Hentai/said"""
    k = kw.lower()
    if re.fullmatch(r"[a-z0-9][a-z0-9\.\-]*", k):
        return re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", text) is not None
    return k in text


def score_all(items, domains_filter=None):
    for it in items:
        if domains_filter:
            it["matched"] = bool(set(it["domains"]) & set(domains_filter))
        else:
            it["matched"] = it["relevance"] > 0
    items = cluster_items(items)
    for it in items:
        rel_n = 1.0 - math.exp(-it["relevance"] / 8.0)  # 平滑饱和，命中词越多分越高、不设硬上限
        cross = min(1.0, (it.get("cluster_size", 1) - 1) / 2.0)
        it["score"] = round(100 * (0.60 * rel_n + 0.25 * it["heat_norm"] + 0.15 * cross), 1)
    return items


def dedupe(items):
    seen, out = set(), []
    for it in items:
        k = re.sub(r"\W+", "", it["title"]).lower()
        if k in seen:
            continue
        seen.add(k)
        out.append(it)
    return out


# ---------------- 渲染 ----------------
def render_brief(items, ok_src, fail_src, domains_filter, top_n, limit, hide_hype=True):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    matched = [i for i in items if i["matched"] and (not hide_hype or not i["hype"])]
    matched.sort(key=lambda x: -x["score"])
    hype_n = sum(1 for i in items if i["matched"] and i["hype"])
    L = ["# 🌊 星潮 StarTide 热点简报（%s）" % now, ""]
    L.append("采集 %d 个源 / %d 条 · 领域命中 %d 条 · 已过滤 hype/资料帖 %d 条%s" % (
        len(ok_src), len(items), len(matched), hype_n,
        (" · 失败源：" + "、".join(fail_src)) if fail_src else ""))
    L.append("")

    # 跨平台共振
    clusters = {}
    for it in matched:
        if it.get("cluster_size", 1) >= 2:
            clusters.setdefault(it["cluster"], []).append(it)
    if clusters:
        L.append("## 🔗 跨平台共振")
        for gid, ms in list(clusters.items())[:6]:
            ms.sort(key=lambda x: -x["score"])
            L.append("- **%s**（%s）" % (ms[0]["title"], " / ".join(ms[0]["cluster_sources"])))
            for m in ms[:3]:
                L.append("  - [%s] [%s](%s)" % (m["source"], m["title"], m["url"]))
        L.append("")

    # 分领域命中
    L.append("## 🎯 关注领域命中（相关度 × 热度排序）")
    doms = domains_filter or list(load_cfg().get("domains", {}).keys())
    any_hit = False
    for dom in doms:
        hits = [i for i in matched if dom in i["domains"]][:limit]
        if not hits:
            continue
        any_hit = True
        L.append("")
        L.append("### %s" % dom)
        for i, it in enumerate(hits, 1):
            heat = (" ｜ " + it["heat_label"]) if it.get("heat_label") else (
                (" ｜ 热度 %s" % it["heat"]) if it.get("heat") else "")
            L.append("%d. [%s](%s) — %s%s ｜ 得分 %.0f ｜ 关键词：%s" % (
                i, it["title"], it["url"], it["source"], heat, it["score"],
                "、".join(it["keywords"][:4])))
    if not any_hit:
        L.append("")
        L.append("（本轮未命中关注领域关键词，可看下方全量热榜）")

    # 全量榜单
    if top_n > 0:
        L.append("")
        L.append("## 📊 各平台热榜 Top %d" % top_n)
        for src in ok_src:
            key, name = (src["key"], src["name"]) if isinstance(src, dict) else (src, src)
            lst = sorted([i for i in items if i.get("src_key") == key or i["source"] == name],
                         key=lambda x: x["rank"])[:top_n]
            if not lst:
                continue
            L.append("")
            L.append("### %s" % name)
            for i, it in enumerate(lst, 1):
                L.append("%d. [%s](%s)" % (i, it["title"], it["url"]))
    return "\n".join(L)


def snapshot_path():
    return os.path.join(DATA, "latest.json")


def save_snapshot(items, ok_src):
    os.makedirs(HIST, exist_ok=True)
    rec = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "sources_ok": [s["name"] if isinstance(s, dict) else s for s in ok_src],
        "items": [{k: it.get(k) for k in ("id", "source", "title", "url", "score", "rank",
                                           "heat_norm", "relevance", "domains", "hype", "matched")}
                  for it in items],
    }
    with open(snapshot_path(), "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    with open(os.path.join(HIST, "pool_%s.json" % datetime.now().strftime("%Y%m%d_%H%M")),
              "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False)
    # 只保留最近 30 份
    files = sorted(os.listdir(HIST))
    for old in files[:-30]:
        os.remove(os.path.join(HIST, old))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["brief", "pool", "topics", "diff"])
    ap.add_argument("--domains", default="")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--sources", default="")
    ap.add_argument("--no-hype-filter", action="store_true")
    ap.add_argument("--no-save", action="store_true")
    args = ap.parse_args()

    cfg = load_cfg()
    df = [d.strip() for d in args.domains.replace("，", ",").split(",") if d.strip()] if args.domains else None
    for d in df or []:
        if d not in cfg.get("domains", {}):
            print("⚠ 未知领域: %s，可选: %s" % (d, "、".join(cfg.get("domains", {}).keys())))
            sys.exit(2)
    only = [s.strip() for s in args.sources.split(",") if s.strip()] if args.sources else None

    items, ok_src, fail_src = collect(cfg, only)
    if not items:
        print("⚠ 所有热榜源均拉取失败，请稍后重试。")
        sys.exit(1)
    items = dedupe(items)
    items = score_all(items, df)

    if args.mode == "brief":
        print(render_brief(items, ok_src, fail_src, df, args.top, args.limit,
                           hide_hype=not args.no_hype_filter))
        if not args.no_save:
            save_snapshot(items, ok_src)

    elif args.mode == "pool":
        ok_names = [s["name"] if isinstance(s, dict) else s for s in ok_src]
        pool = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "sources_ok": ok_names, "sources_failed": fail_src,
            "total": len(items), "matched": sum(1 for i in items if i["matched"]),
            "items": [{k: it.get(k) for k in ("id", "source", "title", "url", "domains", "keywords",
                                               "relevance", "heat", "heat_label", "heat_norm",
                                               "hype", "hype_reason", "score", "rank",
                                               "cluster_size", "cluster_sources")}
                      for it in sorted(items, key=lambda x: -x["score"])],
        }
        out_dir = os.path.join(DATA, "pool")
        os.makedirs(out_dir, exist_ok=True)
        fp = os.path.join(out_dir, "pool_%s.json" % datetime.now().strftime("%Y%m%d_%H%M"))
        with open(fp, "w", encoding="utf-8") as f:
            json.dump(pool, f, ensure_ascii=False, indent=1)
        print(json.dumps({"file": fp, "total": pool["total"], "matched": pool["matched"],
                          "sources_ok": ok_names, "sources_failed": fail_src}, ensure_ascii=False))
        if not args.no_save:
            save_snapshot(items, ok_src)

    elif args.mode == "topics":
        cand = [i for i in items if i["matched"] and (args.no_hype_filter or not i["hype"])]
        cand.sort(key=lambda x: -x["score"])
        # 按聚类去重，取每簇得分最高者
        picked, seen_cl = [], set()
        for it in cand:
            cid = it.get("cluster", it["id"])
            if cid in seen_cl:
                continue
            seen_cl.add(cid)
            picked.append(it)
            if len(picked) >= args.n:
                break
        topics = [{"topic": it["title"], "score": it["score"], "domains": it["domains"],
                   "keywords": it["keywords"], "source": it["source"],
                   "also_on": [s for s in it.get("cluster_sources", []) if s != it["source"]],
                   "url": it["url"], "heat": it.get("heat_label") or it.get("heat"),
                   "summary": it.get("summary", "")} for it in picked]
        print(json.dumps({"generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                          "topics": topics}, ensure_ascii=False, indent=1))
        if not args.no_save:
            save_snapshot(items, ok_src)

    elif args.mode == "diff":
        p = snapshot_path()
        cur = {it["id"]: it for it in items}
        if not os.path.exists(p):
            if not args.no_save:
                save_snapshot(items, ok_src)
            print("首次运行，已保存基线快照。下次运行 diff 即可看到新增/消失/上升。")
            return
        with open(p, encoding="utf-8") as f:
            prev = json.load(f)
        pmap = {x["id"]: x for x in prev.get("items", [])}
        new = [cur[k] for k in cur if k not in pmap]
        gone = [v for k, v in pmap.items() if k not in cur]
        risen = []
        for k, v in cur.items():
            if k in pmap:
                dv = v["score"] - pmap[k].get("score", 0)
                if abs(dv) >= 8:
                    risen.append((v, dv))
        new.sort(key=lambda x: -x["score"])
        gone.sort(key=lambda x: -x.get("score", 0))
        L = ["# 🔄 热点变化（对比 %s）" % prev.get("generated_at", "上次"), ""]
        L.append("新增 %d 条 · 消失 %d 条 · 明显升降 %d 条" % (len(new), len(gone), len(risen)))
        L.append("")
        L.append("## 🆕 新上榜")
        for it in [x for x in new if x["matched"]][:15] or new[:10]:
            L.append("- [%s] [%s](%s) ｜ 得分 %.0f%s" % (
                it["source"], it["title"], it["url"], it["score"],
                (" ｜ " + "、".join(it["domains"])) if it["domains"] else ""))
        L.append("")
        L.append("## 📈 明显上升")
        for it, dv in sorted([x for x in risen if x[1] > 0], key=lambda x: -x[1])[:10]:
            L.append("- [%s] [%s](%s) ｜ %+.0f 分" % (it["source"], it["title"], it["url"], dv))
        L.append("")
        L.append("## 📉 明显下降 / 掉榜")
        for it, dv in sorted([x for x in risen if x[1] < 0], key=lambda x: x[1])[:10]:
            L.append("- [%s] [%s](%s) ｜ %+.0f 分" % (it["source"], it["title"], it["url"], dv))
        for it in [x for x in gone if x.get("matched")][:10]:
            L.append("- [掉榜·%s] %s" % (it["source"], it["title"]))
        print("\n".join(L))
        if not args.no_save:
            save_snapshot(items, ok_src)


if __name__ == "__main__":
    main()