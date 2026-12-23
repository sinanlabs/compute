# -*- coding: utf-8 -*-
"""站点数据导出 v2：给首页 + 每站详情页。全部真数据，每个数字带快照 ID。

新增：站点画像（中位比率 → 簇）、可用性（T0 心跳 24h）、面板事实（登录方式/人机验证/通道价）、
真实价格变动（同 sku 前后价不同）、模型芯片按厂商分组。
"""
from __future__ import unicode_literals
import re, os, sys, json, statistics as st
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import db as D
from core.cost_floor import band
from core.latest import latest_by_family
from core.media import is_addon
from core.modelname import canonical

HERE = os.path.dirname(os.path.abspath(__file__))
REF_KINDS = ("official", "marketplace")
PRETTY = json.load(open(os.path.join(HERE, "pretty.json"))) if os.path.exists(os.path.join(HERE, "pretty.json")) else {}
VENDOR_OF = [("anthropic", r"^claude"), ("openai", r"^(gpt|o\d|codex)"), ("google", r"^gemini"), ("deepseek", r"^deepseek"),
             ("moonshot", r"^kimi"), ("zhipu", r"^glm"), ("xai", r"^grok"), ("alibaba", r"^qwen"), ("minimax", r"^minimax")]
VENDOR_NAME = {"anthropic": "Anthropic", "openai": "OpenAI", "google": "Google", "deepseek": "DeepSeek", "moonshot": "Moonshot",
               "zhipu": "智谱", "xai": "xAI", "alibaba": "阿里", "minimax": "MiniMax"}
# 站点画像与单条分档用同一把尺：<15% 不可持续 · 15–40% 低于批量折扣 · 40–125% 说得通/接近 · ≥125% 高于公开价
CLUSTER = [(0.15, "ultra", "超低价", "该站主流模型的实付中位数不到公开价的 15%，在无补贴假设下数学上不可持续"),
           (0.40, "cheap", "低于批量折扣", "实付中位数约为公开价的 15%–40%，低于常见批量采购折扣区间"),
           (1.25, "near", "与公开价接近", "实付中位数约为公开价的 40%–125%，价格本身说得通"),
           (1e9, "high", "高于公开价", "实付中位数高于公开价 1.25 倍，通常含服务溢价或倍率基数差异")]
LABEL_HELP = {
    "unsustainable": "实付低于该模型在无补贴假设下的成本下限。本站不推测成因，只给算术；是否下单由你判断。",
    "below_bulk": "低于常见的批量采购折扣区间（通常为公开价的 40%–75%）。存在真实批量渠道的可能，本站不下结论。",
    "explainable": "落在常见批量折扣区间内，价格本身说得通。这只说明价格不反常，不说明其他。",
    "normal": "与公开渠道价接近，相当于按官方价转售，差价是支付与稳定性的服务费。",
    "premium": "高于公开价，常见于含稳定性、并发或发票等服务的渠道。",
    "far_above": "显著高于公开价。常见原因是站方倍率基数与上游不同，也可能是本站读取的基数有误。",
}

def vendor_of(model):
    for v, rx in VENDOR_OF:
        if re.match(rx, model): return v
    return "other"

def pretty(m):
    if m in PRETTY: return PRETTY[m]
    # 归一时数字间的 - 变成了 .：gpt-image-2-2k → gpt-image-2.2k，显示出来像「2.2 版」。1k/2k/4k/8k 是分辨率（或上下文），拆回来
    m = re.sub(r"(\d)\.([1248])k(?![a-z0-9])", r"\1-\2K", m)
    s = m.replace("-", " ").replace("claude ", "Claude ").replace("gpt ", "GPT-").replace("gemini ", "Gemini ").replace("deepseek ", "DeepSeek ")
    s = s.replace("kimi ", "Kimi ").replace("glm ", "GLM-").replace("grok ", "Grok ").replace("qwen", "Qwen ").replace("minimax ", "MiniMax ")
    s = re.sub(r"\b(v\d)", lambda x: x.group(1).upper(), s).replace("  ", " ").strip()
    # 展示名统一首字母大写：fable→Fable、astra→Astra、flash→Flash、m3→M3；已含连字符大写的（GPT-6）不动
    return " ".join((w[:1].upper() + w[1:]) if w and w[0].isalpha() and "-" not in w else w for w in s.split())

def fx(db):
    r = db.execute("SELECT rate, as_of, snapshot_id FROM fx_rate ORDER BY id DESC LIMIT 1").fetchone()
    return r["rate"], r["as_of"], r["snapshot_id"]

def snap(db, sid):
    r = db.execute("SELECT id, source, url, fetched_at, sha256 FROM source_snapshot WHERE id=?", (sid,)).fetchone()
    return dict(r) if r else None

def floors(db):
    out = {}
    for r in db.execute("SELECT model, unit, price, currency, vendor, snapshot_id, conditions FROM offer_norm WHERE vendor_kind IN (?,?) "
                        "AND superseded_by IS NULL AND unit IN ('per_mtok_in','per_mtok_out') AND vendor NOT LIKE '参考官方%'", REF_KINDS):
        rate = FX[0]
        usd = r["price"] / rate if r["currency"] == "CNY" else r["price"]
        k = (canonical(r["model"]), r["unit"])
        if k not in out or usd < out[k]["usd"]:
            out[k] = {"usd": usd, "vendor": r["vendor"], "sid": r["snapshot_id"], "cny": r["price"] if r["currency"] == "CNY" else None}
    return out

SECRET_RX = re.compile(r"(sk-[A-Za-z0-9_\-]{16,}|sk_[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{12,}|AIza[0-9A-Za-z_\-]{30,}|hf_[A-Za-z0-9]{20,}|eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{10,})")

PRICING_BASIS = {}


PRICING_LAST_OK = {}   # 站 → 最近一次成功读到定价接口的时间
USD_DIRECT = set()     # 直接按美元标价的站（kie.ai、api.martllm.com）：实付 = 标价
CNY_DIRECT = set()     # 人民币直接标价的站（站方标价就是人民币，1 元余额 = 1 元）
USD_TOPUP = {}         # 美元充值的站 → (每 $1 额度实付美元, 依据, auto|owner)（core/db.usd_topup，2026-11-25 起）
STALE_DAYS = 7          # 超过这么多天读不到定价接口：旧报价撤下不展示（2026-10-14 起；此前会一直显示几周前的价）

