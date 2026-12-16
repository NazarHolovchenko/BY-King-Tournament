import customtkinter as ctk
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, messagebox, filedialog, Canvas
import csv
import os
import sys
import math
import json
import re
import datetime
from PIL import Image, ImageTk, ImageDraw, ImageFont

ctk.set_appearance_mode("light")

# ======================================================================
#  ТЕМА
# ======================================================================
NAVY = "#0F2742"
NAVY_2 = "#1B3A5E"
PRIMARY = "#1F4E8C"
PRIMARY_HOVER = "#173E70"
ACCENT = "#C9A227"
ACCENT_HOVER = "#B58F1C"
BG = "#EEF1F5"
CARD = "#FFFFFF"
BORDER = "#D5DBE3"
TEXT = "#1B2733"
MUTED = "#6B7785"
DANGER = "#B3372F"
DANGER_BG = "#FBEAE8"
SOFT = "#E3E8EF"
SOFT_HOVER = "#D3DAE4"
CELL_EMPTY = "#E6EAF0"
CELL_WIN = "#F1DE9A"
LINE = "#8FA3BA"

if sys.platform.startswith("win"):
    FONT_FAMILY = "Segoe UI"
elif sys.platform == "darwin":
    FONT_FAMILY = "Helvetica Neue"
else:
    FONT_FAMILY = "DejaVu Sans"


def F(size, bold=False):
    return (FONT_FAMILY, size, "bold" if bold else "normal")


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
APP_NAME = "BYKingTournament"


def resource_path(name):
    """Шлях до вбудованого ресурсу (працює і зі скрипта, і зі зібраного .exe)."""
    return os.path.join(getattr(sys, "_MEIPASS", SCRIPT_DIR), name)


def user_data_dir():
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    path = os.path.join(base, APP_NAME)
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        path = SCRIPT_DIR
    return path


AUTOSAVE_PATH = os.path.join(user_data_dir(), "by_king_autosave.json")


def find_resource(*names):
    for n in names:
        p = resource_path(n)
        if os.path.exists(p):
            return p
    return resource_path(names[0])


LOGO_PATH = find_resource("logo.png", "by_king_logo.png")    # логотип у програмі (шапка, звіти)
ICON_PATH = find_resource("icon.ico", "by_king_logo.ico")    # іконка програми та всіх вікон

RESULT_TO_LABEL = {"1-0": "1-0", "½-½": "½", "0-1": "0-1"}
LABEL_TO_RESULT = {v: k for k, v in RESULT_TO_LABEL.items()}


# ======================================================================
#  ДОПОМІЖНІ ФУНКЦІЇ
# ======================================================================
def load_icon_frame():
    """Найбільший кадр із icon.ico (для систем, де не можна поставити .ico напряму)."""
    try:
        im = Image.open(ICON_PATH)
        sizes = sorted(im.info.get("sizes") or {im.size})
        im.size = sizes[-1]
        return im.convert("RGBA")
    except Exception:
        return None


def load_logo_image():
    """Логотип для інтерфейсу та звітів: logo.png (якщо його немає — найбільший кадр icon.ico)."""
    try:
        return Image.open(LOGO_PATH).convert("RGBA")
    except Exception:
        return load_icon_frame()


