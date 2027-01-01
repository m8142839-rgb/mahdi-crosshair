import ctypes
import json
import os
import re
import urllib.request
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox

import customtkinter as ctk

VERSION = 8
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
        try:
            os.remove(UPDATE_FILE)  # broken update: go back next time
        except OSError:
            pass
        raise
    raise SystemExit

user32 = ctypes.windll.user32
# colors are (light mode, dark mode)
BG, SIDE, CARD = ("#f3f4f7", "#0d0f18"), ("#e4e7ee", "#131726"), ("#ffffff", "#1d2338")
FG, MUTED = ("#151821", "#eef0f5"), ("#5d6475", "#8b93a7")
ACCENT, ACCENT_HOVER, TILE = "#00e5ff", "#8b6cff", "#161b2c"  # crosshair tiles stay dark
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
    parts = [p.strip() for p in code.strip().split(";")]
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
        except (ValueError, TypeError):
            return default

    def rect(x1, y1, x2, y2):
        if x2 <= x1 or y2 <= y1:
            return
        if border:
            cv.create_rectangle(x1 - border, y1 - border, x2 + border, y2 + border,
                                fill="#000000", width=0)
        cv.create_rectangle(x1, y1, x2, y2, fill=col, width=0)

    index = num("c", 0)
    raw_hex = re.sub(r"[^0-9A-Fa-f]", "", data.get("u", "FFFFFF"))[:6].ljust(6, "F")
    col = COLORS[index] if 0 <= index < len(COLORS) else "#" + raw_hex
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


ctk.set_appearance_mode("dark")
root = ctk.CTk(fg_color=BG)
root.title("Mahdi Crosshair")
root.geometry("1280x800")
root.minsize(1080, 680)
root.resizable(True, True)

current, cfg, updaters, cards = {}, {"opacity": 100, "x": 0, "y": 0, "theme": "dark", "fav": []}, [], {}
image, selected, marked = None, None, None
show = tk.BooleanVar(value=True)
SAVE_FILE = os.path.join(os.getenv("APPDATA", "."), "MahdiCrosshair.json")

overlay = tk.Toplevel(root)
overlay.overrideredirect(True)
overlay.attributes("-topmost", True)
overlay.attributes("-transparentcolor", TRANSPARENT)
screen = tk.Canvas(overlay, width=SIZE, height=SIZE, bg=TRANSPARENT, highlightthickness=0)
screen.pack()


def font(size, bold=False):
    return ctk.CTkFont("Segoe UI", size, "bold" if bold else "normal")


def label(parent, text, size=13, bold=False, color=FG, **kw):
    return ctk.CTkLabel(parent, text=text, font=font(size, bold), text_color=color, **kw)


def button(parent, text, command, **kw):
    kw.setdefault("fg_color", CARD)
    kw.setdefault("text_color", "#05121a" if kw["fg_color"] == ACCENT else FG)
    return ctk.CTkButton(parent, text=text, command=command, font=font(13, True), height=38,
                         corner_radius=10, hover_color=ACCENT_HOVER, **kw)


def refresh():
    screen.delete("all")
    preview.delete("all")
    overlay.attributes("-alpha", cfg["opacity"] / 100 if show.get() else 0.0)
    if image:
        screen.create_image(C, C, image=image)
        preview.create_image(180, 110, image=image)
    else:
        draw_cross(screen, C, C, current)
        draw_cross(preview, 180, 110, current)
        preview.scale("all", 180, 110, 5, 5)
        preview.itemconfig("stroke", width=5 * max(1, get("0t", 2)))
    status.configure(text="● ACTIVE" if show.get() else "○ HIDDEN",
                     text_color="#3ddc84" if show.get() else MUTED)
    fav_button.configure(text="★ Saved" if code_text() in cfg["fav"] else "☆ Save crosshair")
    global marked
    now = PRESETS[selected] if selected is not None else None
    if marked != now:
        for code in (marked, now):
            if code in cards:
                cards[code].configure(border_color=ACCENT if code == now else TILE)
        marked = now


def sync():
    for update in updaters:
        update()


def use(data, index=None):
    global image, selected
    image, selected = None, index
    current.clear()
    current.update(data)
    refresh()
    sync()


def change(key, value):
    global image, selected
    image, selected = None, None
    current[key] = str(value)
    refresh()
    sync()


def get(key, default):
    try:
        return int(float(current.get(key, default)))
    except (ValueError, TypeError):
        return default


def place():
    px = (overlay.winfo_screenwidth() - SIZE) // 2 + cfg["x"]
    py = (overlay.winfo_screenheight() - SIZE) // 2 + cfg["y"]
    overlay.geometry(f"{SIZE}x{SIZE}+{px}+{py}")


