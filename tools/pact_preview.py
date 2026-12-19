import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "mods" / "challenge_pact" / "data"
OUT = ROOT / "docs" / "challenge_pact" / "prototype"
CONTRACTS = ROOT / "mods" / "challenge_pact" / "scripts" / "pact" / "contracts.lua"

PAGE = r"""<!doctype html>
<html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>__TITLE__</title>
<style>
:root{--bg:#0f0f11;--panel:#18181a;--card:#222224;--sunken:#111113;--line:#343436;--edge:#4d4d4e;--text:#e8e6e0;--sub:#a8a49c;--accent:#eba304;
--good:#6cc070;--warn:#e8893a;--bad:#e5584f;--muted:#a8a49c;--theme-bg:var(--panel);--theme-text:var(--text)}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;background:radial-gradient(ellipse at 50% 0,#26282c 0,var(--bg) 70%);color:var(--text);
font-family:"Microsoft YaHei UI","Microsoft YaHei","Noto Sans SC","PingFang SC",sans-serif;font-size:16px;line-height:1.5;display:flex;justify-content:center;align-items:flex-start;padding:28px 16px}
.win{width:var(--w);max-width:100%;background:var(--panel);border:1px solid #2c2c2e;border-radius:12px;box-shadow:0 18px 50px #000a;overflow:hidden}
.bar{position:relative;padding:14px 24px 10px;text-align:center;background:#18181a;border-bottom:1px solid #262628}
.bar .x{position:absolute;right:18px;top:16px;color:#a8a49c;font-size:20px;line-height:1}
.bar h1{margin:0;font-size:22px;font-weight:700;color:#eee}
.bar .mod{font-size:13px;color:#a8a49c}
.body{max-height:760px;overflow:auto;padding:16px 20px 20px;background:var(--theme-bg);color:var(--theme-text);scrollbar-width:thin;scrollbar-color:#444 transparent}
.body::-webkit-scrollbar{width:6px;height:6px}.body::-webkit-scrollbar-thumb{background:#444;border-radius:3px}.body::-webkit-scrollbar-track{background:transparent}
.col,.row,.grid{display:flex;min-width:0}
.col{flex-direction:column}
.row{flex-direction:row}
.grid{display:grid}
.scroll{overflow:auto;min-width:0;scrollbar-width:thin;scrollbar-color:#444 transparent}
.scroll.h-s{max-height:200px}.scroll.h-m{max-height:400px}.scroll.h-l{max-height:600px}
.gap-s{gap:8px}.gap-m{gap:16px}.gap-l{gap:24px}
.pad-s{padding:8px}.pad-m{padding:16px}.pad-l{padding:24px}
.bg-card{background:var(--card)}.bg-sunken{background:var(--sunken)}.bg-accent{background:var(--accent-bg, #eba30422)}.bg-good{background:#6cc07022}.bg-warn{background:#e8893a22}.bg-bad{background:#e5584f22}
.b-line{border:1px solid var(--line)}.b-accent{border:1px solid var(--accent)}
.r-s{border-radius:4px}.r-m{border-radius:8px}
.al-start{align-items:flex-start}.al-center{align-items:center}.al-end{align-items:flex-end}
.basis-auto{flex:0 0 auto}.basis-quarter{flex:1 1 25%}.basis-third{flex:1 1 33.333%}.basis-half{flex:1 1 50%}.basis-twoThirds{flex:1 1 66.667%}.basis-grow{flex:1 1 0}
.text{min-width:0;white-space:pre-wrap}.t-start{text-align:start}.t-center{text-align:center}.t-end{text-align:end}
.s-xs{font-size:12px}.s-s{font-size:14px}.s-m{font-size:16px}.s-l{font-size:20px}.s-xl{font-size:26px}.w-bold{font-weight:700}
.tn-good{color:var(--good)}.tn-warn{color:var(--warn)}.tn-bad{color:var(--bad)}.tn-muted{color:var(--sub)}.tn-accent{color:var(--accent)}
.badge{display:inline-block;flex-shrink:0;padding:2px 8px;border-radius:6px;font-size:13px;line-height:1.4;background:#343434;color:var(--theme-text);white-space:nowrap}
.col>.badge{align-self:flex-start}
.badge.tn-good{background:#6cc07026;color:var(--good)}.badge.tn-warn{background:#e8893a26;color:var(--warn)}
.badge.tn-bad{background:#e5584f26;color:var(--bad)}.badge.tn-muted{background:#343434;color:var(--sub)}.badge.tn-accent{background:var(--accent-bg, #eba30426);color:var(--accent)}
button{font:inherit;color:var(--theme-text);background:#343436;border:1px solid var(--edge);border-radius:8px;height:40px;padding:0 16px;cursor:pointer;white-space:nowrap;
transition:background-color 150ms ease,border-color 150ms ease,color 150ms ease,transform 100ms ease}
button.basis-grow{min-width:0;overflow:hidden;text-overflow:ellipsis;padding:0 10px}
button:hover{background:#3d3d40;border-color:#666668}
button:active:not(:disabled){transform:scale(0.98)}
button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
button.tn-good{background:#2f8a4a;border-color:#46a862;color:#f5faf6}
button.tn-good:hover{background:#369c54;border-color:#57bb74}
button.tn-bad{background:#a83a34;border-color:#c9504a;color:#fff5f5}
button.tn-bad:hover{background:#be433c;border-color:#dc635d}
button.tn-accent{background:var(--accent);border-color:var(--accent);color:#15120a;font-weight:700}
button.tn-accent:hover{filter:brightness(1.08)}
button.tn-muted{color:var(--sub)}
button:disabled{opacity:.45;cursor:default}
.spacer{flex:1 1 auto}.spacer.sz-s{flex:0 0 8px}.spacer.sz-m{flex:0 0 16px}.spacer.sz-l{flex:0 0 24px}
.divider{height:1px;background:var(--line);margin:2px 0}
.tabs{display:flex;gap:4px;border-bottom:1px solid var(--line);margin-bottom:14px}
.tab{background:none;border:none;height:auto;padding:8px 14px 10px;border-radius:0;color:var(--sub);font-size:17px;border-bottom:2px solid transparent}
.tab:hover{background:none;color:var(--theme-text)}
.tab.on{color:var(--accent);border-bottom-color:var(--accent);font-weight:700}
.ph{border:1px dashed #4a4a4c;border-radius:8px;padding:10px 14px;color:var(--sub);font-size:14px}
.bar-prog{height:10px;background:#2a2a2c;border-radius:5px;overflow:hidden;flex:1}.bar-prog i{display:block;height:100%;background:var(--good)}
.slot{display:flex;align-items:center;gap:8px;padding:6px 10px;background:#232220;border:1px solid #3c3a36;border-radius:8px;min-width:0}
.slot b{width:34px;height:34px;border-radius:6px;background:#343436;border:1px solid var(--edge);display:inline-flex;align-items:center;justify-content:center;font-size:20px;flex-shrink:0;font-weight:400}
.slot span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px;color:var(--theme-text)}
.slot em{font-style:normal;font-size:13px;color:var(--sub);margin-left:auto;flex-shrink:0}
.rowline{padding:4px 0;border-bottom:1px solid #262628}
.picon{display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto;line-height:1}
.picon.s-s{width:32px;height:32px;font-size:24px}.picon.s-m{width:48px;height:48px;font-size:38px}.picon.s-l{width:64px;height:64px;font-size:50px}
@media (max-width:960px){
  .body{max-height:none}
  .row:has(> .basis-twoThirds),.row.wrap-narrow{flex-wrap:wrap}
  .basis-twoThirds,.basis-third{flex:1 1 100%}
  .grid{grid-template-columns:repeat(2,1fr) !important}
}
@media (max-width:600px){
  .grid{grid-template-columns:1fr !important}
}
@media (prefers-reduced-motion:reduce){
  button{transition:none}
  button:active:not(:disabled){transform:none}
}
</style></head><body>
<div class="win" id="app" style="--w:__WIDTH__px">
  <div class="bar"><span class="x">✕</span><h1>__TITLE__</h1><div class="mod">__MOD__</div></div>
  <div class="body" id="body"></div>
</div>
<script>
const WIN = __WINJSON__, STATE = __INIT__, PICK = __PICK__, DIFFS = __DIFFS__, DEFERS = __DEFERS__;
const PICT = { 2522: "🥕", 2158: "🍺", 2156: "🍷", 2130: "🥤", 2305: "🥩", 20362: "🔩", 2128: "🍲", 2536: "🌽", 20387: "🛡", 2401: "🩹", 26141: "🚪", 20384: "🔦", 2406: "💊", 2118: "🥛", 2167: "🍓", 2101: "🌾", 2102: "🍜", 2103: "🍑", 2104: "🥬", 2105: "🍦", 2106: "🍩", 2107: "🎃", 2108: "🍎", 2109: "🥚", 2110: "🥩", 2111: "🐟", 2112: "🥓", 2113: "🍗", 2114: "🦐", 2115: "🍱", 2116: "🥟", 2117: "🍖", 2119: "🌭", 2120: "🥫" };
const ITEM_NAMES = { 2101: "生态香米", 2102: "挂面", 2103: "黄桃罐头", 2104: "榨菜丝", 2105: "香草冰淇淋", 2106: "甜甜圈", 2522: "胡萝卜", 2107: "南瓜", 2108: "红富士苹果", 2109: "鸡蛋", 2118: "纯牛奶", 2536: "玉米", 2110: "冷冻牛排", 2111: "鲜鱼", 2112: "培根", 2113: "烤鸡腿", 2114: "鲜虾鱼板面", 2115: "午餐肉盖饭", 2116: "猪肉水饺", 2117: "酱大骨", 2119: "烤肠", 2120: "午餐肉罐头" };
const SAMPLE = { keep: 6, tier: 3, brk: 0, today: 1, next: 5, best: 9, cap_s: "+3", cap_m: "+3", cap_t: "+3", cap_v: "+3", depth: 10 };
const L = navigator.language.startsWith("zh") ? "zh" : "en";
const txt = t => (t && typeof t === "object") ? (t[L] ?? t.zh) : t;
const el = (tag, cls, css) => { const n = document.createElement(tag); if (cls) n.className = cls; if (css) n.style.cssText = css; return n; };
const STD_TONES = new Set(["normal", "muted", "good", "warn", "bad", "accent"]);
const STD_BGS = new Set(["none", "card", "sunken", "accent", "good", "warn", "bad"]);
const STD_BORDERS = new Set(["none", "line", "accent"]);
const pal = name => (WIN.palette && name && WIN.palette[name]) || null;
const tone = n => n && n.tone && STD_TONES.has(n.tone) ? "tn-" + n.tone : "";
function darken(hex, factor) {
  const m = /^#([0-9a-f]{6})$/i.exec(hex || "");
  if (!m) return null;
  const v = parseInt(m[1], 16);
  const c = [v >> 16, (v >> 8) & 255, v & 255].map(x => Math.max(0, Math.round(x * factor)).toString(16).padStart(2, "0"));
  return "#" + c.join("");
}
function applyTheme() {
  const b = document.getElementById("body");
  const th = WIN.theme || {};
  if (th.bg) { b.style.setProperty("--theme-bg", th.bg); b.style.setProperty("--sunken", darken(th.bg, 0.78) || "#111113"); }
  if (th.card) b.style.setProperty("--card", th.card);
  if (th.accent) { b.style.setProperty("--accent", th.accent); b.style.setProperty("--accent-bg", th.accent + "26"); }
  if (th.text) b.style.setProperty("--theme-text", th.text);
  if (th.textSub) b.style.setProperty("--sub", th.textSub);
}
function readBind(src, row) {
  if (!src) return undefined;
  if (src.bind === "row") return row ? row[src.name] : undefined;
  return src.bind === "win" ? STATE[src.name] : SAMPLE[src.name];
}
function cond(c, row) {
  if (!c) return true;
  const v = readBind(c, row);
  if (v === undefined || v === null) return false;
  return { has: v > 0, not: !(v > 0), eq: v === c.value, ne: v !== c.value, gte: v >= c.value, lte: v <= c.value }[c.op];
}
function fill(text, args, row) {
  return (args || []).reduce((s, a, i) => s.replaceAll("{" + i + "}", readBind(a, row) ?? "—"), text);
}
function render(node, parent, depth, row) {
  if (!cond(node.visibleIf, row)) return;
  let n, cls = "", css = "";
  switch (node.type) {
    case "column": case "row":
      cls = node.type === "row" ? "row" : "col"; break;
    case "scroll":
      cls = "col scroll h-" + (node.maxHeight || "m"); break;
    case "grid":
      cls = "grid"; css = `grid-template-columns:repeat(${node.cols ?? 2},1fr)`; break;
    case "tabs": return tabs(node, parent, depth);
    case "list": {
      const box = el("div", "col gap-s");
      const items = STATE[node.name] || [];
      items.forEach(r => (node.template || []).forEach(tpl => render(tpl, box, depth + 1, r)));
      parent.appendChild(box);
      return;
    }
    case "itemSlot": {
      const itemId = node.itemBind ? readBind(node.itemBind, row) : node.item;
      const cnt = node.countBind ? readBind(node.countBind, row) : node.count;
      const slot = el("div", "slot" + (node.basis ? " basis-" + node.basis : ""));
      const ic = el("b"); ic.textContent = PICT[itemId] ?? "📦";
      const nm = el("span"); nm.textContent = ITEM_NAMES[itemId] ?? ("物品 #" + itemId);
      slot.appendChild(ic); slot.appendChild(nm);
      if (cnt !== undefined && cnt !== null) { const em = el("em"); em.textContent = "×" + cnt; slot.appendChild(em); }
      parent.appendChild(slot);
      return;
    }
    case "text":
      cls = "text " + (node.style === "title" ? "s-l w-bold" : node.style === "caption" ? "s-s tn-muted" : "s-m");
      css = ""; break;
    case "badge": cls = "badge " + tone(node); break;
    case "button": n = document.createElement("button"); break;
    case "spacer": cls = "spacer" + (node.size ? " sz-" + node.size : ""); break;
    case "icon":
      n = el("span", "picon s-" + (node.size || "m")); n.textContent = PICT[node.item] ?? "□";
      if (node.tip) n.title = txt(node.tip);
      parent.appendChild(n); return;
    case "divider": cls = "divider"; break;
    default:
      parent.appendChild(el("div", "ph")).textContent = "（" + node.type + " 组件的示意位）"; return;
  }
  if (!n) n = el("div", cls, css);
  if (node.gap) n.classList.add("gap-" + node.gap); else if (node.type !== "spacer") n.style.gap ||= "16px";
  if (node.align && (node.type === "column" || node.type === "row")) n.classList.add("al-" + node.align);
  if (node.wrap) n.style.flexWrap = "wrap";
  if (node.pad) n.classList.add("pad-" + node.pad);
  if (node.bg) {
    if (STD_BGS.has(node.bg)) n.classList.add("bg-" + node.bg);
    else if (pal(node.bg)) n.style.backgroundColor = pal(node.bg);
  }
  if (node.border) {
    if (STD_BORDERS.has(node.border)) n.classList.add("b-" + node.border);
    else if (pal(node.border)) n.style.border = "1px solid " + pal(node.border);
  }
  if (node.radius) n.classList.add("r-" + node.radius);
  if (node.basis) n.classList.add("basis-" + node.basis);
  if (node.tip) n.title = txt(node.tip);
  const pc = pal(node.tone);
  if (node.type === "text") {
    if (node.size) n.classList.add("s-" + node.size);
    if (node.weight) n.classList.add("w-bold");
    if (node.tone) { if (tone(node)) n.classList.add(tone(node)); else if (pc) n.style.color = pc; }
    if (node.align) n.classList.add("t-" + node.align);
    n.textContent = node.textBind ? (STATE[node.textBind.name] ?? "—") : fill(txt(node.text), node.args, row);
  }
  if (node.type === "badge") {
    n.textContent = txt(node.text);
    if (pc) { n.style.color = pc; n.style.backgroundColor = pc + "26"; }
  }
  if (node.type === "button") {
    n.textContent = txt(node.text);
    if (node.tone) {
      if (tone(node)) n.classList.add(tone(node));
      else if (pc) { n.style.backgroundColor = pc; n.style.borderColor = pc; }
    }
    n.disabled = !cond(node.enabledIf, row);
    n.onclick = () => click(node);
  }
  if (node.type === "row" && !node.wrap && node.children && node.children.some(c => c.type === "spacer")) {
    n.classList.add("wrap-narrow");
  }
  parent.appendChild(n);
  (node.children || []).forEach(c => render(c, n, depth + 1, row));
}
function tabs(node, parent) {
  const on = node.tabs.findIndex(t => t.__on);
  const bar = el("div", "tabs");
  node.tabs.forEach((t, i) => {
    const b = el("button", "tab" + (i === (on < 0 ? 0 : on) ? " on" : ""));
    b.textContent = txt(t.title);
    b.onclick = () => { node.tabs.forEach(x => delete x.__on); t.__on = true; draw(); };
    bar.appendChild(b);
  });
  parent.appendChild(bar);
  const page = el("div", "col gap-m");
  parent.appendChild(page);
  (node.tabs[on < 0 ? 0 : on].children || []).forEach(c => render(c, page, 2));
}
function click(node) {
  const m = /^pick_(\w+)$/.exec(node.id || "");
  if (m) {
    const idx = PICK.indexOf(m[1]);
    if (idx >= 0) {
      STATE.pick = idx + 1;
      STATE.diff = DIFFS[idx];
      STATE.defer = DEFERS[idx];
      draw();
    }
    return;
  }
  if (/^sel_(\w+)$/.test(node.id || "")) return;
  if (node.action && node.action.do !== "script") document.getElementById("body").appendChild(el("div", "ph")).textContent = "动作：" + node.action.do;
}
function draw() {
  applyTheme();
  const body = document.getElementById("body");
  body.innerHTML = "";
  const root = el("div", "col gap-m");
  body.appendChild(root);
  render(WIN.root, root, 1);
}
draw();
</script></body></html>
"""

