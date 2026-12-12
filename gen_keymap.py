#!/usr/bin/env python3
"""トラボ付き OM（torabo-tsuki OM）の ZMK キーマップをキー配列どおりの SVG にする（外部ライブラリなし）。

    python3 gen_keymap.py <zmk-keyboard-torabo-tsuki-lp のディレクトリ> <出力ディレクトリ>

- キーマップ: config/keymap.keymap
- 物理配列: トラボ付き OM の格子配列（17mm ピッチ、ずらし・回転なし）。grid_layout() に書く
  キーマップの 44 か所は 左 5・5・6・6、右 5・5・6・6（右の最下段の内側から 3〜5 列目はトラックボール）
- 出力: keymap.svg（全レイヤー）、layer-<n>.svg（レイヤーごと）、index.html
"""

import html
import math
import os
import re
import sys

REPO, OUT = sys.argv[1], sys.argv[2]
KEYMAP = os.path.join(REPO, "config", "keymap.keymap")
LAYOUT = os.path.join(REPO, "boards", "shields", "torabo_tsuki_lp", "torabo_tsuki_lp_layouts.dtsi")
LAYOUT_NAME = "physical_layout_s"
BALL_POS = (40, 41, 42)  # 右手の最下段で &none のまま。トラックボールの位置として描く

LAYER_TITLE = {
    "default_layer": "0: 基本",
    "ARROW_FN": "1: ARROW_FN（矢印・F キー）",
    "SYMBOL": "2: SYMBOL（記号）",
    "NUM_FN": "3: NUM_FN（数字）",
    "MOUSE": "4: MOUSE（ボールを動かすと自動で入る）",
    "SCROLL": "5: SCROLL（ボールでスクロール）",
    "BLUETOOTH": "6: BLUETOOTH",
    "ALT_LAYER": "7: ALT_LAYER（Alt を押したまま）",
}
LAYER_SHORT = ["基本", "ARROW", "SYMBOL", "NUM", "MOUSE", "SCROLL", "BT", "ALT"]

KEYNAME = {
    "SPACE": "Space", "ENTER": "Enter", "RETURN": "Enter", "BACKSPACE": "BS", "BSPC": "BS", "DEL": "Del",
    "DELETE": "Del", "ESCAPE": "Esc", "ESC": "Esc", "TAB": "Tab", "MINUS": "-", "EQUAL": "=", "SLASH": "/",
    "COMMA": ",", "DOT": ".", "PERIOD": ".", "SEMICOLON": ";", "SEMI": ";", "SINGLE_QUOTE": "'", "SQT": "'",
    "GRAVE": "`", "BACKSLASH": "\\", "LEFT_BRACKET": "[", "RIGHT_BRACKET": "]", "LEFT_BRACE": "{",
    "RIGHT_BRACE": "}", "LEFT_PARENTHESIS": "(", "RIGHT_PARENTHESIS": ")", "LESS_THAN": "<",
    "GREATER_THAN": ">", "EXCLAMATION": "!", "AT_SIGN": "@", "HASH": "#", "DOLLAR": "$", "PERCENT": "%",
    "CARET": "^", "AMPERSAND": "&", "ASTERISK": "*", "LEFT_ARROW": "←", "RIGHT_ARROW": "→",
    "UP_ARROW": "↑", "DOWN_ARROW": "↓", "UP": "↑", "DOWN": "↓", "LEFT": "←", "RIGHT": "→", "HOME": "Home",
    "END": "End", "PAGE_UP": "PgUp", "PAGE_DOWN": "PgDn", "LANG1": "かな", "LANG2": "英数",
    "LEFT_CONTROL": "Ctrl", "LCTRL": "Ctrl", "RIGHT_CONTROL": "Ctrl", "LEFT_SHIFT": "Shift",
    "RIGHT_SHIFT": "Shift", "LSHIFT": "Shift", "LEFT_ALT": "Alt", "LALT": "Alt", "LEFT_GUI": "Cmd",
    "LEFT_WIN": "Cmd", "LEFT_COMMAND": "Cmd", "LGUI": "Cmd", "RIGHT_GUI": "Cmd",
}
MODFN = {"LC": "Ctrl", "LS": "Shift", "LA": "Alt", "LG": "Cmd", "RC": "Ctrl", "RS": "Shift", "RA": "Alt", "RG": "Cmd"}
MOUSE = {"MB1": "左クリック", "MB2": "右クリック", "MB3": "中クリック", "MB4": "戻る", "MB5": "進む"}