def relay_rows(db):
    rows = {}; variants = {}
    PRICING_LAST_OK.update(D.pricing_last_ok(db))
    USD_TOPUP.update(D.usd_topup(db))
    import datetime as _dt
    cutoff = (_dt.datetime.now(_dt.timezone(_dt.timedelta(hours=8))) - _dt.timedelta(days=STALE_DAYS)).isoformat()
    stale = {v for v, t in PRICING_LAST_OK.items() if t and t.replace(" ", "T") < cutoff}
    for r in db.execute("SELECT vendor, model, unit, price, conditions, snapshot_id, valid_from FROM offer_norm WHERE vendor_kind='relay' "
                        "AND superseded_by IS NULL AND unit IN ('per_mtok_in','per_mtok_out','per_call','per_second')"):
        if r["vendor"] in stale: continue   # 定价接口一周以上读不到：旧价不再当成"在卖"展示
        c = json.loads(r["conditions"] or "{}")
        if SECRET_RX.search(str(r["model"])) or SECRET_RX.search(str(c.get("raw_name") or "")): continue   # 发布兜底：疑似凭据不出站
        if c.get("billing_expr"):   # 动态计价：记下我们用的是哪个分组、哪个上下文档，页面要标出来
            PRICING_BASIS[r["vendor"]] = {"mode": "tiered_expr", "group": c.get("group") or "default", "group_ratio": c.get("group_ratio"),
                                          "tier": c.get("tier"), "multi_tier": bool(c.get("multi_tier")), "unit": "站内额度"}
        p = c.get("panel_price"); ut = USD_TOPUP.get(r["vendor"])
        if c.get("usd_direct"): eff = r["price"]; p = FX[0]        # 直接美元标价（kie.ai）：等价 price=汇率
        elif ut: eff = r["price"] * ut[0]; p = ut[0] * FX[0]          # 美元充值：每 $1 额度实付 ut 美元，不除汇率；p 折合成「元 / $1」便于和人民币充值站并排看
        elif p is None: continue
        else: eff = r["price"] * float(p) / FX[0]
        # 先按"站 × 站方原名"聚：输入价、输出价必须出自同一个名字（以前按标准名直接覆盖，输入输出可能来自两个名字）
        raw = c.get("raw_name") or r["model"]
        if is_addon(c.get("spec")): continue      # 加价项不是报价（见 core/media.is_addon）
        key = (r["vendor"], canonical(r["model"]), raw)
        m = variants.setdefault(key, {"vendor": r["vendor"], "model": canonical(r["model"]), "raw": raw,
                                      "in": None, "out": None, "call": None, "sec": None, "nominal_out": None, "nominal_in": None, "price_field": float(p),
                                      "stripe": c.get("panel_stripe_unit_price"), "sids": set(), "as_of": r["valid_from"], "mtype": c.get("model_type"),
                                      "group": c.get("group"), "group_ratio": c.get("group_ratio"), "time_mult": c.get("time_multipliers")})
        side = {"per_mtok_in": "in", "per_mtok_out": "out", "per_call": "call", "per_second": "sec"}[r["unit"]]
        if side in ("call", "sec"):
            # 同一个名字有多个规格（kie.ai 一个型号十几个规格，各有各的价）：站点页列最低的一个，写明是哪个、一共几个
            sp = m.setdefault("specs", {}).setdefault(side, []); sp.append((eff, c.get("spec") or ""))
            if m[side] is not None and eff >= m[side]: m["sids"].add(r["snapshot_id"]); continue
        m[side] = eff
        if side == "out": m["nominal_out"] = r["price"]
        if side == "in": m["nominal_in"] = r["price"]
        if side in ("call", "sec"): m["nominal_" + side] = r["price"]   # 按次 / 按秒的站方标价（含分组倍率，站内额度）：页面要能和站方页面逐条对上
        if c.get("usd_direct"): m["usd_direct"] = True; USD_DIRECT.add(r["vendor"])
        if c.get("price_from") == "sub2api_plaza":   # Sub2API 公开模型广场（2026-12-21 起）：充值比例来自站方公开说明或站长来信，不是面板字段
            m["plaza"] = True; PRICING_BASIS[r["vendor"]] = {"mode": "sub2api_plaza", "group": "各模型倍率最低的公开按量", "unit": "站内额度"}
        if c.get("cny_direct"): m["cny"] = True; CNY_DIRECT.add(r["vendor"])   # 人民币直接标价（lumdatech.com 等自研站）
        if r["valid_from"] > m["as_of"]: m["as_of"] = r["valid_from"]
        m["sids"].add(r["snapshot_id"])
    # 同一站同一模型有多个名字（claude-opus-5 / claude-opus-5-thinking / 厂商前缀版…）：代表名按固定规则选，
    # 不再看遍历顺序——①原名就是标准名本身 ②名字最短（少前缀后缀）③更便宜。其余名字记数与价格区间，页面写明。
    by = {}
    for (v, mdl, raw), m in variants.items(): by.setdefault((v, mdl), []).append(m)
    for key, lst in by.items():
        def rank(m):
            price = m["out"] if m["out"] is not None else (m["call"] if m["call"] is not None else (m["sec"] if m["sec"] is not None else 9e9))
            return (0 if m["raw"].lower() == m["model"] else 1, len(m["raw"]), price)
        lst.sort(key=rank)
        rep = dict(lst[0])
        outs = [x["out"] for x in lst if x["out"] is not None]
        rep["variants"] = len(lst)
        sp = sorted((rep.pop("specs", None) or {}).get("call" if rep["call"] is not None else "sec") or [])
        if len(sp) > 1 and rep["out"] is None: rep["spec_info"] = {"n": len(sp), "at": sp[0][1], "max": sp[-1][0]}
        if len(lst) > 1:
            rep["variant_names"] = [x["raw"] for x in lst[1:6]]
            if len(outs) > 1: rep["variant_out_range"] = [min(outs), max(outs)]
        rows[key] = rep
    return rows

def site_gate(per_site_ratios):
    held = set()
    for v, rs in per_site_ratios.items():
        if len(rs) >= 3:
            med = st.median(rs); wild = sum(1 for x in rs if x > 20) / float(len(rs))
            if med > 3 or wild > 0.10 or med < 0.01: held.add(v)
    return held

OUR_OUTAGE_ROUNDS = set()   # 全市场同一轮可达率 <50% 的轮次 = 我方网络故障，不算任何站的账

def availability(db, hours=24):
    out = {}
    # 先按轮（小时）算全市场可达率，<50% 的轮次剔除：2026-09-11 18:00–09-12 02:00 我方断网 9 轮，1801 站全部 0%，否则每站都被扣到 93%
    bad = set(r["h"] for r in db.execute("SELECT substr(window_from,1,13) h, AVG(p50) up FROM metric_ts WHERE metric='availability' "
                                          "AND window_from >= datetime('now','-%d hours') GROUP BY h HAVING COUNT(*) >= 50 AND up < 0.5" % hours))
    OUR_OUTAGE_ROUNDS.update(bad)
    for r in db.execute("SELECT entity, metric, p50, window_from FROM metric_ts WHERE metric IN ('availability','ttfb_ms') "
                        "AND window_from >= datetime('now','-%d hours') ORDER BY window_from" % hours):
        if r["window_from"][:13] in bad: continue
        d = out.setdefault(r["entity"], {"up": [], "ms": [], "last": r["window_from"]})
        (d["up"] if r["metric"] == "availability" else d["ms"]).append(r["p50"]); d["last"] = r["window_from"]
    res = {}
    for k, d in out.items():
        res[k] = {"uptime": round(100.0 * sum(d["up"]) / len(d["up"]), 1) if d["up"] else None, "n": len(d["up"]),
                  "ttfb_p50": round(st.median(d["ms"])) if d["ms"] else None, "last": d["last"]}
    return res

def crowd_summary(db, days=30):
    """众测回流汇总（来自 pull_crowd 拉下来的 crowd_probe）：每个 站×模型 {n, srcs, consistent, prefix, divergent, failed, ttfb_p50, last}。"""
    out = {}
    try:
        rows = db.execute("SELECT base, model, src_hash, user_id, source, verdict, ttfb_json, created_at FROM crowd_probe WHERE created_at >= datetime('now','-%d days')" % days).fetchall()
    except Exception:
        return out
    for r in rows:
        k = (r["base"], r["model"]); d = out.setdefault(k, {"n": 0, "srcs": set(), "consistent": 0, "prefix": 0, "divergent": 0, "failed": 0, "no_ref": 0, "tt": [], "last": None, "cli": 0})
        d["n"] += 1; d["srcs"].add(r["src_hash"] or r["user_id"] or "?"); d[r["verdict"] if r["verdict"] in d else "failed"] += 1
        if r["source"] == "cli": d["cli"] += 1
        try: d["tt"] += [x for x in json.loads(r["ttfb_json"] or "[]") if x]
        except Exception: pass
        d["last"] = max(d["last"] or "", r["created_at"][:10])
    for d in out.values():
        d["srcs"] = len(d["srcs"]); d["ttfb_p50"] = round(st.median(d["tt"])) if d["tt"] else None; del d["tt"]
    return out

