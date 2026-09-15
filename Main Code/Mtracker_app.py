import math
import random
import sys
import os
import json
import uuid
import webbrowser
from datetime import datetime

try:
    import customtkinter as ctk
    from tkinter import messagebox, filedialog, colorchooser
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
except ImportError as exc:
    raise SystemExit(
        "Missing required dependencies. Install them with:\n"
        "python -m venv .venv\n"
        ".\\.venv\\Scripts\\activate\n"
        "python -m pip install --upgrade pip\n"
        "pip install -r requirements.txt\n"
    ) from exc

# ============================================================
# CONFIGURATION
# ============================================================

APP_NAME = "Manhwa Tracker"
DATA_FILE = "manwha.json"
BACKGROUND_FILE = "manhwa_background_v2.png"
GENRES_FILE = "manhwa_genres.json"

# Main palette
BG = "#070912"
SIDEBAR = "#0A0D1C"
CARD = "#111329"
BORDER = "#30336B"
TEXT = "#F4F6FF"
MUTED = "#9BA0C4"
ACCENT = "#7567FF"
ACCENT_HOVER = "#5E50E8"
BLUE = "#61B8FF"
GREEN = "#32D296"
PURPLE = "#B58CFF"
GOLD = "#F2BC57"
DANGER = "#FF6D82"

SORT_OPTIONS = ["Recently Added", "Title A\u2013Z", "Highest Rated", "Most Progress"]


def now_iso():
    return datetime.now().isoformat()


SAMPLE_DATA = [
    {
        "title": "Global Martial Arts",
        "genre": "Action",
        "status": "Ongoing",
        "link": "https://comix.to/title/5zgnl-global-martial-arts/8950420-chapter-35",
        "chapter": 35,
        "total_chapters": 0,
        "rating": 4,
        "favorite": True,
        "added": now_iso(),
    },
    {
        "title": "Boundless Necromancer",
        "genre": "Fantasy",
        "status": "Ongoing",
        "link": "https://comix.to/title/boundless-necromancer",
        "chapter": 12,
        "total_chapters": 0,
        "rating": 3,
        "favorite": False,
        "added": now_iso(),
    },
    {
        "title": "Return Survival",
        "genre": "Survival",
        "status": "Completed",
        "link": "https://comix.to/title/return-survival",
        "chapter": 98,
        "total_chapters": 98,
        "rating": 5,
        "favorite": True,
        "added": now_iso(),
    },
]


# ============================================================
# PATHS
# ============================================================


