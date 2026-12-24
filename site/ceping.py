# -*- coding: utf-8 -*-
"""/ceping 中转站测评：把全部收录的站按六道公开门槛逐层筛，剩下的列出来。
给搜「中转站测评 / 评测 / 排行 / 对比」的人看的入口页（2026-12-25 起；此前全站没有出现过这几个词，搜这些词找不到我们）。
规矩：门槛都是能复算的测量值，不加权、不打总分；没过门槛不等于有问题，页面上要写明；不出现推荐性说法。
门槛改了要同时改 docs/METHOD.md 的「中转站测评页」一段。"""
import json
from html import escape as esc

GATES = [("quote", "有公开报价", "定价接口能读到，不用登录"),
         ("clear", "计价方式清楚", "充值比例和倍率能换算成实付"),
         ("core", "主流模型够比", "至少 8 个主流模型能和参考价比"),
         ("price", "价格说得通", "实付中位在参考价的 40%–125%"),
         ("up", "24 小时可达 99%", "过去 24 小时的探测里至少 99% 能连上"),
         ("reg", "新用户能注册", "注册页开放，不用邀请码")]


def _av(s): return s.get("avail") or {}
def _code(s): return (s.get("cluster") or {}).get("code")


def fails(s):
    """逐道门槛是否没过，返回 6 位 0/1。price 用站点画像的实付中位（主流模型）。"""
    m = s.get("median")
    return [0 if s["n_models"] else 1,
            0 if s["n_models"] and _code(s) != "held" else 1,
            0 if (s.get("n_core") or 0) >= 8 else 1,
            0 if m is not None and 0.40 <= round(m, 3) < 1.25 else 1,
            0 if (_av(s).get("uptime") or 0) >= 99 else 1,
            0 if (s.get("register") or {}).get("state") == "open" else 1]


def funnel(sites):
    left = [(s, fails(s)) for s in sites]; out = [len(left)]
    for i in range(len(GATES)):
        left = [x for x in left if not x[1][i]]; out.append(len(left))
    return out, sorted((s for s, _ in left), key=lambda s: (round(s["median"], 3), -(s.get("n_core") or 0), s["domain"]))