def upstream_index():
    p_ = os.path.join(HERE, "upstream_claims.json")
    return json.load(open(p_, encoding="utf-8")) if os.path.exists(p_) else {}

def about_index():
    p_ = os.path.join(HERE, "about_pages.json")
    return json.load(open(p_, encoding="utf-8")) if os.path.exists(p_) else {}

def plaza_facts(db):
    """Sub2API 站的公开模型广场：{站: {models, groups, checked, ratio, basis}}（adapters/sub2api_plaza.py 每天写；三天没读到就不算公开）。"""
    try:
        return {r["vendor"]: {"models": r["n_models"], "groups": r["n_groups"], "checked": r["checked"][:10], "ratio": r["cny_per_credit"], "basis": r["basis"]}
                for r in db.execute("SELECT * FROM plaza_fact WHERE replace(checked,'T',' ') >= datetime('now','+8 hours','-3 days')")}
    except Exception: return {}

def survival_index():
    p_ = os.path.join(HERE, "survival.json")
    if not os.path.exists(p_): return {}
    return json.load(open(p_, encoding="utf-8"))

def status_facts(db):
    facts = {}
    for r in db.execute("SELECT c.domain, s.raw_key FROM relay_candidate c LEFT JOIN source_snapshot s ON s.id=c.snapshot_id WHERE c.level>=1"):
        if not r["raw_key"]: continue
        try:
            js = json.loads(open(os.path.join(os.path.dirname(D.DB_PATH), r["raw_key"]), "rb").read().decode("utf-8", "ignore"))
            d = js.get("data", js)
            if "registration_enabled" in d or "site_name" in d:   # Sub2API 的 settings/public
                login = ["邮箱"] + [n for k, n in (("linuxdo_oauth_enabled", "LINUX DO"), ("github_oauth_enabled", "GitHub"), ("google_oauth_enabled", "Google"), ("passkey_enabled", "Passkey")) if d.get(k)]
                facts[r["domain"]] = {"system_name": d.get("site_name"), "version": None, "login": login, "turnstile": bool(d.get("turnstile_enabled") or d.get("tencent_captcha_enabled")),
                                      "price": None, "stripe": None, "display": None, "announce": False, "checkin": False, "start_time": None,
                                      "panel_family": "sub2api", "invite_only": bool(d.get("invitation_code_enabled")), "email_verify": bool(d.get("email_verify_enabled"))}
                continue
            login = [n for k, n in (("email_verification", "邮箱"), ("github_oauth", "GitHub"), ("wechat_login", "微信"), ("telegram_oauth", "Telegram"),
                                    ("linuxdo_oauth", "LINUX DO"), ("oidc_enabled", "OIDC"), ("discord_oauth", "Discord")) if d.get(k)]
            facts[r["domain"]] = {"system_name": d.get("system_name"), "version": d.get("version"), "login": login,
                                  "turnstile": bool(d.get("turnstile_check")), "price": d.get("price"), "stripe": d.get("stripe_unit_price"),
                                  "display": d.get("quota_display_type"), "announce": bool(d.get("announcements")), "checkin": bool(d.get("checkin_enabled")),
                                  "start_time": d.get("start_time")}
        except Exception: pass
    return facts

def probe_summary(db, days=7, n_probes=12, min_peers=3):
    """T1 指纹探针汇总：每个 站×模型 取最近一轮（同一 probe_idx 取最新一条），
    与同模型其他渠道的 token 计数签名比对：≥min_peers 站签名相同 → 形成共识簇。
    产出 {(site, model): {status, ok, n, echo, peers, ts}}，status ∈ consistent / divergent / no_consensus / failed。"""
    try:
        rows = db.execute("SELECT site, model, probe_idx, prompt_tokens, echo_model, status, ts FROM probe_t1 WHERE ts >= datetime('now','-%d days') ORDER BY id" % days).fetchall()
    except Exception:
        return {}
    latest = {}
    for r in rows:
        latest[(r["site"], r["model"], r["probe_idx"])] = r
    pairs = {}
    for (site, m, idx), r in latest.items():
        d = pairs.setdefault((site, m), {"sig": {}, "ok": 0, "n": 0, "echo_ok": 0, "ts": r["ts"][:10]})
        d["n"] += 1; d["ts"] = max(d["ts"], r["ts"][:10])
        if r["status"] == 200 and r["prompt_tokens"] is not None:
            d["ok"] += 1; d["sig"][idx] = r["prompt_tokens"]
            echo = (r["echo_model"] or "").lower().replace("_", "-")
            if m.lower() in echo or echo == "": d["echo_ok"] += 1
    out = {}
    by_model = {}
    for (site, m), d in pairs.items(): by_model.setdefault(m, []).append(site)
    def match(sa, sb):
        """两站签名在重叠位上差值恒定 → 同一分词器（差值 = 固定前缀 token 数）。返回 (是否匹配, 差值 b-a)。"""
        ks = [i for i in range(n_probes) if sa.get(i) is not None and sb.get(i) is not None]
        if len(ks) < 8: return False, 0
        ds = {sb[i] - sa[i] for i in ks}
        return (len(ds) == 1, ds.pop() if len(ds) == 1 else 0)
    for m, sites in by_model.items():
        full = [s_ for s_ in sites if pairs[(s_, m)]["ok"] >= n_probes - 2]
        clusters = []   # [{"sites": [...], "ref": sig, "offsets": {site: 相对 ref 的差}}]
        for s_ in full:
            sig = pairs[(s_, m)]["sig"]
            for cl in clusters:
                ok, off = match(cl["ref"], sig)
                if ok: cl["sites"].append(s_); cl["offsets"][s_] = off; break
            else:
                clusters.append({"sites": [s_], "ref": sig, "offsets": {s_: 0}})
        major = max(clusters, key=lambda c: len(c["sites"])) if clusters else None
        npeer = len(major["sites"]) if major else 0
        base_off = min(major["offsets"].values()) if major else 0
        for s_ in sites:
            d = pairs[(s_, m)]; offset = 0
            if d["ok"] == 0: status = "failed"
            elif s_ not in full: status = "partial"
            elif npeer < min_peers: status = "no_consensus"
            elif s_ in major["sites"]:
                status = "consistent"; offset = major["offsets"][s_] - base_off   # 相对簇内最小者多出的固定前缀
            else: status = "divergent"
            out[(s_, m)] = {"status": status, "ok": d["ok"], "n": max(d["n"], n_probes if d["ok"] else d["n"]), "echo": (d["echo_ok"] >= max(1, d["ok"])) if d["ok"] else None,
                            "peers": npeer, "offset": offset, "ts": d["ts"]}
    return out