def writable_dir() -> str:
    """A directory that persists across runs, for both source and frozen (PyInstaller) builds."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


ASSET_DIR = writable_dir()
DATA_PATH = os.path.join(ASSET_DIR, DATA_FILE)
BACKGROUND_PATH = os.path.join(ASSET_DIR, BACKGROUND_FILE)
GENRES_PATH = os.path.join(ASSET_DIR, GENRES_FILE)
COVERS_DIR = os.path.join(ASSET_DIR, "covers")

try:
    os.makedirs(COVERS_DIR, exist_ok=True)
except OSError:
    pass


# ============================================================
# DATA
# ============================================================


def normalize_item(item):
    item.setdefault("id", uuid.uuid4().hex)
    item.setdefault("chapter", 0)
    item.setdefault("total_chapters", 0)
    item.setdefault("rating", 0)
    item.setdefault("favorite", False)
    item.setdefault("current_reading", False)
    item.setdefault("added", now_iso())
    item.setdefault("cover", "")
    return item


def load_data():
    if not os.path.exists(DATA_PATH):
        try:
            with open(DATA_PATH, "w", encoding="utf-8") as file:
                json.dump(SAMPLE_DATA, file, indent=4, ensure_ascii=False)
        except OSError:
            pass
        return [normalize_item(dict(m)) for m in SAMPLE_DATA]

    try:
        with open(DATA_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
            if not isinstance(data, list):
                return []
            return [normalize_item(m) for m in data]
    except (OSError, json.JSONDecodeError):
        return [normalize_item(dict(m)) for m in SAMPLE_DATA]


manwha_list = load_data()


def save_data():
    try:
        with open(DATA_PATH, "w", encoding="utf-8") as file:
            json.dump(manwha_list, file, indent=4, ensure_ascii=False)
        return True
    except OSError as exc:
        messagebox.showerror("Save Error", f"Could not save the library.\n\n{exc}")
        return False


# ============================================================
# GENRES
# ============================================================
# Genres are tracked as their own persisted list, separate from whatever
# genres happen to be assigned to items right now. That way a genre can be
# created ahead of time (before any manhwa uses it) and won't disappear the
# moment the last manhwa using it is deleted or reassigned.


def load_genres():
    defaults = {
        "Action": BLUE,
        "Fantasy": PURPLE,
        "Survival": DANGER,
        "Romance": "#FF83C2",
        "Adventure": GOLD,
        "Mystery": "#69D8FF",
    }
    if not os.path.exists(GENRES_PATH):
        default = sorted(
            {
                m.get("genre", "").strip()
                for m in SAMPLE_DATA
                if m.get("genre", "").strip()
            }
        )
        try:
            with open(GENRES_PATH, "w", encoding="utf-8") as file:
                json.dump(
                    {"genres": default, "colors": {g: defaults.get(g, BLUE) for g in default}},
                    file,
                    indent=4,
                    ensure_ascii=False,
                )
        except OSError:
            pass
        return default, {g: defaults.get(g, BLUE) for g in default}

    try:
        with open(GENRES_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
            if isinstance(data, list):
                genres = [g.strip() for g in data if isinstance(g, str) and g.strip()]
                return genres, {g: defaults.get(g, BLUE) for g in genres}
            if isinstance(data, dict):
                genres = [
                    g.strip()
                    for g in data.get("genres", [])
                    if isinstance(g, str) and g.strip()
                ]
                colors = {
                    g: value
                    for g, value in data.get("colors", {}).items()
                    if g in genres and isinstance(value, str)
                }
                return genres, {
                    g: colors.get(g, defaults.get(g, BLUE)) for g in genres
                }
            return [], {}
    except (OSError, json.JSONDecodeError):
        return [], {}


custom_genres, genre_colors = load_genres()


def save_genres():
    try:
        with open(GENRES_PATH, "w", encoding="utf-8") as file:
            json.dump(
                {"genres": custom_genres, "colors": genre_colors},
                file,
                indent=4,
                ensure_ascii=False,
            )
        return True
    except OSError as exc:
        messagebox.showerror("Save Error", f"Could not save genres.\n\n{exc}")
        return False


def all_genres():
    from_items = {
        m.get("genre", "").strip() for m in manwha_list if m.get("genre", "").strip()
    }
    return sorted(set(custom_genres) | from_items)


# ============================================================
# ARTWORK
# ============================================================
# Provides a local fallback background and generated poster artwork so the
# app remains usable when an image asset is unavailable.


def hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def generate_manhwa_background(path, size=(1920, 1200), seed=7):
    rnd = random.Random(seed)
    w, h = size

    top_color = (9, 14, 26)
    bottom_color = (32, 20, 62)

    img = Image.new("RGB", size, top_color)
    draw = ImageDraw.Draw(img)

    for y in range(h):
        t = y / h
        r = int(top_color[0] + (bottom_color[0] - top_color[0]) * t)
        g = int(top_color[1] + (bottom_color[1] - top_color[1]) * t)
        b = int(top_color[2] + (bottom_color[2] - top_color[2]) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    img = img.convert("RGBA")

    # Soft glow orbs
    glow_layer = Image.new("RGBA", size, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_layer)
    orbs = [
        (int(w * 0.80), int(h * 0.20), 460, (99, 91, 255, 95)),
        (int(w * 0.14), int(h * 0.78), 400, (78, 165, 255, 70)),
        (int(w * 0.55), int(h * 0.90), 340, (181, 140, 255, 60)),
    ]
    for cx, cy, r, color in orbs:
        glow_draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(130))
    img = Image.alpha_composite(img, glow_layer)

    draw = ImageDraw.Draw(img, "RGBA")

    # A moonlit skyline and scattered stars create a stronger story-world
    # atmosphere without using external artwork.
    sky_layer = Image.new("RGBA", size, (0, 0, 0, 0))
    sky_draw = ImageDraw.Draw(sky_layer, "RGBA")
    moon_x, moon_y, moon_r = int(w * 0.78), int(h * 0.22), 92
    sky_draw.ellipse(
        [moon_x - moon_r, moon_y - moon_r, moon_x + moon_r, moon_y + moon_r],
        fill=(219, 228, 255, 42),
        outline=(226, 234, 255, 85),
        width=3,
    )
    for _ in range(95):
        sx = rnd.randint(30, w - 30)
        sy = rnd.randint(25, int(h * 0.62))
        radius = rnd.choice([1, 1, 1, 2])
        alpha = rnd.randint(35, 110)
        sky_draw.ellipse(
            [sx - radius, sy - radius, sx + radius, sy + radius],
            fill=(218, 229, 255, alpha),
        )
    skyline_y = int(h * 0.84)
    for bx in range(-40, w + 80, 95):
        bh = rnd.randint(45, 190)
        sky_draw.rectangle(
            [bx, skyline_y - bh, bx + rnd.randint(55, 110), h],
            fill=(4, 8, 18, 135),
        )
    sky_layer = sky_layer.filter(ImageFilter.GaussianBlur(0.4))
    img = Image.alpha_composite(img, sky_layer)
    draw = ImageDraw.Draw(img, "RGBA")

    # Manga-style speed lines fanning from the top-right corner
    cx, cy = int(w * 0.92), int(h * 0.02)
    for _ in range(150):
        angle = rnd.uniform(2.35, 3.55)
        length = rnd.uniform(300, 1700)
        width_px = rnd.choice([1, 1, 1, 2])
        alpha = rnd.randint(5, 20)
        ex = cx + length * math.cos(angle)
        ey = cy + length * math.sin(angle)
        draw.line([(cx, cy), (ex, ey)], fill=(255, 255, 255, alpha), width=width_px)

    # Halftone dot texture, lower-left corner (classic print-manga texture)
    spacing = 22
    y0, y1 = int(h * 0.55), h
    x0, x1 = 0, int(w * 0.55)
    for gy in range(y0, y1, spacing):
        for gx in range(x0, x1, spacing):
            t = 1 - (
                ((gx - x0) / max(1, x1 - x0)) * 0.5
                + ((gy - y0) / max(1, y1 - y0)) * 0.5
            )
            radius = max(0.0, 4.6 * t * rnd.uniform(0.7, 1.0))
            if radius > 0.4:
                draw.ellipse(
                    [gx - radius, gy - radius, gx + radius, gy + radius],
                    fill=(99, 91, 255, 26),
                )

    # Faint comic-panel divider lines
    panel_color = (255, 255, 255, 12)
    draw.line([(0, int(h * 0.37)), (w, int(h * 0.33))], fill=panel_color, width=2)
    draw.line([(int(w * 0.63), 0), (int(w * 0.71), h)], fill=panel_color, width=2)

    img = img.convert("RGB")
    try:
        img.save(path, "PNG")
    except OSError:
        pass
    return img


# ============================================================
# APPLICATION
# ============================================================


class ManhwaTracker(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title(APP_NAME)
        self.geometry("1450x900")
        self.minsize(1100, 700)
        self.configure(fg_color=BG)

        self.current_filter = "All"
        self.search_text = ""
        self.sort_mode = SORT_OPTIONS[0]
        self.current_reading_id = None

        self.poster_cache = {}
        self.cover_cache = {}

        self.build_shell()
        self.build_background()
        self.bind_shortcuts()
        self.refresh()

    def bind_shortcuts(self):
        self.bind_all("<Control-n>", lambda event: self.open_add_window())
        self.bind_all("<Control-f>", lambda event: self.focus_search())
        self.bind_all("<Control-r>", lambda event: self.refresh())
        self.bind_all("<Escape>", lambda event: self.clear_search())

    def focus_search(self):
        self.search_entry.focus_set()
        self.search_entry.select_range(0, "end")

    def clear_search(self):
        self.search_entry.delete(0, "end")
        self.on_search()

    # --------------------------------------------------------
    # Right-side background artwork
    # --------------------------------------------------------

    def build_background(self):
        if not os.path.exists(BACKGROUND_PATH):
            generate_manhwa_background(BACKGROUND_PATH)

        try:
            image = Image.open(BACKGROUND_PATH).convert("RGB")
            image = image.filter(ImageFilter.GaussianBlur(0.35))
            image = ImageEnhance.Color(image).enhance(1.35)
            image = ImageEnhance.Contrast(image).enhance(1.18)
            image = ImageEnhance.Brightness(image).enhance(0.72)

            self.update_idletasks()
            target_w = max(self.main.winfo_width(), 1100)
            target_h = max(self.main.winfo_height(), 700)

            src_w, src_h = image.size
            scale = max(target_w / src_w, target_h / src_h)
            new_size = (max(1, int(src_w * scale)), max(1, int(src_h * scale)))
            image = image.resize(new_size, Image.Resampling.LANCZOS)

            left = max(0, (image.width - target_w) // 2)
            top = max(0, (image.height - target_h) // 2)
            image = image.crop((left, top, left + target_w, top + target_h))

            self.background_photo = ctk.CTkImage(
                light_image=image, dark_image=image, size=(target_w, target_h)
            )

            self.background_label = ctk.CTkLabel(
                self.main,
                text="",
                image=self.background_photo,
                fg_color="transparent",
                corner_radius=0,
            )
            self.background_label.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.background_label.lower()
        except Exception:
            self.background_label = None

    # --------------------------------------------------------
    # Poster art (per-card genre-tinted halftone thumbnail)
    # --------------------------------------------------------

    def get_poster_image(self, genre, color, size=(252, 104)):
        key = (genre or "Unknown", size)
        if key in self.poster_cache:
            return self.poster_cache[key]

        w, h = size
        base = hex_to_rgb(color)
        img = Image.new("RGBA", size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(img, "RGBA")

        top = (18, 22, 38)
        for y in range(h):
            t = y / h
            r = int(top[0] + (base[0] - top[0]) * t * 0.6)
            g = int(top[1] + (base[1] - top[1]) * t * 0.6)
            b = int(top[2] + (base[2] - top[2]) * t * 0.6)
            draw.line([(0, y), (w, y)], fill=(r, g, b, 255))

        # Soft glow behind where the genre symbol sits, so the icon reads
        # as a deliberate focal point instead of floating in empty space.
        glow = Image.new("RGBA", size, (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow, "RGBA")
        gcx, gcy = int(w * 0.5), int(h * 0.46)
        gr = int(min(w, h) * 0.48)
        glow_draw.ellipse([gcx - gr, gcy - gr, gcx + gr, gcy + gr], fill=(*base, 90))
        glow = glow.filter(ImageFilter.GaussianBlur(max(1, int(gr * 0.35))))
        img = Image.alpha_composite(img, glow)
        draw = ImageDraw.Draw(img, "RGBA")

        rnd = random.Random(abs(hash(genre or "Unknown")) % 9999)
        # Full-bleed diagonal panels make generated artwork read like a
        # deliberate manhwa banner rather than a centered icon on a blank card.
        draw.polygon(
            [(0, int(h * 0.72)), (int(w * 0.48), 0), (int(w * 0.72), 0), (0, h)],
            fill=(*base, 42),
        )
        draw.polygon(
            [(int(w * 0.72), h), (w, int(h * 0.26)), (w, h)],
            fill=(255, 255, 255, 18),
        )
        draw.line(
            [(int(w * 0.05), h), (int(w * 0.62), 0)],
            fill=(255, 255, 255, 48),
            width=max(2, int(h * 0.025)),
        )

        for gy in range(0, h, 9):
            for gx in range(0, w, 9):
                if rnd.random() < 0.45:
                    radius = rnd.uniform(0.6, 2.0)
                    draw.ellipse(
                        [gx - radius, gy - radius, gx + radius, gy + radius],
                        fill=(*base, 60),
                    )

        img = img.filter(ImageFilter.SMOOTH)
        ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=size)
        self.poster_cache[key] = ctk_img
        return ctk_img

    # --------------------------------------------------------
    # Per-manhwa cover art
    # --------------------------------------------------------

    def save_cover_image(self, source_path):
        try:
            img = Image.open(source_path).convert("RGB")
        except Exception as exc:
            messagebox.showerror("Image Error", f"Could not load that image.\n\n{exc}")
            return ""

        max_dim = 900
        if max(img.size) > max_dim:
            scale = max_dim / max(img.size)
            img = img.resize(
                (max(1, int(img.width * scale)), max(1, int(img.height * scale))),
                Image.Resampling.LANCZOS,
            )

        filename = f"cover_{uuid.uuid4().hex}.png"
        dest = os.path.join(COVERS_DIR, filename)
        try:
            img.save(dest, "PNG")
        except OSError as exc:
            messagebox.showerror(
                "Save Error", f"Could not save the cover image.\n\n{exc}"
            )
            return ""
        return filename

    def get_cover_image(self, filename, size=(252, 104)):
        if not filename:
            return None

        key = (filename, size)
        if key in self.cover_cache:
            return self.cover_cache[key]

        path = os.path.join(COVERS_DIR, filename)
        if not os.path.exists(path):
            return None

        try:
            img = Image.open(path).convert("RGB")
        except Exception:
            return None

        w, h = size
        src_w, src_h = img.size
        scale = max(w / src_w, h / src_h)
        new_size = (max(1, int(src_w * scale)), max(1, int(src_h * scale)))
        img = img.resize(new_size, Image.Resampling.LANCZOS)

        left = max(0, (img.width - w) // 2)
        top = max(0, (img.height - h) // 2)
        img = img.crop((left, top, left + w, top + h))

        ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=size)
        self.cover_cache[key] = ctk_img
        return ctk_img

    # --------------------------------------------------------
    # Shell
    # --------------------------------------------------------

    def build_shell(self):
        self.overlay = ctk.CTkFrame(
            self,
            fg_color=BG,
            corner_radius=0,
        )
        self.overlay.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.sidebar = ctk.CTkFrame(
            self.overlay,
            width=255,
            corner_radius=0,
            fg_color="#0D1128",
            border_width=1,
            border_color="#3A3D78",
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkFrame(
            self.sidebar,
            width=2,
            fg_color="#25295E",
            corner_radius=0,
        ).place(relx=1.0, rely=0, relheight=1, anchor="ne")

        self.main = ctk.CTkFrame(
            self.overlay,
            fg_color="transparent",
            corner_radius=0,
        )
        self.main.pack(side="left", fill="both", expand=True)

        self.build_main_gradient()
        self.build_sidebar()
        self.build_main_header()
        self.build_dashboard()
        self.build_feature_banner()
        self.build_library_header()

        self.library_scroll = ctk.CTkScrollableFrame(
            self.main,
            fg_color="transparent",
            scrollbar_button_color="#373B7A",
            scrollbar_button_hover_color="#565CC0",
        )
        self.library_scroll.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=(0, 24),
        )

    def build_main_gradient(self):
        width, height = 1600, 1000
        gradient = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(gradient)
        top = (10, 8, 28)
        middle = (18, 20, 60)
        bottom = (5, 9, 20)

        for y in range(height):
            position = y / max(1, height - 1)
            if position < 0.58:
                local = position / 0.58
                start, end = top, middle
            else:
                local = (position - 0.58) / 0.42
                start, end = middle, bottom
            color = tuple(
                int(start[channel] + (end[channel] - start[channel]) * local)
                for channel in range(3)
            )
            draw.line([(0, y), (width, y)], fill=color)

        self.main_gradient_image = ctk.CTkImage(
            light_image=gradient,
            dark_image=gradient,
            size=(width, height),
        )
        gradient_label = ctk.CTkLabel(
            self.main,
            text="",
            image=self.main_gradient_image,
            fg_color="transparent",
            corner_radius=0,
        )
        gradient_label.place(relx=0, rely=0, relwidth=1, relheight=1)
        gradient_label.lower()

    # --------------------------------------------------------
    # Sidebar
    # --------------------------------------------------------

    def build_sidebar(self):
        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=24, pady=(28, 24))

        icon = ctk.CTkLabel(
            brand,
            text="\u25c8",
            font=("Segoe UI Symbol", 35),
            text_color=BLUE,
        )
        icon.pack(side="left", padx=(0, 10))

        brand_text = ctk.CTkFrame(brand, fg_color="transparent")
        brand_text.pack(side="left")

        ctk.CTkLabel(
            brand_text,
            text="MANHWA",
            font=("Segoe UI", 24, "bold"),
            text_color=TEXT,
        ).pack(anchor="w")

        ctk.CTkLabel(
            brand_text,
            text="TRACKER",
            font=("Segoe UI", 11, "bold"),
            text_color=ACCENT,
        ).pack(anchor="w")

        ctk.CTkFrame(
            self.sidebar,
            height=1,
            fg_color="#292D63",
        ).pack(fill="x", padx=22, pady=(0, 20))

        ctk.CTkLabel(
            self.sidebar,
            text="LIBRARY",
            font=("Segoe UI", 10, "bold"),
            text_color="#65718A",
        ).pack(anchor="w", padx=24, pady=(0, 8))

        self.nav_buttons = {}
        self.nav_buttons["All"] = self.make_nav_button("\u2302   Home", "All")
        self.nav_buttons["Favorites"] = self.make_nav_button(
            "\u2605   Favorites", "Favorites"
        )
        self.nav_buttons["Ongoing"] = self.make_nav_button(
            "\u25b6   Ongoing", "Ongoing"
        )
        self.nav_buttons["Completed"] = self.make_nav_button(
            "\u2713   Completed", "Completed"
        )

        for button in self.nav_buttons.values():
            button.configure(fg_color="transparent", border_width=0)
        genre_header = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        genre_header.pack(fill="x", padx=24, pady=(28, 8))

        ctk.CTkLabel(
            genre_header,
            text="GENRES",
            font=("Segoe UI", 10, "bold"),
            text_color="#65718A",
        ).pack(side="left")

        ctk.CTkButton(
            genre_header,
            text="+  Add",
            width=54,
            height=22,
            corner_radius=8,
            font=("Segoe UI", 10, "bold"),
            fg_color="#171A3B",
            hover_color="#292D63",
            text_color=ACCENT,
            command=self.open_add_genre_dialog,
        ).pack(side="right")

        self.genre_container = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent",
        )
        self.genre_container.pack(fill="x", padx=14)

        bottom = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=18, pady=18)

        ctk.CTkButton(
            bottom,
            text="+   ADD MANHWA",
            height=46,
            corner_radius=12,
            font=("Segoe UI", 13, "bold"),
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            border_width=1,
            border_color="#9890FF",
            command=self.open_add_window,
        ).pack(fill="x")

        ctk.CTkLabel(
            bottom,
            text="Your stories. Your library.",
            font=("Segoe UI", 10),
            text_color="#5E6880",
        ).pack(pady=(11, 0))

    def make_nav_button(self, text, value):
        button = ctk.CTkButton(
            self.sidebar,
            text=text,
            anchor="w",
            height=42,
            corner_radius=12,
            font=("Segoe UI", 13),
            fg_color="transparent",
            hover_color="#1B2050",
            text_color="#AEB7CB",
            border_width=0,
            command=lambda v=value: self.set_filter(v),
        )
        button.pack(fill="x", padx=13, pady=2)
        return button

    def refresh_genres(self):
        for widget in self.genre_container.winfo_children():
            widget.destroy()

        genres = all_genres()

        if not genres:
            ctk.CTkLabel(
                self.genre_container,
                text="No genres yet",
                font=("Segoe UI", 11),
                text_color="#4C5772",
            ).pack(anchor="w", pady=(2, 4))
            return

        for genre in genres:
            count = sum(1 for m in manwha_list if m.get("genre", "") == genre)
            accent = self.genre_color(genre)

            row = ctk.CTkFrame(self.genre_container, fg_color="transparent")
            row.pack(fill="x", pady=1)

            btn = ctk.CTkButton(
                row,
                text=f"\u25cf   {genre}",
                anchor="w",
                height=34,
                corner_radius=9,
                font=("Segoe UI", 12),
                fg_color="transparent",
                hover_color="#1B2050",
                text_color="#909BB0",
                border_width=1,
                border_color="#24295A",
                command=lambda g=genre: self.set_filter(g),
            )
            btn.pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                row,
                text="",
                width=5,
                height=22,
                corner_radius=3,
                fg_color=accent,
            ).pack(side="left", padx=(4, 3))

            ctk.CTkLabel(
                row,
                text=str(count),
                width=18,
                font=("Segoe UI", 10, "bold"),
                text_color="#536078",
            ).pack(side="left", padx=(2, 0))

            ctk.CTkButton(
                row,
                text="\u00d7",
                width=22,
                height=22,
                corner_radius=11,
                font=("Segoe UI", 13, "bold"),
                fg_color="transparent",
                hover_color="#2A1620",
                text_color="#5C6884",
                command=lambda g=genre: self.delete_genre(g),
            ).pack(side="left", padx=(2, 0))

    def open_add_genre_dialog(self):
        window = ctk.CTkToplevel(self)
        window.title("Add Genre")
        window.geometry("390x285")
        window.resizable(False, False)
        window.configure(fg_color="#111329")
        window.transient(self)
        window.grab_set()

        ctk.CTkLabel(
            window,
            text="Create a genre",
            font=("Segoe UI", 20, "bold"),
            text_color=TEXT,
        ).pack(anchor="w", padx=24, pady=(22, 3))
        ctk.CTkLabel(
            window,
            text="Choose a name and an accent color for its cards.",
            font=("Segoe UI", 11),
            text_color=MUTED,
        ).pack(anchor="w", padx=24, pady=(0, 18))

        name_entry = ctk.CTkEntry(
            window,
            height=40,
            placeholder_text="Genre name",
            fg_color="#191B3A",
            border_color="#45488B",
        )
        name_entry.pack(fill="x", padx=24)

        color_state = {"value": BLUE}
        color_row = ctk.CTkFrame(window, fg_color="transparent")
        color_row.pack(fill="x", padx=24, pady=16)
        swatch = ctk.CTkLabel(
            color_row,
            text="",
            width=32,
            height=32,
            corner_radius=8,
            fg_color=color_state["value"],
        )
        swatch.pack(side="left", padx=(0, 10))

        def choose_color():
            selected = colorchooser.askcolor(
                color=color_state["value"],
                title="Choose genre color",
                parent=window,
            )[1]
            if selected:
                color_state["value"] = selected
                swatch.configure(fg_color=selected)

        ctk.CTkButton(
            color_row,
            text="CHOOSE COLOR",
            height=32,
            corner_radius=9,
            fg_color="#292B5E",
            hover_color="#3B3E82",
            command=choose_color,
        ).pack(side="left")

        buttons = ctk.CTkFrame(window, fg_color="transparent")
        buttons.pack(fill="x", padx=24, pady=(4, 22))

        def save_form():
            name = name_entry.get().strip()
            if not name:
                messagebox.showwarning("Missing Name", "Enter a genre name.", parent=window)
                return
            if name.lower() in {g.lower() for g in all_genres()}:
                messagebox.showinfo(
                    "Already Exists", f'"{name}" is already a genre.', parent=window
                )
                return
            custom_genres.append(name)
            genre_colors[name] = color_state["value"]
            if save_genres():
                self.refresh()
                window.destroy()

        ctk.CTkButton(
            buttons,
            text="CANCEL",
            width=100,
            height=38,
            fg_color="#24264C",
            hover_color="#323568",
            command=window.destroy,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            buttons,
            text="ADD GENRE",
            width=120,
            height=38,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            command=save_form,
        ).pack(side="right")
        name_entry.focus()

    def delete_genre(self, genre):
        count = sum(1 for m in manwha_list if m.get("genre", "") == genre)

        if count:
            confirmed = messagebox.askyesno(
                "Delete Genre",
                f'Delete "{genre}"? {count} manhwa currently in this genre '
                f"will be set to Uncategorized.",
            )
        else:
            confirmed = messagebox.askyesno("Delete Genre", f'Delete "{genre}"?')

        if not confirmed:
            return

        if genre in custom_genres:
            custom_genres.remove(genre)
        genre_colors.pop(genre, None)
        save_genres()

        changed = False
        for m in manwha_list:
            if m.get("genre", "") == genre:
                m["genre"] = ""
                changed = True
        if changed:
            save_data()

        if self.current_filter == genre:
            self.set_filter("All")
        else:
            self.refresh()

    # --------------------------------------------------------
    # Header
    # --------------------------------------------------------

    def build_main_header(self):
        header = ctk.CTkFrame(self.main, fg_color="transparent", height=92)
        header.pack(fill="x", padx=30, pady=(22, 0))
        header.pack_propagate(False)

        title_block = ctk.CTkFrame(header, fg_color="transparent")
        title_block.pack(side="left", fill="y")

        ctk.CTkLabel(
            title_block,
            text="Good Stories.",
            font=("Segoe UI", 28, "bold"),
            text_color=TEXT,
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_block,
            text="Better Days.",
            font=("Segoe UI", 28, "bold"),
            text_color="#A6B9FF",
        ).pack(anchor="w")

        search_shell = ctk.CTkFrame(
            header,
            width=360,
            height=46,
            corner_radius=23,
            fg_color="#12152E",
            border_width=1,
            border_color="#45488B",
        )
        search_shell.pack(side="right", pady=11)
        search_shell.pack_propagate(False)

        ctk.CTkLabel(
            search_shell,
            text="\u2315",
            font=("Segoe UI", 23),
            text_color="#8FA6D8",
        ).pack(side="left", padx=(15, 4))

        self.search_entry = ctk.CTkEntry(
            search_shell,
            placeholder_text="Search manhwa...",
            font=("Segoe UI", 13),
            text_color=TEXT,
            placeholder_text_color="#6980A5",
            fg_color="transparent",
            border_width=0,
        )
        self.search_entry.pack(side="left", fill="both", expand=True, padx=(0, 12))
        self.search_entry.bind("<KeyRelease>", self.on_search)

    # --------------------------------------------------------
    # Dashboard
    # --------------------------------------------------------

    def build_dashboard(self):
        self.stats = ctk.CTkFrame(self.main, fg_color="transparent")
        self.stats.pack(fill="x", padx=30, pady=(3, 21))

        self.total_stat = self.make_stat_card(self.stats, "TOTAL", "0", BLUE, "\u25a6")
        self.ongoing_stat = self.make_stat_card(
            self.stats, "ONGOING", "0", GREEN, "\u25b6"
        )
        self.completed_stat = self.make_stat_card(
            self.stats, "COMPLETED", "0", PURPLE, "\u2713"
        )
        self.favorites_stat = self.make_stat_card(
            self.stats, "FAVORITES", "0", GOLD, "\u2605"
        )
        self.genre_stat = self.make_stat_card(
            self.stats, "GENRES", "0", "#69D8FF", "\u2726"
        )

    def make_stat_card(self, parent, label, value, accent, symbol):
        card = ctk.CTkFrame(
            parent,
            height=90,
            corner_radius=18,
            fg_color="#151735",
            border_width=1,
            border_color=BORDER,
        )
        card.pack(side="left", fill="x", expand=True, padx=5)
        card.pack_propagate(False)

        ctk.CTkFrame(
            card,
            height=4,
            fg_color=accent,
            corner_radius=999,
        ).pack(fill="x", padx=12, pady=(12, 0))

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=14, pady=(9, 14))

        icon = ctk.CTkLabel(
            content,
            text=symbol,
            font=("Segoe UI Symbol", 22),
            text_color=accent,
        )
        icon.pack(side="left", padx=(0, 12))

        text = ctk.CTkFrame(content, fg_color="transparent")
        text.pack(side="left", pady=3)

        ctk.CTkLabel(
            text,
            text=label,
            font=("Segoe UI", 10, "bold"),
            text_color="#68748B",
        ).pack(anchor="w")

        value_label = ctk.CTkLabel(
            text,
            text=value,
            font=("Segoe UI", 23, "bold"),
            text_color=TEXT,
        )
        value_label.pack(anchor="w")

        return value_label

    def update_stats(self):
        total = len(manwha_list)
        ongoing = sum(
            1 for m in manwha_list if m.get("status", "").lower() == "ongoing"
        )
        completed = sum(
            1 for m in manwha_list if m.get("status", "").lower() == "completed"
        )
        favorites = sum(1 for m in manwha_list if m.get("favorite"))
        genres = len({m.get("genre", "") for m in manwha_list if m.get("genre", "")})

        self.total_stat.configure(text=str(total))
        self.ongoing_stat.configure(text=str(ongoing))
        self.completed_stat.configure(text=str(completed))
        self.favorites_stat.configure(text=str(favorites))
        self.genre_stat.configure(text=str(genres))

        if hasattr(self, "feature_status"):
            reading = [
                m
                for m in manwha_list
                if m.get("status", "").lower() == "ongoing"
                and (m.get("chapter", 0) or 0) > 0
            ]
            reading.sort(
                key=lambda m: (
                    bool(m.get("current_reading")),
                    m.get("added", ""),
                ),
                reverse=True,
            )

            if reading:
                current = next(
                    (m for m in reading if m.get("id") == self.current_reading_id),
                    reading[0],
                )
                self.current_reading_id = current.get("id")
                self.feature_title.configure(
                    text=current.get("title", "Untitled story")
                )
                chapter = current.get("chapter", 0) or 0
                total = current.get("total_chapters", 0) or 0
                progress = f"Chapter {chapter}"
                if total:
                    progress += f" of {total}"
                self.feature_status.configure(
                    text=f"{progress} · {current.get('genre', 'Uncategorized')}"
                )
                if total:
                    self.feature_progress.set(max(0.0, min(1.0, chapter / total)))
                    self.feature_progress_label.configure(
                        text=f"{round((chapter / total) * 100)}% complete"
                    )
                else:
                    self.feature_progress.set(0)
                    self.feature_progress_label.configure(text="Progress not capped")
                self.feature_read_button.configure(
                    state="normal" if current.get("link") else "disabled",
                    command=lambda url=current.get("link", ""): self.open_link(url),
                )
                self.current_reading_combo.configure(
                    values=[m.get("title", "Untitled story") for m in reading]
                )
                self.current_reading_combo.set(current.get("title", "Untitled story"))
            else:
                self.current_reading_id = None
                self.feature_title.configure(text="Nothing in progress")
                self.feature_status.configure(
                    text="Add an ongoing story with a chapter to start reading"
                )
                self.feature_progress.set(0)
                self.feature_progress_label.configure(text="Your next chapter awaits")
                self.feature_read_button.configure(state="disabled")
                self.current_reading_combo.configure(values=["No stories in progress"])
                self.current_reading_combo.set("No stories in progress")

    def change_current_reading(self, title):
        selected = next(
            (
                m
                for m in manwha_list
                if m.get("title") == title and m.get("status", "").lower() == "ongoing"
            ),
            None,
        )
        if selected is None:
            return
        for item in manwha_list:
            item["current_reading"] = item.get("id") == selected.get("id")
        self.current_reading_id = selected.get("id")
        save_data()
        self.update_stats()

    def build_feature_banner(self):
        banner = ctk.CTkFrame(
            self.main,
            height=170,
            fg_color="#19133D",
            corner_radius=20,
            border_width=1,
            border_color="#6760C2",
        )
        banner.pack(fill="x", padx=30, pady=(0, 18))
        banner.pack_propagate(False)

        gradient = Image.new("RGB", (1400, 170))
        gradient_draw = ImageDraw.Draw(gradient)
        purple = (61, 36, 126)
        blue = (24, 62, 145)
        black = (5, 9, 24)
        for x in range(gradient.width):
            position = x / max(1, gradient.width - 1)
            if position < 0.52:
                local = position / 0.52
                start, end = purple, blue
            else:
                local = (position - 0.52) / 0.48
                start, end = blue, black
            color = tuple(
                int(start[channel] + (end[channel] - start[channel]) * local)
                for channel in range(3)
            )
            gradient_draw.line([(x, 0), (x, gradient.height)], fill=color)

        self.feature_gradient_image = ctk.CTkImage(
            light_image=gradient,
            dark_image=gradient,
            size=(1400, 170),
        )
        gradient_label = ctk.CTkLabel(
            banner,
            text="",
            image=self.feature_gradient_image,
            corner_radius=20,
        )
        gradient_label.place(relx=0, rely=0, relwidth=1, relheight=1)
        gradient_label.lower()

        left = ctk.CTkFrame(banner, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=22, pady=18)

        ctk.CTkLabel(
            left,
            text="CURRENTLY READING",
            font=("Segoe UI", 10, "bold"),
            text_color="#D4C9FF",
        ).pack(anchor="w")

        self.feature_title = ctk.CTkLabel(
            left,
            text="Nothing in progress",
            font=("Segoe UI", 21, "bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.feature_title.pack(anchor="w")

        self.feature_status = ctk.CTkLabel(
            left,
            text="Add an ongoing story with a chapter to start reading",
            font=("Segoe UI", 11),
            text_color="#C0C7F7",
            anchor="w",
        )
        self.feature_status.pack(anchor="w", pady=(4, 0))

        self.feature_progress_label = ctk.CTkLabel(
            left,
            text="Your next chapter awaits",
            font=("Segoe UI", 10, "bold"),
            text_color="#9BA0FF",
        )
        self.feature_progress_label.pack(anchor="w", pady=(12, 2))

        self.feature_progress = ctk.CTkProgressBar(
            left,
            height=7,
            corner_radius=4,
            progress_color="#B08CFF",
            fg_color="#25295E",
        )
        self.feature_progress.pack(fill="x", pady=(0, 0))
        self.feature_progress.set(0)

        right = ctk.CTkFrame(banner, fg_color="transparent")
        right.pack(side="right", padx=20, pady=18)

        self.current_reading_combo = ctk.CTkComboBox(
            right,
            values=["No stories in progress"],
            width=220,
            height=34,
            corner_radius=10,
            font=("Segoe UI", 11),
            fg_color="#151B43",
            border_color="#7169CC",
            button_color="#3C4CA0",
            button_hover_color="#5365C7",
            command=self.change_current_reading,
        )
        self.current_reading_combo.pack(pady=(0, 8))
        self.current_reading_combo.set("Choose a story")

        self.feature_read_button = ctk.CTkButton(
            right,
            text="OPEN NEXT CHAPTER  ↗",
            height=32,
            corner_radius=10,
            font=("Segoe UI", 10, "bold"),
            fg_color="#7567FF",
            hover_color="#998FFF",
            state="disabled",
        )
        self.feature_read_button.pack(pady=(0, 8))

        mini = ctk.CTkFrame(
            right,
            width=260,
            height=74,
            fg_color="#1A1D47",
            corner_radius=16,
            border_width=1,
            border_color="#4A4D96",
        )
        mini.pack_propagate(False)

        rows = ctk.CTkFrame(mini, fg_color="transparent")
        rows.pack(fill="both", expand=True, padx=14, pady=10)

        ctk.CTkLabel(
            rows,
            text="READING STREAK",
            font=("Segoe UI", 9, "bold"),
            text_color="#8FB5FF",
        ).pack(anchor="w")

        ctk.CTkLabel(
            rows,
            text="Keep your next chapter close.",
            font=("Segoe UI", 12),
            text_color=TEXT,
        ).pack(anchor="w", pady=(6, 0))

    # --------------------------------------------------------
    # Library Header
    # --------------------------------------------------------

    def build_library_header(self):
        row = ctk.CTkFrame(self.main, height=48, fg_color="transparent")
        row.pack(fill="x", padx=30, pady=(0, 8))
        row.pack_propagate(False)

        self.library_title = ctk.CTkLabel(
            row,
            text="All Manhwa",
            font=("Segoe UI", 20, "bold"),
            text_color=TEXT,
        )
        self.library_title.pack(side="left")

        self.result_label = ctk.CTkLabel(
            row,
            text="",
            font=("Segoe UI", 11),
            text_color=MUTED,
        )
        self.result_label.pack(side="left", padx=10)

        self.sort_combo = ctk.CTkComboBox(
            row,
            values=SORT_OPTIONS,
            width=150,
            height=36,
            corner_radius=9,
            font=("Segoe UI", 11),
            fg_color="#10182A",
            border_color=BORDER,
            button_color="#18223A",
            button_hover_color="#253252",
            command=self.on_sort_change,
        )
        self.sort_combo.pack(side="right", padx=(8, 0))
        self.sort_combo.set(self.sort_mode)

        self.status_combo = ctk.CTkComboBox(
            row,
            values=["All Status", "Ongoing", "Completed", "Hiatus"],
            width=125,
            height=36,
            corner_radius=9,
            font=("Segoe UI", 11),
            fg_color="#10182A",
            border_color=BORDER,
            button_color="#18223A",
            button_hover_color="#253252",
            command=self.on_header_status_change,
        )
        self.status_combo.pack(side="right", padx=(8, 0))
        self.status_combo.set("All Status")

        self.genre_combo = ctk.CTkComboBox(
            row,
            values=["All Genres"],
            width=135,
            height=36,
            corner_radius=9,
            font=("Segoe UI", 11),
            fg_color="#10182A",
            border_color=BORDER,
            button_color="#18223A",
            button_hover_color="#253252",
            command=self.on_header_genre_change,
        )
        self.genre_combo.pack(side="right")
        self.genre_combo.set("All Genres")

    # --------------------------------------------------------
    # Filtering / sorting
    # --------------------------------------------------------

    def set_filter(self, value):
        self.current_filter = value
        self.search_text = self.search_entry.get().strip().lower()
        self.update_nav_state()

        if value in ("All", "Ongoing", "Completed"):
            self.genre_combo.set("All Genres")
            self.status_combo.set("All Status" if value == "All" else value)
        elif value == "Favorites":
            self.genre_combo.set("All Genres")
            self.status_combo.set("All Status")
        else:
            self.genre_combo.set(value)
            self.status_combo.set("All Status")

        self.refresh_cards()

    def update_nav_state(self):
        for value, button in self.nav_buttons.items():
            if self.current_filter == value:
                button.configure(
                    fg_color="#1C274C",
                    text_color="#FFFFFF",
                    border_width=1,
                    border_color="#3A4E83",
                )
            else:
                button.configure(
                    fg_color="transparent",
                    text_color="#AEB7CB",
                    border_width=0,
                )

    def on_header_genre_change(self, value):
        self.current_filter = "All" if value == "All Genres" else value
        self.status_combo.set("All Status")
        self.update_nav_state()
        self.refresh_cards()

    def on_header_status_change(self, value):
        self.current_filter = "All" if value == "All Status" else value
        self.genre_combo.set("All Genres")
        self.update_nav_state()
        self.refresh_cards()

    def on_sort_change(self, value):
        self.sort_mode = value
        self.refresh_cards()

    def on_search(self, event=None):
        self.search_text = self.search_entry.get().strip().lower()
        self.refresh_cards()

    def get_filtered(self):
        results = []

        for item in manwha_list:
            title = item.get("title", "")
            genre = item.get("genre", "")
            status = item.get("status", "")

            if self.search_text:
                haystack = f"{title} {genre} {status}".lower()
                if self.search_text not in haystack:
                    continue

            if self.current_filter == "Ongoing":
                if status.lower() != "ongoing":
                    continue
            elif self.current_filter == "Completed":
                if status.lower() != "completed":
                    continue
            elif self.current_filter == "Favorites":
                if not item.get("favorite"):
                    continue
            elif self.current_filter not in ("All", ""):
                if genre != self.current_filter:
                    continue

            results.append(item)

        def progress_key(item):
            total = item.get("total_chapters") or 0
            chapter = item.get("chapter") or 0
            return (chapter / total) if total else (chapter / 1000)

        if self.sort_mode == "Title A\u2013Z":
            results.sort(key=lambda m: m.get("title", "").lower())
        elif self.sort_mode == "Highest Rated":
            results.sort(key=lambda m: m.get("rating", 0), reverse=True)
        elif self.sort_mode == "Most Progress":
            results.sort(key=progress_key, reverse=True)
        else:  # Recently Added
            results.sort(key=lambda m: m.get("added", ""), reverse=True)

        return results

    # --------------------------------------------------------
    # Cards
    # --------------------------------------------------------

    def refresh_cards(self):
        for widget in self.library_scroll.winfo_children():
            widget.destroy()

        results = self.get_filtered()

        title = "All Manhwa" if self.current_filter == "All" else self.current_filter
        self.library_title.configure(text=title)

        count = len(results)
        self.result_label.configure(text=f"{count} item" + ("" if count == 1 else "s"))

        if not results:
            empty = ctk.CTkFrame(
                self.library_scroll,
                fg_color=CARD,
                corner_radius=16,
                border_width=1,
                border_color=BORDER,
            )
            empty.pack(fill="x", padx=6, pady=15)

            ctk.CTkLabel(
                empty,
                text="No stories found",
                font=("Segoe UI", 21, "bold"),
                text_color=TEXT,
            ).pack(pady=(40, 5))

            ctk.CTkLabel(
                empty,
                text="Try another search or add a new manhwa.",
                font=("Segoe UI", 12),
                text_color=MUTED,
            ).pack(pady=(0, 40))
            return

        # A tighter grid keeps cards compact while giving each one a clear
        # gutter so the full card surface remains easy to scan.
        columns = 5

        for col in range(columns):
            self.library_scroll.grid_columnconfigure(col, weight=1)

        for index, item in enumerate(results):
            row = index // columns
            col = index % columns
            self.make_card(item).grid(
                row=row, column=col, sticky="nsew", padx=8, pady=8
            )

    def make_card(self, item):
        card = ctk.CTkFrame(
            self.library_scroll,
            fg_color="#11142D",
            corner_radius=18,
            border_width=1,
            border_color="#363A7A",
        )

        ctk.CTkFrame(
            card,
            height=4,
            fg_color=self.genre_color(item.get("genre", "")),
            corner_radius=0,
        ).pack(fill="x")

        top = ctk.CTkFrame(card, fg_color="#171A3A", height=146, corner_radius=0)
        top.pack(fill="x")
        top.pack_propagate(False)

        genre = item.get("genre", "")
        accent = self.genre_color(genre)
        cover_filename = item.get("cover", "")
        # Generate a deliberately wide source image so CustomTkinter fills
        # the entire poster frame instead of centering a narrow banner.
        poster_size = (520, 142)
        cover_img = self.get_cover_image(cover_filename, size=poster_size)

        if cover_img:
            poster = ctk.CTkLabel(top, text="", image=cover_img, corner_radius=0)
            poster.pack(fill="both", expand=True)
        else:
            poster = ctk.CTkLabel(
                top,
                text="",
                image=self.get_poster_image(genre, accent, size=poster_size),
                corner_radius=0,
            )
            poster.pack(fill="both", expand=True)

            ctk.CTkLabel(
                poster,
                text=self.get_poster_symbol(genre),
                font=("Segoe UI Symbol", 46),
                text_color=accent,
            ).place(relx=0.5, rely=0.42, anchor="center")

            ctk.CTkLabel(
                poster,
                text=genre or "Manhwa",
                font=("Segoe UI", 10, "bold"),
                text_color="#C7CFE6",
            ).place(relx=0.5, rely=0.82, anchor="center")

        fav_on = bool(item.get("favorite"))
        ctk.CTkButton(
            poster,
            text="\u2605" if fav_on else "\u2606",
            width=22,
            height=22,
            corner_radius=11,
            fg_color="#12182A",
            hover_color="#1D2440",
            text_color=GOLD if fav_on else "#D8DEEC",
            font=("Segoe UI Symbol", 12, "bold"),
            command=lambda i=item: self.toggle_favorite(i),
        ).place(relx=0.90, rely=0.18, anchor="center")

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=12, pady=(10, 12))

        ctk.CTkLabel(
            body,
            text=item.get("title", "Untitled"),
            anchor="w",
            justify="left",
            wraplength=210,
            font=("Segoe UI", 13, "bold"),
            text_color=TEXT,
        ).pack(fill="x")

        rating = int(item.get("rating") or 0)
        stars = "\u2605" * rating + "\u2606" * (5 - rating)
        ctk.CTkLabel(
            body,
            text=stars,
            font=("Segoe UI Symbol", 11),
            text_color=GOLD if rating else "#3A4560",
        ).pack(anchor="w", pady=(1, 4))

        tags = ctk.CTkFrame(body, fg_color="transparent")
        tags.pack(fill="x", pady=(0, 4))

        genre_accent = self.genre_color(genre)
        self.make_pill(
            tags,
            genre or "Unknown",
            self.shade_color(genre_accent, 0.22),
            genre_accent,
        )
        self.make_status_pill(tags, item.get("status", "Unknown"))

        chapter = int(item.get("chapter") or 0)
        total = int(item.get("total_chapters") or 0)

        if total:
            progress = max(0.0, min(1.0, chapter / total))
            ctk.CTkLabel(
                body,
                text=f"Chapter {chapter} / {total}",
                anchor="w",
                font=("Segoe UI", 10),
                text_color="#8A96AE",
            ).pack(fill="x")
            bar = ctk.CTkProgressBar(
                body,
                height=5,
                corner_radius=3,
                progress_color=accent,
                fg_color="#1C2438",
            )
            bar.pack(fill="x", pady=(2, 5))
            bar.set(progress)
        elif chapter:
            ctk.CTkLabel(
                body,
                text=f"Chapter {chapter}",
                anchor="w",
                font=("Segoe UI", 10),
                text_color="#8A96AE",
            ).pack(fill="x", pady=(0, 5))
        else:
            ctk.CTkLabel(
                body,
                text=(
                    "\u2197  Reading link available"
                    if item.get("link")
                    else "\u2014  No reading link"
                ),
                anchor="w",
                font=("Segoe UI", 10),
                text_color="#6E7B95",
            ).pack(fill="x", pady=(0, 5))

        actions = ctk.CTkFrame(body, fg_color="transparent")
        actions.pack(fill="x")

        ctk.CTkButton(
            actions,
            text="OPEN",
            height=26,
            corner_radius=8,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            font=("Segoe UI", 10, "bold"),
            command=lambda url=item.get("link", ""): self.open_link(url),
        ).pack(side="left", fill="x", expand=True, padx=(0, 3))

        ctk.CTkButton(
            actions,
            text="\u270e",
            width=28,
            height=26,
            corner_radius=8,
            fg_color="#1A2236",
            hover_color="#26314B",
            font=("Segoe UI Symbol", 12),
            command=lambda i=item: self.open_edit_window(i),
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            actions,
            text="\u232b",
            width=28,
            height=26,
            corner_radius=8,
            fg_color="#281821",
            hover_color="#3B202A",
            text_color=DANGER,
            font=("Segoe UI Symbol", 12),
            command=lambda i=item: self.delete_manwha(i),
        ).pack(side="left", padx=(3, 0))

        return card

    def make_pill(self, parent, text, bg, fg):
        ctk.CTkLabel(
            parent,
            text=f"  {text}  ",
            height=22,
            corner_radius=7,
            fg_color=bg,
            text_color=fg,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(0, 4))

    def make_status_pill(self, parent, status):
        status_key = status.lower()

        if status_key == "ongoing":
            bg, fg = "#103529", GREEN
        elif status_key == "completed":
            bg, fg = "#2A1E40", PURPLE
        else:
            bg, fg = "#3A2F18", GOLD

        self.make_pill(parent, status, bg, fg)

    def get_poster_symbol(self, genre):
        symbols = {
            "Action": "\u2694",
            "Fantasy": "\u2726",
            "Survival": "\u25c8",
            "Romance": "\u2665",
            "Adventure": "\u25c6",
            "Mystery": "\u25c7",
        }
        return symbols.get(genre, "\u25a3")

    def genre_color(self, genre):
        colors = {
            "Action": BLUE,
            "Fantasy": PURPLE,
            "Survival": DANGER,
            "Romance": "#FF83C2",
            "Adventure": GOLD,
            "Mystery": "#69D8FF",
        }
        return genre_colors.get(genre, colors.get(genre, BLUE))

    def shade_color(self, color, factor):
        red, green, blue = hex_to_rgb(color)
        return "#{:02X}{:02X}{:02X}".format(
            int(red * factor),
            int(green * factor),
            int(blue * factor),
        )

    # --------------------------------------------------------
    # CRUD
    # --------------------------------------------------------

    def open_link(self, url):
        if not url.strip():
            messagebox.showinfo("No Link", "This manhwa does not have a reading link.")
            return
        webbrowser.open(url)

    def toggle_favorite(self, item):
        item["favorite"] = not item.get("favorite", False)
        if save_data():
            self.update_stats()
            self.refresh_cards()

    def open_add_window(self):
        self.open_form(mode="add")

    def open_edit_window(self, item):
        self.open_form(mode="edit", item=item)

    def open_form(self, mode="add", item=None):
        window = ctk.CTkToplevel(self)
        window.title("Add Manhwa" if mode == "add" else "Edit Manhwa")
        window.geometry("560x900")
        window.resizable(False, False)
        window.configure(fg_color="#0C1220")
        window.transient(self)
        window.grab_set()

        ctk.CTkLabel(
            window,
            text="ADD MANHWA" if mode == "add" else "EDIT MANHWA",
            font=("Segoe UI", 24, "bold"),
            text_color=TEXT,
        ).pack(anchor="w", padx=30, pady=(28, 4))

        ctk.CTkLabel(
            window,
            text="Save the details of your story.",
            font=("Segoe UI", 12),
            text_color=MUTED,
        ).pack(anchor="w", padx=30, pady=(0, 22))

        form = ctk.CTkFrame(window, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=30)

        def field(label, placeholder):
            ctk.CTkLabel(
                form,
                text=label,
                font=("Segoe UI", 10, "bold"),
                text_color="#75829C",
            ).pack(anchor="w")
            entry = ctk.CTkEntry(
                form,
                height=42,
                corner_radius=10,
                font=("Segoe UI", 12),
                placeholder_text=placeholder,
                fg_color="#10192B",
                border_color="#263450",
            )
            entry.pack(fill="x", pady=(5, 15))
            return entry

        title_entry = field("TITLE", "e.g. Solo Leveling")

        genres = all_genres() or ["Action"]

        ctk.CTkLabel(
            form,
            text="GENRE",
            font=("Segoe UI", 10, "bold"),
            text_color="#75829C",
        ).pack(anchor="w")
        genre_combo = ctk.CTkComboBox(
            form,
            values=genres,
            height=42,
            corner_radius=10,
            font=("Segoe UI", 12),
            fg_color="#10192B",
            border_color="#263450",
        )
        genre_combo.pack(fill="x", pady=(5, 15))

        ctk.CTkLabel(
            form,
            text="STATUS",
            font=("Segoe UI", 10, "bold"),
            text_color="#75829C",
        ).pack(anchor="w")
        status_combo = ctk.CTkComboBox(
            form,
            values=["Ongoing", "Completed", "Hiatus"],
            height=42,
            corner_radius=10,
            font=("Segoe UI", 12),
            fg_color="#10192B",
            border_color="#263450",
        )
        status_combo.pack(fill="x", pady=(5, 15))

        chapters_row = ctk.CTkFrame(form, fg_color="transparent")
        chapters_row.pack(fill="x")

        chapter_col = ctk.CTkFrame(chapters_row, fg_color="transparent")
        chapter_col.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkLabel(
            chapter_col,
            text="CURRENT CHAPTER",
            font=("Segoe UI", 10, "bold"),
            text_color="#75829C",
        ).pack(anchor="w")
        chapter_entry = ctk.CTkEntry(
            chapter_col,
            height=42,
            corner_radius=10,
            font=("Segoe UI", 12),
            placeholder_text="0",
            fg_color="#10192B",
            border_color="#263450",
        )
        chapter_entry.pack(fill="x", pady=(5, 15))

        total_col = ctk.CTkFrame(chapters_row, fg_color="transparent")
        total_col.pack(side="left", fill="x", expand=True, padx=(6, 0))
        ctk.CTkLabel(
            total_col,
            text="TOTAL CHAPTERS (0 = unknown)",
            font=("Segoe UI", 10, "bold"),
            text_color="#75829C",
        ).pack(anchor="w")
        total_entry = ctk.CTkEntry(
            total_col,
            height=42,
            corner_radius=10,
            font=("Segoe UI", 12),
            placeholder_text="0",
            fg_color="#10192B",
            border_color="#263450",
        )
        total_entry.pack(fill="x", pady=(5, 15))

        ctk.CTkLabel(
            form,
            text="RATING",
            font=("Segoe UI", 10, "bold"),
            text_color="#75829C",
        ).pack(anchor="w")
        rating_combo = ctk.CTkComboBox(
            form,
            values=["0", "1", "2", "3", "4", "5"],
            height=42,
            corner_radius=10,
            font=("Segoe UI", 12),
            fg_color="#10192B",
            border_color="#263450",
        )
        rating_combo.pack(fill="x", pady=(5, 15))

        ctk.CTkLabel(
            form,
            text="COVER IMAGE",
            font=("Segoe UI", 10, "bold"),
            text_color="#75829C",
        ).pack(anchor="w")

        cover_row = ctk.CTkFrame(form, fg_color="transparent")
        cover_row.pack(fill="x", pady=(5, 15))

        cover_preview = ctk.CTkLabel(
            cover_row,
            text="No\nImage",
            width=70,
            height=70,
            corner_radius=8,
            fg_color="#10192B",
            font=("Segoe UI", 9),
            text_color="#54617A",
        )
        cover_preview.pack(side="left", padx=(0, 12))

        cover_state = {"filename": (item.get("cover", "") if item else "")}

        def update_cover_preview():
            fname = cover_state["filename"]
            preview_img = self.get_cover_image(fname, size=(70, 70)) if fname else None
            if preview_img:
                cover_preview.configure(image=preview_img, text="")
            else:
                cover_preview.configure(image=None, text="No\nImage")

        def choose_cover():
            path = filedialog.askopenfilename(
                title="Choose a cover image",
                filetypes=[
                    ("Image files", "*.png *.jpg *.jpeg *.webp *.bmp"),
                    ("All files", "*.*"),
                ],
                parent=window,
            )
            if not path:
                return
            saved_name = self.save_cover_image(path)
            if saved_name:
                cover_state["filename"] = saved_name
                update_cover_preview()

        def clear_cover():
            cover_state["filename"] = ""
            update_cover_preview()

        cover_buttons = ctk.CTkFrame(cover_row, fg_color="transparent")
        cover_buttons.pack(side="left", fill="both", expand=True)

        ctk.CTkButton(
            cover_buttons,
            text="CHOOSE IMAGE",
            height=34,
            corner_radius=8,
            font=("Segoe UI", 11, "bold"),
            fg_color="#1A2236",
            hover_color="#26314B",
            text_color=TEXT,
            command=choose_cover,
        ).pack(fill="x", pady=(0, 6))

        ctk.CTkButton(
            cover_buttons,
            text="REMOVE IMAGE",
            height=28,
            corner_radius=8,
            font=("Segoe UI", 10),
            fg_color="transparent",
            hover_color="#241922",
            text_color=DANGER,
            command=clear_cover,
        ).pack(fill="x")

        update_cover_preview()

        link_entry = field("READING LINK", "https://...")

        favorite_var = ctk.BooleanVar(
            value=bool(item.get("favorite")) if item else False
        )
        ctk.CTkSwitch(
            form,
            text="Mark as favorite",
            variable=favorite_var,
            font=("Segoe UI", 12),
            progress_color=ACCENT,
            text_color=TEXT,
        ).pack(anchor="w", pady=(4, 10))

        if item:
            title_entry.insert(0, item.get("title", ""))
            genre_combo.set(item.get("genre", "") or genres[0])
            status_combo.set(item.get("status", "") or "Ongoing")
            chapter_entry.insert(0, str(item.get("chapter", 0) or 0))
            total_entry.insert(0, str(item.get("total_chapters", 0) or 0))
            rating_combo.set(str(item.get("rating", 0) or 0))
            link_entry.insert(0, item.get("link", ""))
        else:
            genre_combo.set(genres[0])
            status_combo.set("Ongoing")
            rating_combo.set("0")

        buttons = ctk.CTkFrame(window, fg_color="transparent")
        buttons.pack(fill="x", padx=30, pady=(0, 25))

        ctk.CTkButton(
            buttons,
            text="CANCEL",
            width=105,
            height=42,
            corner_radius=10,
            fg_color="#1A2235",
            hover_color="#28334D",
            text_color="#D9DFEC",
            font=("Segoe UI", 11, "bold"),
            command=window.destroy,
        ).pack(side="right", padx=(8, 0))

        def parse_int(entry, default=0):
            raw = entry.get().strip()
            if not raw:
                return default
            try:
                return max(0, int(raw))
            except ValueError:
                return default

        def save_form():
            title = title_entry.get().strip()
            genre = genre_combo.get().strip()
            status = status_combo.get().strip()
            link = link_entry.get().strip()

            if not title or not genre or not status:
                messagebox.showwarning(
                    "Missing Information",
                    "Title, genre, and status are required.",
                    parent=window,
                )
                return

            chapter = parse_int(chapter_entry)
            total_chapters = parse_int(total_entry)
            rating = max(
                0,
                min(
                    5,
                    (
                        parse_int(rating_combo, 0)
                        if rating_combo.get().strip().isdigit()
                        else 0
                    ),
                ),
            )
            favorite = favorite_var.get()
            cover = cover_state["filename"]

            if mode == "add":
                manwha_list.append(
                    {
                        "title": title,
                        "genre": genre,
                        "status": status,
                        "link": link,
                        "chapter": chapter,
                        "total_chapters": total_chapters,
                        "rating": rating,
                        "favorite": favorite,
                        "cover": cover,
                        "added": now_iso(),
                    }
                )
            else:
                item["title"] = title
                item["genre"] = genre
                item["status"] = status
                item["link"] = link
                item["chapter"] = chapter
                item["total_chapters"] = total_chapters
                item["rating"] = rating
                item["favorite"] = favorite
                item["cover"] = cover

            if save_data():
                self.refresh()
                window.destroy()

        ctk.CTkButton(
            buttons,
            text="ADD MANHWA" if mode == "add" else "SAVE CHANGES",
            width=150,
            height=42,
            corner_radius=10,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            font=("Segoe UI", 11, "bold"),
            command=save_form,
        ).pack(side="right")

    def delete_manwha(self, item):
        title = item.get("title", "this manhwa")

        confirmed = messagebox.askyesno(
            "Delete Manhwa",
            f'Delete "{title}" from your library?',
            parent=self,
        )
        if not confirmed:
            return

        try:
            manwha_list.remove(item)
        except ValueError:
            return

        if save_data():
            self.refresh()

    # --------------------------------------------------------
    # Refresh
    # --------------------------------------------------------

    def refresh(self):
        self.refresh_genres()

        genre_values = ["All Genres"] + all_genres()
        self.genre_combo.configure(values=genre_values)

        self.update_stats()
        self.update_nav_state()
        self.refresh_cards()


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    app = ManhwaTracker()
    app.mainloop()