# AimForge-inspired desktop layout: sidebar, community tabs and reticle gallery
BG, SIDE, CARD = "#0d0f18", "#111522", "#1a2030"
FG, MUTED = "#eef0f5", "#8993a8"
ACCENT, ACCENT_HOVER, TILE = "#00d9f5", "#8b5cf6", "#171d2d"

root.configure(fg_color=BG)
root.title("Mahdi Crosshair")
root.geometry("1280x800")
root.minsize(1080, 680)
root.resizable(True, True)

shell = ctk.CTkFrame(root, fg_color=BG, corner_radius=0)
shell.pack(fill="both", expand=True)

sidebar = ctk.CTkFrame(shell, width=196, fg_color=SIDE, corner_radius=0)
sidebar.pack(side="left", fill="y")
sidebar.pack_propagate(False)

workspace = ctk.CTkFrame(shell, fg_color=BG, corner_radius=0)
workspace.pack(side="left", fill="both", expand=True)

brand = ctk.CTkFrame(sidebar, fg_color=SIDE, height=76, corner_radius=0)
brand.pack(fill="x")
brand.pack_propagate(False)
label(brand, "✣  MAHDI", 20, True).pack(anchor="w", padx=19, pady=(17, 0))
label(brand, "       CROSSHAIR", 10, True, ACCENT).pack(anchor="w", padx=19)

pages, nav = {}, {}
page_names = ("Studio", "Editor", "Import", "Settings", "Help")
nav_labels = {
    "Studio": ("◎", "Reticles", "ESSENTIALS"),
    "Editor": ("✎", "Editor", "CUSTOMIZATION"),
    "Import": ("⇧", "Import", ""),
    "Settings": ("⚙", "Preferences", "SUPPORT"),
    "Help": ("?", "Help", ""),
}

for name in page_names:
    pages[name] = ctk.CTkFrame(workspace, fg_color=BG, corner_radius=0)

def open_page(name):
    for key in pages:
        pages[key].pack_forget()
        if key in nav:
            nav[key].configure(
                fg_color="#202a3b" if key == name else "transparent",
                text_color=ACCENT if key == name else FG
            )
    pages[name].pack(fill="both", expand=True, padx=22, pady=(18, 16))

def add_nav(name):
    glyph, caption, section = nav_labels[name]
    if section:
        label(sidebar, section, 10, True, MUTED).pack(anchor="w", padx=19, pady=(18, 6))
    nav[name] = ctk.CTkButton(
        sidebar, text=f"{glyph}   {caption}", anchor="w",
        command=lambda n=name: open_page(n), height=38, corner_radius=9,
        fg_color="transparent", hover_color="#202a3b",
        text_color=FG, font=font(13, name == "Studio"), border_spacing=10
    )
    nav[name].pack(fill="x", padx=9, pady=2)

for n in page_names:
    add_nav(n)

label(sidebar, "AIMFORGE COMMUNITY", 9, True, MUTED).pack(side="bottom", anchor="w", padx=17, pady=16)

# Main top bar
header = ctk.CTkFrame(workspace, height=58, fg_color=SIDE, corner_radius=0)
header.pack(side="top", fill="x")
header.pack_propagate(False)
label(header, "RETICLE LIBRARY", 14, True).pack(side="left", padx=22)
label(header, f"v{VERSION}", 10, True, ACCENT).pack(side="right", padx=(0, 15))

def check_update():
    title = "Mahdi Crosshair"
    try:
        req = urllib.request.Request(UPDATE_URL, headers={"User-Agent": f"MahdiCrosshair/{VERSION}"})
        with urllib.request.urlopen(req, timeout=8) as answer:
            remote_code = answer.read().decode("utf-8")
        compile(remote_code, "update", "exec")
    except (OSError, SyntaxError, ValueError):
        messagebox.showerror(title, "Cannot check. Look at your internet and the GitHub link.")
        return
    new = version_of(remote_code)
    if new <= VERSION:
        messagebox.showinfo(title, f"You have the latest version (v{VERSION}).")
    elif messagebox.askyesno(title, f"Version {new} is available. Install it?"):
        with open(UPDATE_FILE, "w", encoding="utf-8", newline="") as f:
            f.write(remote_code)
        messagebox.showinfo(title, "Installed. Close the app and open it again.")

button(header, "Check for update", check_update, width=138, height=32).pack(side="right", padx=18)