CSS = r"""
.cp-b{grid-template-columns:repeat(3,1fr)}.cp-b>*{min-width:0}.cp-b .rk .bar{width:40px;flex:0 0 40px}.cp-b .rk .who{flex:1 1 0;min-width:0;overflow:hidden}.cp-b .rk .who a{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}@media (max-width:1180px){.cp-b{grid-template-columns:1fr}}.cp-hero,.cp-fh{margin-top:12px}
.cp-hero{position:relative;overflow:hidden;border-radius:30px;color:#fff;background:radial-gradient(900px 520px at 78% 108%,rgba(230,196,138,.34),transparent 62%),radial-gradient(760px 520px at 8% -10%,rgba(110,176,226,.55),transparent 60%),linear-gradient(158deg,#1d4a70 0%,#12324f 46%,#0a1c30 100%);box-shadow:var(--shadow-2);display:grid;grid-template-columns:minmax(300px,.82fr) 1.35fr}
.cp-txt{padding:38px 0 34px 38px;display:flex;flex-direction:column;position:relative;z-index:2}
.cp-hero .eyebrow{color:#a9d2f1;opacity:1}.cp-hero h1{font-size:clamp(28px,3.1vw,42px);line-height:1.2;margin:12px 0 0;letter-spacing:-.01em;color:#fff}
.cp-hero .lead{color:rgba(255,255,255,.82);font-size:14.5px;line-height:1.75;margin-top:14px;max-width:440px}
.cp-big{margin-top:auto;padding-top:26px;display:flex;align-items:flex-end;gap:16px}.cp-big b{font-family:var(--mono);font-size:clamp(76px,9vw,124px);line-height:.82;font-weight:600;letter-spacing:-.06em;color:#f1d6a4;text-shadow:0 0 44px rgba(241,214,164,.42);font-variant-numeric:tabular-nums}
.cp-big span{font-size:13.5px;line-height:1.6;color:rgba(255,255,255,.8);padding-bottom:2px}.cp-big span i{font-style:normal;display:block;color:#fff;font-weight:600;font-size:15px}
.cp-sv{position:relative;height:560px;--gl:196px}.cp-sv canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
.cp-g{position:absolute;left:0;right:0;height:0;z-index:2;pointer-events:none}
.cp-g button{pointer-events:auto;position:absolute;left:18px;bottom:7px;width:172px;text-align:left;background:none;border:0;padding:0;color:#fff;font:inherit;cursor:pointer;display:flex;gap:10px;align-items:center}
.cp-g button[disabled]{cursor:default}.cp-g button b{font-size:13.5px;font-weight:600;line-height:1.3;transition:opacity .25s}
.cp-g .sw{flex:none;width:30px;height:18px;border-radius:9px;background:rgba(255,255,255,.18);position:relative;transition:background .3s}.cp-g .sw:after{content:"";position:absolute;width:14px;height:14px;border-radius:50%;left:2px;top:2px;background:#fff;transition:transform .35s var(--spring)}
.cp-g button[aria-pressed=true] .sw{background:#e2b973}.cp-g button[aria-pressed=true] .sw:after{transform:translateX(12px)}.cp-g button[aria-pressed=false] b{opacity:.5;text-decoration:line-through}
.cp-g button[disabled] .sw{opacity:.55}.cp-g button:focus-visible{outline:2px solid #f1d6a4;outline-offset:5px;border-radius:8px}
.cp-g em{position:absolute;right:26px;bottom:3px;font-style:normal;font-family:var(--mono);font-size:21px;font-weight:600;font-variant-numeric:tabular-nums;color:#dcecf9}
.cp-g.src em{color:#fff}.cp-g.src b{position:absolute;left:18px;bottom:7px;font-size:13.5px}
.cp-tip{position:absolute;z-index:5;pointer-events:none;background:#fff;color:var(--ink);font-size:12px;border-radius:10px;padding:6px 10px;transform:translate(-50%,-140%);white-space:nowrap;opacity:0;transition:opacity .15s;box-shadow:0 10px 30px -8px rgba(0,0,0,.5)}.cp-tip b{font-family:var(--mono)}
.cp-hint{position:absolute;right:26px;bottom:12px;font-size:11.5px;color:rgba(255,255,255,.62);z-index:2}
.cp-note{margin:14px 4px 0;font-size:13px;line-height:1.75;color:var(--ink-2)}
#cptbl .cpv{display:inline-block;min-width:38px}#cptbl td:first-child .dom{font-size:14px}#cptbl .cpbar{display:inline-block;vertical-align:middle;width:96px;height:8px;border-radius:4px;background:var(--ground-2);position:relative;margin-right:10px;overflow:hidden}#cptbl .cpbar i{position:absolute;left:0;top:0;bottom:0;border-radius:4px;background:linear-gradient(90deg,#8ec5ea,#457ea9)}
.cp-fam{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:14px}
.cp-fam>div{position:relative;overflow:hidden;border-radius:24px;padding:20px 20px 18px;color:#fff;min-height:190px;display:flex;flex-direction:column;transition:transform .45s var(--spring),box-shadow .3s}.cp-fam>div:hover{transform:translateY(-6px) rotate(-.6deg);box-shadow:var(--shadow-2)}
.cp-fam>div:after{content:"";position:absolute;right:-46px;bottom:-46px;width:170px;height:170px;border-radius:50%;background:radial-gradient(circle at 34% 30%,rgba(255,255,255,.62),rgba(255,255,255,.1) 58%,transparent 60%);transition:transform .7s var(--ease)}.cp-fam>div:hover:after{transform:scale(1.35)}
.cp-fam h3{font-size:19px;margin:0 0 auto;color:#fff}.cp-fam h3 a{color:#fff;text-decoration:none}.cp-fam p{margin:22px 0 0;font-size:12.5px;line-height:1.5;opacity:.92;position:relative;z-index:1}.cp-fam p b{font-family:var(--mono);font-size:25px;font-weight:600;letter-spacing:-.03em}
.cp-fam nav{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;position:relative;z-index:1}.cp-fam nav a{font-size:12px;color:#fff;background:rgba(255,255,255,.2);border-radius:999px;padding:4px 11px;transition:background .2s}.cp-fam nav a:hover{background:rgba(255,255,255,.4)}
.cp-ask{display:grid;grid-template-columns:repeat(4,1fr);margin-top:16px;counter-reset:q}.cp-ask>div{padding:4px 22px 4px 0;counter-increment:q;position:relative}.cp-ask>div+div{padding-left:22px;border-left:1px solid var(--hair)}
.cp-ask>div:before{content:counter(q);font-family:var(--mono);font-size:44px;font-weight:600;line-height:1;color:var(--p);opacity:.32;display:block}.cp-ask h3{font-size:15px;margin:10px 0 6px}.cp-ask p{font-size:13px;line-height:1.7;color:var(--ink-2);margin:0}
.cp-fh{border-radius:30px;color:#fff;padding:34px 38px;display:flex;gap:30px;align-items:flex-end;justify-content:space-between;position:relative;overflow:hidden;box-shadow:var(--shadow-2)}.cp-fh:after{content:"";position:absolute;right:-90px;top:-150px;width:420px;height:420px;border-radius:50%;background:radial-gradient(circle at 34% 66%,rgba(255,255,255,.38),rgba(255,255,255,.04) 60%,transparent 62%)}
.cp-fh>div{position:relative;z-index:1}.cp-fh .eyebrow{color:rgba(255,255,255,.85);opacity:1}.cp-fh h1{font-size:clamp(28px,3.4vw,44px);margin:10px 0 0;color:#fff}.cp-fh .lead{color:rgba(255,255,255,.9);font-size:14.5px;margin-top:10px}.cp-fh .n{flex:none;text-align:right}.cp-fh .n b{display:block;font-family:var(--mono);font-size:clamp(64px,8vw,112px);line-height:.85;letter-spacing:-.05em;font-weight:600}.cp-fh .n span{font-size:13px;opacity:.92;display:block;margin-top:12px}
.cp-sw{overflow-x:auto;margin-top:12px;padding-top:26px;position:relative}.cp-sw .cp-tip{background:var(--ink);color:#fff}.cp-sw svg{display:block;width:100%;min-width:640px;height:auto}.cp-sw .zone{fill:#fbf3e2}.cp-sw line{stroke:var(--hair-2);stroke-width:1.5}.cp-sw text{font-family:var(--mono);font-size:12px;fill:var(--ink-2)}.cp-sw circle{fill:#9fc3de;animation:cpdrop .7s var(--ease) both}.cp-sw circle.ok{fill:#c08a35}.cp-sw a:hover circle,.cp-sw a:focus-visible circle{fill:#14283a}
@keyframes cpdrop{from{transform:translateY(-220px);opacity:0}}@media (prefers-reduced-motion:reduce){.cp-sw circle{animation:none}}
.cp-ref{display:grid;grid-template-columns:repeat(4,1fr);gap:0;margin-top:12px;border-top:2px solid var(--ink)}.cp-ref a{padding:14px 16px 14px 0;color:var(--ink);border-bottom:1px solid var(--hair);display:flex;flex-direction:column;gap:3px;transition:padding .3s var(--ease)}.cp-ref a:hover{padding-left:8px}.cp-ref b{font-size:15px}.cp-ref span{font-family:var(--mono);font-size:12px;color:var(--ink-2)}
@media (max-width:760px){.cp-fh{flex-direction:column;align-items:flex-start;padding:26px 22px}.cp-fh .n{text-align:left}.cp-ref{grid-template-columns:1fr 1fr}}
@media (max-width:1180px){.cp-hero{grid-template-columns:1fr}.cp-txt{padding:30px 30px 0}.cp-big{margin-top:0}.cp-hero .lead{max-width:680px}.cp-fam,.cp-ask{grid-template-columns:repeat(2,1fr)}.cp-ask{gap:22px 0}.cp-ask>div:nth-child(3){padding-left:0;border-left:0}}
@media (max-width:640px){.cp-hero{border-radius:24px}.cp-txt{padding:24px 20px 0}.cp-sv{height:640px;--gl:0px}.cp-g button,.cp-g.src b{left:16px;bottom:auto;top:7px;width:auto}.cp-g em{right:16px;bottom:auto;top:5px;font-size:18px}.cp-hint{display:none}.cp-fam{grid-template-columns:1fr 1fr;gap:10px}.cp-fam>div{padding:16px;min-height:170px}.cp-ask{grid-template-columns:1fr}.cp-ask>div,.cp-ask>div+div{padding:0;border:0}}
"""

