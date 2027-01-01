import ctypes
import gc
import json
import os
import re
import threading
import tkinter as tk
import urllib.request

user32 = ctypes.windll.user32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

VERSION = 17
UPDATE_URL = "https://raw.githubusercontent.com/m8142839-rgb/mahdi-crosshair/main/mahdi_crosshair.py"
UPDATE_FILE = os.path.join(os.getenv("APPDATA", "."), "MahdiCrosshair_update.py")


def version_of(code):
    found = re.search(r"^VERSION = (\d+)", code, re.M)
    return int(found[1]) if found else 0


# start the downloaded update if it is newer than this file
try:
    with open(UPDATE_FILE, encoding="utf-8") as f:
        new_code = f.read()
except OSError:
    new_code = ""
if version_of(new_code) > VERSION:
    try:
        exec(compile(new_code, UPDATE_FILE, "exec"), {"__name__": "__main__"})
    except Exception:
        os.remove(UPDATE_FILE)  # broken update: go back next time
        raise
    raise SystemExit

try:
    import webview
except ImportError:
    user32.MessageBoxW(0, "Version 10 needs a new build. Run build_exe.bat once.", "Mahdi Crosshair", 0)
    if os.path.exists(UPDATE_FILE):
        os.remove(UPDATE_FILE)
    raise SystemExit

TRANSPARENT = "#010101"
SIZE = 300
C = SIZE // 2
COLORS = ["#ffffff", "#00ff00", "#7fff00", "#dfff00",
          "#ffff00", "#00ffff", "#ff00ff", "#ff0000"]

MY_CODE = "0;s;1;P;c;5;h;0;m;1;0l;4;0o;2;0a;1;0f;0;1b;0;S;c;4;o;1"
PRESETS = [MY_CODE] + ["0;P;" + p + ";1b;0" for p in (
    "c;1;0l;6;0o;3", "c;7;0l;5;0o;4", "c;5;0t;5;0l;4;0o;3", "c;6;0l;6;0o;3",
    "c;0;0t;4;0l;7;0o;2", "c;0;0l;8;0o;3;0t;1", "c;7;0l;4;0o;0", "c;0;0l;4;0o;0",
    "c;4;d;1;z;4;0b;0", "c;7;d;1;z;6;0b;0", "c;1;0l;3;0o;2;d;1", "c;5;0l;2;0o;2;0t;4",
    "c;0;h;0;d;1;0l;5;0o;5", "c;2;0l;10;0o;5", "c;5;d;1;0l;4;0o;3")]


# more crosshairs: 11 shapes in 8 colors, up to 100 in total
PRESETS += [f"0;P;c;{c};h;{c % 2};0l;{l};0o;{o};0t;{t};d;{d};z;{3 if l else 4};1b;0"
            for l, o, t, d in ((4, 3, 2, 0), (7, 2, 2, 0), (3, 1, 2, 0), (5, 2, 1, 0),
                               (4, 4, 4, 0), (8, 5, 2, 0), (2, 3, 2, 1), (6, 0, 2, 0),
                               (0, 0, 2, 1), (10, 3, 1, 0), (5, 5, 3, 0))
            for c in (1, 5, 7, 0, 4, 6, 2, 3)]
# new shapes, right after your crosshair
PRESETS[1:1] = [f"0;P;sh;{shape};c;{c};u;8B5CF6FF;h;0;0l;{size};0t;2;d;{dot}"
                for shape, size, dot in (("brackets", 10, 1), ("chevron", 9, 0),
                                         ("ring", 9, 1), ("square", 7, 0))
                for c in (5, 8, 1, 0)]
del PRESETS[100:]


def read_code(code):
    parts = code.strip().split(";")
    data, section, i = {}, "", 1  # parts[0] is the version
    while i < len(parts):
        if parts[i] in ("P", "A", "S"):
            section, i = parts[i], i + 1
            continue
        if section == "P" and i + 1 < len(parts):
            data[parts[i]] = parts[i + 1]
        i += 2
    if "P" in parts:
        data["P"] = "1"
    return data