WIDTHS = {"s": 480, "m": 720, "l": 960, "xl": 1200}
DEFER_KEYS = {"goout", "nomidnight"}


def windows():
    merged = {}
    for path in sorted(DATA.glob("*.json")):
        for window in json.loads(path.read_text(encoding="utf-8-sig")).get("windows", []):
            merged[window["key"]] = window
    return merged


def pack_pairs(items):
    rows = []
    for i in range(0, len(items), 2):
        a = items[i]
        b = items[i + 1] if i + 1 < len(items) else None
        row = {"item": a[0], "count": a[1], "has2": 1 if b else 0}
        if b:
            row["item2"], row["count2"] = b[0], b[1]
        rows.append(row)
    return rows


PANEL_INIT = {
    "st": 2, "live": 1, "can_sign": 0, "ck": 1,
    "tier": 2, "bt": 1, "keep": 4, "brk": 0, "today": 1, "next": 2, "best": 9,
    "cap_s": "+0", "cap_m": "+0", "cap_t": "+0", "cap_v": "+0",
    "p1": 10, "p2": 10, "p3": 0, "p4": 0, "mats": 1, "m_c": 2, "m_m": 0, "gain": 0, "capg": 0,
    "h1": -5, "h2": 0, "h3": 0, "capl": 1, "again": 3,
    "qr": 1, "list_mode": 1, "ban_mode": 1, "drink_mode": 0, "done": -1, "empty": 0,
    "cnt_a": 12, "cnt_b": 10, "more_a": 0, "more_b": 0,
    "allowed": pack_pairs([
        (2101, 1), (2102, 3), (2103, 1), (2104, 1), (2105, 1), (2106, 1),
        (2522, 1), (2107, 1), (2108, 4), (2109, 6), (2118, 2), (2536, 3),
    ]),
    "banned": pack_pairs([
        (2110, 2), (2111, 1), (2112, 3), (2113, 1), (2114, 2),
        (2115, 1), (2116, 4), (2117, 1), (2119, 2), (2120, 3),
    ]),
    "log_cnt": 4,
    "log": [
        {"day": 4, "k": 1, "n": 4, "tiered": 0, "has_item": 0, "item_name": ""},
        {"day": 3, "k": 3, "n": 2, "tiered": 1, "has_item": 0, "item_name": ""},
        {"day": 2, "k": 2, "n": 1, "tiered": 1, "has_item": 1, "item_name": "面包"},
        {"day": 1, "k": 1, "n": 1, "tiered": 0, "has_item": 0, "item_name": ""},
    ],
}