# Reticles / Community gallery
gallery = pages["Studio"]
tabs = ctk.CTkFrame(gallery, fg_color=BG)
tabs.pack(fill="x", pady=(0, 10))
tab_state = tk.StringVar(value="Community")
for tab in ("Search", "Featured", "Favorites", "Community", "Workshop"):
    ctk.CTkButton(
        tabs, text=("◎  " if tab == "Community" else "") + tab,
        width=104 if tab != "Community" else 126, height=38,
        corner_radius=8, fg_color="#202a3b" if tab == "Community" else "transparent",
        hover_color="#202a3b", text_color=ACCENT if tab == "Community" else FG,
        font=font(13, tab == "Community"),
        command=lambda t=tab: (tab_state.set(t), show_filter("Saved" if t == "Favorites" else "All"))
    ).pack(side="left", padx=(0, 5))

tools_row = ctk.CTkFrame(gallery, fg_color=BG)
tools_row.pack(fill="x", pady=(0, 7))
COLOR_FILTERS = {"Green": "1", "Cyan": "5", "Red": "7", "White": "0"}
items = list(PRESETS)
active_filter = "All"

def pick(code):
    use(read_code(code), PRESETS.index(code) if code in PRESETS else None)
    open_page("Editor")

def toggle_code_fav(code):
    if code in cfg["fav"]:
        cfg["fav"].remove(code)
    else:
        cfg["fav"].append(code)
    show_filter()

def add_cards():
    start_index = len(cards)
    for i in range(start_index, min(start_index + 24, len(items))):
        code = items[i]
        r, col_index = divmod(i, 6)
        card = ctk.CTkFrame(
            grid, fg_color=TILE, corner_radius=12, border_width=1,
            border_color=ACCENT if code == marked else "#293247",
            width=150, height=132
        )
        card.grid(row=r, column=col_index, padx=7, pady=7, sticky="nsew")
        card.grid_propagate(False)
        cv = tk.Canvas(card, width=112, height=88, bg=TILE, highlightthickness=0, cursor="hand2")
        cv.pack(pady=(14, 2))
        draw_cross(cv, 56, 44, read_code(code))
        cv.bind("<Button-1>", lambda e, c=code: pick(c))
        card.bind("<Button-1>", lambda e, c=code: pick(c))
        bookmark = ctk.CTkButton(
            card, text="★" if code in cfg["fav"] else "☆", width=25, height=24,
            corner_radius=6, fg_color="transparent", hover_color="#30394e",
            text_color=ACCENT if code in cfg["fav"] else MUTED,
            command=lambda c=code: toggle_code_fav(c)
        )
        bookmark.place(relx=1.0, x=-7, y=6, anchor="ne")
        cards[code] = card
    more.configure(
        text=f"Load more  ·  {len(cards)} / {len(items)}",
        state="normal" if len(cards) < len(items) else "disabled"
    )

def show_filter(name=None):
    global active_filter
    if name is not None:
        active_filter = name
    query = search_var.get().strip().lower()
    for child in grid.winfo_children():
        child.destroy()
    cards.clear()
    base = cfg["fav"] if active_filter == "Saved" else [
        c for c in PRESETS
        if active_filter == "All" or read_code(c).get("c", "0") == COLOR_FILTERS.get(active_filter)
    ]
    items[:] = [c for c in base if not query or query in c.lower()]
    if not items:
        label(grid, "No matching crosshairs.", color=MUTED).grid(padx=12, pady=28)
    add_cards()

filter_values = ["All", "Saved", *COLOR_FILTERS.keys()]
chips = ctk.CTkSegmentedButton(
    tools_row, values=filter_values, command=show_filter,
    selected_color=ACCENT, selected_hover_color=ACCENT_HOVER,
    unselected_color="#202638", unselected_hover_color="#30394e",
    text_color=FG, font=font(12, True), height=34
)
chips.pack(side="left")
chips.set("All")

search_var = tk.StringVar()
search_entry = ctk.CTkEntry(
    tools_row, textvariable=search_var, placeholder_text="⌕  Search reticle code...",
    width=230, height=35, corner_radius=9, fg_color=CARD,
    border_color="#30394e"
)
search_entry.pack(side="left", padx=12)
search_var.trace_add("write", lambda *_: show_filter())
more = button(tools_row, "Load more", add_cards, width=125, height=34)
more.pack(side="right")

label(gallery, "Community designs", 18, True).pack(anchor="w", pady=(5, 1))
label(gallery, "Choose a reticle preset, save your favorites, or open the editor to customize it.",
      11, False, MUTED).pack(anchor="w", pady=(0, 8))

