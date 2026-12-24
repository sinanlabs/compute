# 中转站测评 · AI API 中转站实付价、可用率、延迟实测（司南 Sinan Compute）

**每天测量全部收录的 AI 中转站：Claude、GPT、Gemini、DeepSeek 的 API 实付价和官方价逐条对比，附可用率、延迟和模型检测。不收被测方的钱，每个数字都能点开抓取快照。**
Daily measured reviews of AI API relay sites: effective price, uptime and latency, with every number linked to a hashed snapshot. [English site](https://compute.sinanlab.com/en/ceping)

🔎 [中转站测评](https://compute.sinanlab.com/ceping) · 🧭 [中转站大全](https://compute.sinanlab.com/sites) · 🏆 [中转站排行榜](https://compute.sinanlab.com/rank) · 🧪 [中转站检测工具](https://compute.sinanlab.com/check)

🌐 https://compute.sinanlab.com · 🇬🇧 https://compute.sinanlab.com/en/ · 📡 [RSS](https://compute.sinanlab.com/feed.xml) · 🧾 [Methodology](https://compute.sinanlab.com/method) · 📦 [Raw data](https://compute.sinanlab.com/data_v2.json)

[![司南 Token 价格指数](https://compute.sinanlab.com/badge/price-index.svg)](https://compute.sinanlab.com/price-index)

<!-- ceping:start -->
## 中转站测评（2026-12-24，每天自动更新）

收录 **2,426** 家 AI API 中转站，按六道公开门槛逐层筛：

| 门槛 | 过了的站 |
|---|---:|
| 全部收录 | 2,426 |
| 有公开报价（定价接口能读到，不用登录） | 728 |
| 计价方式清楚（充值比例和倍率能换算成实付） | 694 |
| 主流模型够比（至少 8 个主流模型能和参考价比） | 555 |
| 价格说得通（实付中位在参考价的 40%–125%） | 62 |
| 24 小时可达 99%（过去 24 小时的探测里至少 99% 能连上） | 51 |
| 新用户能注册（注册页开放，不用邀请码） | 39 |

六道全过的 39 家里，按主流模型实付中位从低到高排前 20。这是测量顺序，不构成推荐；没过门槛也不等于有问题。

| 中转站 | 实付是参考价的 | 在卖模型 | 24 小时可达 | 延迟 p50 |
|---|---:|---:|---:|---:|
| [apidock.ai](https://compute.sinanlab.com/s/apidock.ai) APIDOCK | 40% | 23 | 100% | 1317 ms |
| [cliprelayai.com](https://compute.sinanlab.com/s/cliprelayai.com) ClipRelay AI | 42% | 77 | 100% | 1763 ms |
| [onenode.space](https://compute.sinanlab.com/s/onenode.space) OneNode API | 48% | 30 | 100% | 2074 ms |
| [xinsuanai.com](https://compute.sinanlab.com/s/xinsuanai.com) 芯算AI | 50% | 439 | 100% | 2117 ms |
| [sta1n.ai](https://compute.sinanlab.com/s/sta1n.ai) STA1N API | 50% | 107 | 100% | 1414 ms |
| [aigcbest.top](https://compute.sinanlab.com/s/aigcbest.top) 钱多多 API | 52% | 632 | 100% | 1432 ms |
| [fastsubs.org](https://compute.sinanlab.com/s/fastsubs.org) FastSubs | 54% | 36 | 100% | 2063 ms |
| [tokhubs.com](https://compute.sinanlab.com/s/tokhubs.com) TokHubs Nexus | 59% | 52 | 100% | 1796 ms |
| [runapi.co](https://compute.sinanlab.com/s/runapi.co) Run API | 60% | 168 | 100% | 1512 ms |
| [aitokenyes.com](https://compute.sinanlab.com/s/aitokenyes.com) 1024Token | 65% | 38 | 100% | 1722 ms |
| [moonapix.com](https://compute.sinanlab.com/s/moonapix.com) 月灵API | 71% | 173 | 100% | 2207 ms |
| [codebloom.club](https://compute.sinanlab.com/s/codebloom.club) codebloom | 76% | 70 | 100% | 1323 ms |
| [yizhinengai.com](https://compute.sinanlab.com/s/yizhinengai.com) 宜智 AI | 76% | 18 | 100% | 1428 ms |
| [tempools.com](https://compute.sinanlab.com/s/tempools.com) TokenByte | 87% | 79 | 100% | 1968 ms |
| [passion8.cc](https://compute.sinanlab.com/s/passion8.cc) Passion8 API | 87% | 30 | 100% | 1378 ms |
| [tokex.vip](https://compute.sinanlab.com/s/tokex.vip) Tokex | 91% | 14 | 100% | 1670 ms |
| [openai-labs.com](https://compute.sinanlab.com/s/openai-labs.com) Ai实验室 | 92% | 131 | 100% | 1452 ms |
| [zen-ai.top](https://compute.sinanlab.com/s/zen-ai.top) | 92% | 146 | 100% | 2320 ms |
| [clawrouter.com](https://compute.sinanlab.com/s/clawrouter.com) ClawRouter | 98% | 79 | 100% | 1390 ms |
| [codaya.ai](https://compute.sinanlab.com/s/codaya.ai) Codaya | 100% | 47 | 100% | 1563 ms |

完整名单和可开关的门槛：[中转站测评](https://compute.sinanlab.com/ceping)。按模型看：[Claude 中转站](https://compute.sinanlab.com/ceping/claude)、[GPT 中转站](https://compute.sinanlab.com/ceping/gpt)、[Gemini 中转站](https://compute.sinanlab.com/ceping/gemini)、[DeepSeek 中转站](https://compute.sinanlab.com/ceping/deepseek)、[GLM 中转站](https://compute.sinanlab.com/ceping/glm)、[Grok 中转站](https://compute.sinanlab.com/ceping/grok)、[Qwen 中转站](https://compute.sinanlab.com/ceping/qwen)、[MiniMax 中转站](https://compute.sinanlab.com/ceping/minimax)。
<!-- ceping:end -->

## 其他数据 / More data

| | |
|---|---|
| 📈 **Token Price Index / Token 价格指数** | market median effective price ÷ official price, three tiers, daily · [page](https://compute.sinanlab.com/price-index) · [JSON](https://compute.sinanlab.com/price-index.json) |
| 🏆 **Sinan Rankings / 司南榜** | 12 measured boards, weekly, permanent links · [page](https://compute.sinanlab.com/rank) |
| 📰 **Monthly report / 月报** | market size, structure, prices, reachability, probes, multimodal, compute · [page](https://compute.sinanlab.com/report) · [Releases](https://github.com/sinanlabs/compute/releases) |
| 🧪 **sinan-probe CLI** | test a relay with your own key, stdlib only · [cli/](cli/) |
| 🤖 **GitHub Action · price watch** | copy one workflow, get an Issue when your models' relay-market price moves · [templates/github-action](templates/github-action/) |
| 📚 **Open data & API docs** | every file, field, update cadence and the stability promise · [page](https://compute.sinanlab.com/api-docs) |
| 🛠 **Corrections log** | user reports, verification results, credited · [page](https://compute.sinanlab.com/corrections) |
| ✅ **Verified by Sinan / 经司南核验** | free, criteria public, auto-granted and auto-revoked · [apply](https://compute.sinanlab.com/verify) |
| 📣 **Press & researchers / 媒体与研究者** | citable data and formats · [page](https://compute.sinanlab.com/press) |

Data files in `site/reports/`, `site/rank/`, `site/weekly/` are committed nightly by the pipeline.

---

## What it does / 这是什么

Hundreds of "relay sites" (中转站) resell LLM APIs at a discount. Their panels show a *nominal* USD price, but what you actually pay depends on a top-up rate, currency and multiplier that differ per site. Sinan Compute turns all of that into one number:

```
effective $/M tokens = panel nominal price × top-up rate (¥ per $1 nominal) ÷ USD/CNY
ratio                = effective ÷ lowest public reference (official page or OpenRouter)
```

Every ratio is then placed in an arithmetic band (below cost floor / below bulk discount / within range / near public price / above). We state the band; we do not speculate on why.

| | |
|---|---|
| Relay sites indexed | 2,400+ (confirmed by panel fingerprint; 700+ with public pricing) |
| Models tracked | 40 text models + 27 image/video families |
| Quotes | 110,000+ effective prices, refreshed nightly |
| Reachability | hourly probe, 24h uptime + p50 latency per site |
| Consistency probe | 12 fixed prompts per model, token-count fingerprint compared across sites |
| Evidence | every number links to a sha256-hashed fetch snapshot |

## What it is not / 我们不做什么

- No recommendations, no rankings by "quality", no "scam" labels. Ratios are arithmetic; wording is gated by a banned-word linter before every deploy.
- No money from any measured vendor: zero affiliate links, zero ads, zero sponsors ([why trust us](https://sinanlab.com/constitution)).
- Not a verdict on authenticity. The consistency probe reports *counts consistent / counts differ / too few peers*, nothing more.

## Use the data / 用数据

| Endpoint | Content |
|---|---|
| `/data_v2.json` | model ledger, 2,400+ sites, snapshot index, FX rate |
| `/media.json` | image / video quotes vs official prices |
| `/history/<model>.json` | price history per model |
| `/feed.xml` | daily price changes + new sites |
| `/citation-context.json` · `.md` | compact, timestamped context for AI assistants and researchers |
| `/llms.txt` | how to read and cite this site |
| `/badge/<domain>.svg` | embeddable measured-facts badge for site owners |

License for data: CC BY 4.0 — cite `compute.sinanlab.com` and the snapshot date.

## How it works / 怎么运转

```
CT-log tail + directory harvest ──▶ panel fingerprint (/api/status, /v1/models)
        │                                        │
        ▼                                        ▼
  relay_candidate (SQLite)  ──▶ pricing adapters (one-api / new-api …) ──▶ offer_norm
        │                                        │
  hourly heartbeat (uptime, TTFB)          official reference pullers (OpenAI, Anthropic, Google, DeepSeek,
        │                                  Volcengine, Aliyun Bailian, Vidu, Kling … + OpenRouter)
        ▼                                        ▼
  export_data.py ──▶ data_v2.json ──▶ build_v5.py (static HTML, zh + /en/) ──▶ Cloudflare Pages
                                   └▶ i18n_apply.py · seo_assets.py · citation_context.py · notify_email.py
```

Everything runs once a night (03:00 Beijing). No framework: Python 3.9 + httpx, one static-site generator, Cloudflare Pages Functions for login / watch / mail.

## Run it yourself / 本地运行

```bash
pip install httpx pyyaml pillow markdown
python3 site/export_data.py && python3 site/export_media.py && python3 site/build_v5.py
python3 -m http.server -d site/dist 8792
```

Data lives in `data/compass.sqlite` (not in the repo) and is produced by the collection engine (private). The generators above run against the exported `data_v2.json` / `media.json`, which are also published at the URLs listed under *Use the data*.

## Corrections / 纠错

Found a wrong number? Open an issue with the page URL and a source link, or email hello@sinanlab.com. Corrections are logged publicly; original records are kept.

## Layout / 目录

| Path | What |
|---|---|
| `site/build_v5.py` | static site generator (zh) · `site/i18n_apply.py` + `site/i18n_dict.py` → `/en/` |
| `site/export_data.py` | SQLite → `data_v2.json` (bands, clusters, probes) |
| *collection engine* | pricing adapters, discovery, probes and the nightly runner live in a private repo; this public repo holds the presentation layer, the user system, the methodology and the data snapshots |
| `functions/` | Cloudflare Pages Functions: GitHub login, watches, email subscriptions, alerts |
| `docs/METHOD.md` | the full methodology, versioned |

---

Part of **Sinan Lab / 司南实验室** — neutral measurement for AI infrastructure. Sister project: [Sinan Robo](https://github.com/sinanlabs/robo), an auditable index of open embodied (VLA) models.