def keyname(code):
    code = code.strip()
    m = re.fullmatch(r"([LR][CSAG])\((.*)\)", code)
    if m:
        inner = keyname(m.group(2))
        return f"{MODFN[m.group(1)]}+{inner}"
    m = re.fullmatch(r"(?:N|NUMBER_)(\d)", code)
    if m:
        return m.group(1)
    if re.fullmatch(r"F\d{1,2}", code):
        return code
    if code in KEYNAME:
        return KEYNAME[code]
    return code


def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"//[^\n]*", "", s)


GAP_U = 2.4  # 左右のあいだ（キーの幅を 1 とする）


def grid_layout():
    """トラボ付き OM のキーの位置（キーマップの順）。左は列 0 = 小指側、右は列 0 = 内側"""
    keys = []

    def k(x, y):
        keys.append(dict(w=100, h=100, x=x * 100, y=y * 100, rot=0.0, rx=0, ry=0))

    for row, n in enumerate((5, 5, 6, 6)):
        for c in range(n):
            k(c, row)
        for c in range(6 - n, 6):
            k(6 + GAP_U + c, row)
    return keys


def parse_layout():
    s = strip_comments(open(LAYOUT, encoding="utf-8").read())
    body = re.search(LAYOUT_NAME + r"\s*:\s*\w+\s*\{(.*?)\};", s, re.S).group(1)
    keys = []
    for m in re.finditer(r"<&key_physical_attrs([^>]*)>", body):
        nums = [int(x) for x in re.findall(r"\(?-?\d+\)?", m.group(1)) for x in [x.strip("()")]]
        w, h, x, y, rot, rx, ry = nums
        keys.append(dict(w=w, h=h, x=x, y=y, rot=rot / 100.0, rx=rx, ry=ry))
    return keys


def parse_keymap():
    s = strip_comments(open(KEYMAP, encoding="utf-8").read())
    km = s[s.index("compatible = \"zmk,keymap\""):]
    layers = []
    for m in re.finditer(r"(\w+)\s*\{\s*bindings\s*=\s*<(.*?)>\s*;", km, re.S):
        toks = re.split(r"\s*&", " " + m.group(2).strip())
        binds = [t.split() for t in toks if t.strip()]
        layers.append((m.group(1), binds))
    combos = []
    cb = s[s.index("zmk,combos"):s.index("macros")]
    for m in re.finditer(r"(\w+)\s*\{\s*bindings\s*=\s*<&([^>]*)>;\s*key-positions\s*=\s*<([^>]*)>;", cb, re.S):
        combos.append((m.group(1), m.group(2).split(), [int(x) for x in m.group(3).split()]))
    return layers, combos


def label(b):
    """(tap, hold, kind) を返す。kind: normal / trans / none / layer / special"""
    name, args = b[0], b[1:]
    if name == "trans":
        return "▽", "", "trans"
    if name == "none":
        return "", "", "none"
    if name == "kp":
        return keyname(" ".join(args)), "", "normal"
    if name in ("mt", "mt_qt"):
        hold = keyname(args[0])
        return keyname(args[1]), hold + ("（連打可）" if name == "mt_qt" else ""), "normal"
    if name == "lt":
        return keyname(args[1]), "▸" + LAYER_SHORT[int(args[0])], "layer"
    if name == "alt_lt":
        return keyname(args[1]), "Alt+▸" + LAYER_SHORT[int(args[0])], "layer"
    if name == "mo":
        return "▸" + LAYER_SHORT[int(args[0])], "", "layer"
    if name == "mkp":
        return MOUSE.get(args[0], args[0]), "", "special"
    if name == "bt":
        if args[0] == "BT_SEL":
            return f"BT {args[1]}", "接続先", "special"
        return {"BT_CLR": "BT 解除", "BT_CLR_ALL": "BT 全解除"}.get(args[0], args[0]), "", "special"
    if name == "bootloader":
        return "Boot", "書き込み", "special"
    if name == "bat_led":
        return "電池", "LED で表示", "special"
    if name == "m_c_pgup":
        return "Ctrl+PgUp", "", "normal"
    if name == "m_c_pgdn":
        return "Ctrl+PgDn", "", "normal"
    if name == "tog_ls_on":
        return "配列切替 ON", "", "special"
    if name == "tog_ls_off":
        return "配列切替 OFF", "", "special"
    return "&" + " ".join(b), "", "special"