grid_wrap = ctk.CTkScrollableFrame(
    gallery, fg_color=SIDE, corner_radius=13,
    scrollbar_button_color="#30394e", scrollbar_button_hover_color=ACCENT
)
grid_wrap.pack(fill="both", expand=True)
grid = ctk.CTkFrame(grid_wrap, fg_color=SIDE)
grid.pack(fill="both", expand=True, padx=5, pady=5)
for column in range(6):
    grid.grid_columnconfigure(column, weight=1, uniform="reticles")
add_cards()

# Editor page retains live preview and all original customization controls
studio = pages["Editor"]
stage = ctk.CTkFrame(studio, fg_color=SIDE, corner_radius=16, border_width=1, border_color=CARD)
stage.pack(side="left", fill="y")
preview = tk.Canvas(stage, width=360, height=220, bg="#252c45", highlightthickness=0)
preview.pack(padx=14, pady=14)
status = label(stage, "", 14, True)
status.pack()
ctk.CTkSwitch(stage, text="Visible (F6)", variable=show, onvalue=True, offvalue=False,
              progress_color=ACCENT, font=font(13), command=refresh).pack(pady=6)

def row(parent, text):
    r = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=10)
    r.pack(fill="x", pady=3, padx=(0, 6))
    label(r, text).pack(side="left", padx=14, pady=9)
    return r

def slider(parent, text, lo, hi, read, write):
    r = row(parent, text)
    number = label(r, "", 13, True, ACCENT, width=44)
    number.pack(side="right", padx=8)
    bar = ctk.CTkSlider(r, from_=lo, to=hi, number_of_steps=hi - lo, width=230,
                        progress_color=ACCENT, button_color=FG, button_hover_color=ACCENT_HOVER,
                        command=lambda v: write(int(round(v))))
    bar.pack(side="right")
    def update():
        bar.set(read())
        number.configure(text=str(read()))
    updaters.append(update)

def switch(parent, text, key, default):
    r = row(parent, text)
    sw = ctk.CTkSwitch(r, text="", width=46, progress_color=ACCENT,
                       command=lambda: change(key, sw.get()))
    sw.pack(side="right", padx=10)
    updaters.append(lambda: sw.select() if get(key, default) else sw.deselect())

def pick_color():
    new = colorchooser.askcolor()[1]
    if new:
        current["u"] = new[1:].upper()
        change("c", 8)

def code_text():
    return ";".join(["0", "P"] + [x for k, v in current.items() if k != "P" for x in (k, v)])

def copy_code():
    root.clipboard_clear()
    root.clipboard_append(code_text())

def toggle_fav():
    if image:
        return
    code = code_text()
    if code in cfg["fav"]:
        cfg["fav"].remove(code)
    else:
        cfg["fav"].append(code)
    refresh()
    show_filter("Saved" if active_filter == "Saved" else active_filter)

fav_button = button(stage, "☆ Save crosshair", toggle_fav)
fav_button.pack(fill="x", padx=14, pady=3)
pair = ctk.CTkFrame(stage, fg_color=SIDE)
pair.pack(pady=(3, 10))
button(pair, "Copy code", copy_code, fg_color=ACCENT, width=172).pack(side="left", padx=4)
button(pair, "Reset", lambda: use({"P": "1"}), width=172).pack(side="left", padx=4)
design = ctk.CTkScrollableFrame(studio, fg_color=BG)
design.pack(side="left", fill="both", expand=True, padx=(12, 0))
r = row(design, "Color")
button(r, "+", pick_color, width=30, fg_color=BG).pack(side="right", padx=(4, 10))
for n in range(7, -1, -1):
    ctk.CTkButton(r, text="", width=24, height=24, corner_radius=12, fg_color=COLORS[n],
                  hover_color=COLORS[n], border_width=1, border_color=MUTED,
                  command=lambda n=n: change("c", n)).pack(side="right", padx=2)

def stat(key, default):
    return (lambda: get(key, default)), (lambda v: change(key, v))

switch(design, "Outlines", "h", 1)
slider(design, "Outline thickness", 1, 6, *stat("t", 1))
switch(design, "Center dot", "d", 0)
slider(design, "Dot size", 1, 6, *stat("z", 2))
for title, n, length, offset in (("INNER LINES", "0", 6, 3), ("OUTER LINES", "1", 2, 10)):
    label(design, title, 12, True, MUTED).pack(anchor="w", pady=(14, 4))
    switch(design, "Show lines", n + "b", 1)
    slider(design, "Length", 0, 20, *stat(n + "l", length))
    slider(design, "Thickness", 0, 10, *stat(n + "t", 2))
    slider(design, "Offset", 0, 40, *stat(n + "o", offset))