def t2_summary(db, PB, days=7, min_peers=3):
    """T2 能力抽样：每个 站×模型 取最近一轮（同一 task_idx 取最新一条）的答对数；同模型 ≥min_peers 个渠道时给中位数。
    并入 PB[(site, model)]["cap"] = {score, n, median, peers, status}，status ∈ in_line（≥中位-2）/ below / no_ref。"""
    try:
        rows = db.execute("SELECT site, model, task_idx, ok, status, ts FROM probe_t2 WHERE ts >= datetime('now','-%d days') ORDER BY id" % days).fetchall()
    except Exception:
        return
    latest = {}
    for r in rows: latest[(r["site"], r["model"], r["task_idx"])] = r
    agg = {}
    for (site, m, i), r in latest.items():
        d = agg.setdefault((site, m), {"score": 0, "n": 0, "ok_req": 0, "ts": r["ts"][:10]})
        d["n"] += 1; d["score"] += r["ok"] or 0; d["ok_req"] += 1 if r["status"] == 200 else 0; d["ts"] = max(d["ts"], r["ts"][:10])
    by_model = {}
    for (site, m), d in agg.items():
        if d["ok_req"] >= 24: by_model.setdefault(m, []).append(d["score"])
    import statistics
    for (site, m), d in agg.items():
        if d["ok_req"] < 24: continue   # 请求成功太少，不出分
        peers = len(by_model.get(m, []))
        med = int(statistics.median(by_model[m])) if peers >= min_peers else None
        status = "no_ref" if med is None else ("in_line" if d["score"] >= med - 2 else "below")
        cap = {"score": d["score"], "n": d["n"], "median": med, "peers": peers, "status": status, "ts": d["ts"]}
        if (site, m) in PB: PB[(site, m)]["cap"] = cap
        else: PB[(site, m)] = {"status": "cap_only", "ok": 0, "n": 0, "echo": None, "peers": 0, "offset": 0, "ts": d["ts"], "cap": cap}

def task_tokens(db, days=14):
    """任务成本账单原料：每模型完成同一套 30 道小题，各渠道报的 completion_tokens 中位（每题）。只统计成功且有 usage 的行。"""
    try:
        rows = db.execute("SELECT model, site, task_idx, completion_tokens, prompt_tokens FROM probe_t2 WHERE status=200 AND completion_tokens IS NOT NULL AND ts >= datetime('now','-%d days')" % days).fetchall()
    except Exception:
        return {}
    by = {}
    for r in rows: by.setdefault(r["model"], {}).setdefault(r["site"], []).append((r["completion_tokens"], r["prompt_tokens"] or 0))
    out = {}
    for m, sites in by.items():
        per_site = [(st.median([c for c, _ in v]), st.median([p for _, p in v]), len(v)) for v in sites.values() if len(v) >= 10]
        if not per_site: continue
        out[m] = {"out_per_task": round(st.median([x[0] for x in per_site]), 1), "in_per_task": round(st.median([x[1] for x in per_site]), 1), "channels": len(per_site), "n_tasks": sum(x[2] for x in per_site)}
    return out

def price_changes(db, days=7):
    out = []
    for r in db.execute("""SELECT n.vendor, n.model, n.unit, o.price AS old_p, n.price AS new_p, n.valid_from, n.vendor_kind
                           FROM offer_norm n JOIN offer_norm o ON o.superseded_by=n.id
                           WHERE n.unit='per_mtok_out' AND abs(n.price-o.price)>1e-9 AND n.valid_from >= datetime('now','-%d days')
                             AND json_extract(o.conditions,'$.raw_name') IS json_extract(n.conditions,'$.raw_name')   -- 换了计价分组也不是变价（口径修正）
                             AND json_extract(o.conditions,'$.spec') IS json_extract(n.conditions,'$.spec')   -- 规格不同是两样东西
                             AND json_extract(o.conditions,'$.group') IS json_extract(n.conditions,'$.group')   -- 同一个站方原名改价才算；换了个名字不是变价
                           ORDER BY n.valid_from DESC LIMIT 200""" % days):
        out.append({"t": r["valid_from"], "vendor": r["vendor"], "model": canonical(r["model"]), "old": r["old_p"], "new": r["new_p"], "kind": r["vendor_kind"]})
    return out