U = 0.56  # 1u（100）を何 px にするか
PAD = 18
COL = {
    "normal": ("#ffffff", "#1f2937"), "trans": ("#f3f4f6", "#c0c4cc"), "none": ("#f9fafb", "#000"),
    "layer": ("#e0ecff", "#1e3a8a"), "special": ("#fff4d6", "#7c4a03"), "held": ("#1f2937", "#ffffff"),
}


def esc(t):
    return html.escape(t, quote=True)


def fit(text, base, maxw):
    """文字数から字の大きさを決める（全角は 1、半角は 0.6 と数える）"""
    w = sum(1.0 if ord(c) > 0x2000 else 0.6 for c in text) or 1
    return min(base, maxw / w)


def bounds(keys):
    xs, ys = [], []
    for k in keys:
        a = math.radians(k["rot"])
        for dx, dy in ((0, 0), (k["w"], 0), (0, k["h"]), (k["w"], k["h"])):
            px, py = k["x"] + dx - k["rx"], k["y"] + dy - k["ry"]
            if k["rot"]:
                px, py = px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)
                px, py = px + k["rx"], py + k["ry"]
            else:
                px, py = k["x"] + dx, k["y"] + dy
            xs.append(px)
            ys.append(py)
    return min(xs), min(ys), max(xs), max(ys)


def key_center(k):
    cx, cy = k["x"] + k["w"] / 2, k["y"] + k["h"] / 2
    if k["rot"]:
        a = math.radians(k["rot"])
        px, py = cx - k["rx"], cy - k["ry"]
        cx, cy = px * math.cos(a) - py * math.sin(a) + k["rx"], px * math.sin(a) + py * math.cos(a) + k["ry"]
    return cx, cy


def layer_svg_group(keys, binds, held, ox, oy, title, combos=None):
    out = [f'<g transform="translate({ox:.1f},{oy:.1f})">']
    if title:
        out.append(f'<text x="0" y="-10" class="lt">{esc(title)}</text>')
    x0, y0, _, _ = bounds(keys)
    for i, (k, b) in enumerate(zip(keys, binds)):
        if i in BALL_POS:
            continue
        tap, hold, kind = label(b)
        if i in held:
            kind = "held"
        fill, ink = COL[kind]
        x, y = (k["x"] - x0) * U, (k["y"] - y0) * U
        w, h = k["w"] * U, k["h"] * U
        rx, ry = (k["rx"] - x0) * U, (k["ry"] - y0) * U
        tr = f' transform="rotate({k["rot"]:.1f} {rx:.1f} {ry:.1f})"' if k["rot"] else ""
        out.append(f"<g{tr}>")
        stroke = "#d1d5db" if kind in ("trans", "none") else "#9ca3af"
        out.append(f'<rect x="{x+2:.1f}" y="{y+2:.1f}" width="{w-4:.1f}" height="{h-4:.1f}" rx="6" '
                   f'fill="{fill}" stroke="{stroke}"/>')
        cx = x + w / 2
        if kind == "held":
            tap, hold = "押している", ""
        if tap:
            fs = fit(tap, 15 if not hold else 14, w - 10)
            ty = y + h / 2 + (fs * 0.35 if not hold else -2)
            out.append(f'<text x="{cx:.1f}" y="{ty:.1f}" font-size="{fs:.1f}" fill="{ink}" '
                       f'text-anchor="middle" font-weight="600">{esc(tap)}</text>')
        if hold:
            fs = fit(hold, 9.5, w - 8)
            col = "#2563eb" if kind == "layer" else "#6b7280"
            out.append(f'<text x="{cx:.1f}" y="{y+h-9:.1f}" font-size="{fs:.1f}" fill="{col}" '
                       f'text-anchor="middle">{esc(hold)}</text>')
        out.append("</g>")
    # トラックボール
    cs = [key_center(keys[i]) for i in BALL_POS]
    bx = (sum(c[0] for c in cs) / len(cs) - x0) * U
    by = (sum(c[1] for c in cs) / len(cs) - y0) * U
    out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{0.47*100*U:.1f}" fill="#c0392b" stroke="#7f1d1d"/>')
    out.append(f'<text x="{bx:.1f}" y="{by+4:.1f}" font-size="8" fill="#fff" text-anchor="middle">ボール</text>')
    # コンボ（2 キーの中間に札を置く）
    for name, bind, pos in combos or []:
        if bind[0].startswith("tog_ls"):
            continue
        cs = [key_center(keys[p]) for p in pos]
        mx = (sum(c[0] for c in cs) / len(cs) - x0) * U
        my = (sum(c[1] for c in cs) / len(cs) - y0) * U
        t, _, _ = label(bind)
        fs = fit(t, 10.5, 60)
        bw = max(22, sum(1.0 if ord(c) > 0x2000 else 0.62 for c in t) * fs + 10)
        out.append(f'<rect x="{mx-bw/2:.1f}" y="{my-9:.1f}" width="{bw:.1f}" height="18" rx="9" '
                   f'fill="#16a34a" opacity="0.92"/>')
        out.append(f'<text x="{mx:.1f}" y="{my+3.8:.1f}" font-size="{fs:.1f}" fill="#fff" '
                   f'text-anchor="middle" font-weight="700">{esc(t)}</text>')
    out.append("</g>")
    return "\n".join(out)