# 页内脚本：不写中文（要显示的字都放在页面里的隐藏文字，英文镜像才翻得到）
JS = r"""
(function(){var box=document.getElementById("cpsv");if(!box)return;var P=JSON.parse(document.getElementById("cpd").textContent),S=P.s,N=P.n,G=6,cv=box.querySelector("canvas"),c=cv.getContext("2d"),base=document.createElement("canvas"),b=base.getContext("2d");
var L={};document.querySelectorAll("#cpt span").forEach(function(x){L[x.dataset.k]=x.textContent;});
var btn=[].slice.call(box.querySelectorAll("button[data-g]")),ems=[].slice.call(box.querySelectorAll(".cp-g em")),rows=[].slice.call(box.querySelectorAll(".cp-g")),big=document.getElementById("cpn"),tip=box.querySelector(".cp-tip"),still=matchMedia("(prefers-reduced-motion:reduce)").matches,en=document.documentElement.lang==="en"?"/en":"";
var W=0,H=0,dpr=1,Y=[],x0=0,x1=0,dots=[],raf=0,seen=false,t0=0,last=0,hot=[],moved=0;
function on(i){return btn[i].getAttribute("aria-pressed")==="true";}
function failAt(f){for(var i=0;i<G;i++)if(f[i]&&(i===0||on(i)))return i;return G;}
function layout(){var r=box.getBoundingClientRect();W=r.width;H=r.height;dpr=Math.min(2,window.devicePixelRatio||1);[cv,base].forEach(function(k){k.width=W*dpr;k.height=H*dpr;});var m=W<640;x0=m?14:206;x1=W-(m?14:92);var top=m?34:46,step=(H-(m?120:128)-top)/G;Y=[top];for(var i=1;i<=G;i++)Y.push(top+step*i);Y.push(H-26);rows.forEach(function(e,i){e.style.top=Y[i]+"px";});}
function lines(){b.setTransform(dpr,0,0,dpr,0,0);b.clearRect(0,0,W,H);for(var i=1;i<=G;i++){var a=i===1||on(i-1);b.globalAlpha=a?1:.25;b.strokeStyle="rgba(190,222,247,.75)";b.lineWidth=2;b.setLineDash([7,5]);b.beginPath();b.moveTo(x0,Y[i]+1);b.lineTo(x1,Y[i]+1);b.stroke();}b.setLineDash([]);b.globalAlpha=1;}
function count(){var n=[N],left=S.map(function(s){return s;});for(var i=0;i<G;i++){if(i===0||on(i))left=left.filter(function(s){return !s[8][i];});n.push(i===0?left.length:left.length);}return [n,left];}
function make(){dots=[];hot=[];var fails=[];for(var i=0;i<=G;i++)fails.push(0);var all=S.map(function(s){return [failAt(s[8]),s];});for(i=S.length;i<N;i++)all.push([0,null]);all.forEach(function(a){fails[a[0]]++;});
var most=0;for(i=0;i<G;i++)most=Math.max(most,fails[i]);var room=(Y[2]-Y[1])*(W<640?.5:.62),cell=Math.max(1.9,Math.min(4.6,Math.sqrt((x1-x0)*room*.72/Math.max(1,most)))),cols=Math.floor((x1-x0)/cell),st=[];for(i=0;i<G;i++)st.push(new Uint16Array(cols));
for(i=all.length-1;i>0;i--){var j=Math.random()*(i+1)|0,t=all[i];all[i]=all[j];all[j]=t;}
var pass=fails[G],k=0,gap=Math.min(26,Math.max(5,Math.sqrt((x1-x0)*74/Math.max(1,pass)))),per=Math.max(1,Math.floor((x1-x0)/gap)),nr=Math.ceil(pass/per);
var win=all.filter(function(a){return a[0]===G;}).sort(function(p,q){return p[1][2]-q[1][2];});win.forEach(function(a,q){a[2]=q;});
all.forEach(function(a,q){var f=a[0],d={f:f,s:a[1],x:x0+Math.random()*(x1-x0),y:Y[0],v:0,t:q/all.length*(N>1200?2.6:1.6),g:0,done:0};if(f<G){var u=Math.random()*cols|0,w=Math.random()*cols|0;if(st[f][w]<st[f][u])u=w;d.tx=x0+u*cell+cell/2;d.ty=Y[f+1]-cell*(st[f][u]+++.5)-1;d.r=cell*.42;}else{var r=a[2],row=Math.floor(r/per),inrow=row===nr-1?pass-per*(nr-1):per;d.tx=(x0+x1)/2+((r%per)-(inrow-1)/2)*gap;d.ty=Y[G]+34+row*Math.min(gap,20);d.r=Math.min(5.2,gap*.3);hot.push(d);}d.x=d.tx+(Math.random()-.5)*60;dots.push(d);});}
function dot(k,d,al){if(d.f===G){k.globalAlpha=al*.28;k.fillStyle="#f1d6a4";k.beginPath();k.arc(d.x,d.y,d.r*2.3,0,7);k.fill();k.globalAlpha=al;k.fillStyle="#ffe7bd";k.beginPath();k.arc(d.x,d.y,d.r,0,7);k.fill();}else{k.globalAlpha=al*(d.s?.95:.55);k.fillStyle=d.s?"#8cc4ee":"#7fa3c2";k.fillRect(d.x-d.r,d.y-d.r,d.r*2,d.r*2);}k.globalAlpha=1;}
function settle(d){d.done=1;d.x=d.tx;d.y=d.ty;if(d.f<G)dot(b,d,1);}
function num(p){var n=count()[0];ems.forEach(function(e,i){e.textContent=(n[i]).toLocaleString("en-US");e.style.opacity=i<2||on(i-1)?1:.35;});big.textContent=n[G].toLocaleString("en-US");}
function frame(ts){raf=0;if(!t0)t0=last=ts;var dt=Math.min(.034,(ts-last)/1000),T=(ts-t0)/1000,live=0;last=ts;c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,cv.width,cv.height);c.drawImage(base,0,0);c.setTransform(dpr,0,0,dpr,0,0);
for(var i=0;i<dots.length;i++){var d=dots[i];if(d.done){if(d.f===G){var tw=.82+.18*Math.sin(ts/700+d.tx);dot(c,d,tw);}continue;}if(T<d.t){live=1;continue;}live=1;d.v+=(d.f===G?760:900)*dt;d.y+=d.v*dt;var u=Math.min(1,(d.y-Y[0])/(d.ty-Y[0]));d.x+=(d.tx-d.x)*Math.min(1,u*u*.2+.02);if(d.y>=d.ty){if(d.v>170&&d.g<2){d.y=d.ty;d.v*=-.26;d.g++;}else settle(d);}if(!d.done)dot(c,d,1);}
if((live||hot.length)&&seen)raf=requestAnimationFrame(frame);}
function run(){cancelAnimationFrame(raf);raf=0;t0=0;lines();make();num();if(still){dots.forEach(settle);c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,cv.width,cv.height);c.drawImage(base,0,0);c.setTransform(dpr,0,0,dpr,0,0);hot.forEach(function(d){dot(c,d,1);});}else if(seen)raf=requestAnimationFrame(frame);}
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(m){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[m];});}
var key="p",tb=document.querySelector("#cptbl tbody"),foot=document.getElementById("cpfoot"),sorts=[].slice.call(document.querySelectorAll("[data-cps]"));
function table(){var l=count()[1].slice(),f={p:function(s){return s[2]==null?9e9:s[2];},l:function(s){return s[5]==null?9e9:s[5];},m:function(s){return -s[6];},c:function(s){return s[7]==null?9e9:s[7];}}[key];l.sort(function(a,z){return f(a)-f(z)||(a[2]==null?9:a[2])-(z[2]==null?9:z[2])||(a[0]<z[0]?-1:1);});var show=l.slice(0,60);
tb.innerHTML=show.map(function(s){var p=s[2]==null||s[8][1]?null:Math.round(s[2]*100);return '<tr><td><a class="dom" href="'+en+'/s/'+esc(s[0])+'">'+esc(s[0])+'</a>'+(s[1]?'<div class="sub">'+esc(s[1])+'</div>':'')+'</td><td class="num">'+(p==null?'—':'<span class="cpbar"><i style="width:'+Math.min(100,p/1.25)+'%"></i></span><span class="cpv">'+p+'%</span>')+'</td><td class="num">'+s[3]+'</td><td class="num">'+s[6]+'</td><td class="num">'+(s[4]==null?'—':Math.round(s[4])+'%')+'</td><td class="num">'+(s[5]==null?'—':s[5]+'ms')+'</td><td class="num">'+(s[7]==null?'—':s[7])+'</td><td>'+esc(L[s[9]]||'—')+'</td></tr>';}).join("");
foot.textContent=L[l.length>60?"more":"all"].replace("#",l.length);}
btn.forEach(function(x,i){if(!x.disabled)x.addEventListener("click",function(){x.setAttribute("aria-pressed",on(i)?"false":"true");run();table();});});
sorts.forEach(function(x){x.addEventListener("click",function(){key=x.dataset.cps;sorts.forEach(function(z){z.setAttribute("aria-pressed",z===x?"true":"false");});table();});});
function near(e){var r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,best=null,bd=196;hot.forEach(function(d){if(!d.done)return;var q=(d.x-x)*(d.x-x)+(d.y-y)*(d.y-y);if(q<bd){bd=q;best=d;}});return best;}
cv.addEventListener("pointermove",function(e){var d=near(e);cv.style.cursor=d?"pointer":"";tip.style.opacity=d?1:0;if(d){tip.innerHTML="<b>"+esc(d.s[0])+"</b> · "+Math.round(d.s[2]*100)+"%";tip.style.left=Math.max(80,Math.min(W-80,d.x))+"px";tip.style.top=d.y+"px";}});
cv.addEventListener("pointerleave",function(){tip.style.opacity=0;});cv.addEventListener("click",function(e){var d=near(e);if(d)location.href=en+"/s/"+d.s[0];});
var w0=0;addEventListener("resize",function(){clearTimeout(moved);moved=setTimeout(function(){if(Math.abs(box.clientWidth-w0)<2)return;w0=box.clientWidth;layout();run();},180);});
w0=box.clientWidth;layout();if("IntersectionObserver" in window&&!still){new IntersectionObserver(function(es){var v=es[0].isIntersecting;if(v&&!seen){seen=true;if(!dots.length)run();else if(!raf)raf=requestAnimationFrame(frame);}else if(!v)seen=false;},{threshold:.05}).observe(box);}else{seen=true;run();}
})();
"""