def main():
    global FX
    db = D.connect(); FX = fx(db)
    F = floors(db); R = relay_rows(db); AV = availability(db); SF = status_facts(db); PB = probe_summary(db); t2_summary(db, PB); TT = task_tokens(db); CR = crowd_summary(db); SV = survival_index(); SVS = SV.get("sites") or {}; UP = upstream_index(); AB = about_index()
    PLAZA = plaza_facts(db)
    try: REG = {r["domain"]: (r["register_state"], r["register_msg"], r["register_checked"]) for r in db.execute("SELECT domain, register_state, register_msg, register_checked FROM relay_candidate WHERE level>=1")}
    except Exception: REG = {}
    CLOSED = {d_ for d_, v in REG.items() if v[0] == "closed"}

    # 站级比率 + 闸
    per_site = {}
    for (v, m), row in R.items():
        f = F.get((m, "per_mtok_out"))
        if f and row["out"] is not None and f["usd"] > 0:
            row["ratio"] = row["out"] / f["usd"]; row["floor"] = f
            per_site.setdefault(v, []).append(row["ratio"])
    HELD = site_gate(per_site)
    # 全站统一倍率：大半模型用同一个倍率、连旗舰和小模型都同价 = 面板默认值，不是实际价格（2026-10-18 起）。
    # 例：a6api.com 是供应商市场，102 个模型里 101 个默认分组都是倍率 0.5 / 输出 1（Opus 与 Haiku 同为每百万 $1），实际价按几百个供应商分组另计、公开接口看不到。
    HELD_WHY = {}
    _pairs = {}
    for r_ in db.execute("SELECT vendor, conditions FROM offer_norm WHERE vendor_kind='relay' AND superseded_by IS NULL AND unit='per_mtok_out'"):
        c_ = json.loads(r_["conditions"] or "{}")
        if c_.get("billing_expr") or c_.get("model_ratio") is None: continue
        _pairs.setdefault(r_["vendor"], []).append(((c_.get("model_ratio"), c_.get("completion_ratio")), str(c_.get("raw_name") or "").lower()))
    for v_, L_ in _pairs.items():
        if len(L_) < 20: continue
        from collections import Counter as _C
        top_, n_ = _C(k for k, _ in L_).most_common(1)[0]
        nm_ = [x for k, x in L_ if k == top_]
        if n_ / len(L_) >= 0.6 and any(("opus" in x or "fable" in x) for x in nm_) and any(("haiku" in x or "mini" in x or "flash" in x) for x in nm_):
            HELD.add(v_); HELD_WHY[v_] = "该站 %d 个按 token 计价的模型里有 %d 个用同一个倍率，连旗舰模型和小模型都同价，像是面板默认值；实际价格很可能按分组另计、公开接口看不到。核实前本站只列名义报价，不出比率。" % (len(L_), n_)
    # 人工站级待核：data/site_holds.json {域名: 原因}（值班核实站长来信时用 inbox_duty.py holdsite / unholdsite 维护，2026-11-14 起）。
    # 例：apiniuma.com 充值是美元，我们按人民币充值折算，全站实付被除了一次汇率；按次视频价页面另有前端倍率，公开接口看不到。
    try:
        for v_, why_ in json.load(open(os.path.join(os.path.dirname(HERE), "data", "site_holds.json"))).items():
            if not v_.startswith("_"): HELD.add(v_); HELD_WHY[v_] = why_
    except FileNotFoundError: pass
    # 站级待核要同样管住它的图像 / 视频报价（2026-10-24 前图像页照常列这些站的按次价，如 a6api.com 的 GPT Image 2.5）：
    # 写一份给 export_media（每日刷新里 export_data 之后再跑一次 export_media），本轮多模态榜也直接排除
    json.dump({"generated_at": D.now8(), "held": {v_: (HELD_WHY.get(v_) or "该站全线报价与公开价差距异常，常见原因是面板倍率基数或充值比例与实际不同。") for v_ in sorted(HELD)}},
              open(os.path.join(HERE, "text_held.json"), "w"), ensure_ascii=False)

    # ---- 模型表 ----
    latest = [x["model"] for x in latest_by_family(db, per_family=2) if x["has_reference"]]
    sold = {}
    for (v, m), row in R.items():
        if row.get("ratio") is not None: sold[m] = sold.get(m, 0) + 1
    hot = sorted([m for m, n in sold.items() if n >= 8 and (m, "per_mtok_out") in F], key=lambda m: -sold[m])
    # 新模型哨：中转站在卖（≥5 站）但没有官方/公开参考价 → 上不了账本，要么等 OpenRouter 收录，要么加官方定价适配器。每天打印，别再让新旗舰漏掉。
    sellers = {}
    for (v, m), row in R.items():
        if row.get("out") is not None: sellers[m] = sellers.get(m, 0) + 1
    no_ref = sorted([(m, n) for m, n in sellers.items() if n >= 5 and (m, "per_mtok_out") not in F and not re.search(r"(thinking|-cc$|-r$|-vip|-aws|-kiro|-je$|-qe$|-er$|-mi$|-wf$|-dt$|-da$|premium|\[|熊猫|特价)", m)], key=lambda x: -x[1])[:25]
    if no_ref: print("新模型哨（有中转报价、无参考价，上不了账本）：", ", ".join("%s(%d站)" % x for x in no_ref))
    order = latest + [m for m in hot if m not in latest]
    models, groups = [], {}
    for m in order[:40]:
        f = F.get((m, "per_mtok_out")); fi = F.get((m, "per_mtok_in"))
        if not f: continue
        rows = []
        for (v, mm), row in R.items():
            if mm != m or row.get("ratio") is None: continue
            code, label = band(row["ratio"])
            rows.append({"vendor": v, "out": round(row["out"], 3), "in": round(row["in"], 3) if row["in"] is not None else None,
                         "ratio": round(row["ratio"], 4), "band": code, "held": v in HELD, "as_of": row["as_of"][:16],
                         "nominal_out": row["nominal_out"], "price_field": row["price_field"], "stripe": row["stripe"], "usd_topup": (USD_TOPUP.get(v) or (None,))[0], "cny_direct": bool(row.get("cny")), **({"usd_direct": True} if row.get("usd_direct") else {}), **({"plaza": True} if row.get("plaza") else {}), "sids": sorted(row["sids"]),
                         "uptime": (AV.get(v) or {}).get("uptime"), "name": (SF.get(v) or {}).get("system_name"), "probe": PB.get((v, m)), "reg": (REG.get(v) or ("unknown",))[0]})
        if not rows: continue
        rank = {"explainable": 0, "normal": 1, "premium": 2, "below_bulk": 3, "unsustainable": 4, "far_above": 5}
        rows.sort(key=lambda x: (1 if x["held"] else 0, rank.get(x["band"], 9), x["out"]))
        ven = vendor_of(m)
        entry = {"id": m, "name": pretty(m), "vendor": ven, "floor": {"vendor": f["vendor"], "out": round(f["usd"], 3), "in": round(fi["usd"], 3) if fi else None,
                 "sid": f["sid"], "cny": f["cny"]}, "n_relay": len(rows), "rows": rows, "is_latest": m in latest}
        models.append(entry); groups.setdefault(ven, []).append(m)

    # ---- 站点 ----
    CORE_MODELS = {m_["id"] for m_ in models}
    # 价格画像按主流模型（模型账本的 40 个）的中位定（2026-10-14 Eric 拍板）：全部可比模型的中位会被冷门模型的高价 / 低价拉偏，
    # 如 aigcbest.top 全部 205 个中位 267%，主流 37 个中位 52%。主流可比模型不足 3 个的站退回用全部模型。
    core_rs = {}
    for (v_, m_), row_ in R.items():
        if m_ in CORE_MODELS and row_.get("ratio") is not None: core_rs.setdefault(v_, []).append(row_["ratio"])
    sites = []
    for r in db.execute("SELECT domain, first_seen_at, first_channel, level, panel_kind, panel_version, entity_name, site_url FROM relay_candidate WHERE level>=1"):
        v = r["domain"]; rs = per_site.get(v, [])
        med_all = st.median(rs) if rs else None
        crs = core_rs.get(v, [])
        med, med_basis = (st.median(crs), "core") if len(crs) >= 3 else (med_all, "all")
        cl = None
        if v in HELD: cl = {"code": "held", "name": "计价方式待核", "help": HELD_WHY.get(v) or "该站全线报价与公开价差距异常，常见原因是面板倍率基数与上游不同。核实前本站只列名义报价，不出比率。"}
        elif med is not None:
            for th, code, name, help_ in CLUSTER:
                if round(med, 6) < th: cl = {"code": code, "name": name, "help": help_}; break
        mrows = []
        for (vv, m), row in R.items():
            if vv != v: continue
            code, label = band(row["ratio"]) if row.get("ratio") is not None else (None, None)
            mrows.append({"model": m, "name": pretty(m), "raw": row["raw"], "in": row["in"], "out": row["out"], "call": row["call"], "sec": row["sec"],
                          "ratio": row.get("ratio"), "band": code, "floor_vendor": (row.get("floor") or {}).get("vendor"),
                          "floor_out": (row.get("floor") or {}).get("usd"), "mtype": row["mtype"], "sids": sorted(row["sids"]), "as_of": row["as_of"][:16], "probe": PB.get((v, m)), "crowd": CR.get((v, m)),
                          # 站方面板上看到的标价（站内额度/百万 token，未按充值比例折算）——和站方页面逐条对得上
                          "nom_in": row.get("nominal_in"), "nom_out": row.get("nominal_out"), "nom_call": row.get("nominal_call"), "nom_sec": row.get("nominal_sec"), "usd_direct": row.get("usd_direct"),
                          "variants": row.get("variants", 1), "variant_names": row.get("variant_names"), "variant_out_range": row.get("variant_out_range"),
                          "time_mult": row.get("time_mult"), **({"spec_info": row["spec_info"]} if row.get("spec_info") else {}), "group": row.get("group"), "group_ratio": row.get("group_ratio")})
        mrows.sort(key=lambda x: (0 if x["ratio"] is not None else 1, x["ratio"] or 0))
        sf = SF.get(v) or {}; pz = PLAZA.get(v)
        if pz and pz["ratio"] and v in PRICING_BASIS: sf = dict(sf, price=pz["ratio"])   # 充值比例：站方公开说明 / 站长来信
        sites.append({"domain": v, "name": sf.get("system_name") or r["entity_name"], "site_url": r["site_url"], "first_seen": r["first_seen_at"][:10],
                      "channel": r["first_channel"], "panel": r["panel_kind"], "version": sf.get("version") or r["panel_version"],
                      "cluster": cl, "median": round(med, 3) if med is not None else None, "median_basis": med_basis if med is not None else None,
                      "median_all": round(med_all, 3) if med_all is not None else None, "n_models": len(mrows), "n_ratio": len(rs),
                      # 本站算价用的分组（按模型数排）：没有公开 default 分组的站，每个模型取它公开分组里倍率最低的，这里列出来免得读者误以为是普通价
                      "groups_used": [{"group": g_, "ratio": r_, "n": n_} for (g_, r_), n_ in __import__("collections").Counter((x.get("group") or "default", x.get("group_ratio")) for x in mrows if x.get("out") is not None or x.get("call") is not None or x.get("sec") is not None).most_common(3)],
                      # 主流模型（模型账本那 40 个）的中位：全部可比模型的中位会被冷门模型的高价拉偏，并列给出免得误读（2026-10-14 起）
                      "median_core": (lambda cr: round(st.median(cr), 3) if len(cr) >= 3 else None)([x["ratio"] for x in mrows if x.get("ratio") is not None and x["model"] in CORE_MODELS]),
                      "n_core": sum(1 for x in mrows if x.get("ratio") is not None and x["model"] in CORE_MODELS),
                      "avail": AV.get(v), "facts": sf, **({"plaza": pz} if pz else {}), "pricing_basis": PRICING_BASIS.get(v), "models": mrows, "pricing_last_ok": (PRICING_LAST_OK.get(v) or "")[:10] or None, "usd_topup": ({"usd": USD_TOPUP[v][0], "source": USD_TOPUP[v][1], "by": USD_TOPUP[v][2]} if v in USD_TOPUP else None), "cny_direct": v in CNY_DIRECT, **({"usd_direct": True} if v in USD_DIRECT else {}), "register": {"state": (REG.get(v) or ("unknown", None, None))[0], "msg": (REG.get(v) or (None, None, None))[1], "checked": ((REG.get(v) or (None, None, None))[2] or "")[:10]}, "ok_count": sum(1 for x in mrows if x["band"] in ("explainable", "normal")),
                      "un_count": sum(1 for x in mrows if x["band"] == "unsustainable"),
                      "probe": {"pairs": sum(1 for x in mrows if x["probe"]), "consistent": sum(1 for x in mrows if x["probe"] and x["probe"]["status"] == "consistent"),
                                "divergent": sum(1 for x in mrows if x["probe"] and x["probe"]["status"] == "divergent"), "ts": max([x["probe"]["ts"] for x in mrows if x["probe"]] or [""])} if any(x["probe"] for x in mrows) else None})
    sites.sort(key=lambda s: (-(s["n_ratio"]), s["domain"]))

    snaps = {}
    for mdl in models:
        for row in mdl["rows"]:
            for sid in row["sids"]: snaps[sid] = snaps.get(sid) or snap(db, sid)
        snaps[mdl["floor"]["sid"]] = snaps.get(mdl["floor"]["sid"]) or snap(db, mdl["floor"]["sid"])
    snaps[FX[2]] = snap(db, FX[2])
    for s_ in sites:
        for row in s_["models"]:
            for sid in row["sids"]: snaps[sid] = snaps.get(sid) or snap(db, sid)

    changes_raw = price_changes(db)
    from collections import Counter
    cnt = Counter((c["vendor"], c["model"]) for c in changes_raw)
    changes = [c for c in changes_raw if cnt[(c["vendor"], c["model"])] == 1]
    # 只展示账本里的主流模型（最新两代 + 在卖最多的 40 个）的变动；老模型、站方自造名字的变价不进变动流 / RSS / 邮件 / 周报
    ledger_ids = {m["id"] for m in models}
    changes = [c for c in changes if c["model"] in ledger_ids]
    new_sites = [r["domain"] for r in db.execute("SELECT domain FROM relay_candidate WHERE level>=1 AND first_seen_at >= datetime('now','-1 day')")]

    # ---- 司南榜（测量榜，不是推荐榜）：六张榜 + 检测覆盖，全部带门槛与样本量 ----
    import datetime as _dt
    _t = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=8)))
    week_id = "%d-w%02d" % _t.isocalendar()[:2]
    AV7 = availability(db, hours=168)
    # 退场规则：7 天里探测 ≥100 次且一次都没连上 → 视为已下线（页面保留、标"7 天未连通"，不进任何榜、不计入可达统计）
    DEAD = {d_ for d_, v in AV7.items() if v["n"] >= 80 and (v["uptime"] or 0) == 0}   # 7 天 ≥80 轮有效探测（剔除我方故障轮后）且一次没连上
    for s_ in sites:
        s_["dead"] = s_["domain"] in DEAD
        cr = [d for (v_, m_), d in CR.items() if v_ == s_["domain"]]
        s_["crowd"] = {"n": sum(d["n"] for d in cr), "srcs": max([d["srcs"] for d in cr] or [0]), "models": len(cr), "consistent": sum(d["consistent"] for d in cr), "prefix": sum(d["prefix"] for d in cr), "divergent": sum(d["divergent"] for d in cr), "failed": sum(d["failed"] for d in cr), "last": max([d["last"] for d in cr if d["last"]] or [None])} if cr else None
        s_["upstream"] = UP.get(s_["domain"])
        ab = AB.get(s_["domain"])
        s_["about"] = {k: ab.get(k) for k in ("public_url", "url", "fetched", "sha256", "chars", "topics", "self_updated")} if ab else None
        sv = SVS.get(s_["domain"])
        s_["survive"] = {k: sv.get(k) for k in ("created", "age_src", "age_days", "age_bucket", "tld", "icp", "register", "family", "uptime7", "trend3d", "price_changes7", "observed_days")} if sv else None
    # 经司南核验：有 Key 的站，7 天里 ≥5 个模型一致性探针全部"一致"、无"不一致"、能力抽样无"低于中位"、7 天可达 ≥99%、注册开放
    for s_ in sites:
        pbs = [r.get("probe") for r in s_["models"] if r.get("probe")]
        t1 = [p_ for p_ in pbs if p_["status"] in ("consistent", "divergent")]
        caps = [p_.get("cap") for p_ in pbs if p_.get("cap")]
        av7 = AV7.get(s_["domain"]) or {}
        s_["verified"] = bool(len(t1) >= 5 and all(p_["status"] == "consistent" for p_ in t1) and not any((c or {}).get("status") == "below" for c in caps)
                             and (av7.get("uptime") or 0) >= 99 and s_["domain"] not in CLOSED and s_["domain"] not in DEAD)
    CLOSED = CLOSED | DEAD   # 榜单排除口径：注册已关 ∪ 已下线
    site_by = {s_["domain"]: s_ for s_ in sites}
    def _nm(d_):
        """榜单/帖子用的站名：去掉站方塞在名字里的联系方式（QQ 号、微信、TG、"充值联系"），只留品牌名。"""
        n = (site_by.get(d_) or {}).get("name")
        if not n: return None
        n = re.sub(r"(充值)?(联系|咨询|加|找)?\s*(QQ|Q|qq|微信|vx|VX|wx|WX|TG|tg|Telegram|电报)[:：]?\s*[A-Za-z0-9_@]{4,}.*$", "", n)
        n = re.sub(r"\b[Qq]\d{5,}\b.*$", "", n); n = re.sub(r"https?://\S+", "", n)
        n = n.strip(" -·|,，。;；")[:30]
        return n or None
    def _dd(rows, val, key="domain"):
        """同一运营方的多个域名（toapis.cn / toapis.com、runapi.host / runapi.co）只占一个名次：站名相同且数值相差 <2% 视为同站，保留先出现的，其余记进 also。"""
        out = []
        for r in rows:
            nm_ = r.get("name"); v = val(r)
            dup = next((o for o in out if nm_ and o.get("name") == nm_ and v is not None and val(o) is not None and abs(v - val(o)) <= 0.02 * max(abs(v), 1e-9)), None)
            if dup: dup.setdefault("also", []).append(r[key]); continue
            out.append(r)
        return out
    elig = [(d_, v) for d_, v in AV7.items() if v["n"] >= 24 and d_ in site_by and site_by[d_]["n_models"] >= 10 and d_ not in CLOSED]   # 关闭注册的站不上榜
    up_board = [{"domain": d_, "name": _nm(d_), "uptime": v["uptime"], "n": v["n"], "p50": v["ttfb_p50"]} for d_, v in sorted(elig, key=lambda kv: (-kv[1]["uptime"], kv[1]["ttfb_p50"] or 9e9))[:8]]
    fast_board = [{"domain": d_, "name": _nm(d_), "uptime": v["uptime"], "n": v["n"], "p50": v["ttfb_p50"]} for d_, v in sorted([kv for kv in elig if kv[1]["uptime"] >= 99 and kv[1]["ttfb_p50"]], key=lambda kv: kv[1]["ttfb_p50"])[:8]]
    vol = Counter(c["vendor"] for c in changes)
    big = [s_ for s_ in sites if s_["n_models"] >= 20 and s_["domain"] not in CLOSED]
    vol_board = [{"domain": d_, "name": _nm(d_), "n": n_} for d_, n_ in sorted([(s_["domain"], vol.get(s_["domain"], 0)) for s_ in big if vol.get(s_["domain"], 0) > 0], key=lambda x: -x[1])[:8]]
    zero_change = sum(1 for s_ in big if vol.get(s_["domain"], 0) == 0)
    cov_board = [{"domain": s_["domain"], "name": s_.get("name"), "n": s_["n_models"]} for s_ in sorted([s_ for s_ in sites if s_["n_models"] and s_["domain"] not in CLOSED], key=lambda s_: -s_["n_models"])[:8]]
    cov_board = _dd(cov_board, lambda x: x["n"])
    def _inrange(m): return sorted([r for r in m["rows"] if not r["held"] and r["band"] in ("explainable", "normal") and r["vendor"] not in CLOSED], key=lambda r: r["out"])
    flagship = []
    for m in [x for x in models if x["is_latest"]]:
        rs = _inrange(m)[:3]
        if rs: flagship.append({"id": m["id"], "name": m["name"], "vendor": m["vendor"], "floor": m["floor"]["out"], "n_inrange": len(_inrange(m)),
                                "rows": [{"vendor": r["vendor"], "name": r.get("name"), "out": r["out"], "ratio": r["ratio"]} for r in rs]})
    def _rows_of(mid):
        m = next((x for x in models if x["id"] == mid), None); return {r["vendor"]: r for r in _inrange(m)} if m else {}
    g6, f51 = _rows_of("gpt-6-astra"), _rows_of("claude-fable-5.1")
    dual = sorted([{"domain": v, "name": _nm(v), "gpt6": g6[v]["out"], "fable": f51[v]["out"], "sum": round(g6[v]["out"] + f51[v]["out"], 3)} for v in set(g6) & set(f51)], key=lambda x: x["sum"])[:8]
    dual = _dd(dual, lambda x: x["sum"])
    probe_cov = sorted([dict(domain=s_["domain"], name=s_.get("name"), **s_["probe"]) for s_ in sites if s_.get("probe")], key=lambda x: (-x["consistent"], -x["pairs"]))
    # 可达分布 + 最低 8 家（满屏 100% 没有区分度，改成看分布和尾部）
    fast_board = _dd(fast_board, lambda x: x["p50"]); up_board = _dd(up_board, lambda x: x["uptime"])
    dist_up = {"full": sum(1 for _, v in elig if v["uptime"] >= 99.95), "hi": sum(1 for _, v in elig if 99 <= v["uptime"] < 99.95), "low": sum(1 for _, v in elig if v["uptime"] < 99)}
    low_board = [{"domain": d_, "name": _nm(d_), "uptime": v["uptime"], "n": v["n"], "p50": v["ttfb_p50"]} for d_, v in sorted(elig, key=lambda kv: (kv[1]["uptime"], -(kv[1]["ttfb_p50"] or 0)))[:8]]
    # 价格优势榜：最新代模型在说得通区间内的实付中位数（参考价的几成）最低；≥8 个可比模型
    latest_ids = {m["id"] for m in models if m["is_latest"]}
    psr = {}
    for m in models:
        if m["id"] not in latest_ids: continue
        for r in m["rows"]:
            if not r["held"] and r["band"] in ("explainable", "normal"): psr.setdefault(r["vendor"], []).append(r["ratio"])
    price_board = sorted([{"domain": v, "name": _nm(v), "median": round(st.median(rs), 4), "n": len(rs)} for v, rs in psr.items() if len(rs) >= 8 and v not in CLOSED], key=lambda x: x["median"])[:8]
    price_board = _dd(price_board, lambda x: x["median"])
    # 期号徽章：只对四张“正向语义”榜发（响应 / 价格优势 / 双旗舰 / 覆盖），每站取最好名次
    BOARD_NAME = {"fast": "响应榜", "price": "价格优势榜", "dual": "双旗舰榜", "coverage": "覆盖榜"}
    placements = {}
    for key, items, vt in (("fast", fast_board, lambda x: "%dms" % x["p50"]), ("price", price_board, lambda x: "参考价的 %d%%" % round(x["median"] * 100)),
                           ("dual", dual, lambda x: "$%s" % round(x["sum"], 2)), ("coverage", cov_board, lambda x: "%d 个模型" % x["n"])):
        for i, x in enumerate(items):
            cur = placements.get(x["domain"])
            if cur is None or i + 1 < cur["pos"]:
                placements[x["domain"]] = {"week": week_id, "board": key, "board_name": BOARD_NAME[key], "pos": i + 1, "value": vt(x)}
    for s_ in sites: s_["rank_badge"] = placements.get(s_["domain"])
    # ---- 多模态榜（图像 / 视频）：读 media.json（export_media 先跑）----
    media_rank = {"video": [], "image": [], "coverage": [], "price": []}; rank_audit = []
    mp = os.path.join(HERE, "media.json")
    if os.path.exists(mp):
        MJ = json.load(open(mp, encoding="utf-8")); held_media = set(MJ.get("held_sites") or [])
        fam_count, site_ratios = {}, {}
        for mod in ("video", "image"):
            for f in MJ.get(mod, []):
                rows = [r for r in f.get("rows", []) if not r.get("held") and r.get("site") not in held_media and r.get("site") not in CLOSED and r.get("site") not in HELD]
                for r in rows: fam_count.setdefault(r["site"], set()).add(f["family"])
                inr = [r for r in rows if r.get("band") in ("explainable", "normal") and r.get("ratio") is not None]
                for r in inr: site_ratios.setdefault(r["site"], []).append(r["ratio"])
                if not inr: continue
                keyf = lambda r: r.get("val") if r.get("val") is not None else (r.get("per_s") if mod == "video" else r.get("eff"))   # 统一口径：视频 $/秒、图像 $/张
                seen_site, best = set(), []
                for r in sorted([r for r in inr if keyf(r)], key=keyf):   # 同一站多个版本只取最低的一条；同名同价的别名域不重复占位
                    if r["site"] in seen_site: continue
                    if any(_nm(b["site"]) and _nm(b["site"]) == _nm(r["site"]) and abs(keyf(b) - keyf(r)) <= 0.02 * keyf(r) for b in best): seen_site.add(r["site"]); continue
                    seen_site.add(r["site"]); best.append(r)
                    if len(best) >= 4: break
                # 规则 D · 榜首差距：榜首比第二名低 40% 以上且只此一家 → 榜首待核，不进榜（写 quality_hold，核查放行前不再上榜）
                while len(best) >= 2 and keyf(best[0]) < 0.6 * keyf(best[1]):
                    top = best.pop(0)
                    rank_audit.append({"board": mod, "family": f["family"], "site": top["site"], "name": top["name"], "value": round(keyf(top), 4), "second": round(keyf(best[0]), 4)})
                    try:
                        if not db.execute("SELECT 1 FROM quality_hold WHERE vendor=? AND raw_name=? AND reason='board_margin' AND cleared IS NULL", (top["site"], top["name"])).fetchone():
                            db.execute("INSERT INTO quality_hold(vendor, model, raw_name, unit, reason, detail, created) VALUES (?,?,?,?,?,?,?)",
                                       (top["site"], top.get("ref_model"), top["name"], top.get("unit"), "board_margin", "%s/%s 榜首 %.4f 比第二名 %.4f 低 40%% 以上，只此一家" % (mod, f["family"], keyf(top), keyf(best[0])), D.now8())); db.commit()
                    except Exception: pass
                best = best[:3]
                if best:
                    media_rank[mod].append({"family": f["family"], "name": f.get("name") or f["family"], "ref": (f.get("ref") or {}).get("usd") or best[0].get("ref_price"), "n_inrange": len(inr), "n_sites": f.get("n_sites"),
                                            "rows": [{"site": r["site"], "name": _nm(r["site"]), "value": round(keyf(r), 4), "ratio": r["ratio"], "label": r.get("version_label") or r.get("name")} for r in best]})
        media_rank["coverage"] = [{"domain": d_, "name": _nm(d_), "n": len(fs)} for d_, fs in sorted(fam_count.items(), key=lambda kv: -len(kv[1]))[:8]]
        media_rank["price"] = _dd(sorted([{"domain": d_, "name": _nm(d_), "median": round(st.median(rs), 4), "n": len(rs)} for d_, rs in site_ratios.items() if len(rs) >= 5], key=lambda x: x["median"]), lambda x: x["median"])[:8]
        media_rank["coverage"] = _dd(media_rank["coverage"], lambda x: x["n"])
        for i, x in enumerate(media_rank["price"]):
            cur = placements.get(x["domain"])
            if cur is None or i + 1 < cur["pos"]:
                placements[x["domain"]] = {"week": week_id, "board": "media_price", "board_name": "多模态价格优势榜", "pos": i + 1, "value": "参考价的 %d%%" % round(x["median"] * 100)}
        for s_ in sites: s_["rank_badge"] = placements.get(s_["domain"])
    rank = {"week": week_id, "media": media_rank, "date": D.now8()[:10], "window_days": 7, "n_sites": len(sites), "n_quotes": stats_quotes if False else None,
            "uptime": up_board, "fast": fast_board, "flagship": flagship, "dual": dual, "volatility": vol_board, "zero_change": zero_change, "n_big": len(big),
            "coverage": cov_board, "probe": probe_cov, "audit": rank_audit, "audit_open": (lambda: (db.execute("SELECT COUNT(*) c FROM quality_hold WHERE cleared IS NULL").fetchone()["c"]))() if True else 0, "eligible_uptime": len(elig), "dist_up": dist_up, "low": low_board, "price": price_board,
            "dead": len(DEAD), "verified": sum(1 for s_ in sites if s_.get("verified")), "outage_rounds_excluded": len(OUR_OUTAGE_ROUNDS), "register": {"closed": len(CLOSED - DEAD), "open": sum(1 for v in REG.values() if v[0] == "open"), "unknown": sum(1 for v in REG.values() if v[0] not in ("open", "closed"))}}
    stats = {"confirmed": len(sites), "with_quotes": sum(1 for s_ in sites if s_["n_models"]), "quotes": db.execute("SELECT COUNT(*) c FROM offer_norm WHERE vendor_kind='relay' AND superseded_by IS NULL").fetchone()["c"],
             "seen_domains": db.execute("SELECT COUNT(*) c FROM seen_domain").fetchone()["c"], "held": len(HELD),
             "clusters": {k: sum(1 for s_ in sites if s_["cluster"] and s_["cluster"]["code"] == k) for k in ("ultra", "cheap", "near", "high", "held")},
             "reachable": sum(1 for s_ in sites if (s_["avail"] or {}).get("uptime", 0) and s_["avail"]["uptime"] >= 50),
             "reg_closed": len(CLOSED), "reg_open": sum(1 for v in REG.values() if v[0] == "open"),
             "probed_sites": sum(1 for s_ in sites if s_["probe"]), "probed_pairs": len(PB), "probe_consistent": sum(1 for v in PB.values() if v["status"] == "consistent"), "cap_pairs": sum(1 for v in PB.values() if v.get("cap")), "cap_below": sum(1 for v in PB.values() if (v.get("cap") or {}).get("status") == "below"), "probe_divergent": sum(1 for v in PB.values() if v["status"] == "divergent")}
    crowd_sites = {s_["domain"]: {"n": s_["crowd"]["n"], "srcs": s_["crowd"]["srcs"], "consistent": s_["crowd"]["consistent"], "divergent": s_["crowd"]["divergent"], "prefix": s_["crowd"]["prefix"], "failed": s_["crowd"]["failed"], "last": s_["crowd"]["last"]} for s_ in sites if s_.get("crowd")}
    stats["crowd_reports"] = sum(d["n"] for d in CR.values()); stats["crowd_sites"] = len(crowd_sites)
    _SURV = {"windows": SV.get("windows"), "churn": SV.get("churn"), "definition": SV.get("definition"), "age_coverage": SV.get("age_coverage"), "generated_at": SV.get("generated_at"), "events": (SV.get("events") or [])[:50]}
    data = {"generated_at": D.now8(), "fx": {"rate": FX[0], "as_of": FX[1], "sid": FX[2]}, "models": models, "groups": groups, "crowd_sites": crowd_sites, "survival": _SURV,
            "vendor_name": VENDOR_NAME, "sites": sites, "stats": stats, "task_tokens": TT, "changes": changes[:40], "new_sites": new_sites,
            "snaps": {str(k): v for k, v in snaps.items() if v}, "label_help": LABEL_HELP, "probe_node": "美国西部探测节点", "rank": rank,
            "probe_help": "用本站在该中转站注册的 Key，向声明的模型发 12 条固定探针串（中英/emoji/代码/生僻字混排），各只要 1 个输出 token；记录返回的 prompt_tokens 计数与回显的模型名。同一模型不同分词器切出的 token 数不同：若 ≥3 个渠道对同一模型报出完全相同的 12 个计数，视为该模型的共识簇；某渠道的计数与共识簇不同，只记为“计数不一致”，不推测成因。这是一致性测量，不是真伪判定。"}
    rank["n_quotes"] = stats["quotes"]
    os.makedirs(os.path.join(HERE, "rank"), exist_ok=True)
    json.dump(rank, open(os.path.join(HERE, "rank", week_id + ".json"), "w"), ensure_ascii=False, default=str)   # 每周一期，永久链接用
    # 瘦身：站点页每条报价的可选字段为空 / 默认值时不写，浮点保留 4 位有效数字，紧凑分隔符。
    # 2026-10-18 加了标价、同名多名字、分时、分组后文件到 27.6 MB，超过 Cloudflare Pages 单文件 25 MB 上限导致部署失败。
    OPT_NONE = ("floor_vendor", "floor_out", "probe", "crowd", "mtype", "nom_in", "nom_out", "nom_call", "nom_sec", "usd_direct", "variant_names", "variant_out_range", "time_mult")
    def _r4(v): return float("%.4g" % v) if isinstance(v, float) else v
    for s_ in data.get("sites", []):
        for m_ in s_.get("models", []):
            for k_ in OPT_NONE:
                if k_ in m_ and m_[k_] is None: del m_[k_]
            if m_.get("variants") == 1: m_.pop("variants", None)
            if (m_.get("group") or "default") == "default" and m_.get("group_ratio") in (None, 1, 1.0): m_.pop("group", None); m_.pop("group_ratio", None)
            for k_ in ("in", "out", "call", "sec", "ratio", "nom_in", "nom_out", "nom_call", "nom_sec", "floor_out"):
                if k_ in m_: m_[k_] = _r4(m_[k_])
    json.dump(data, open(os.path.join(HERE, "data_v2.json"), "w"), ensure_ascii=False, default=str, separators=(",", ":"))
    print("模型 %d · 站点 %d（有报价 %d，待核 %d）· 价格变动 %d · 新收录 %d · 快照 %d" % (
        len(models), len(sites), stats["with_quotes"], stats["held"], len(changes), len(new_sites), len(snaps)))
    print("簇：", stats["clusters"])

if __name__ == "__main__":
    main()