STYLE = """<style>
text { font-family: -apple-system, "Hiragino Sans", "Hiragino Kaku Gothic ProN", "Noto Sans JP", "Segoe UI", sans-serif; }
.lt { font-size: 17px; font-weight: 700; fill: #111827; }
</style>"""


def main():
    keys = grid_layout()
    layers, combos = parse_keymap()
    for name, binds in layers:
        assert len(binds) == len(keys), (name, len(binds), len(keys))
    # レイヤー n を押しているキー（基本レイヤーで &lt n / &alt_lt n の位置）
    held = {}
    for i, b in enumerate(layers[0][1]):
        if b[0] in ("lt", "alt_lt", "mo"):
            held.setdefault(int(b[1]), set()).add(i)
    x0, y0, x1, y1 = bounds(keys)
    W, H = (x1 - x0) * U, (y1 - y0) * U
    os.makedirs(OUT, exist_ok=True)
    groups = []
    gap = 54
    for n, (name, binds) in enumerate(layers):
        title = LAYER_TITLE.get(name, f"{n}: {name}")
        g = layer_svg_group(keys, binds, held.get(n, set()), PAD, PAD, "", combos if n == 0 else None)
        one = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W+2*PAD:.0f}" height="{H+2*PAD:.0f}" '
               f'viewBox="0 0 {W+2*PAD:.0f} {H+2*PAD:.0f}">{STYLE}{g}</svg>')
        open(os.path.join(OUT, f"layer-{n}.svg"), "w", encoding="utf-8").write(one)
        groups.append(layer_svg_group(keys, binds, held.get(n, set()), PAD, PAD + 26 + n * (H + gap), title,
                                      combos if n == 0 else None))
    TH = PAD * 2 + 26 + len(layers) * (H + gap) - gap
    allsvg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W+2*PAD:.0f}" height="{TH:.0f}" '
              f'viewBox="0 0 {W+2*PAD:.0f} {TH:.0f}">{STYLE}<rect width="100%" height="100%" fill="#fff"/>'
              + "\n".join(groups) + "</svg>")
    open(os.path.join(OUT, "keymap.svg"), "w", encoding="utf-8").write(allsvg)
    write_index(layers, combos, round(W + 2 * PAD), round(H + 2 * PAD))
    print(f"keys {len(keys)}, layers {len(layers)}, combos {len(combos)} -> {OUT}")


LAYER_NOTE = {
    "default_layer": "普段の入力。長押しのあるキーは、タップと長押しで役割が変わる",
    "ARROW_FN": "- を長押しして入る",
    "SYMBOL": "Space を長押しして入る",
    "NUM_FN": "Enter を長押しして入る",
    "MOUSE": "トラックボールを動かすと自動で入り、止めると戻る",
    "SCROLL": "P を長押しして入る。この間はボールでスクロールする",
    "BLUETOOTH": "Esc を長押しして入る。接続先の切り替えと書き込みモード",
    "ALT_LAYER": "英数を長押しして入る。Alt を押したままになるので、Tab でウィンドウを切り替えられる",
}