def draw_cross(cv, cx, cy, data):
    def num(key, default):
        try:
            return int(float(data.get(key, default)))
        except ValueError:
            return default

    def rect(x1, y1, x2, y2):
        if x2 <= x1 or y2 <= y1:
            return
        if border:
            cv.create_rectangle(x1 - border, y1 - border, x2 + border, y2 + border,
                                fill="#000000", width=0)
        cv.create_rectangle(x1, y1, x2, y2, fill=col, width=0)

    index = num("c", 0)
    col = COLORS[index] if 0 <= index < len(COLORS) else "#" + data.get("u", "FFFFFF")[:6]
    border = num("t", 1) if num("h", 1) else 0
    shape = data.get("sh")
    r, w = num("0l", 9), max(1, num("0t", 2))
    if shape in ("brackets", "square"):
        arm = r // 2 if shape == "brackets" else r
        for side in (-1, 1):
            edge = cx + side * r
            rect(min(edge, edge - side * w), cy - r, max(edge, edge - side * w), cy + r)
            left, right_ = sorted((edge, edge - side * arm))
            rect(left, cy - r, right_, cy - r + w)
            rect(left, cy + r - w, right_, cy + r)
    elif shape == "chevron":
        low, high = cy + r // 2, cy - r // 2
        cv.create_polygon(cx - r, low, cx, high, cx + r, low, cx + r, low + w + 1,
                          cx, high + w + 1, cx - r, low + w + 1, fill=col, outline="")
    elif shape == "ring":
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col, width=w, tags="stroke")
        a, b = cx - w // 2, cy - w // 2
        rect(cx + r - 3, b, cx + r + 4, b + w)
        rect(cx - r - 4, b, cx - r + 3, b + w)
        rect(a, cy + r - 3, a + w, cy + r + 4)
        rect(a, cy - r - 4, a + w, cy - r + 3)
    for n, length, offset in (() if shape else (("0", 6, 3), ("1", 2, 10))):
        if not num(n + "b", 1):
            continue
        l = num(n + "l", length)
        v = num(n + "v", l) if num(n + "g", 0) else l
        o = num(n + "o", offset)
        t = num(n + "t", 2)
        x, y = cx - t // 2, cy - t // 2
        rect(cx + o, y, cx + o + l, y + t)
        rect(cx - o - l, y, cx - o, y + t)
        rect(x, cy + o, x + t, cy + o + v)
        rect(x, cy - o - v, x + t, cy - o)
    if num("d", 0):
        z = num("z", 2)
        rect(cx - z // 2, cy - z // 2, cx - z // 2 + z, cy - z // 2 + z)


class Recorder(list):
    """Records what draw_cross draws, so the HTML menu shows the same shapes."""

    def create_rectangle(self, x1, y1, x2, y2, fill, **kw):
        self.append(["r", x1, y1, x2 - x1, y2 - y1, fill])

    def create_polygon(self, *points, fill, **kw):
        self.append(["p", " ".join(map(str, points)), fill])

    def create_oval(self, x1, y1, x2, y2, outline, width, **kw):
        self.append(["o", (x1 + x2) / 2, (y1 + y2) / 2, (x2 - x1) / 2, width, outline])


def prims(data):
    shapes = Recorder()
    draw_cross(shapes, 0, 0, data)
    return list(shapes)


def tile(code):
    data = read_code(code)
    return {"code": code, "prims": prims(data), "color": data.get("c", "0")}


SAVE_FILE = os.path.join(os.getenv("APPDATA", "."), "MahdiCrosshair.json")
S = {"data": read_code(MY_CODE), "show": True, "opacity": 100, "x": 0, "y": 0,
     "theme": "dark", "fav": [], "image": None, "rev": 1, "quit": False}
window = None
LINKS = {"Discord": "", "Instagram": ""}  # put your links between the quotes


def code_text():
    return ";".join(["0", "P"] + [x for k, v in S["data"].items() if k != "P" for x in (k, v)])


def use(code):
    S["data"], S["image"] = read_code(code), None


def load():
    try:
        with open(SAVE_FILE) as f:
            saved = json.load(f)
        S.update(opacity=int(saved["opacity"]), x=int(saved["x"]), y=int(saved["y"]),
                 theme="light" if saved.get("theme") == "light" else "dark",
                 fav=[c for c in saved.get("fav", []) if isinstance(c, str)])
        use(saved["code"])
    except (OSError, ValueError, KeyError, TypeError):
        pass


def save():
    keep = {k: S[k] for k in ("opacity", "x", "y", "theme", "fav")}
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(dict(keep, code=code_text()), f)
    except OSError:
        pass


def _extract_codes_from_html(html):
    # Matches Valorant crosshair codes like 0;P;c;5;h;0;...
    found = re.findall(r"0;[Ps];[0-9A-Za-z;:-]{12,}", html)
    cleaned, seen = [], set()
    for raw in found:
        code = raw.strip().rstrip(";")
        if ";P;" not in code and not code.startswith("0;P;"):
            continue
        if len(read_code(code)) < 2:
            continue
        if code not in seen:
            seen.add(code)
            cleaned.append(code)
    return cleaned


def fetch_web_crosshairs():
    """Fetches Valorant crosshair codes from public crosshair sites (best-effort)."""
    sources = [
        "https://vcrdb.net/",
        "https://www.crosshair.gg/",
        "https://valorantcrosshair.com/",
    ]
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    codes = []
    for url in sources:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = resp.read().decode("utf-8", errors="ignore")
            for c in _extract_codes_from_html(body):
                if c not in codes:
                    codes.append(c)
        except Exception:
            continue
    return codes


class Api:
    """Functions that the HTML menu can call."""

    def state(self):
        keys = ("data", "show", "opacity", "x", "y", "theme", "image")
        return dict({k: S[k] for k in keys}, prims=prims(S["data"]), code=code_text(),
                    fav=[tile(c) for c in S["fav"]], saved=code_text() in S["fav"])

    def _done(self):
        S["rev"] += 1
        return self.state()

    def init(self):
        return {
            "presets": [tile(c) for c in PRESETS],
            "version": VERSION,
            "state": self.state(),
        }

    def pick(self, code):
        use(code)
        return self._done()

    def change(self, key, value):
        S["data"], S["image"] = {**S["data"], key: str(value)}, None
        return self._done()

    def option(self, key, value):
        if key in ("show", "opacity", "x", "y", "theme"):
            S[key] = value
        return self._done()

    def apply_code(self, code):
        if not read_code(code):
            return None
        return self.pick(code)

    def reset(self):
        S["data"], S["image"] = {"P": "1"}, None
        return self._done()

    def favorite(self):
        code = code_text()
        if code in S["fav"]:
            S["fav"].remove(code)
        elif not S["image"]:
            S["fav"].append(code)
        return self._done()

    def image(self, url):
        S["image"] = url.split(",", 1)[1]
        return self._done()

    def social(self, name):
        if not LINKS.get(name):
            return f"No {name} link added yet."
        os.startfile(LINKS[name])
        return ""

    def sync_web_presets(self):
        global PRESETS
        fetched = fetch_web_crosshairs()
        if not fetched:
            return {"ok": False, "added": 0, "msg": "Could not reach Valorant crosshair sites."}
        merged = list(PRESETS)
        added = 0
        for c in fetched:
            if c not in merged:
                merged.append(c)
                added += 1
        PRESETS = merged[:250]
        return {
            "ok": True,
            "added": added,
            "total": len(PRESETS),
            "presets": [tile(c) for c in PRESETS],
            "msg": f"Synced {added} new crosshairs ({len(PRESETS)} total).",
        }

    def check(self):
        try:
            with urllib.request.urlopen(UPDATE_URL, timeout=8) as answer:
                code = answer.read().decode("utf-8")
            compile(code, "update", "exec")
        except (OSError, SyntaxError, ValueError):
            return {"new": 0, "msg": "Cannot check. Look at your internet and the GitHub link."}
        new = version_of(code)
        if new <= VERSION:
            return {"new": 0, "msg": f"You have the latest version ({VERSION})."}
        self._code = code
        return {"new": new}

    def install(self):
        with open(UPDATE_FILE, "w", encoding="utf-8", newline="") as f:
            f.write(self._code)
        return "Installed. Close the app and open it again."


def overlay():
    """The crosshair on the screen and the hotkeys, in their own thread."""
    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-transparentcolor", TRANSPARENT)
    canvas = tk.Canvas(root, width=SIZE, height=SIZE, bg=TRANSPARENT, highlightthickness=0)
    canvas.pack()
    root.update()
    hwnd = user32.GetParent(root.winfo_id())
    ex = user32.GetWindowLongW(hwnd, -20)
    user32.SetWindowLongW(hwnd, -20, ex | 0x80000 | 0x20 | 0x80 | 0x08000000)
    pressed = {0x75: False, 0x76: False, 0x77: False}  # F6, F7, F8
    drawn, preset, small, photo = 0, 0, False, None

    def tick():
        nonlocal drawn, preset, small, photo
        if S["quit"]:
            root.destroy()
            return
        for key in pressed:
            down = bool(user32.GetAsyncKeyState(key) & 0x8000)
            if down and not pressed[key]:
                if key == 0x77:
                    window.restore() if small else window.minimize()
                    small = not small
                else:
                    if key == 0x75:
                        S["show"] = not S["show"]
                    else:
                        preset = (preset + 1) % len(PRESETS)
                        use(PRESETS[preset])
                    S["rev"] += 1
                    try:
                        window.evaluate_js("void sync()")
                    except Exception:
                        pass
            pressed[key] = down
        if drawn != S["rev"]:
            drawn = S["rev"]
            canvas.delete("all")
            if S["image"]:
                try:
                    photo = tk.PhotoImage(data=S["image"])
                    big = max(photo.width(), photo.height())
                    if big > SIZE:
                        photo = photo.subsample(big // SIZE + 1)
                    canvas.create_image(C, C, image=photo)
                except tk.TclError:
                    S["image"] = None
            else:
                draw_cross(canvas, C, C, S["data"])
            root.attributes("-alpha", S["opacity"] / 100 if S["show"] else 0.0)
            px = (root.winfo_screenwidth() - SIZE) // 2 + S["x"]
            py = (root.winfo_screenheight() - SIZE) // 2 + S["y"]
            root.geometry(f"{SIZE}x{SIZE}+{px}+{py}")
        root.after(30, tick)

    tick()
    root.mainloop()
    photo = canvas = root = None
    gc.collect()


HTML = r"""<!doctype html><meta charset="utf-8"><style>
:root{--bg:#0d1015;--panel:#131720;--item:#1a202c;--text:#eef2f7;--muted:#8d99ae;--a:#38bdf8;--line:#252d3d}
body.light{--bg:#f8fafc;--panel:#ffffff;--item:#f1f5f9;--text:#0f172a;--muted:#64748b;--line:#cbd5e1}
*{box-sizing:border-box;margin:0}
body{height:100vh;display:flex;flex-direction:column;overflow:hidden;font:13px "Segoe UI",sans-serif;color:var(--text);background:var(--bg)}
header{display:flex;align-items:center;gap:8px;padding:0 14px;height:48px;background:var(--panel);border-bottom:2px solid var(--a)}
.brand-mark{width:26px;height:26px;flex:none}
h1{font-size:15px;margin-right:auto;display:flex;align-items:center;gap:8px}h1 b{color:var(--a)}
main{flex:1;min-height:0;display:grid;}
section{padding:14px;overflow:auto;display:flex;flex-direction:column;gap:9px;background:var(--panel)}
section:nth-child(2){background:var(--bg);border-inline:1px solid var(--line)}
::-webkit-scrollbar{width:8px;height:8px}::-webkit-scrollbar-track{background:var(--bg)}
::-webkit-scrollbar-thumb{background:var(--a);border-radius:4px}
#ver{font-size:11px;font-weight:400;color:var(--muted)}
main{grid-template-columns:360px 1fr}main.edit{grid-template-columns:360px 1fr 300px}
#panel{display:none}main.edit #panel{display:flex}
input[type=radio]{accent-color:var(--a);width:16px;height:16px;margin:0}
button,input[type=text]{font:inherit;color:var(--text);background:var(--item);border:1px solid var(--line);border-radius:5px;padding:7px 11px}
button{cursor:pointer;transition:border-color .15s ease}button:hover{border-color:var(--a)}
button.on,.main{background:var(--a);border-color:var(--a);color:#061018;font-weight:600}
.row{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:5px}
.tile{aspect-ratio:1;padding:0;background:#11151d}.tile.on{background:#11151d;border:2px solid var(--a)}
svg{width:100%;height:100%}
#stage{flex:none;height:320px;display:grid;place-items:center;background:#11151d;border:1px solid var(--line);border-radius:6px}
#stage[data-bg=Sand]{background:#b9a47a}#stage[data-bg=Grass]{background:#4f7038}#stage[data-bg=Sky]{background:#9cc8ee}
#view{width:300px;height:300px;display:grid;place-items:center}
h3{font-size:12px;border-bottom:1px solid var(--line);padding-bottom:5px;margin-top:6px}
label{display:flex;align-items:center;justify-content:space-between;gap:10px;color:var(--muted)}
label span{flex:1}label b{width:34px;text-align:right;color:var(--text)}
input[type=range]{width:130px;accent-color:var(--a)}input[type=checkbox]{width:16px;height:16px;accent-color:var(--a)}
.dot{width:22px;height:22px;padding:0;border-radius:50%}
#toast{position:fixed;bottom:20px;left:50%;translate:-50%;background:var(--a);color:#061018;font-weight:600;padding:9px 16px;border-radius:5px;z-index:1000}
#power{position:relative;width:70px;height:30px;padding:0 11px 0 0;border:0;border-radius:15px;background:#475569;color:#fff;font-size:11px;font-weight:700;text-align:right}
#power::after{content:"";position:absolute;top:3px;left:3px;width:24px;height:24px;border-radius:50%;background:#fff}
#power.on{background:#22c55e;color:#052e16;padding:0 0 0 13px;text-align:left}#power.on::after{left:43px}

/* Clean minimal open animation */
#splash{position:fixed;inset:0;z-index:999;display:grid;place-items:center;background:#0d1015;transition:opacity .35s ease,visibility .35s ease}
#splash.hide{opacity:0;visibility:hidden;pointer-events:none}
.splash-wrap{display:flex;flex-direction:column;align-items:center;gap:12px;animation:cleanFade .45s ease both}
.splash-title{font-size:21px;font-weight:700;color:#eef2f7;letter-spacing:.3px}
.splash-title b{color:var(--a)}
.splash-track{width:190px;height:3px;background:#1e293b;border-radius:99px;overflow:hidden}
.splash-fill{height:100%;width:38%;background:var(--a);border-radius:99px;animation:slideBar .95s ease-in-out infinite alternate}
@keyframes cleanFade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}
@keyframes slideBar{from{transform:translateX(-15%)}to{transform:translateX(195%)}}
</style>
<div id="splash">
  <div class="splash-wrap">
    <div class="splash-title">Mahdi <b>Crosshair</b></div>
    <div class="splash-track"><div class="splash-fill"></div></div>
  </div>
</div>
<header><h1><svg class="brand-mark" viewBox="0 0 32 32" fill="none"><circle cx="16" cy="16" r="10" stroke="#38bdf8" stroke-width="2"/><path d="M16 3v5M16 24v5M3 16h5M24 16h5" stroke="#38bdf8" stroke-width="2" stroke-linecap="round"/><circle cx="16" cy="16" r="2" fill="#eef2f7"/></svg>Mahdi <b>Crosshair</b> <span id="ver"></span></h1><button id="sync-web">Sync Web Codes</button><button id="edit">Customize</button><button id="theme">Light / Dark</button><button id="update" class="main">Check for update</button></header>
<main>
<section><div class="row"><b style="margin-right:auto">Crosshair (F6)</b><button id="power"></button></div>
<div id="stage"><div id="view"></div></div>
<div class="row" id="scenes"></div>
<div class="row"><input type="text" id="code" placeholder="Valorant code" style="flex:1"><button id="apply">Apply</button><button id="copy">Copy</button></div>
<div class="row"><button id="fav" class="main">Save</button><button id="import">Import PNG</button><input type="file" id="png" accept=".png,.gif" hidden><span style="color:var(--muted)">F7 next &middot; F8 minimize</span></div>
<div class="row" style="margin-top:auto"><button id="dc">Discord</button><button id="ig">Instagram</button></div></section>
<section><h3>Library</h3><div class="row" id="filters"></div><div id="grid"></div><button id="more">Show more</button></section>
<section id="panel"><h3>Color</h3><div class="row" id="colors"></div><div id="controls" style="display:contents"></div><button id="reset">Reset crosshair</button></section>
</main><div id="toast" hidden></div>
<script>
const $=id=>document.getElementById(id),api=()=>window.pywebview.api;
const HEX=["#fff","#0f0","#7fff00","#dfff00","#ff0","#0ff","#f0f","#f00"],FILTERS={All:"",White:"0",Green:"1",Cyan:"5",Red:"7",Saved:""};
const LOOK=[["Style"],["Outline","h",1],["Outline size","t",1,1,6],["Center dot","d",0],["Dot size","z",2,1,6],["Inner lines"],["Show","0b",1],["Length","0l",6,0,20],["Thickness","0t",2,0,10],["Gap","0o",3,0,40],["Outer lines"],["Show","1b",1],["Length","1l",2,0,20],["Thickness","1t",2,0,10],["Gap","1o",10,0,40]];
const PLACE=[["Screen"],["Opacity","opacity",20,100],["Left / right","x",-200,200],["Up / down","y",-200,200]];
let P=[],S,filter="All",shown=0,sel="";
const svg=(list,h)=>`<svg viewBox="${-h} ${-h} ${2*h} ${2*h}">`+list.map(p=>p[0]=="r"?`<rect x="${p[1]}" y="${p[2]}" width="${p[3]}" height="${p[4]}" fill="${p[5]}"/>`:p[0]=="p"?`<polygon points="${p[1]}" fill="${p[2]}"/>`:`<circle cx="${p[1]}" cy="${p[2]}" r="${p[3]}" fill="none" stroke="${p[5]}" stroke-width="${p[4]}"/>`).join("")+"</svg>";
const el=(parent,tag,props)=>parent.appendChild(Object.assign(document.createElement(tag),props));
let timer;function toast(t){$("toast").textContent=t;$("toast").hidden=false;clearTimeout(timer);timer=setTimeout(()=>$("toast").hidden=true,3500)}
const updaters=[];
function control(c,place){const box=$("controls");
 if(c.length==1){el(box,"h3",{textContent:c[0]});return}
 const row=el(box,"label",{});el(row,"span",{textContent:c[0]});
 const toggle=!place&&c.length==3,i=el(row,"input",{type:toggle?"checkbox":"range"}),out=toggle?null:el(row,"b",{});
 if(!toggle){i.min=place?c[2]:c[3];i.max=place?c[3]:c[4]}
 i.oninput=async()=>render(await (place?api().option(c[1],+i.value):api().change(c[1],toggle?+i.checked:i.value)));
 updaters.push(()=>{const v=place?S[c[1]]:Math.trunc(+(S.data[c[1]]??c[2]));if(toggle)i.checked=!!v;else{if(document.activeElement!=i)i.value=v;out.textContent=v}})}
function fill(){const g=$("grid"),cols=getComputedStyle(g).gridTemplateColumns.split(" ").length;
 return cols*Math.ceil(g.parentElement.clientHeight/(g.clientWidth/cols))}
function library(){const list=filter=="Saved"?S.fav:P.filter(t=>!FILTERS[filter]||t.color==FILTERS[filter]);
 const count=Math.max(shown,fill());
 $("grid").innerHTML=list.length?"":"Nothing saved yet.";
 list.slice(0,count).forEach(t=>el($("grid"),"button",{className:"tile"+(t.code==sel?" on":""),innerHTML:svg(t.prims,22),onclick:async()=>{sel=t.code;render(await api().pick(t.code))}}));
 $("more").hidden=count>=list.length;$("more").textContent=`Show more (${Math.min(count,list.length)} / ${list.length})`;
 [...$("filters").children].forEach(b=>b.className=b.textContent==filter?"on":"")}
function render(state){S=state;document.body.className=S.theme;
 $("view").innerHTML=S.image?`<img src="data:image/png;base64,${S.image}" style="max-width:280px">`:svg(S.prims,30);
 $("power").className=S.show?"on":"";$("power").textContent=S.show?"ON":"OFF";$("fav").textContent=S.saved?"Saved":"Save";updaters.forEach(u=>u());library()}
async function sync(){render(await api().state())}
function hideSplash(){
 setTimeout(()=>$("splash").classList.add("hide"),650);
}
addEventListener("pywebviewready",async()=>{const start=await api().init();P=start.presets;S=start.state;$("ver").textContent="v"+start.version;
 Object.keys(FILTERS).forEach(n=>el($("filters"),"button",{textContent:n,onclick:()=>{filter=n;shown=0;library()}}));
 ["Night","Sand","Grass","Sky"].forEach(n=>el($("scenes"),"button",{textContent:n,onclick:()=>$("stage").dataset.bg=n}));
 HEX.forEach((h,n)=>el($("colors"),"button",{className:"dot",style:"background:"+h,onclick:async()=>render(await api().change("c",n))}));
 el($("colors"),"input",{type:"color",onchange:async e=>{await api().change("u",e.target.value.slice(1));render(await api().change("c",8))}});
 LOOK.forEach(c=>control(c,false));PLACE.forEach(c=>control(c,true));
 $("more").onclick=()=>{shown=Math.max(shown,fill())+20;library()};
 $("theme").onclick=async()=>render(await api().option("theme",S.theme=="dark"?"light":"dark"));
 $("power").onclick=async()=>render(await api().option("show",!S["show"]));
 $("edit").onclick=()=>{$("edit").classList.toggle("on",document.querySelector("main").classList.toggle("edit"));library()};
 addEventListener("resize",library);
 [["dc","Discord"],["ig","Instagram"]].forEach(([i,n])=>$(i).onclick=async()=>{const m=await api().social(n);if(m)toast(m)});
 $("apply").onclick=async()=>{const r=await api().apply_code($("code").value);r?render(r):toast("This code is not valid.")};
 $("copy").onclick=()=>{$("code").value=S.code;$("code").select();document.execCommand("copy");toast("Code copied")};
 $("fav").onclick=async()=>render(await api().favorite());
 $("reset").onclick=async()=>render(await api().reset());
 $("import").onclick=()=>$("png").click();
 $("png").onchange=()=>{const f=new FileReader();f.onload=async()=>render(await api().image(f.result));f.readAsDataURL($("png").files[0])};
 $("sync-web").onclick=async()=>{toast("Syncing Valorant crosshairs...");const r=await api().sync_web_presets();if(r.ok){P=r.presets;library()}toast(r.msg)};
 $("update").onclick=async()=>{const r=await api().check();if(!r.new)toast(r.msg);else if(confirm(`Version ${r.new} is available. Install it?`))toast(await api().install())};
 render(S);hideSplash()});
</script>"""

load()
window = webview.create_window("Mahdi Crosshair", html=HTML, js_api=Api(), width=1220,
                               height=780, min_size=(1040, 660), background_color="#0d1015")
thread = threading.Thread(target=overlay, daemon=True)
thread.start()
webview.start()
save()
S["quit"] = True
thread.join(2)