SWARM_JS = r"""(function(){var b=document.querySelector(".cp-sw"),t=b.querySelector(".cp-tip");b.addEventListener("pointerover",function(e){var d=e.target.getAttribute&&e.target.getAttribute("data-t");t.style.opacity=d?1:0;if(!d)return;var r=b.getBoundingClientRect(),c=e.target.getBoundingClientRect();t.textContent=d;t.style.left=Math.max(80,Math.min(b.clientWidth-80,c.left-r.left+c.width/2))+b.scrollLeft+"px";t.style.top=(c.top-r.top)+"px";});b.addEventListener("pointerleave",function(){t.style.opacity=0;});})();"""

FAM = [("anthropic", "Claude", "linear-gradient(150deg,#e39a6d,#b45f38)"), ("openai", "GPT", "linear-gradient(150deg,#3fb59a,#14705f)"), ("google", "Gemini", "linear-gradient(150deg,#6ea3f5,#3657c0)"), ("deepseek", "DeepSeek", "linear-gradient(150deg,#5a83ea,#26408f)"),
       ("zhipu", "GLM", "linear-gradient(150deg,#57b4d8,#1d6c97)"), ("xai", "Grok", "linear-gradient(150deg,#66768a,#222d3b)"), ("alibaba", "Qwen", "linear-gradient(150deg,#9a86ea,#5a3fb4)"), ("minimax", "MiniMax", "linear-gradient(150deg,#ee8a86,#b8434f)")]