def square_logo(img, side):
    """Квадратна версія логотипу без спотворень, якісне зменшення."""
    box = max(img.size)
    sq = Image.new("RGBA", (box, box), (0, 0, 0, 0))
    sq.paste(img, ((box - img.width) // 2, (box - img.height) // 2))
    return sq.resize((side, side), Image.LANCZOS)


FONT_BOLD = ["arialbd.ttf", "Arial Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
             "/Library/Fonts/Arial Bold.ttf", "DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]
FONT_REGULAR = ["arial.ttf", "Arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
                "/Library/Fonts/Arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "LiberationSans-Regular.ttf"]
_font_cache = {}


def load_pil_font(size, bold=True):
    key = (int(round(size)), bold)
    if key not in _font_cache:
        font = None
        for cand in (FONT_BOLD if bold else FONT_REGULAR):
            try:
                font = ImageFont.truetype(cand, key[0])
                break
            except OSError:
                continue
        _font_cache[key] = font or ImageFont.load_default()
    return _font_cache[key]


def pil_put(d, text, x, y, font, fill, anchor="mm"):
    try:
        d.text((x, y), text, font=font, fill=fill, anchor=anchor)
    except (ValueError, TypeError):
        d.text((x, y), text, font=font, fill=fill)


def wrap_text(text, measure, width, hard=False):
    """Розбиває текст на рядки шириною <= width. None — якщо слово не влазить (і hard=False)."""
    words = text.split()
    if not words:
        return [""]
    lines, cur = [], ""
    for w in words:
        if measure(w) > width:
            if not hard:
                return None
            pieces, chunk = [], ""
            for ch in w:
                if chunk and measure(chunk + ch) > width:
                    pieces.append(chunk)
                    chunk = ch
                else:
                    chunk += ch
            pieces.append(chunk)
            if cur:
                lines.append(cur)
                cur = ""
            lines.extend(pieces[:-1])
            cur = pieces[-1]
            continue
        t = f"{cur} {w}" if cur else w
        if measure(t) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


LINE_RE = re.compile(r"^(.*?)[\s;,]+(\d{3,4})$")


def parse_player_line(line, default_rating=1000):
    """'Прізвище Ім'я', 'Прізвище Ім'я 1500', 'Прізвище Ім'я; 1500', '1. Прізвище Ім'я<Tab>1500'."""
    line = re.sub(r"^\s*\d+[.)]\s+", "", line.strip()).strip(" ,;\t")
    if not line:
        return None
    m = LINE_RE.match(line)
    if m and m.group(1).strip(" ,;\t"):
        return " ".join(m.group(1).split()).strip(" ,;"), int(m.group(2))
    return " ".join(line.split()), default_rating


def safe_destroy(win):
    try:
        if win is not None and win.winfo_exists():
            win.destroy()
    except tk.TclError:
        pass


def window_alive(win):
    try:
        return win is not None and bool(win.winfo_exists())
    except tk.TclError:
        return False


class ScrollFrame(ctk.CTkScrollableFrame):
    """Прокрутку (миша + тачпад) обробляє ByKingApp, тож власну вимикаємо."""
    def _mouse_wheel_all(self, event):
        pass


class Player:
    def __init__(self, name, rating=1000):
        self.name = name
        self.rating = rating
        self.points = 0
        self.losses = 0
        self.buchholz = 0
        self.opponents = []
        self.disqualified = False
        self.had_bye = False


# ======================================================================
#  ЗАСТОСУНОК
# ======================================================================
class ByKingApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("BY King Chess Club — Tournament Manager")
        self.configure(fg_color=BG)
        self.fit_window(self, 0.95, 0.92)

        self.players = []
        self.rounds_total = 5
        self.playoff_stage = 8
        self.current_round = 0
        self.started = False
        self.history = []
        self.bracket = []
        self.third_place = {'p1': None, 'p2': None, 'winner': None}

        self.playoff_win = None
        self.history_win = None
        self.canvas = None
        self.row_player = {}

        self._wheel_targets = {}
        self._wheel_acc = 0.0
        self.setup_wheel()

        self.logo_pil = load_logo_image()
        self.logo_img = None
        if self.logo_pil is not None:
            self.logo_img = ctk.CTkImage(light_image=self.logo_pil, dark_image=self.logo_pil, size=(46, 46))
        self.apply_app_icon()

        self.setup_ui()
        self.setup_window(self, fit=False)
        self.update_controls()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(600, self.try_restore)

    # ------------------------------------------------------------------
    # ВІКНА І ІКОНКА
    # ------------------------------------------------------------------
    @staticmethod
    def _scale(win):
        try:
            return float(win._get_window_scaling())
        except Exception:
            return 1.0

    def fit_window(self, win, wf=0.95, hf=0.90):
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        w, h = int(sw * wf), int(sh * hf)
        x, y = (sw - w) // 2, max(0, (sh - h) // 2 - 15)
        s = self._scale(win)
        win.geometry(f"{int(w / s)}x{int(h / s)}+{x}+{y}")

    def center_window(self, win, width, height):
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        s = self._scale(win)
        win.geometry(f"{int(width / s)}x{int(height / s)}+{(sw - width) // 2}+{(sh - height) // 2}")

    def maximize_window(self, win):
        if not window_alive(win):
            return
        try:
            win.state('zoomed')
        except tk.TclError:
            try:
                win.attributes('-zoomed', True)
            except tk.TclError:
                pass

    def toggle_fullscreen(self, win, force=None):
        try:
            cur = bool(win.attributes('-fullscreen'))
            win.attributes('-fullscreen', (not cur) if force is None else force)
        except tk.TclError:
            pass

    def apply_app_icon(self):
        """Усі іконки вікон — з icon.ico. Windows: .ico напряму (усі розміри, без пікселізації)."""
        self._icon_photos = []
        try:
            if sys.platform.startswith("win") and os.path.exists(ICON_PATH):
                self.iconbitmap(ICON_PATH)
            else:
                frame = load_icon_frame()
                if frame is not None:
                    self._icon_photos = [ImageTk.PhotoImage(square_logo(frame, n)) for n in (256, 128, 64, 32)]
                    self.iconphoto(True, *self._icon_photos)
        except Exception as e:
            print(f"Іконка: {e}")

    def apply_icon(self, win):
        """CTkToplevel на Windows сам ставить іконку бібліотеки — замінюємо на icon.ico."""
        def _set():
            try:
                if not window_alive(win):
                    return
                if sys.platform.startswith("win") and os.path.exists(ICON_PATH):
                    win.iconbitmap(ICON_PATH)
                elif self._icon_photos:
                    win.iconphoto(False, *self._icon_photos)
            except tk.TclError:
                pass
        win.after(350, _set)

    def expand_icon(self):
        """Охайна іконка «на весь екран» (кутові дужки), намальована з згладжуванням."""
        if getattr(self, "_expand_img", None) is None:
            S, w = 512, 40
            img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            m, L = 96, 120
            for cx, cy, dx, dy in ((m, m, 1, 1), (S - m, m, -1, 1), (m, S - m, 1, -1), (S - m, S - m, -1, -1)):
                d.line([(cx + dx * L, cy), (cx, cy), (cx, cy + dy * L)], fill="white", width=w, joint="curve")
                for ex, ey in ((cx + dx * L, cy), (cx, cy + dy * L)):
                    d.ellipse([ex - w / 2, ey - w / 2, ex + w / 2, ey + w / 2], fill="white")
            self._expand_img = ctk.CTkImage(light_image=img, dark_image=img, size=(18, 18))
        return self._expand_img

    def add_fullscreen_btn(self, win, parent):
        """Кнопка повного екрана — всередині шапки (parent), тому фон завжди збігається з нею."""
        btn = ctk.CTkButton(parent, text="", image=self.expand_icon(), width=38, height=34, corner_radius=8,
                            fg_color=NAVY_2, hover_color=PRIMARY, command=lambda: self.toggle_fullscreen(win))
        btn.place(relx=1.0, x=-18, rely=0.5, anchor="e")
        return btn

    def setup_window(self, win, wf=0.95, hf=0.92, fit=True):
        """Вікно відкривається розгорнутим; F11 або кнопка в шапці — повноекранний режим, Esc — вихід."""
        if fit:
            self.fit_window(win, wf, hf)
        try:
            win.resizable(True, True)
        except tk.TclError:
            pass
        self.apply_icon(win)
        win.bind("<F11>", lambda e: self.toggle_fullscreen(win))
        win.bind("<Escape>", lambda e: self.toggle_fullscreen(win, False))
        win.after(300, lambda: self.maximize_window(win))

    def make_modal(self, win, parent=None):
        self.apply_icon(win)
        win.transient(parent or self)
        win.lift()
        win.after(250, lambda: window_alive(win) and win.grab_set())

    def title_band(self, win, text):
        band = ctk.CTkFrame(win, fg_color=NAVY, height=64, corner_radius=0)
        band.pack(fill="x")
        band.pack_propagate(False)
        ctk.CTkLabel(band, text=text, font=F(20, True), text_color="white").pack(side="left", padx=28)
        self.add_fullscreen_btn(win, band)
        return band

    # ------------------------------------------------------------------
    # ПРОКРУТКА (миша + тачпад, у т.ч. MacBook)
    # ------------------------------------------------------------------
    def setup_wheel(self):
        self.bind_all("<MouseWheel>", self._on_wheel, add="+")
        self.bind_all("<Button-4>", lambda e: self._on_wheel(e, -1), add="+")
        self.bind_all("<Button-5>", lambda e: self._on_wheel(e, 1), add="+")
        try:
            self.bind_all("<TouchpadScroll>", self._on_touchpad, add="+")
        except tk.TclError:
            pass
        for seq in ("<MouseWheel>", "<TouchpadScroll>", "<Button-4>", "<Button-5>"):
            try:
                self.unbind_class("Treeview", seq)
            except tk.TclError:
                pass

    def register_scroll(self, target, *hit_widgets):
        for w in (hit_widgets or (target,)):
            self._wheel_targets[w] = target

    def make_scroll_frame(self, master, **kwargs):
        sf = ScrollFrame(master, **kwargs)
        try:
            sf._parent_canvas.configure(yscrollincrement=20)
        except tk.TclError:
            pass
        self.register_scroll(sf._parent_canvas, sf._parent_canvas, sf._parent_frame)
        return sf

    def _find_target(self, event):
        candidates = []
        try:
            candidates.append(self.winfo_containing(event.x_root, event.y_root))
        except (KeyError, tk.TclError):
            pass
        candidates.append(getattr(event, "widget", None))
        for w in candidates:
            while w is not None:
                target = self._wheel_targets.get(w)
                if target is not None:
                    return target
                w = getattr(w, "master", None)
        return None

    @staticmethod
    def _apply_scroll(target, n):
        try:
            lo, hi = target.yview()
            if lo <= 0.0 and hi >= 1.0:
                return
            if n:
                target.yview_scroll(int(n), "units")
        except tk.TclError:
            pass

    def _on_wheel(self, event, linux_dir=None):
        target = self._find_target(event)
        if target is None:
            return
        if linux_dir is not None:
            n = linux_dir * 3
        else:
            d = event.delta
            if abs(d) >= 100:
                n = -int(round(d / 120 * 3))
            elif sys.platform == "darwin":
                n = -d * 2
            else:
                self._wheel_acc += -d / 40.0
                n = int(self._wheel_acc)
                self._wheel_acc -= n
        self._apply_scroll(target, n)

    def _on_touchpad(self, event):
        target = self._find_target(event)
        if target is None:
            return
        try:
            deltas = self.tk.splitlist(self.tk.call("tk::PreciseScrollDeltas", event.delta))
            dy = int(float(deltas[1]))
        except Exception:
            return
        self._apply_scroll(target, -dy)

    # ------------------------------------------------------------------
    # ГОЛОВНИЙ ІНТЕРФЕЙС
    # ------------------------------------------------------------------
    def make_btn(self, parent, text, kind, command, **kw):
        styles = {
            "primary": dict(fg_color=PRIMARY, hover_color=PRIMARY_HOVER, text_color="white"),
            "accent": dict(fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=NAVY),
            "secondary": dict(fg_color=SOFT, hover_color=SOFT_HOVER, text_color=TEXT),
            "danger": dict(fg_color=CARD, hover_color=DANGER_BG, text_color=DANGER, border_width=1, border_color=DANGER),
        }
        return ctk.CTkButton(parent, text=text, height=kw.pop("height", 38), corner_radius=6, font=F(13, True),
                             text_color_disabled="#A3ADB8", command=command, **styles[kind], **kw)

    def section(self, text):
        ctk.CTkLabel(self.right_frame, text=text.upper(), font=F(11, True), text_color=MUTED, anchor="w").pack(fill="x", pady=(16, 4), padx=2)
        ctk.CTkFrame(self.right_frame, height=1, fg_color=BORDER).pack(fill="x", pady=(0, 8))

    def side_btn(self, text, kind, command):
        b = self.make_btn(self.right_frame, text, kind, command)
        b.pack(fill="x", pady=3)
        return b

    def setup_ui(self):
        # --- шапка ---
        header = ctk.CTkFrame(self, fg_color=NAVY, height=78, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)

        brand = ctk.CTkFrame(header, fg_color="transparent")
        brand.pack(side="left", padx=26)
        if self.logo_img:
            ctk.CTkLabel(brand, image=self.logo_img, text="").pack(side="left", padx=(0, 14))
        titles = ctk.CTkFrame(brand, fg_color="transparent")
        titles.pack(side="left")
        ctk.CTkLabel(titles, text="BY King Chess Club", font=F(20, True), text_color="white", anchor="w").pack(anchor="w")
        ctk.CTkLabel(titles, text="TOURNAMENT MANAGER", font=F(11, True), text_color="#9FB3C8", anchor="w").pack(anchor="w")

        self.status_label = ctk.CTkLabel(header, text="", font=F(13, True), text_color="white", fg_color=NAVY_2,
                                         corner_radius=15, width=240, height=32)
        self.status_label.pack(side="right", padx=(0, 76))
        self.add_fullscreen_btn(self, header)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=22, pady=18)

        # --- права панель ---
        self.right_frame = self.make_scroll_frame(body, fg_color="transparent", width=300)
        self.right_frame.pack(side="right", fill="y", padx=(16, 0))

        # --- ліва картка з таблицею ---
        card = ctk.CTkFrame(body, fg_color=CARD, corner_radius=10, border_width=1, border_color=BORDER)
        card.pack(side="left", fill="both", expand=True)

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=22, pady=(18, 10))
        ctk.CTkLabel(top, text="Турнірна таблиця", font=F(18, True), text_color=NAVY).pack(side="left")
        self.count_label = ctk.CTkLabel(top, text="", font=F(12), text_color=MUTED)
        self.count_label.pack(side="right")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=CARD, foreground=TEXT, rowheight=38, fieldbackground=CARD, borderwidth=0, font=F(12))
        style.configure("Treeview.Heading", font=F(12, True), background=NAVY, foreground="white", relief="flat", padding=(8, 9))
        style.map("Treeview.Heading", background=[("active", NAVY_2)])
        style.map("Treeview", background=[("selected", PRIMARY)], foreground=[("selected", "white")])

        table_frame = ctk.CTkFrame(card, fg_color="transparent")
        table_frame.pack(fill="both", expand=True, padx=22, pady=(0, 20))

        self.tree = ttk.Treeview(table_frame, columns=("Num", "Name", "Rating", "Points", "Buch", "Losses", "Status"),
                                 show="headings", selectmode="extended")
        for col, text, width, anchor in [("Num", "№", 56, "center"), ("Name", "Учасник", 240, "w"), ("Rating", "Рейтинг", 84, "center"),
                                         ("Points", "Очки", 70, "center"), ("Buch", "Бухгольц", 90, "center"),
                                         ("Losses", "Поразки", 84, "center"), ("Status", "Статус", 100, "center")]:
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor=anchor)
        tree_scroll = ctk.CTkScrollbar(table_frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scroll.set)
        tree_scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.register_scroll(self.tree)

        self.tree.tag_configure("odd", background="#F6F8FA")
        self.tree.tag_configure("gold", background="#FBF1CC", foreground="#6B5400")
        self.tree.tag_configure("silver", background="#ECEFF3", foreground="#46505C")
        self.tree.tag_configure("bronze", background="#F6E4D4", foreground="#7A431A")
        self.tree.tag_configure("dq", background=DANGER_BG, foreground=DANGER)

        def select_all(event=None):
            self.tree.selection_set(self.tree.get_children())
            return "break"
        for seq in ("<Control-a>", "<Control-A>", "<Command-a>"):
            try:
                self.tree.bind(seq, select_all)
            except tk.TclError:
                pass
        self.tree.bind("<Delete>", lambda e: None if self.started else self.delete_players())

        # --- бічна панель ---
        settings = ctk.CTkFrame(self.right_frame, fg_color=CARD, corner_radius=10, border_width=1, border_color=BORDER)
        settings.pack(fill="x", pady=(0, 4))
        ctk.CTkLabel(settings, text="Параметри турніру", font=F(14, True), text_color=NAVY, anchor="w").pack(fill="x", padx=16, pady=(14, 8))
        ctk.CTkLabel(settings, text="Кількість турів", font=F(12), text_color=MUTED, anchor="w").pack(fill="x", padx=16)
        self.rounds_entry = ctk.CTkEntry(settings, font=F(13), height=34, fg_color=CARD, border_color=BORDER, text_color=TEXT)
        self.rounds_entry.insert(0, "5")
        self.rounds_entry.pack(fill="x", padx=16, pady=(2, 10))
        ctk.CTkLabel(settings, text="Стадія плей-оф", font=F(12), text_color=MUTED, anchor="w").pack(fill="x", padx=16)
        self.stage_var = ctk.StringVar(value="8")
        self.stage_menu = ctk.CTkOptionMenu(settings, values=["4", "8", "16", "32"], variable=self.stage_var, height=34, font=F(13),
                                            fg_color=SOFT, text_color=TEXT, button_color="#C7D0DB", button_hover_color="#B6C1CE",
                                            dropdown_font=F(13), dropdown_fg_color=CARD, dropdown_text_color=TEXT,
                                            dropdown_hover_color=SOFT)
        self.stage_menu.pack(fill="x", padx=16, pady=(2, 16))

        self.section("Учасники")
        self.add_btn = self.side_btn("Додати учасників", "primary", self.open_add_players_dialog)
        self.import_btn = self.side_btn("Імпорт з CSV", "secondary", self.import_csv)
        self.dq_btn = self.side_btn("Дискваліфікувати вибраних", "secondary", self.disqualify_players)
        self.del_btn = self.side_btn("Видалити вибраних", "danger", self.delete_players)
        self.clear_btn = self.side_btn("Очистити список", "danger", self.clear_players)

        self.section("Турнір")
        self.start_btn = self.make_btn(self.right_frame, "Розпочати турнір", "accent", self.start_tournament, height=44)
        self.start_btn.pack(fill="x", pady=3)
        self.next_round_btn = self.side_btn("Наступний тур", "primary", self.next_round)
        self.history_btn = self.side_btn("Історія турів", "secondary", self.show_history)

        self.section("Плей-оф")
        self.playoff_btn = self.side_btn("Сітка плей-оф", "primary", self.open_playoff)
        self.final_results_btn = self.side_btn("Фінальні результати", "secondary", self.show_victory_screen)

        self.section("Експорт")
        self.export_report_btn = self.side_btn("Тури та таблиця (PNG / PDF)", "secondary", self.export_report)
        self.export_bracket_btn = self.side_btn("Сітка плей-оф (PNG / PDF)", "secondary", self.export_bracket)
        self.export_btn = self.side_btn("Результати (CSV)", "secondary", self.export_results)

        self.section("Файл")
        files = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        files.pack(fill="x", pady=3)
        files.grid_columnconfigure((0, 1), weight=1, uniform="f")
        self.make_btn(files, "Зберегти", "secondary", self.save_file).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.make_btn(files, "Відкрити", "secondary", self.open_file).grid(row=0, column=1, sticky="ew", padx=(4, 0))
        self.reset_btn = self.side_btn("Скинути турнір", "danger", self.reset_tournament)

    def sync_entries(self):
        self.rounds_entry.configure(state="normal")
        self.rounds_entry.delete(0, "end")
        self.rounds_entry.insert(0, str(self.rounds_total))
        self.stage_var.set(str(self.playoff_stage))

    def update_controls(self):
        def st(btn, cond):
            btn.configure(state="normal" if cond else "disabled")

        started = self.started
        main_done = started and self.current_round >= self.rounds_total

        st(self.start_btn, not started)
        st(self.add_btn, not started)
        st(self.del_btn, not started)
        st(self.clear_btn, not started and bool(self.players))
        st(self.import_btn, not started)
        st(self.dq_btn, not self.bracket)
        st(self.next_round_btn, started and not main_done)
        st(self.history_btn, started and bool(self.history))
        st(self.playoff_btn, main_done)
        st(self.final_results_btn, self.is_playoff_complete())
        st(self.export_bracket_btn, bool(self.bracket))
        st(self.export_report_btn, started and bool(self.history))

        self.rounds_entry.configure(state="disabled" if started else "normal")
        self.stage_menu.configure(state="disabled" if started else "normal")

        if not started:
            text = "Очікування"
        elif self.is_playoff_complete():
            text = "Турнір завершено"
        elif self.bracket:
            text = "Плей-оф"
        elif main_done:
            text = "Основний етап завершено"
        else:
            text = f"Тур {self.current_round} з {self.rounds_total}"
        self.status_label.configure(text=text)

    # ------------------------------------------------------------------
    # ЗБЕРЕЖЕННЯ / ВІДНОВЛЕННЯ
    # ------------------------------------------------------------------
    def to_dict(self):
        idx = {id(p): i for i, p in enumerate(self.players)}

        def pid(p):
            return idx.get(id(p)) if p is not None else None

        return {
            "version": 1,
            "players": [{"name": p.name, "rating": p.rating, "disqualified": p.disqualified} for p in self.players],
            "started": self.started,
            "rounds_total": self.rounds_total,
            "playoff_stage": self.playoff_stage,
            "current_round": self.current_round,
            "history": [[list(r) for r in rnd] for rnd in self.history],
            "bracket": [[{"p1": pid(m['p1']), "p2": pid(m['p2']), "winner": pid(m['winner'])} for m in rnd] for rnd in self.bracket],
            "third_place": {k: pid(v) for k, v in self.third_place.items()},
        }

    def load_dict(self, d):
        players = []
        for pd in d["players"]:
            p = Player(pd["name"], int(pd.get("rating", 1000)))
            p.disqualified = bool(pd.get("disqualified"))
            players.append(p)

        def P(i):
            return players[i] if i is not None else None

        self.players = players
        self.started = bool(d.get("started"))
        self.rounds_total = int(d.get("rounds_total", 5))
        self.playoff_stage = int(d.get("playoff_stage", 8))
        self.current_round = int(d.get("current_round", 0))
        self.history = [[tuple(r) for r in rnd] for rnd in d.get("history", [])]
        self.bracket = [[{"p1": P(m["p1"]), "p2": P(m["p2"]), "winner": P(m["winner"])} for m in rnd] for rnd in d.get("bracket", [])]
        tp = d.get("third_place") or {}
        self.third_place = {k: P(tp.get(k)) for k in ("p1", "p2", "winner")}

        safe_destroy(self.playoff_win)
        self.playoff_win = None
        self.recalc_stats()
        self.sync_entries()
        self.refresh_table()
        self.update_controls()

    def autosave(self):
        if not self.players:
            return
        try:
            tmp = AUTOSAVE_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.to_dict(), f, ensure_ascii=False, indent=1)
            os.replace(tmp, AUTOSAVE_PATH)
        except OSError as e:
            print(f"Автозбереження не вдалося: {e}")

    def try_restore(self):
        if not os.path.exists(AUTOSAVE_PATH):
            return
        try:
            with open(AUTOSAVE_PATH, encoding="utf-8") as f:
                d = json.load(f)
            if not d.get("players"):
                return
            if messagebox.askyesno("Відновлення", f"Знайдено збережений турнір ({len(d['players'])} учасників). Відновити?"):
                self.load_dict(d)
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося відновити турнір: {e}")

    def save_file(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Турнір (JSON)", "*.json")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.to_dict(), f, ensure_ascii=False, indent=1)
            messagebox.showinfo("Збереження", "Турнір збережено.")
        except OSError as e:
            messagebox.showerror("Помилка", f"Не вдалося зберегти: {e}")

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Турнір (JSON)", "*.json")])
        if not path:
            return
        if self.players and not messagebox.askyesno("Відкрити", "Поточний турнір буде замінено. Продовжити?"):
            return
        try:
            with open(path, encoding="utf-8") as f:
                self.load_dict(json.load(f))
            self.autosave()
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося відкрити файл: {e}")

    def on_close(self):
        self.autosave()
        self.destroy()

    # ------------------------------------------------------------------
    # УЧАСНИКИ
    # ------------------------------------------------------------------
    def open_add_players_dialog(self):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Додати учасників")
        self.center_window(dlg, 660, 620)
        dlg.configure(fg_color=BG)
        self.make_modal(dlg)

        ctk.CTkLabel(dlg, text="Додати учасників", font=F(20, True), text_color=NAVY).pack(anchor="w", padx=28, pady=(24, 4))
        ctk.CTkLabel(dlg, text="Кожен учасник — з нового рядка. Рейтинг (необов'язково) пишіть після імені: через пробіл, кому або Tab.\n"
                               "Список можна вставити з Excel або Word.", font=F(12), text_color=MUTED, justify="left").pack(anchor="w", padx=28)

        box = ctk.CTkTextbox(dlg, font=F(14), fg_color=CARD, text_color=TEXT, border_width=1, border_color=BORDER, corner_radius=8)
        box.pack(fill="both", expand=True, padx=28, pady=12)

        row = ctk.CTkFrame(dlg, fg_color="transparent")
        row.pack(fill="x", padx=28)
        ctk.CTkLabel(row, text="Рейтинг за замовчуванням:", font=F(13), text_color=TEXT).pack(side="left")
        default_entry = ctk.CTkEntry(row, width=90, height=32, font=F(13), fg_color=CARD, border_color=BORDER, text_color=TEXT)
        default_entry.insert(0, "1000")
        default_entry.pack(side="left", padx=10)
        count_lbl = ctk.CTkLabel(row, text="Учасників: 0", font=F(13, True), text_color=PRIMARY)
        count_lbl.pack(side="right")

        def default_rating():
            try:
                return int(default_entry.get())
            except ValueError:
                return 1000

        def update_count(event=None):
            n = sum(1 for ln in box.get("1.0", "end").splitlines() if parse_player_line(ln, 1000))
            count_lbl.configure(text=f"Учасників: {n}")
        box.bind("<KeyRelease>", update_count)

        def add():
            default = default_rating()
            existing = {p.name.lower() for p in self.players}
            added, skipped = 0, []
            for line in box.get("1.0", "end").splitlines():
                parsed = parse_player_line(line, default)
                if not parsed:
                    continue
                name, rating = parsed
                if name.upper() == "BYE" or name.lower() in existing:
                    skipped.append(name)
                    continue
                self.players.append(Player(name, rating))
                existing.add(name.lower())
                added += 1
            if not added and not skipped:
                messagebox.showwarning("Увага", "Введіть хоча б одне ім'я.", parent=dlg)
                return
            self.refresh_table()
            self.autosave()
            dlg.destroy()
            if skipped:
                shown = ", ".join(skipped[:8]) + ("…" if len(skipped) > 8 else "")
                messagebox.showinfo("Додавання", f"Додано: {added}.\nПропущено (вже є в списку): {len(skipped)}\n{shown}")

        btns = ctk.CTkFrame(dlg, fg_color="transparent")
        btns.pack(fill="x", padx=28, pady=(14, 22))
        self.make_btn(btns, "Скасувати", "secondary", dlg.destroy, width=130).pack(side="right", padx=(10, 0))
        self.make_btn(btns, "Додати", "primary", add, width=150).pack(side="right")
        dlg.after(300, box.focus_force)

    def selected_players(self):
        return [self.row_player[i] for i in self.tree.selection() if i in self.row_player]

    def delete_players(self):
        if self.started:
            return
        sel = self.selected_players()
        if not sel:
            messagebox.showwarning("Увага", "Виділіть учасників у таблиці (Ctrl/Shift або Ctrl+A для всіх).")
            return
        msg = f"Видалити «{sel[0].name}»?" if len(sel) == 1 else f"Видалити вибраних учасників ({len(sel)})?"
        if not messagebox.askyesno("Видалення", msg):
            return
        ids = {id(p) for p in sel}
        self.players = [p for p in self.players if id(p) not in ids]
        self.refresh_table()
        self.autosave()
        self.update_controls()

    def clear_players(self):
        if self.started or not self.players:
            return
        if messagebox.askyesno("Очистити список", f"Видалити всіх учасників ({len(self.players)})?"):
            self.players = []
            self.refresh_table()
            self.autosave()
            self.update_controls()

    def disqualify_players(self):
        sel = [p for p in self.selected_players() if not p.disqualified]
        if not sel:
            messagebox.showwarning("Увага", "Виділіть учасників для дискваліфікації.")
            return
        msg = f"Дискваліфікувати «{sel[0].name}»?" if len(sel) == 1 else f"Дискваліфікувати вибраних ({len(sel)})?"
        if messagebox.askyesno("Дискваліфікація", msg + "\nУчасники не братимуть участі в наступних турах."):
            for p in sel:
                p.disqualified = True
            self.refresh_table()
            self.autosave()

    def import_csv(self):
        file_path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
        if not file_path:
            return
        try:
            with open(file_path, mode='r', encoding='utf-8-sig') as file:
                count = 0
                for row in csv.reader(file):
                    if not row:
                        continue
                    name = " ".join(row[0].split())
                    if not name or name.lower() in ("name", "ім'я", "імя", "имя") or name.upper() == "BYE":
                        continue
                    rating = int(row[1]) if len(row) > 1 and row[1].strip().isdigit() else 1000
                    if any(p.name.lower() == name.lower() for p in self.players):
                        continue
                    self.players.append(Player(name, rating))
                    count += 1
            self.refresh_table()
            self.autosave()
            messagebox.showinfo("Імпорт", f"Завантажено учасників: {count}.")
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося прочитати файл: {e}")

    @staticmethod
    def sort_key(p):
        return (-p.points, -p.buchholz, p.losses, -p.rating)

    @staticmethod
    def pairing_key(p):
        return (-p.points, -p.rating)

    def recalc_stats(self):
        by = {p.name: p for p in self.players}
        for p in self.players:
            p.points = 0
            p.losses = 0
            p.buchholz = 0
            p.opponents = []
            p.had_bye = False

        for rnd in self.history:
            for n1, n2, res in rnd:
                p1 = by.get(n1)
                if p1 is None:
                    continue
                if n2 == "BYE":
                    p1.had_bye = True
                    if res == "1-0":
                        p1.points += 5
                        p1.opponents.append("BYE")
                    continue
                p2 = by.get(n2)
                if p2 is None:
                    continue
                if res == "1-0":
                    p1.points += 5
                    p2.losses += 1
                elif res == "0-1":
                    p2.points += 5
                    p1.losses += 1
                else:
                    p1.points += 3
                    p2.points += 3
                p1.opponents.append(n2)
                p2.opponents.append(n1)

        for p in self.players:
            p.buchholz = sum(by[o].points for o in p.opponents if o in by)

    def refresh_table(self):
        dq = [p for p in self.players if p.disqualified]
        if self.is_playoff_complete():
            ordered = [(place, p) for place, p, _ in self.get_final_standings()]
        else:
            active = sorted([p for p in self.players if not p.disqualified], key=self.sort_key)
            ordered = list(enumerate(active, 1))

        for i in self.tree.get_children():
            self.tree.delete(i)
        self.row_player = {}

        idx = 0
        for place, p in ordered:
            tag = {1: "gold", 2: "silver", 3: "bronze"}.get(place, "odd" if idx % 2 else "")
            iid = f"r{idx}"; idx += 1
            self.row_player[iid] = p
            self.tree.insert("", "end", iid=iid, values=(f"{place}", p.name, p.rating, p.points, p.buchholz, p.losses, "Активний"), tags=(tag,))
        for p in dq:
            iid = f"r{idx}"; idx += 1
            self.row_player[iid] = p
            self.tree.insert("", "end", iid=iid, values=("—", p.name, p.rating, p.points, p.buchholz, p.losses, "DQ"), tags=("dq",))
        self.count_label.configure(text=f"Учасників: {len(self.players)}")

    # ------------------------------------------------------------------
    # ШВЕЙЦАРСЬКА СИСТЕМА
    # ------------------------------------------------------------------
    def start_tournament(self):
        active = [p for p in self.players if not p.disqualified]
        if len(active) < 2:
            messagebox.showwarning("Увага", "Потрібно мінімум 2 активних учасники.")
            return
        try:
            rounds = int(self.rounds_entry.get())
            if rounds < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Помилка", "Некоректна кількість турів.")
            return
        stage = int(self.stage_var.get())
        if rounds > len(active) - 1:
            if not messagebox.askyesno("Увага", f"Для {len(active)} учасників турів більше ніж {len(active) - 1} — пари почнуть повторюватись. Продовжити?"):
                return

        self.rounds_total = rounds
        self.playoff_stage = stage
        self.current_round = 0
        self.history = []
        self.started = True
        self.recalc_stats()
        self.refresh_table()
        self.autosave()
        self.update_controls()
        self.next_round()

    def _pair(self, players, allow_rematch, budget):
        if not players:
            return []
        budget[0] -= 1
        if budget[0] < 0:
            return None
        p1 = players[0]
        for j in range(1, len(players)):
            p2 = players[j]
            if allow_rematch or p2.name not in p1.opponents:
                rest = self._pair(players[1:j] + players[j + 1:], allow_rematch, budget)
                if rest is not None:
                    return [(p1, p2)] + rest
        return None

    def next_round(self):
        if not self.started or self.current_round >= self.rounds_total:
            return
        round_no = self.current_round + 1
        sorted_players = sorted([p for p in self.players if not p.disqualified], key=self.pairing_key)

        bye = None
        if len(sorted_players) % 2 == 1:
            candidates = [p for p in reversed(sorted_players) if not p.had_bye] or list(reversed(sorted_players))
            bye_player = candidates[0]
            award = messagebox.askyesno("Бай", f"Учасник «{bye_player.name}» залишився без пари.\nНарахувати йому автоматичну перемогу (5 очок)?")
            bye = (bye_player.name, award)
            sorted_players = [p for p in sorted_players if p is not bye_player]

        pairings = self._pair(sorted_players, False, [20000])
        if pairings is None:
            pairings = self._pair(sorted_players, True, [10 ** 9]) or []

        self.status_label.configure(text=f"Тур {round_no} з {self.rounds_total} · триває")
        self.open_round_window(round_no, [(a.name, b.name, None) for a, b in pairings], bye, edit=False)

    def open_round_window(self, round_no, pairs, bye, edit):
        win = ctk.CTkToplevel(self)
        win.title(f"{'Редагування' if edit else 'Результати'} туру {round_no}")
        self.setup_window(win, 0.9, 0.88)
        win.configure(fg_color=BG)
        self.make_modal(win)

        def cancel():
            win.destroy()
            self.update_controls()
        win.protocol("WM_DELETE_WINDOW", cancel)

        self.title_band(win, f"Тур {round_no}" + ("  ·  редагування" if edit else "  ·  введення результатів"))

        bottom = ctk.CTkFrame(win, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", pady=14)

        sf = self.make_scroll_frame(win, fg_color=CARD, corner_radius=10, border_width=1, border_color=BORDER)
        sf.pack(fill="both", expand=True, padx=40, pady=(20, 8))

        entries = []
        for i, (n1, n2, init) in enumerate(pairs):
            row = ctk.CTkFrame(sf, fg_color="#F7F9FB" if i % 2 == 0 else "transparent", corner_radius=6)
            row.pack(fill="x", pady=2, padx=10)
            row.grid_columnconfigure(0, weight=1, uniform="names")
            row.grid_columnconfigure(1, weight=0)
            row.grid_columnconfigure(2, weight=1, uniform="names")

            ctk.CTkLabel(row, text=n1, anchor="e", text_color=TEXT, font=F(17, True)).grid(row=0, column=0, sticky="e", padx=18, pady=12)
            seg = ctk.CTkSegmentedButton(row, values=["1-0", "½", "0-1"], font=F(15, True), width=240, height=40,
                                         selected_color=NAVY, selected_hover_color=NAVY_2, unselected_color="#9AA9BB",
                                         unselected_hover_color="#8798AD", text_color="white")
            seg.grid(row=0, column=1)
            if init in RESULT_TO_LABEL:
                seg.set(RESULT_TO_LABEL[init])
            ctk.CTkLabel(row, text=n2, anchor="w", text_color=TEXT, font=F(17, True)).grid(row=0, column=2, sticky="w", padx=18)
            entries.append((n1, n2, seg))

        if bye is not None:
            row = ctk.CTkFrame(sf, fg_color="transparent")
            row.pack(fill="x", pady=10, padx=10)
            note = "BYE — перемога без гри (5 очок)" if bye[1] else "BYE — пропускає тур (без очок)"
            ctk.CTkLabel(row, text=f"{bye[0]}   ·   {note}", text_color=MUTED, font=F(15, True)).pack()

        def confirm():
            data = []
            for n1, n2, seg in entries:
                v = seg.get()
                if v not in LABEL_TO_RESULT:
                    messagebox.showwarning("Увага", f"Оберіть результат для пари {n1} — {n2}", parent=win)
                    return
                data.append((n1, n2, LABEL_TO_RESULT[v]))
            if bye is not None:
                data.append((bye[0], "BYE", "1-0" if bye[1] else "—"))

            if edit:
                self.history[round_no - 1] = data
                if self.bracket:
                    self.clear_playoff()
            else:
                self.history.append(data)
                self.current_round = round_no

            self.recalc_stats()
            self.refresh_table()
            win.destroy()
            self.autosave()
            self.update_controls()
            if window_alive(self.history_win):
                self.show_history()
            if not edit and self.current_round >= self.rounds_total:
                messagebox.showinfo("Турнір", "Усі тури зіграно. Можна переходити до плей-оф.")

        self.make_btn(bottom, "Зберегти результати", "accent", confirm, height=48, width=320).pack()

    def edit_round(self, i):
        if self.bracket and not messagebox.askyesno("Редагування", "Сітку плей-оф уже створено. Зміна результату туру скине її. Продовжити?"):
            return
        rows = self.history[i]
        pairs = [(a, b, r) for a, b, r in rows if b != "BYE"]
        byes = [r for r in rows if r[1] == "BYE"]
        bye = (byes[0][0], byes[0][2] == "1-0") if byes else None
        self.open_round_window(i + 1, pairs, bye, edit=True)

    def show_history(self):
        safe_destroy(self.history_win)
        win = ctk.CTkToplevel(self)
        self.history_win = win
        win.title("Історія турів")
        self.setup_window(win, 0.9, 0.88)
        win.configure(fg_color=BG)
        win.transient(self)

        self.title_band(win, "Історія турів")
        sf = self.make_scroll_frame(win, fg_color=CARD, corner_radius=10, border_width=1, border_color=BORDER)
        sf.pack(fill="both", expand=True, padx=40, pady=20)

        for i, round_data in enumerate(self.history):
            head = ctk.CTkFrame(sf, fg_color="transparent")
            head.pack(pady=(22, 8))
            ctk.CTkLabel(head, text=f"Тур {i + 1}", font=F(18, True), text_color=NAVY).pack(side="left", padx=(0, 16))
            self.make_btn(head, "Редагувати", "secondary", lambda i=i: self.edit_round(i), width=120, height=30).pack(side="left")
            for p1, p2, res in round_data:
                row = ctk.CTkFrame(sf, fg_color="transparent")
                row.pack(pady=3)
                ctk.CTkLabel(row, text=p1, width=300, anchor="e", font=F(15), text_color=TEXT).pack(side="left")
                ctk.CTkLabel(row, text=res, width=90, font=F(15, True), text_color=PRIMARY).pack(side="left")
                ctk.CTkLabel(row, text=p2, width=300, anchor="w", font=F(15), text_color=TEXT).pack(side="left")

    def clear_playoff(self):
        self.bracket = []
        self.third_place = {'p1': None, 'p2': None, 'winner': None}
        safe_destroy(self.playoff_win)
        self.playoff_win = None

    def reset_tournament(self):
        if not messagebox.askyesno("Скидання", "Скинути прогрес турніру? Усі очки та результати (включно з плей-оф) буде видалено. Список учасників залишиться."):
            return
        for p in self.players:
            p.disqualified = False
        self.history = []
        self.current_round = 0
        self.started = False
        self.clear_playoff()
        safe_destroy(self.history_win)
        self.recalc_stats()
        self.sync_entries()
        self.refresh_table()
        self.autosave()
        self.update_controls()

    # ------------------------------------------------------------------
    # ПЛЕЙ-ОФ
    # ------------------------------------------------------------------
    def open_playoff(self):
        if self.bracket:
            self.show_bracket_window()
        else:
            self.generate_playoff_bracket()

    def generate_playoff_bracket(self):
        stage = self.playoff_stage
        active = [p for p in self.players if not p.disqualified]
        n = len(active)
        if n < 4:
            messagebox.showwarning("Плей-оф", "Для плей-оф потрібно щонайменше 4 активних учасники.")
            return

        max_stage = 1 << (n - 1).bit_length()
        if stage > max_stage:
            stage = max_stage
            messagebox.showinfo("Плей-оф", f"Учасників замало для обраної стадії — сітку зменшено до {stage}.")

        participants = sorted(active, key=self.sort_key)[:stage]

        seeds = [1]
        while len(seeds) < stage:
            size = len(seeds) * 2
            seeds = [x for s in seeds for x in (s, size + 1 - s)]

        def seed_player(seed):
            return participants[seed - 1] if seed <= len(participants) else None

        first_round = []
        for i in range(stage // 2):
            p1, p2 = seed_player(seeds[2 * i]), seed_player(seeds[2 * i + 1])
            winner = p1 if (p1 and not p2) else (p2 if (p2 and not p1) else None)
            first_round.append({'p1': p1, 'p2': p2, 'winner': winner})

        self.bracket = [first_round]
        for _ in range(1, int(math.log2(stage))):
            self.bracket.append([{'p1': None, 'p2': None, 'winner': None} for _ in range(len(self.bracket[-1]) // 2)])

        for m, match in enumerate(self.bracket[0]):
            if match['winner']:
                self.bracket[1][m // 2]['p1' if m % 2 == 0 else 'p2'] = match['winner']

        self.third_place = {'p1': None, 'p2': None, 'winner': None}
        self.autosave()
        self.update_controls()
        self.show_bracket_window()

    def show_bracket_window(self):
        safe_destroy(self.playoff_win)
        self.playoff_win = ctk.CTkToplevel(self)
        win = self.playoff_win
        win.title(f"Плей-оф · стадія {len(self.bracket[0]) * 2}")
        win.configure(fg_color="#F5F7FA")
        win.transient(self)
        self.title_band(win, f"Плей-оф  ·  стадія {len(self.bracket[0]) * 2}")

        self.canvas = Canvas(win, bg="#F5F7FA", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.draw_bracket())
        self.setup_window(win, 0.95, 0.92)

    # ---- макет сітки: однаковий для екрана та експорту ----------------
    def bracket_layout(self, W, H, measure_for):
        """measure_for(px) -> функція ширини тексту. Усі клітинки однакового розміру, який
        підбирається під найдовше ім'я: спершу зменшується шрифт, потім текст переноситься
        на 2–3 рядки. Текст завжди всередині клітинки."""
        prims = []
        n = len(self.bracket)
        k = len(self.bracket[0]) // 2
        top, bottom_pad, margin, gap, pad = 92, 50, 24, 30, 16
        sp = (H - top - bottom_pad) / (k + 1)
        bw_max = min(340.0, (W / 2 - margin - (n - 1) * gap) / (n - 0.5))
        bh_max = min(84.0, (sp - 16) / 2)

        names = {"TBD", "BYE"}
        for rnd in self.bracket:
            for m in rnd:
                for key in ("p1", "p2"):
                    if m[key]:
                        names.add(m[key].name)
        for key in ("p1", "p2"):
            if self.third_place[key]:
                names.add(self.third_place[key].name)

        cands = [(fs, 1) for fs in range(18, 10, -1)] + [(fs, 2) for fs in range(16, 9, -1)] + [(fs, 3) for fs in range(13, 8, -1)]
        chosen = None
        inner = bw_max - 2 * pad
        for fs, lines in cands:
            bh = max(30.0, lines * fs * 1.4 + 14)
            if bh > bh_max:
                continue
            m = measure_for(fs)
            wrapped, ok = {}, True
            for s in names:
                ls = wrap_text(s, m, inner)
                if ls is None or len(ls) > lines:
                    ok = False
                    break
                wrapped[s] = ls
            if ok:
                chosen = (fs, lines, bh, wrapped, m)
                break
        if chosen is None:
            fs, lines = 8, 3
            m = measure_for(fs)
            bh = min(bh_max, max(30.0, lines * fs * 1.4 + 14))
            chosen = (fs, lines, bh, {s: wrap_text(s, m, inner, hard=True) for s in names}, m)
        fs, lines, bh, wrapped, m = chosen
        longest = max(m(line) for ls in wrapped.values() for line in ls)
        bw = min(bw_max, max(96.0, longest + 2 * pad))
        cx = W / 2
        x_step = (W / 2 - margin - bw / 2) / (n - 1)

        def calc_y(r, mi):
            if r == 0:
                i = mi if mi < k else mi - k
                return top + (i + 1) * sp
            return (calc_y(r - 1, 2 * mi) + calc_y(r - 1, 2 * mi + 1)) / 2

        positions = {}
        for r in range(n):
            cnt = len(self.bracket[r])
            for mi in range(cnt):
                if r == n - 1:
                    x = cx
                elif mi < cnt / 2:
                    x = cx - (n - 1 - r) * x_step
                else:
                    x = cx + (n - 1 - r) * x_step
                positions[(r, mi)] = (x, calc_y(r, mi))

        for r in range(n - 1):
            for mi in range(len(self.bracket[r])):
                x1, y1 = positions[(r, mi)]
                x2, y2 = positions[(r + 1, mi // 2)]
                if x1 < x2:
                    sx, ex = x1 + bw / 2, x2 - bw / 2
                else:
                    sx, ex = x1 - bw / 2, x2 + bw / 2
                mx = (sx + ex) / 2
                for seg in ((sx, y1, mx, y1), (mx, y1, mx, y2), (mx, y2, ex, y2)):
                    prims.append({"t": "line", "p": seg})

        def add_slot(x, ty, player, placeholder, is_winner, action):
            name = player.name if player else placeholder
            if player:
                fill, outline, color = (CELL_WIN if is_winner else CARD), NAVY_2, TEXT
            else:
                fill, outline, color = CELL_EMPTY, "#B7C2CF", MUTED
            prims.append({"t": "rect", "p": (x - bw / 2, ty, x + bw / 2, ty + bh), "fill": fill, "outline": outline, "action": action})
            prims.append({"t": "text", "p": (x, ty + bh / 2), "text": "\n".join(wrapped[name]), "size": fs,
                          "color": color, "action": action})

        def add_match(x, y, p1, p2, winner, placeholder, action):
            act = action if (p1 and p2) else None
            add_slot(x, y - bh - 5, p1, placeholder, winner is not None and winner is p1, act)
            add_slot(x, y + 5, p2, placeholder, winner is not None and winner is p2, act)

        for r in range(n):
            for mi, match in enumerate(self.bracket[r]):
                x, y = positions[(r, mi)]
                add_match(x, y, match['p1'], match['p2'], match['winner'], "BYE" if r == 0 else "TBD", ("m", r, mi))

        fx, fy = positions[(n - 1, 0)]
        prims.append({"t": "text", "p": (fx, fy - bh - 30), "text": "ФІНАЛ", "size": 22, "color": NAVY})

        label_y = fy + bh + 54
        y3 = label_y + 24 + bh + 5
        prims.append({"t": "text", "p": (fx, label_y), "text": "МАТЧ ЗА 3-Є МІСЦЕ", "size": 17, "color": NAVY})
        tp = self.third_place
        add_match(fx, y3, tp['p1'], tp['p2'], tp['winner'], "TBD", ("t",))
        prims.append({"t": "text", "p": (cx, H - 18), "text": "Клікніть на пару, щоб ввести або змінити результат", "size": 13, "color": MUTED, "plain": True})
        return prims

    def canvas_measure_factory(self):
        cache = {}

        def factory(px):
            px = int(px)
            if px not in cache:
                cache[px] = tkfont.Font(root=self, family=FONT_FAMILY, size=-px, weight="bold")
            return cache[px].measure
        return factory

    def draw_bracket(self):
        c = self.canvas
        if not c or not window_alive(self.playoff_win):
            return
        c.delete("all")
        if not self.bracket:
            return
        W, H = c.winfo_width(), c.winfo_height()
        if W < 300 or H < 250:
            return

        def bind_action(item, action):
            if not action:
                return
            c.tag_bind(item, "<Button-1>", lambda e, a=action: self.on_bracket_action(a))
            c.tag_bind(item, "<Enter>", lambda e: c.config(cursor="hand2"))
            c.tag_bind(item, "<Leave>", lambda e: c.config(cursor=""))

        for pr in self.bracket_layout(W, H, self.canvas_measure_factory()):
            t = pr["t"]
            if t == "line":
                c.create_line(*pr["p"], fill=LINE, width=2)
            elif t == "rect":
                bind_action(c.create_rectangle(*pr["p"], fill=pr["fill"], outline=pr["outline"], width=2), pr.get("action"))
            else:
                weight = "normal" if pr.get("plain") else "bold"
                bind_action(c.create_text(*pr["p"], text=pr["text"], justify="center", fill=pr["color"],
                                          font=(FONT_FAMILY, -int(pr["size"]), weight)), pr.get("action"))

    def render_bracket_image(self, W=1600, H=900, s=2):
        img = Image.new("RGB", (W * s, H * s), "#F5F7FA")
        d = ImageDraw.Draw(img)
        measure_for = lambda px: (lambda t, f=load_pil_font(px * s): f.getlength(t) / s)
        for pr in self.bracket_layout(W, H, measure_for):
            if pr["t"] == "line":
                d.line([v * s for v in pr["p"]], fill=LINE, width=2 * s)
            elif pr["t"] == "rect":
                d.rectangle([v * s for v in pr["p"]], fill=pr["fill"], outline=pr["outline"], width=2 * s)
            else:
                font = load_pil_font(pr["size"] * s, not pr.get("plain"))
                lines = pr["text"].split("\n")
                lh = pr["size"] * s * 1.25
                y0 = pr["p"][1] * s - (len(lines) - 1) * lh / 2
                for i, ln in enumerate(lines):
                    pil_put(d, ln, pr["p"][0] * s, y0 + i * lh, font, pr["color"], "mm")
        return img

    def save_images(self, pages, path, title):
        """PDF — один багатосторінковий файл; PNG — один файл на сторінку."""
        try:
            if path.lower().endswith(".pdf"):
                pages[0].save(path, "PDF", resolution=200.0, save_all=True, append_images=pages[1:])
                messagebox.showinfo("Експорт", f"{title}: збережено.")
            else:
                base, ext = os.path.splitext(path)
                ext = ext or ".png"
                if len(pages) == 1:
                    pages[0].save(base + ext)
                    messagebox.showinfo("Експорт", f"{title}: збережено.")
                else:
                    for i, pg in enumerate(pages, 1):
                        pg.save(f"{base}_{i}{ext}")
                    messagebox.showinfo("Експорт", f"{title}: збережено {len(pages)} файлів ({os.path.basename(base)}_1{ext} …).")
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося зберегти: {e}")

    def export_bracket(self):
        if not self.bracket:
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png"), ("PDF", "*.pdf")], initialfile="playoff")
        if path:
            self.save_images([self.render_bracket_image()], path, "Сітка плей-оф")

    # ---- звіт: таблиця після турів + усі тури --------------------------
    def render_report_pages(self):
        PW, PH, M, RH = 1654, 2339, 110, 50
        logo = load_logo_image()
        logo_s = logo.resize((74, 74), Image.LANCZOS) if logo else None
        pages, st = [], {}

        def new_page():
            img = Image.new("RGB", (PW, PH), "white")
            d = ImageDraw.Draw(img)
            d.rectangle([0, 0, PW, 112], fill=NAVY)
            x = M
            if logo_s is not None:
                img.paste(logo_s, (M, 19), logo_s)
                x = M + 96
            pil_put(d, "BY King Chess Club", x, 44, load_pil_font(40), "white", "lm")
            pil_put(d, "TOURNAMENT MANAGER", x, 86, load_pil_font(20), "#9FB3C8", "lm")
            pil_put(d, datetime.date.today().strftime("%d.%m.%Y"), PW - M, 56, load_pil_font(26, False), "#9FB3C8", "rm")
            pages.append(img)
            st.update(img=img, d=d, y=170)

        def ensure(h):
            if st["y"] + h > PH - 130:
                new_page()

        def fit_put(text, x, yc, maxw, size, bold, fill, align):
            s = size
            while s > 14 and load_pil_font(s, bold).getlength(text) > maxw:
                s -= 1
            font = load_pil_font(s, bold)
            if font.getlength(text) > maxw:
                while text and font.getlength(text + "…") > maxw:
                    text = text[:-1]
                text += "…"
            pil_put(st["d"], text, x, yc, font, fill, {"left": "lm", "center": "mm", "right": "rm"}[align])

        def cell_x(x0, w, align):
            return x0 + 16 if align == "left" else (x0 + w / 2 if align == "center" else x0 + w - 16)

        def heading(text):
            ensure(RH * 3)
            pil_put(st["d"], text, M, st["y"] + 20, load_pil_font(34), NAVY, "lm")
            st["d"].rectangle([M, st["y"] + 48, M + 90, st["y"] + 52], fill=ACCENT)
            st["y"] += 80

        def table(headers, widths, aligns, rows, repeat_title=None):
            def draw_header():
                d, y = st["d"], st["y"]
                d.rectangle([M, y, M + sum(widths), y + RH], fill=NAVY)
                x = M
                for h, w, a in zip(headers, widths, aligns):
                    pil_put(d, h, cell_x(x, w, a), y + RH / 2, load_pil_font(22), "white", {"left": "lm", "center": "mm", "right": "rm"}[a])
                    x += w
                st["y"] += RH
            ensure(RH * 3)
            if headers:
                draw_header()
            for i, row in enumerate(rows):
                if st["y"] + RH > PH - 130:
                    new_page()
                    if repeat_title:
                        pil_put(st["d"], repeat_title, M, st["y"] + 14, load_pil_font(26, False), MUTED, "lm")
                        st["y"] += 44
                    if headers:
                        draw_header()
                d, y = st["d"], st["y"]
                if i % 2 == 0:
                    d.rectangle([M, y, M + sum(widths), y + RH], fill="#F3F6F9")
                d.line([M, y + RH, M + sum(widths), y + RH], fill="#DDE3EA", width=1)
                x = M
                for j, (val, w, a) in enumerate(zip(row, widths, aligns)):
                    bold = (j == 1) if len(widths) > 3 else False
                    fit_put(str(val), cell_x(x, w, a), y + RH / 2, w - 30, 25, bold, TEXT, a)
                    x += w
                st["y"] += RH
            st["y"] += 40

        new_page()
        pil_put(st["d"], "Швейцарський етап", M, st["y"] + 10, load_pil_font(46), NAVY, "lm")
        st["y"] += 80

        active = sorted([p for p in self.players if not p.disqualified], key=self.sort_key)
        dq = [p for p in self.players if p.disqualified]
        heading("Таблиця після турів")
        rows = [(i, p.name, p.rating, p.points, p.buchholz, p.losses) for i, p in enumerate(active, 1)]
        rows += [("—", f"{p.name} (DQ)", p.rating, p.points, p.buchholz, p.losses) for p in dq]
        table(["№", "Учасник", "Рейтинг", "Очки", "Бухгольц", "Поразки"], [90, 690, 170, 150, 170, 164],
              ["center", "left", "center", "center", "center", "center"], rows, "Таблиця після турів (продовження)")

        for i, rnd in enumerate(self.history, 1):
            heading(f"Тур {i}")
            rows = []
            for a, b, r in rnd:
                if b == "BYE":
                    rows.append((a, "BYE +5" if r == "1-0" else "BYE", ""))
                else:
                    rows.append((a, r, b))
            table([], [610, 214, 610], ["right", "center", "left"], rows, f"Тур {i} (продовження)")

        if self.is_playoff_complete():
            heading("Фінальні результати")
            table(["Місце", "Учасник"], [140, 1294], ["center", "left"],
                  [(pl, p.name) for pl, p, _ in self.get_final_standings()], "Фінальні результати (продовження)")

        for i, img in enumerate(pages, 1):
            d = ImageDraw.Draw(img)
            pil_put(d, f"Сторінка {i} з {len(pages)}", PW / 2, PH - 60, load_pil_font(22, False), MUTED, "mm")
        return pages

    def export_report(self):
        if not self.history:
            return
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf"), ("PNG", "*.png")], initialfile="tournament_rounds")
        if path:
            self.save_images(self.render_report_pages(), path, "Тури та таблиця")

    # ---- результати матчів плей-оф -----------------------------------
    def on_bracket_action(self, action):
        if action[0] == "m":
            self.on_player_click(action[1], action[2])
        else:
            self.on_3rd_place_click()

    def _ask_winner(self, title, p1, p2, on_pick):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Результат матчу")
        self.center_window(dialog, 480, 330)
        dialog.configure(fg_color=BG)
        self.make_modal(dialog, self.playoff_win)
        dialog.after(100, dialog.focus_force)

        frame = ctk.CTkFrame(dialog, fg_color="transparent")
        frame.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(frame, text=title, font=F(17, True), text_color=NAVY, wraplength=400).pack(pady=(0, 18))

        def pick(p):
            dialog.destroy()
            on_pick(p)

        self.make_btn(frame, p1.name, "primary", lambda: pick(p1), height=50, width=380).pack(pady=6)
        self.make_btn(frame, p2.name, "primary", lambda: pick(p2), height=50, width=380).pack(pady=6)

    def has_downstream(self, r, m):
        last = len(self.bracket) - 1
        if r < last and self.bracket[r + 1][m // 2]['winner'] is not None:
            return True
        return r == last - 1 and self.third_place['winner'] is not None

    def clear_match(self, r, m):
        last = len(self.bracket) - 1
        self.bracket[r][m]['winner'] = None
        if r < last:
            nxt = self.bracket[r + 1][m // 2]
            key = 'p1' if m % 2 == 0 else 'p2'
            if nxt[key] is not None:
                nxt[key] = None
                if nxt['winner'] is not None:
                    self.clear_match(r + 1, m // 2)
        if r == last - 1:
            self.third_place['p1' if m == 0 else 'p2'] = None
            self.third_place['winner'] = None

    def set_match_winner(self, r, m, winner):
        match = self.bracket[r][m]
        last = len(self.bracket) - 1
        match['winner'] = winner
        if r < last:
            nxt = self.bracket[r + 1][m // 2]
            key = 'p1' if m % 2 == 0 else 'p2'
            if nxt[key] is not winner:
                nxt[key] = winner
                if nxt['winner'] is not None:
                    self.clear_match(r + 1, m // 2)
        if r == last - 1:
            loser = match['p2'] if winner is match['p1'] else match['p1']
            key = 'p1' if m == 0 else 'p2'
            if self.third_place[key] is not loser:
                self.third_place[key] = loser
                self.third_place['winner'] = None

    def _after_playoff_change(self, was_complete):
        self.autosave()
        self.refresh_table()
        self.draw_bracket()
        self.update_controls()
        if not was_complete and self.is_playoff_complete():
            self.show_victory_screen()

    def on_player_click(self, r_idx, m_idx):
        match = self.bracket[r_idx][m_idx]
        if not (match['p1'] and match['p2']):
            return
        title = "Хто переміг?" if not match['winner'] else f"Змінити результат?\nЗараз переможець: {match['winner'].name}"

        def on_pick(winner):
            if winner is match['winner']:
                return
            if self.has_downstream(r_idx, m_idx) and not messagebox.askyesno(
                    "Зміна результату", "Результати наступних матчів, що залежать від цього, буде скинуто. Продовжити?"):
                return
            was = self.is_playoff_complete()
            self.set_match_winner(r_idx, m_idx, winner)
            self._after_playoff_change(was)

        self._ask_winner(title, match['p1'], match['p2'], on_pick)

    def on_3rd_place_click(self):
        tp = self.third_place
        if not (tp['p1'] and tp['p2']):
            return
        title = "Хто зайняв 3-є місце?" if not tp['winner'] else f"Змінити результат?\nЗараз 3-є місце: {tp['winner'].name}"

        def on_pick(winner):
            if winner is self.third_place['winner']:
                return
            was = self.is_playoff_complete()
            self.third_place['winner'] = winner
            self._after_playoff_change(was)

        self._ask_winner(title, tp['p1'], tp['p2'], on_pick)

    # ------------------------------------------------------------------
    # ФІНАЛЬНІ РЕЗУЛЬТАТИ
    # ------------------------------------------------------------------
    def is_playoff_complete(self):
        return bool(self.bracket and self.bracket[-1][0]['winner'] and self.third_place['winner'])

    def get_final_standings(self):
        ranked, used = [], set()

        def add(p, label):
            if p is not None and id(p) not in used:
                used.add(id(p))
                ranked.append((p, label))

        if self.is_playoff_complete():
            final = self.bracket[-1][0]
            w = final['winner']
            add(w, "Переможець")
            add(final['p2'] if w is final['p1'] else final['p1'], "Фінал")

            tp = self.third_place
            tw = tp['winner']
            add(tw, "Бронза")
            add(tp['p2'] if tw is tp['p1'] else tp['p1'], "Матч за 3-є місце")

            for r in range(len(self.bracket) - 3, -1, -1):
                losers = []
                for m in self.bracket[r]:
                    if m['winner'] and m['p1'] and m['p2']:
                        losers.append(m['p2'] if m['winner'] is m['p1'] else m['p1'])
                label = f"1/{len(self.bracket[r])} фіналу"
                for p in sorted(losers, key=self.sort_key):
                    add(p, label)

        for p in sorted([p for p in self.players if not p.disqualified and id(p) not in used], key=self.sort_key):
            add(p, "Груповий етап")

        return [(i, p, label) for i, (p, label) in enumerate(ranked, 1)]

    def fit_font_px(self, text, max_w, start, min_px=14):
        px = start
        while px > min_px:
            if tkfont.Font(root=self, family=FONT_FAMILY, size=-px, weight="bold").measure(text) <= max_w:
                break
            px -= 1
        return px

    def show_victory_screen(self):
        if not self.is_playoff_complete():
            messagebox.showinfo("Інфо", "Спочатку завершіть плей-оф.")
            return

        standings = self.get_final_standings()
        by_place = {pl: p for pl, p, _ in standings if pl <= 3}
        rest = [(pl, p) for pl, p, _ in standings if pl > 3]
        medals = {1: "#C9A227", 2: "#9AA5B1", 3: "#B87333"}
        tops = {1: "#E0C25A", 2: "#BCC5CF", 3: "#D39A63"}
        date_txt = datetime.date.today().strftime("%d.%m.%Y")

        win = ctk.CTkToplevel(self)
        win.title("Фінальні результати")
        self.setup_window(win, 0.95, 0.92)
        win.configure(fg_color=BG)
        win.transient(self)
        band = self.title_band(win, "Фінальні результати")
        ctk.CTkButton(band, text="Закрити", width=96, height=34, corner_radius=8, fg_color=NAVY_2, hover_color=PRIMARY,
                      text_color="white", font=F(13, True), command=win.destroy).place(relx=1.0, x=-70, rely=0.5, anchor="e")

        sf = self.make_scroll_frame(win, fg_color="transparent")
        sf.pack(fill="both", expand=True, padx=24, pady=(6, 10))

        scale = self._scale(win)
        st = {"size": None, "job": None}

        def render():
            st["job"] = None
            if not window_alive(win):
                return
            ww = max(640.0, win.winfo_width() / scale)
            wh = max(520.0, win.winfo_height() / scale)
            key = (int(ww) // 24, int(wh) // 24)
            if key == st["size"]:
                return
            st["size"] = key
            for ch in sf.winfo_children():
                ch.destroy()

            content_w = int(max(560, min(1180, ww - 120)))
            k = max(0.62, min(1.0, (wh - 64 - 80) / 760))     # висота вікна -> масштаб подіуму
            colw = content_w // 3

            ctk.CTkLabel(sf, text="ПІДСУМКИ ТУРНІРУ", font=F(12, True), text_color=MUTED).pack(pady=(14, 0))
            ctk.CTkLabel(sf, text=f"BY King Chess Club  ·  {date_txt}", font=F(13), text_color=MUTED).pack(pady=(2, 18))

            # --- п'єдестал: усі блоки стоять на одній лінії, цифри — внизу блоків на одному рівні ---
            heights = {1: int(210 * k), 2: int(156 * k), 3: int(112 * k)}
            name_px = {1: int(40 * max(k, 0.8)), 2: int(30 * max(k, 0.8)), 3: int(26 * max(k, 0.8))}
            num_px = {1: 54, 2: 46, 3: 40}
            podium = ctk.CTkFrame(sf, fg_color="transparent")
            podium.pack()
            for col, place in enumerate((2, 1, 3)):
                p = by_place.get(place)
                if p is None:
                    continue
                column = ctk.CTkFrame(podium, fg_color="transparent")
                column.grid(row=0, column=col, sticky="s", padx=3)

                block = ctk.CTkFrame(column, fg_color=medals[place], corner_radius=0, width=colw, height=heights[place])
                block.pack(side="bottom")
                block.pack_propagate(False)
                ctk.CTkFrame(block, fg_color=tops[place], height=6, corner_radius=0).place(relx=0, rely=0, relwidth=1)
                ctk.CTkLabel(block, text=str(place), font=F(num_px[place], True), text_color="white").place(
                    relx=0.5, rely=1.0, anchor="s", y=-12)

                name_area = ctk.CTkFrame(column, fg_color="transparent", width=colw, height=104)
                name_area.pack(side="bottom")
                name_area.pack_propagate(False)
                avail = colw - 24
                px = self.fit_font_px(p.name, avail, name_px[place])
                ctk.CTkLabel(name_area, text=p.name, font=F(px, True), text_color=NAVY, wraplength=avail,
                             justify="center").place(relx=0.5, rely=1.0, anchor="s", y=-12)

            ctk.CTkFrame(sf, fg_color=NAVY, height=4, width=colw * 3 + 18, corner_radius=0).pack(pady=(0, 30))

            # --- решта: номери в окремій колонці на одному рівні, імена по центру ---
            if rest:
                ctk.CTkLabel(sf, text="ІНШІ УЧАСНИКИ", font=F(12, True), text_color=MUTED).pack(pady=(0, 8))
                lw = min(820, content_w)
                lst = ctk.CTkFrame(sf, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
                lst.pack(pady=(0, 24))
                for i, (place, p) in enumerate(rest):
                    row = ctk.CTkFrame(lst, fg_color="#F4F6F9" if i % 2 == 0 else "transparent", corner_radius=8,
                                       width=lw - 24, height=52)
                    row.pack(padx=12, pady=(12 if i == 0 else 2, 12 if i == len(rest) - 1 else 2))
                    row.grid_propagate(False)
                    row.grid_columnconfigure(0, minsize=72)
                    row.grid_columnconfigure(1, weight=1)
                    row.grid_columnconfigure(2, minsize=72)
                    row.grid_rowconfigure(0, weight=1)
                    ctk.CTkLabel(row, text=str(place), width=34, height=34, corner_radius=17, fg_color=SOFT,
                                 text_color=NAVY, font=F(14, True)).grid(row=0, column=0)
                    px = self.fit_font_px(p.name, lw - 24 - 150, 22, 13)
                    ctk.CTkLabel(row, text=p.name, font=F(px, True), text_color=TEXT).grid(row=0, column=1)

        def on_configure(e):
            if e.widget is win and st["job"] is None:
                st["job"] = win.after(180, render)

        win.bind("<Configure>", on_configure, add="+")
        win.after(60, render)

    # ------------------------------------------------------------------
    # ЕКСПОРТ CSV
    # ------------------------------------------------------------------
    def export_results(self):
        if not self.players:
            messagebox.showwarning("Експорт", "Немає даних.")
            return
        if self.bracket and not self.is_playoff_complete():
            if not messagebox.askyesno("Експорт", "Плей-оф ще не завершено. Експортувати поточну швейцарську таблицю?"):
                return

        standings = self.get_final_standings()
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not file_path:
            return
        try:
            with open(file_path, mode='w', newline='', encoding='utf-8-sig') as file:
                writer = csv.writer(file)
                writer.writerow(["Місце", "Ім'я", "Рейтинг", "Очки", "Бухгольц", "Поразки", "Етап"])
                for place, p, label in standings:
                    writer.writerow([place, p.name, p.rating, p.points, p.buchholz, p.losses, label])
                for p in self.players:
                    if p.disqualified:
                        writer.writerow(["-", p.name, p.rating, p.points, p.buchholz, p.losses, "DQ"])
            messagebox.showinfo("Експорт", "Результати збережено.")
        except OSError as e:
            messagebox.showerror("Помилка", f"Не вдалося зберегти файл: {e}")


if __name__ == "__main__":
    app = ByKingApp()
    app.mainloop()