def git_info():
    import subprocess
    try:
        c = subprocess.check_output(["git", "-C", REPO, "rev-parse", "--short", "HEAD"], text=True).strip()
        d = subprocess.check_output(["git", "-C", REPO, "log", "-1", "--format=%cd", "--date=format:%Y-%m-%d"],
                                    text=True).strip()
        return c, d
    except Exception:
        return "?", "?"


def write_index(layers, combos, iw, ih):
    commit, date = git_info()
    v = commit
    tabs = "".join(f'<a href="#layer-{n}"><span class="num">{n}</span>{esc(LAYER_SHORT[n])}</a>'
                   for n in range(len(layers)))
    cards = []
    for n, (name, _) in enumerate(layers):
        t = LAYER_TITLE.get(name, f"{n}: {name}").split(": ", 1)[-1]
        cards.append(f'''<section class="layer" id="layer-{n}">
  <header class="layer-head">
    <span class="badge">{n}</span>
    <div><h3>{esc(t)}</h3><p>{esc(LAYER_NOTE.get(name, ""))}</p></div>
  </header>
  <div class="plate"><img src="layer-{n}.svg?v={v}" alt="レイヤー {n}: {esc(t)}" loading="lazy" width="{iw}" height="{ih}"></div>
</section>''')
    combo_rows = "".join(
        f"<tr><td>{' + '.join(esc(label(layers[0][1][p])[0] or '?') for p in pos)}</td><td>{esc(label(bind)[0])}</td></tr>"
        for _, bind, pos in combos)
    page = f'''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>トラボ付き OM キーマップ</title>
<link rel="stylesheet" href="style.css?v={v}">
</head>
<body>
<header class="site-head">
  <div class="wrap">
    <h1>トラボ付き OM <span>キーマップ</span></h1>
    <nav class="tabs" aria-label="レイヤー">{tabs}</nav>
  </div>
</header>

<main class="wrap">
  <p class="lead">ZMK の <code>config/keymap.keymap</code> から生成した、いまのキーマップ。キーの位置はトラボ付き OM の格子配列（左 22 キー・右 19 キー＋トラックボール）。</p>

  <section class="info">
    <div class="box">
      <h2>見方</h2>
      <ul class="legend">
        <li><span class="k">A<small>Ctrl</small></span>大きい字はタップ、下の小さい字は長押し</li>
        <li><span class="k k-layer">Space<small>▸SYMBOL</small></span>長押しでレイヤーを切り替える</li>
        <li><span class="k k-held">押している</span>そのレイヤーに入るために押さえているキー</li>
        <li><span class="k k-trans">▽</span>下のレイヤーと同じ（透過）</li>
        <li><span class="k k-special">電池</span>キー入力以外の機能</li>
        <li><span class="pill">Tab</span>コンボ（両側の 2 キーを同時に押す）</li>
      </ul>
    </div>
    <div class="box">
      <h2>コンボ</h2>
      <table class="combos"><thead><tr><th>同時に押すキー</th><th>入力</th></tr></thead><tbody>{combo_rows}</tbody></table>
    </div>
    <div class="box wide">
      <h2>補足</h2>
      <ul class="notes">
        <li>Z の長押しは Shift。タップした直後にもう一度長押しすると Z をリピートする（F の長押しの Ctrl と合わせて Ctrl+Z を連打できる）</li>
        <li>「電池」キーは電池残量を LED の点滅回数（1〜5 回）で知らせる</li>
        <li>GUI キーは Cmd、LANG1・LANG2 は かな・英数 と書いている（Mac の表記）</li>
      </ul>
    </div>
  </section>

  <h2 class="section-title">レイヤー</h2>
  {"".join(cards)}
</main>

<footer class="site-foot">
  <div class="wrap">
    <p>生成元: <a href="https://github.com/msk-1/zmk-keyboard-torabo-tsuki-lp/blob/main/config/keymap.keymap">config/keymap.keymap</a>（コミット {esc(commit)}、{esc(date)}）</p>
    <p>全レイヤーを 1 枚で: <a href="keymap.png?v={v}">PNG</a> ・ <a href="keymap.svg?v={v}">SVG</a></p>
  </div>
</footer>
</body>
</html>
'''
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)


if __name__ == "__main__":
    main()
