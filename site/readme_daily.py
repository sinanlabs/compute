# -*- coding: utf-8 -*-
"""每天把 README.md 里 <!-- ceping:start --> 与 <!-- ceping:end --> 之间换成当天的中转站测评表。
数字和 /ceping 页同一套算法（site/ceping.py），由 publish_github.sh 在每日提交前调用。"""
import io, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ceping
BASE = "https://compute.sinanlab.com"


def block(D):
    F, passed = ceping.funnel(D["sites"]); date = D["generated_at"][:10]; c = lambda x: format(x, ",")
    out = ["## 中转站测评（%s，每天自动更新）" % date, "",
           "收录 **%s** 家 AI API 中转站，按六道公开门槛逐层筛：" % c(F[0]), "",
           "| 门槛 | 过了的站 |", "|---|---:|", "| 全部收录 | %s |" % c(F[0])]
    out += ["| %s（%s） | %s |" % (g[1], g[2], c(F[i + 1])) for i, g in enumerate(ceping.GATES)]
    out += ["", "六道全过的 %d 家里，按主流模型实付中位从低到高排前 20。这是测量顺序，不构成推荐；没过门槛也不等于有问题。" % F[-1], "",
            "| 中转站 | 实付是参考价的 | 在卖模型 | 24 小时可达 | 延迟 p50 |", "|---|---:|---:|---:|---:|"]
    for s in passed[:20]:
        av = s.get("avail") or {}
        nm = re.sub(r"[|\[\]<>`\n]", " ", s.get("name") or "").strip()
        out.append("| [%s](%s/s/%s)%s | %d%% | %d | %d%% | %s |" % (s["domain"], BASE, s["domain"], (" " + nm) if nm else "", round(s["median"] * 100), s["n_models"], round(av["uptime"]), ("%d ms" % av["ttfb_p50"]) if av.get("ttfb_p50") else "—"))
    out += ["", "完整名单和可开关的门槛：[中转站测评](%s/ceping)。按模型看：%s。" % (BASE, "、".join("[%s 中转站](%s/ceping/%s)" % (l, BASE, l.lower()) for _, l, _ in ceping.families(D)))]
    return "\n".join(out)


def main(path=None):
    p = path or os.path.join(os.path.dirname(HERE), "README.md")
    D = json.load(io.open(os.path.join(HERE, "data_v2.json"), encoding="utf-8")); t = io.open(p, encoding="utf-8").read()
    new, n = re.subn(r"(<!-- ceping:start -->\n).*?(\n<!-- ceping:end -->)", lambda m: m.group(1) + block(D) + m.group(2), t, flags=re.S)
    if n != 1: sys.exit("README 里没找到测评表的标记")
    if new != t: io.open(p, "w", encoding="utf-8").write(new)
    print("README 测评表：", "已更新" if new != t else "无变化")


if __name__ == "__main__":
    main(*sys.argv[1:2])