# import page
entry = ctk.CTkEntry(pages["Import"], placeholder_text="Paste a Valorant code here",
                     height=42, corner_radius=10, fg_color=CARD)
entry.pack(fill="x", pady=6)


def apply_code():
    data = read_code(entry.get())
    if data:
        use(data)
        open_page("Editor")
    else:
        messagebox.showerror("Mahdi Crosshair", "This code is not valid.")


def import_image():
    global image, selected
    path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.gif")])
    if not path:
        return
    try:
        img = tk.PhotoImage(file=path)
    except tk.TclError:
        messagebox.showerror("Mahdi Crosshair", "Cannot open this image.")
        return
    big = max(img.width(), img.height())
    image, selected = (img.subsample(big // SIZE + 1) if big > SIZE else img), None
    refresh()
    open_page("Editor")


button(pages["Import"], "Apply code", apply_code, fg_color=ACCENT).pack(fill="x", pady=6)
button(pages["Import"], "Import PNG image", import_image).pack(fill="x", pady=6)


# settings page
def setting(key):
    def write(v):
        cfg[key] = v
        place()
        refresh()
        sync()
    return (lambda: cfg[key]), write


def reset_settings():
    cfg.update(opacity=100, x=0, y=0)
    place()
    refresh()
    sync()


def toggle_theme():
    cfg["theme"] = "dark" if theme_switch.get() else "light"
    ctk.set_appearance_mode(cfg["theme"])


theme_switch = ctk.CTkSwitch(row(pages["Settings"], "Dark mode"), text="", width=46,
                             progress_color=ACCENT, command=toggle_theme)
theme_switch.pack(side="right", padx=10)
updaters.append(lambda: theme_switch.select() if cfg["theme"] == "dark"
                else theme_switch.deselect())
slider(pages["Settings"], "Opacity (%)", 20, 100, *setting("opacity"))
slider(pages["Settings"], "Left / right", -200, 200, *setting("x"))
slider(pages["Settings"], "Up / down", -200, 200, *setting("y"))
button(pages["Settings"], "Reset settings", reset_settings).pack(fill="x", pady=12, padx=(0, 6))

# help page
for title, text in (
        ("Hotkeys", "F6  show / hide\nF7  next crosshair\nF8  minimize / open menu"),
        ("In game", "Use Borderless or Windowed mode.\nCheck that the game allows overlays."),
        ("Your own image", "Use a small PNG with a transparent background."),
        ("Saving", "Saved when you close. Imported images are not saved.")):
    box = ctk.CTkFrame(pages["Help"], fg_color=CARD, corner_radius=12)
    box.pack(fill="x", pady=5)
    label(box, title, 14, True, ACCENT).pack(anchor="w", padx=14, pady=(8, 0))
    label(box, text, justify="left").pack(anchor="w", padx=14, pady=(0, 8))

KEYS = (0x75, 0x76, 0x77)  # F6, F7, F8
pressed = dict.fromkeys(KEYS, False)


def check_key():
    for key in KEYS:
        down = bool(user32.GetAsyncKeyState(key) & 0x8000)
        if down and not pressed[key]:
            if key == 0x75:
                show.set(not show.get())
                refresh()
            elif key == 0x76:
                n = 0 if selected is None else (selected + 1) % len(PRESETS)
                use(read_code(PRESETS[n]), n)
            elif root.state() == "iconic":
                root.deiconify()
            else:
                root.iconify()
        pressed[key] = down
    root.after(30, check_key)


def load():
    try:
        with open(SAVE_FILE, encoding="utf-8") as f:
            saved = json.load(f)
        cfg.update(opacity=int(saved["opacity"]), x=int(saved["x"]), y=int(saved["y"]))
        cfg["theme"] = "light" if saved.get("theme") == "light" else "dark"
        cfg["fav"] = [c for c in saved.get("fav", []) if isinstance(c, str)]
        return read_code(saved["code"])
    except (OSError, ValueError, KeyError, TypeError):
        return read_code(MY_CODE)


def close():
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(dict(cfg, code=code_text()), f)
    except OSError:
        pass
    root.destroy()


root.protocol("WM_DELETE_WINDOW", close)
open_page("Studio")
use(load())
ctk.set_appearance_mode(cfg["theme"])
place()
root.update()
# mouse clicks go through the crosshair
hwnd = user32.GetParent(overlay.winfo_id())
ex = user32.GetWindowLongW(hwnd, -20)
user32.SetWindowLongW(hwnd, -20, ex | 0x80000 | 0x20 | 0x80 | 0x08000000)
check_key()
root.mainloop()