def fam_models(D, vid):
    return [m for m in D["models"] if m["id"] in (D["groups"].get(vid) or []) and m["is_latest"] and m["n_relay"] >= 20]


def families(D):
    return [(vid, label, bg) for vid, label, bg in FAM if fam_models(D, vid)]


def fam_rows(ms):
    """某个模型家族里过门槛的站：至少一个最新代模型的实付在参考价 40%–125%，24 小时可达 99%，注册开放。"""
    by = {}
    for i, m in enumerate(ms):
        for r in m["rows"]:
            if r["held"] or r.get("ratio") is None or not 0.40 <= round(r["ratio"], 3) < 1.25: continue
            if (r.get("uptime") or 0) < 99 or r.get("reg") != "open": continue
            by.setdefault(r["vendor"], {"name": r.get("name"), "up": r["uptime"], "c": {}})["c"][i] = r
    out = []
    for d, v in by.items():
        rs = sorted(r["ratio"] for r in v["c"].values()); n = len(rs)
        out.append((d, v, rs[n // 2] if n % 2 else (rs[n // 2 - 1] + rs[n // 2]) / 2.0))
    return sorted(out, key=lambda x: (-len(x[1]["c"]), round(x[2], 3), x[0]))


def swarm(m):
    """每家一个点，横轴 = 实付是参考价的几成。点摞起来就是分布；说得通区间里的点能点开。"""
    X = lambda r: 24 + min(r, 1.6) / 1.6 * 952
    bins, dots = {}, []
    for r in sorted((r for r in m["rows"] if not r["held"] and r.get("ratio") is not None), key=lambda r: r["ratio"]):
        bins.setdefault(int(X(r["ratio"]) // 9), []).append(r)
    top = max([len(v) for v in bins.values()] or [1]); step = min(9.0, 232.0 / top)
    for b, rs in bins.items():
        for j, r in enumerate(rs):
            ok = 0.40 <= round(r["ratio"], 3) < 1.25
            c = '<circle cx="%d" cy="%.1f" r="%.1f" style="animation-delay:%dms"%s data-t="%s · %d%%"/>' % (b * 9 + 4, 252 - j * step - 4, min(4.0, step * .46 + .4), 260 + (b * 7) % 500 + j * 9, ' class="ok"' if ok else "", esc(r["vendor"]), round(r["ratio"] * 100))
            dots.append('<a href="/s/%s">%s</a>' % (esc(r["vendor"]), c) if ok else c)
    ticks = "".join('<text x="%d" y="274" text-anchor="middle">%s</text>' % (X(v), lab) for v, lab in ((0, "0"), (.15, "15%"), (.4, "40%"), (.75, "75%"), (1.0, "100%"), (1.25, "125%"), (1.6, "160%+")))
    # 悬停提示不用 <title>：SVG 里的 <title> 有被搜索引擎当成网页标题的先例
    return ('<div class="cp-sw"><div class="cp-tip"></div><svg viewBox="0 0 1000 282" role="img" aria-label="%s"><rect x="%d" y="6" width="%d" height="248" rx="10" class="zone"/><line x1="24" x2="976" y1="253" y2="253"/>%s%s</svg></div><script>%s</script>'
            % (esc("%s 的实付价分布：每家中转站一个点" % m["name"]), X(.4), X(1.25) - X(.4), ticks, "".join(dots), SWARM_JS))


def build_family(D, kit, vid):
    tpl, fmt = kit["tpl"], kit["fmt"]; date = kit["GEN_DATE"]; ym = "%d 年 %d 月" % (int(date[:4]), int(date[5:7]))
    label, bg = next((l, b) for v, l, b in FAM if v == vid); ms = fam_models(D, vid)[:4]; slug = label.lower(); rows = fam_rows(ms)
    head = max(ms, key=lambda m: m["n_relay"]); live = [r for r in head["rows"] if not r["held"] and r.get("ratio") is not None]
    sellers = len({r["vendor"] for m in ms for r in m["rows"]}); inr = [r for r in live if 0.40 <= round(r["ratio"], 3) < 1.25]; low = sum(1 for r in live if round(r["ratio"], 3) < 0.15)
    th = "".join('<th class="num">%s</th>' % esc(m["name"]) for m in ms)
    def cell(r): return '<td class="num">—</td>' if not r else '<td class="num">$%s<div class="sub">%d%%</div></td>' % (fmt(r["out"]), round(r["ratio"] * 100))
    tr = "".join('<tr><td><a class="dom" href="/s/%s">%s</a>%s</td>%s<td class="num">%d%%</td></tr>' % (esc(d), esc(d), ('<div class="sub">%s</div>' % esc(v["name"])) if v["name"] else "", "".join(cell(v["c"].get(i)) for i in range(len(ms))), round(v["up"])) for d, v, _ in rows[:60])
    ref = "".join('<a href="/m/%s"><b>%s</b><span>参考价 $%s</span><span>%d 家在卖</span></a>' % (esc(m["id"]), esc(m["name"]), fmt(m["floor"]["out"]), m["n_relay"]) for m in ms)
    cheap = min(inr, key=lambda r: r["ratio"]) if inr else None
    qa = [("%s 中转站有多少家？" % label, "截至 %s，本站收录的中转站里有 %d 家公开卖 %s 的最新代模型。其中 %d 家同时满足三项：实付在参考价的 40%%–125%%、24 小时可达 99%% 以上、新用户能注册。" % (date, sellers, label, len(rows)))]
    if cheap: qa.append(("%s 中转站价格大概多少？" % label, "以 %s 为例，参考价是每百万输出 $%s。%d 家有可比报价，其中 %d 家的实付在参考价的 40%%–125%%，这个区间里最低的是 $%s（%s）。" % (head["name"], fmt(head["floor"]["out"]), len(live), len(inr), fmt(cheap["out"]), cheap["vendor"])))
    if low: qa.append(("为什么有的 %s 中转站特别便宜？" % label, "%s 有 %d 家的实付不到参考价的 15%%。在没有补贴的假设下，这个价格低于已知的批量成本。本站只列算术，不推测原因，也不是对任何站的指控。" % (head["name"], low)))
    qa += [("怎么确认中转站给的是不是 %s？" % label, "用自己的 Key 打开本站的检测工具，浏览器会发 8 条固定的探针，核对 token 计数、返回的模型名和延迟。Key 不上传。"),
           ("%s 中转站的价格是怎么算的？" % label, "实付 = 站方标价 × 充值比例 ÷ 汇率，取公开分组里倍率最低的一个。每个价格都能在站点页点开当天的抓取快照。")]
    faq = '<section class="card pad rise" style="margin-top:18px;--i:5"><h2 class="sec">常见问题</h2><dl class="faq">%s</dl></section>' % "".join("<dt>%s</dt><dd>%s</dd>" % (esc(q), esc(a)) for q, a in qa)
    sib = "".join('<a href="/ceping/%s">%s 中转站测评</a>' % (l.lower(), l) for v, l, _ in families(D) if v != vid)
    body = tpl(u"""<section class="cp-fh rise" style="--i:0;background:{{bg}}"><div><div class="eyebrow">{{label}} · {{date}} 更新</div><h1>{{label}} 中转站测评</h1><p class="lead">{{sellers}} 家中转站在卖 {{label}} 的最新代模型。下面先看价格分布，再看过了门槛的站。</p></div><div class="n"><b>{{npass}}</b><span>家价格说得通、连得上、能注册</span></div></section>
<section class="card pad rise" style="--i:1;margin-top:18px"><h2 class="sec">{{head}} 的实付价分布</h2><p class="lead" style="margin-top:4px">每个点是一家中转站，越靠左越便宜。浅色底是参考价的 40%–125%，里面的点可以点开。</p>{{swarm}}</section>
<section class="card rise" style="--i:2;margin-top:18px"><div class="pad" style="padding-bottom:4px"><h2 class="sec">过了门槛的 {{label}} 中转站</h2><p class="lead" style="margin-top:4px">价格是每百万输出 token 的实付美元，小字是参考价的几成。先按在卖的模型个数，再按实付从低到高排。这是测量顺序，不构成推荐。</p></div>
<div class="tablewrap"><table><thead><tr><th>站</th>{{th}}<th class="num">24h 可达</th></tr></thead><tbody>{{tr}}</tbody></table></div><div class="tfoot"><span>{{foot}}</span><span><a href="/ceping">看全部模型的中转站测评 →</a></span></div></section>
<section class="rise" style="--i:3;margin-top:26px"><h2 style="font-size:20px;margin:0">每个 {{label}} 模型的完整价格表</h2><div class="cp-ref">{{ref}}</div></section>
<div class="mlinks card rise" style="margin-top:18px;--i:4"><span class="vn">其他模型</span>{{sib}}</div>{{faq}}{{cite}}
<script id="d" type="application/json">{{light}}</script>""", bg=bg, label=label, date=date, sellers=sellers, npass=len(rows), head=esc(head["name"]), swarm=swarm(head), th=th, tr=tr, foot=("共 %d 家，这里列前 60 家" if len(rows) > 60 else "共 %d 家") % len(rows), ref=ref, sib=sib, faq=faq, cite=kit["cite_block"]("%s 中转站测评" % label, "/ceping/" + slug, date), light=kit["jsdata"](kit["LIGHT_INDEX"]()))
    title = "%s 中转站测评：%d 家 API 中转站实付价对比（%s）· 司南 Sinan Compute" % (label, sellers, ym)
    desc = "%s 中转站实测对比，每天更新：%d 家在卖，%d 家价格说得通、24 小时可达 99%% 以上、能注册。逐家列出 %s 的实付价和官方参考价。不收被测方的钱。" % (label, sellers, len(rows), "、".join(m["name"] for m in ms))
    B = kit["BASE"]; ld = [{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Sinan Compute", "item": B + "/"}, {"@type": "ListItem", "position": 2, "name": "中转站测评", "item": B + "/ceping"}, {"@type": "ListItem", "position": 3, "name": "%s 中转站测评" % label, "item": B + "/ceping/" + slug}]}]
    return kit["shell"](title, desc, "/ceping/" + slug, body, active="ceping", page="ceping", crumbs=[("中转站测评", "/ceping"), ("%s 中转站测评" % label,)], jsonld=ld)


def build(D, kit):
    """kit：build_v5 里的公用件（shell / tpl / fmt / board / rank_rows / relbar / cite_block / PLEDGE / BASE / GEN_DATE / jsdata / LIGHT_INDEX）。"""
    tpl, fmt = kit["tpl"], kit["fmt"]; st = D["stats"]; R = D.get("rank") or {}; date = kit["GEN_DATE"]; ym = "%d 年 %d 月" % (int(date[:4]), int(date[5:7]))
    F, passed = funnel(D["sites"]); n0, nq, ncore, nprice, npass = F[0], F[1], F[3], F[4], F[6]; c = lambda x: format(x, ",")
    core = [s for s in D["sites"] if not any(fails(s)[:3])]
    low15 = sum(1 for s in core if s["median"] is not None and round(s["median"], 3) < 0.15); low40 = sum(1 for s in core if s["median"] is not None and 0.15 <= round(s["median"], 3) < 0.40)
    high = ncore - nprice - low15 - low40
    g = ['<div class="cp-g src" style="top:46px"><b>收录的中转站</b><em>%s</em></div>' % c(n0)]
    for i, (k, name, tip) in enumerate(GATES):
        g.append('<div class="cp-g" style="top:%dpx"><button type="button" data-g="%s" aria-pressed="true" title="%s"%s><span class="sw"></span><b>%s</b></button><em>%s</em></div>' % (46 + 64 * (i + 1), k, esc(tip), " disabled" if i == 0 else "", esc(name), c(F[i + 1])))
    REG = {"open": "开放", "closed": "关闭", "unknown": "未判定"}
    chg = lambda s: (s.get("survive") or {}).get("price_changes7")
    rows = "".join('<tr><td><a class="dom" href="/s/%s">%s</a>%s</td><td class="num"><span class="cpbar"><i style="width:%d%%"></i></span><span class="cpv">%d%%</span></td><td class="num">%d</td><td class="num">%d</td><td class="num">%d%%</td><td class="num">%s</td><td class="num">%s</td><td>开放</td></tr>' % (
        esc(s["domain"]), esc(s["domain"]), ('<div class="sub">%s</div>' % esc(s["name"])) if s.get("name") else "", min(100, round(s["median"] * 100 / 1.25)), round(s["median"] * 100), s["n_core"], s["n_models"], round(_av(s)["uptime"]), ("%dms" % _av(s)["ttfb_p50"]) if _av(s).get("ttfb_p50") else "—", chg(s) if chg(s) is not None else "—") for s in passed[:60])
    data = {"n": n0, "s": [[s["domain"], s.get("name") or "", round(s["median"], 3) if s.get("median") is not None else None, s.get("n_core") or 0, _av(s).get("uptime"), _av(s).get("ttfb_p50"), s["n_models"], chg(s), fails(s), (s.get("register") or {}).get("state") or "unknown"] for s in D["sites"] if s["n_models"]]}
    top = sorted(s["facts"]["price"] for s in D["sites"] if (s.get("facts") or {}).get("price") is not None and s["n_models"] and _code(s) != "held")   # 每 $1 额度收几元：两头各去 5%
    lo, hi = (top[len(top) // 20], top[-len(top) // 20]) if len(top) >= 40 else (1, 7)
    fams = []
    for vid, label, bg in FAM:
        ms = [m for m in D["models"] if m["id"] in (D["groups"].get(vid) or []) and m["is_latest"] and m["n_relay"] >= 20][:3]
        if not ms: continue
        fams.append('<div style="background:%s"><h3><a href="/ceping/%s">%s 中转站测评</a></h3><p><b>%d</b> 家在卖 %s</p><nav>%s</nav></div>' % (bg, label.lower(), label, max(m["n_relay"] for m in ms), esc(max(ms, key=lambda m: m["n_relay"])["name"]), "".join('<a href="/m/%s">%s</a>' % (esc(m["id"]), esc(m["name"])) for m in ms)))
    fast, price, cov = R.get("fast", [])[:5], R.get("price", [])[:5], R.get("coverage", [])[:5]; bd, rr, rel = kit["board"], kit["rank_rows"], kit["relbar"]
    boards = (bd("价格测评", "最新代模型在说得通区间内的实付中位数，至少 8 个可比模型；数值是参考价的几成", rr(price, lambda x: "%d%%" % round(x["median"] * 100), lambda x: "%d 个可比模型" % x["n"], bar=rel(price, lambda x: x["median"], True)), 4)
              + bd("速度测评", "过去 7 天可达率 99% 以上的站里，首字节延迟中位数；美国西部探测节点", rr(fast, lambda x: "%dms" % x["p50"], lambda x: "%d 次探测" % x["n"], bar=rel(fast, lambda x: x["p50"], True)), 5)
              + bd("模型数量测评", "公开定价接口里在卖的模型个数", rr(cov, lambda x: "%d" % x["n"], lambda x: "个模型", bar=rel(cov, lambda x: x["n"])), 6))
    sv = D.get("survival") or {}; w = next((sv["windows"][k] for k in ("90", "30", "14") if (sv.get("windows") or {}).get(k)), None); wk = next((k for k in ("90", "30", "14") if (sv.get("windows") or {}).get(k)), None)
    top3 = passed[:3]
    qa = [("中转站测评看哪几项？", "本站看六项，都是能复算的测量值：有没有公开报价、计价方式能不能换算成实付、主流模型够不够比、实付价说不说得通、24 小时可达率、新用户能不能注册。截至 %s，%s 家收录的中转站里有 %s 家六项都过。" % (date, c(n0), c(npass)))]
    if len(top3) == 3:
        qa.append(("哪家 AI 中转站价格低，又说得通？", "六项都过的站里，按主流模型实付中位从低到高，前三家是 %s（参考价的 %d%%）、%s（%d%%）、%s（%d%%）。这是 %s 的测量顺序，不构成推荐；价格会变，下单前请到站点页核对当天的数。" % (top3[0]["domain"], round(top3[0]["median"] * 100), top3[1]["domain"], round(top3[1]["median"] * 100), top3[2]["domain"], round(top3[2]["median"] * 100), date)))
    qa += [("为什么这么多站没过价格这一项？", "主流模型够比的 %s 家里，有 %s 家的实付中位不到参考价的 15%%，%s 家在 15%%–40%%，%s 家高于 125%%。价格太低，在没有补贴的假设下算不过来账；本站只列算术，不推测原因，也不是对任何站的指控。" % (c(ncore), c(low15), c(low40), c(high))),
           ("中转站会不会突然关站？", ("会。观察满 %s 天的 %s 个站里，有 %s 个已经连续 7 天连不上，占 %.1f%%。余额少充、分次充，是能控制的部分。消失的站都记在站点存续页。" % (wk, c(w["overall"]["n"]), c(w["overall"]["dead"]), w["overall"]["rate"] * 100)) if w else "会。本站每天探测全部收录的站，连续 7 天连不上的记在站点存续页。"),
           ("怎么自己检测一个中转站？", "用自己的 Key 打开本站的检测工具，浏览器会发 8 条固定的探针，核对 token 计数、返回的模型名和延迟。Key 不上传。"),
           ("这份测评收不收钱？", "不收。没有付费收录，也不卖名次，出站链接不带推广参数。数据每天凌晨更新，每个数字都能在站点页点开当天的抓取快照。")]
    faq = '<section class="card pad rise" style="margin-top:16px;--i:9"><h2 class="sec">常见问题</h2><dl class="faq">%s</dl></section>' % "".join("<dt>%s</dt><dd>%s</dd>" % (esc(q), esc(a)) for q, a in qa)
    body = tpl(u"""<section class="cp-hero rise" style="--i:0"><div class="cp-txt"><div class="eyebrow">AI 中转站测评 · {{date}} 更新</div><h1>中转站测评：{{n0}} 家逐项实测</h1><p class="lead">我们每天测量全部收录的 AI API 中转站。每个光点是一家真实的站，从上往下过六道门槛，过不去就停在那一道。门槛可以自己开关。</p><div class="cp-big"><b id="cpn">{{npass}}</b><span><i>家过了打开的门槛</i>没过不等于有问题，只是这一项没达到或测不到</span></div></div>
<div class="cp-sv" id="cpsv"><canvas aria-hidden="true"></canvas>{{gates}}<div class="cp-tip"></div><div class="cp-hint">金色的点可以点开</div></div></section>
<section class="card rise" style="--i:2;margin-top:18px"><div class="pad" style="padding-bottom:4px"><h2 class="sec">过了门槛的中转站</h2><p class="lead" style="margin-top:4px">按实付中位从低到高排。这是测量顺序，不构成推荐。同一站方的多个域名各算一家。</p></div>
<div class="filters"><button class="fchip" data-cps="p" aria-pressed="true">按实付价</button><button class="fchip" data-cps="l" aria-pressed="false">按延迟</button><button class="fchip" data-cps="m" aria-pressed="false">按在卖模型数</button><button class="fchip" data-cps="c" aria-pressed="false">按改价次数</button></div>
<div class="tablewrap"><table id="cptbl"><thead><tr><th>站</th><th class="num">实付是参考价的</th><th class="num">比了几个主流模型</th><th class="num">在卖模型</th><th class="num">24h 可达</th><th class="num">延迟 p50</th><th class="num">7 天改价</th><th>注册</th></tr></thead><tbody>{{rows}}</tbody></table></div>
<div class="tfoot"><span id="cpfoot">共 {{npass}} 家</span><span><a href="/sites">看全部 {{n0}} 家 →</a></span></div></section>
<div id="cpt" hidden><span data-k="open">开放</span><span data-k="closed">关闭</span><span data-k="unknown">未判定</span><span data-k="all">共 # 家</span><span data-k="more">共 # 家，这里列前 60 家</span></div>
<div class="rise" style="--i:3;margin-top:30px"><h2 style="font-size:22px;margin:0">单项测评排行</h2><p class="lead">只看一项时，谁排在前面。完整的榜单在 <a href="/rank" style="color:var(--p-ink)">中转站排行榜（司南榜）</a>，每周一期。</p></div><div class="rkgrid cp-b">{{boards}}</div>
<section class="rise" style="--i:7;margin-top:30px"><h2 style="font-size:22px;margin:0">按模型看中转站价格</h2><p class="lead">选你要用的模型，看每家的实付价和官方价差多少。图像和视频模型在 <a href="/media" style="color:var(--p-ink)">图像 · 视频账本</a>。</p><div class="cp-fam">{{fams}}</div></section>
<section class="card pad rise" style="--i:8;margin-top:30px"><h2 class="sec">看任何一份中转站测评，先核对四件事</h2><div class="cp-ask"><div><h3>哪天测的</h3><p>中转站的价格和分组天天变。没写日期和样本量的结论，过一周就可能不成立。</p></div><div><h3>是标价还是实付</h3><p>面板上的 $1 是站内额度，收 {{lo}} 元到 {{hi}} 元的都很常见。要乘上充值比例、除以汇率，才能和官方价比。</p></div><div><h3>测的是哪个分组</h3><p>同一个模型在不同分组里，倍率可以不一样。本站取公开分组里倍率最低的一个，并写在站点页上。</p></div><div><h3>谁付的钱</h3><p>看有没有付费位、返佣链接。本站不收被测方的钱，<a href="https://sinanlab.com/disclosure" style="color:var(--p-ink)">收入来源公开</a>。</p></div></div><div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:20px"><a class="btn p" href="/check">用自己的 Key 检测一个站</a><a class="btn" href="/vs" style="background:var(--ground-2);color:var(--ink)">两个站放一起比</a><a class="btn" href="/method" style="background:var(--ground-2);color:var(--ink)">看完整口径</a></div></section>
{{faq}}{{cite}}
<script id="cpd" type="application/json">{{cpd}}</script><script>{{js}}</script><script id="d" type="application/json">{{light}}</script>""",
        lo="%g" % lo, hi="%g" % hi, date=date, n0=c(n0), npass=c(npass), gates="".join(g), rows=rows, boards=boards, fams="".join(fams), faq=faq, cite=kit["cite_block"]("中转站测评", "/ceping", date), cpd=kit["jsdata"](data), js=JS, light=kit["jsdata"](kit["LIGHT_INDEX"]()))
    title = "中转站测评：%s 家 AI API 中转站实测排行（%s）· 司南 Sinan Compute" % (c(n0), ym)
    desc = "AI 中转站测评，每天更新：%s 家 API 中转站逐项实测，比价格、可用率、延迟和注册状态，六项都过的有 %s 家。按 Claude、GPT、Gemini、DeepSeek 分别对比实付价。不收被测方的钱，数据可下载。" % (c(n0), c(npass))
    ld = [{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Sinan Compute", "item": kit["BASE"] + "/"}, {"@type": "ListItem", "position": 2, "name": "中转站测评", "item": kit["BASE"] + "/ceping"}]},
          {"@context": "https://schema.org", "@type": "ItemList", "name": "过了六道门槛的中转站", "numberOfItems": len(passed[:60]), "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": s["domain"], "url": kit["BASE"] + "/s/" + s["domain"]} for i, s in enumerate(passed[:60])]}]
    return kit["shell"](title, desc, "/ceping", body, active="ceping", page="ceping", crumbs=[("中转站测评",)], jsonld=ld)