def main(keys):
    mod = json.loads((ROOT / "mods" / "challenge_pact" / "mod.json").read_text(encoding="utf-8-sig"))
    by_key = windows()
    source = CONTRACTS.read_text(encoding="utf-8-sig")
    rules = re.findall(r'\{ "([a-z_]+)", "[a-z]+", (\d), "(?:eod|instant)"', source)
    order = [key for key, _ in rules]
    diffs = [int(diff) for _, diff in rules]
    defers = [1 if key in DEFER_KEYS else 0 for key in order]
    default_idx = order.index("teetotal")
    OUT.mkdir(parents=True, exist_ok=True)
    for key in keys or sorted(by_key):
        window = by_key[key]
        if key == "pact_sign":
            init = {"pick": default_idx + 1, "diff": diffs[default_idx], "defer": defers[default_idx]}
        elif key == "pact_panel":
            init = PANEL_INIT
        else:
            init = {}
        page = (PAGE.replace("__TITLE__", window["title"]["zh"]).replace("__MOD__", "Mod · " + mod["name"]["zh"])
                .replace("__WIDTH__", str(WIDTHS.get(window.get("size", "m")) if window.get("mode") != "widget" else 320))
                .replace("__WINJSON__", json.dumps(window, ensure_ascii=False)).replace("__INIT__", json.dumps(init))
                .replace("__PICK__", json.dumps(order)).replace("__DIFFS__", json.dumps(diffs))
                .replace("__DEFERS__", json.dumps(defers)))
        (OUT / f"{key}.html").write_text(page, encoding="utf-8", newline="\n")
        print(OUT / f"{key}.html")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main(sys.argv[1:]))
