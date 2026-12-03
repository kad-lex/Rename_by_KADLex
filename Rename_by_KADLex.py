"""Rename_by_KADLex — переименование серий сериала в формат SXXEXX_Название.

Copyright (C) 2026 KADLex
License: GNU GPL v3 or later — see the LICENSE file / https://www.gnu.org/licenses/

Перетащите файлы в окно, укажите номер сезона. Список сортируется по имени,
названия серий извлекаются из имён файлов. Название первой серии можно
подправить в поле — те же удаления и вставки (спереди, сзади или в середине)
будут применены к названиям остальных серий.
"""

import difflib
import json
import re
import sys
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, filedialog

import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD

# ------------------------------------------------------------------ пути
if getattr(sys, "frozen", False):
    BASE = Path(sys.executable).parent
    ASSETS = Path(sys._MEIPASS) / "assets"
else:
    BASE = Path(__file__).resolve().parent
    ASSETS = BASE / "assets"
SETTINGS_FILE = BASE / "settings.json"
DONATE_URL = "https://www.donationalerts.com/r/kadlex"

SEP_CHARS = " \t-._–—"

# Палитра — как у Anime Upscaler v2
AMBER = "#FFC107"
BG = "#1E1E1E"
PANEL = "#2D2D2D"
ENTRY = "#191919"
FG = "#E4E4E4"
MUTED = "#A6A6A6"
GREEN, RED = "#2ea043", "#f85149"

ctk.set_appearance_mode("dark")

# ------------------------------------------------------------------ язык
LANG = "ru"  # текущий язык интерфейса
EN = {
    "Rename_by_KADLex — переименование серий (SXXEXX)":
        "Rename_by_KADLex — episode renamer (SXXEXX)",
    "Список серий": "Episode list",
    "Добавить файлы…": "Add files…",
    "Очистить": "Clear",
    "Перетащите сюда файлы серий. Список сортируется по имени, слева — предпросмотр новых имён.":
        "Drag episode files here. The list is sorted by name; the left side shows a preview of new names.",
    "Название первой серии": "First episode title",
    "Правки этого названия (удаление и добавление текста) применяются ко всем сериям.":
        "Edits to this title (removing or adding text) are applied to all episodes.",
    "Сезон:": "Season:",
    "Серия:": "Episode:",
    "Номер серии должен быть числом от 1 до 999.": "Episode start must be a number between 1 and 999.",
    "ПЕРЕИМЕНОВАТЬ": "RENAME",
    "Поддержать": "Donate",
    "Сезоны определены автоматически: {}.": "Seasons detected automatically: {}.",
    "Нет файлов": "No files",
    "Сначала добавьте файлы серий.": "Add episode files first.",
    "Ошибка": "Error",
    "Номер сезона должен быть числом от 1 до 99.": "Season must be a number between 1 and 99.",
    "Конфликт имён": "Name conflict",
    "Новые имена совпадают между собой — проверьте названия серий.":
        "New names collide with each other — check the episode titles.",
    "Файл уже существует и не в списке:": "File already exists and is not in the list:",
    "Готово": "Done",
    "Переименовано файлов: {} из {}": "Renamed {} of {} files",
    "Ошибки": "Errors",
    "Выберите файлы серий": "Select episode files",
}


def T(s: str) -> str:
    return EN.get(s, s) if LANG == "en" else s

# Шаблоны номера эпизода в имени файла: S01E01, 1x01, E01/EP01, «серия 1»
EP_REGEX = re.compile(
    r"(?:[sS]\d{1,2}[ ._-]?[eE]\d{1,3}|\d{1,2}[xX]\d{1,3}|\b[eE][pP]?\.?\s?\d{1,3}\b|серия\s*\d+)",
    re.IGNORECASE,
)
LEADING_NUM_REGEX = re.compile(r"^\s*\d{1,3}[\s\-._)]+")
# Сезон+эпизод: S01E01 или 1x01 — для автоопределения сезона
SEASON_REGEX = re.compile(
    r"(?:[sS](\d{1,2})[ ._-]?[eE]\d{1,3}|(\d{1,2})[xX]\d{1,3})"
)
# Номер эпизода: S01E05, 1x05, E05/EP05, «серия 5»
EPISODE_REGEX = re.compile(
    r"(?:[sS]\d{1,2}[ ._-]?[eE](\d{1,3})|\d{1,2}[xX](\d{1,3})|\b[eE][pP]?\.?\s?(\d{1,3})\b|серия\s*(\d+))",
    re.IGNORECASE,
)
LEADING_EP_REGEX = re.compile(r"^\s*(\d{1,3})[\s\-._)]+")


def detect_season(filename: str):
    """Определяет номер сезона из имени файла, None — если не удалось."""
    matches = list(SEASON_REGEX.finditer(Path(filename).stem))
    if matches:
        last = matches[-1]
        return int(last.group(1) or last.group(2))
    return None


def detect_episode(filename: str):
    """Определяет номер серии из имени файла, None — если не удалось."""
    stem = Path(filename).stem
    matches = list(EPISODE_REGEX.finditer(stem))
    if matches:
        for group in matches[-1].groups():
            if group is not None:
                return int(group)
    # Номера эпизода нет — пробуем ведущий номер вида «05 - ...»
    m = LEADING_EP_REGEX.match(stem)
    if m:
        return int(m.group(1))
    return None


def parse_drop_data(data: str) -> list[str]:
    """Разбирает строку drop-события: пути с пробелами обёрнуты в {фигурные скобки}."""
    return [a or b for a, b in re.findall(r"\{([^}]*)\}|([^\s]+)", data)]


def extract_title(filename: str) -> str:
    """Извлекает название серии из имени файла (без расширения)."""
    stem = Path(filename).stem
    matches = list(EP_REGEX.finditer(stem))
    if matches:
        tail = stem[matches[-1].end():]
    else:
        # Номера эпизода нет — пробуем отрезать ведущий номер вида «01 - ...»
        tail = LEADING_NUM_REGEX.sub("", stem)
    return tail.strip(SEP_CHARS)


def compute_transform(raw: str, edited: str):
    """Разбирает правку названия на операции над текстом.

    Возвращает список операций:
      ('del', фрагмент)                      — удалить фрагмент;
      ('ins', текст, якорь_до, якорь_после)  — вставить текст рядом с якорем.
    Якоря — соседние неизменённые куски исходного названия; пустой якорь_до
    означает вставку в самое начало.
    """
    matcher = difflib.SequenceMatcher(a=raw, b=edited, autojunk=False)
    opcodes = matcher.get_opcodes()
    ops = []
    for k, (tag, i1, i2, j1, j2) in enumerate(opcodes):
        if tag == "equal":
            continue
        if tag in ("delete", "replace") and i2 > i1:
            ops.append(("del", raw[i1:i2]))
        if tag in ("insert", "replace") and j2 > j1:
            before = after = ""
            if k > 0 and opcodes[k - 1][0] == "equal":
                before = raw[opcodes[k - 1][1]:opcodes[k - 1][2]]
            if k + 1 < len(opcodes) and opcodes[k + 1][0] == "equal":
                after = raw[opcodes[k + 1][1]:opcodes[k + 1][2]]
            ops.append(("ins", edited[j1:j2], before, after))
    return ops


def apply_transform(title: str, ops) -> str:
    """Применяет к названию те же удаления и вставки, что сделал пользователь."""
    for op in ops:
        if op[0] == "del":
            title = title.replace(op[1], "")
    for op in ops:
        if op[0] != "ins":
            continue
        _, frag, before, after = op
        if before and before in title:
            pos = title.index(before) + len(before)
            title = title[:pos] + frag + title[pos:]
        elif not before and (not after or title.startswith(after)):
            title = frag + title
        elif after and after in title:
            pos = title.index(after)
            title = title[:pos] + frag + title[pos:]
        # якорь не найден в этом названии — вставку пропускаем
    if ops:
        # Схлопываем двойные разделители, оставшиеся после удаления середины
        # («Title..1080p» -> «Title.1080p»).
        title = re.sub(r"([ \-._–—])\1+", r"\1", title)
    return title.strip(SEP_CHARS)


class App(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        global LANG
        try:
            LANG = json.loads(
                SETTINGS_FILE.read_text(encoding="utf-8")
            ).get("lang", "ru")
        except (OSError, ValueError):
            LANG = "ru"
        self.geometry("780x640")
        self.minsize(700, 560)
        self.configure(bg=BG)
        self._set_icon()

        self.files: list[Path] = []
        self.raw_first_title = ""
        # False — сезон/серия определяются из имён файлов; True — пользователь
        # задал значение вручную, и оно применяется ко всем файлам.
        self.season_touched = False
        self.episode_touched = False

        self.season_var = tk.StringVar(value="01")
        self.episode_var = tk.StringVar(value="01")
        self.title_var = tk.StringVar()
        self.status_var = tk.StringVar()
        self.season_var.trace_add("write", lambda *_: self.refresh())
        self.episode_var.trace_add("write", lambda *_: self.refresh())
        self.title_var.trace_add("write", lambda *_: self.refresh())

        self._build_ui()
        self.after(50, self._dark_titlebar)

    def _build_ui(self):
        self.title(T("Rename_by_KADLex — переименование серий (SXXEXX)"))

        # ---------- панель списка файлов ----------
        frm_files = ctk.CTkFrame(self, corner_radius=12, fg_color=PANEL)
        frm_files.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 5))
        ctk.CTkLabel(
            frm_files, text=T("Список серий"), font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", padx=12, pady=(10, 4))

        row_btns = ctk.CTkFrame(frm_files, fg_color="transparent")
        row_btns.pack(fill=tk.X, padx=12, pady=(0, 6))
        ctk.CTkButton(
            row_btns, text=T("Добавить файлы…"), width=150, corner_radius=10,
            fg_color="#3A3A3A", hover_color="#4A4A4A",
            command=self.add_via_dialog,
        ).pack(side=tk.LEFT)
        ctk.CTkButton(
            row_btns, text=T("Очистить"), width=150, corner_radius=10,
            fg_color="#3A3A3A", hover_color="#4A4A4A",
            command=self.clear,
        ).pack(side=tk.LEFT, padx=8)

        list_wrap = ctk.CTkFrame(frm_files, corner_radius=10, fg_color=ENTRY)
        list_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 4))
        self.listbox = tk.Listbox(
            list_wrap, selectmode=tk.EXTENDED, activestyle="none",
            bg=ENTRY, fg=FG, selectbackground=AMBER, selectforeground="#121212",
            highlightthickness=0, bd=0, font=("Consolas", 10),
        )
        scroll = ctk.CTkScrollbar(list_wrap, command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 4), pady=4)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0), pady=4)
        self.listbox.drop_target_register(DND_FILES)
        self.listbox.dnd_bind("<<Drop>>", self.on_drop)
        self.drop_target_register(DND_FILES)
        self.dnd_bind("<<Drop>>", self.on_drop)

        ctk.CTkLabel(
            frm_files,
            text=T("Перетащите сюда файлы серий. Список сортируется по имени, слева — предпросмотр новых имён."),
            text_color=MUTED, font=("Segoe UI", 10),
        ).pack(anchor="w", padx=12, pady=(0, 8))

        # ---------- панель названия ----------
        frm_title = ctk.CTkFrame(self, corner_radius=12, fg_color=PANEL)
        frm_title.pack(fill=tk.X, padx=10, pady=5)
        ctk.CTkLabel(
            frm_title, text=T("Название первой серии"), font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", padx=12, pady=(10, 4))
        ctk.CTkEntry(
            frm_title, textvariable=self.title_var, corner_radius=10,
            fg_color=ENTRY, border_color="#3A3A3A", text_color=FG,
            font=("Segoe UI", 11),
        ).pack(fill=tk.X, padx=12, pady=(0, 4))
        ctk.CTkLabel(
            frm_title,
            text=T("Правки этого названия (удаление и добавление текста) применяются ко всем сериям."),
            text_color=MUTED, font=("Segoe UI", 10),
        ).pack(anchor="w", padx=12, pady=(0, 8))

        # ---------- панель запуска ----------
        frm_run = ctk.CTkFrame(self, corner_radius=12, fg_color=PANEL)
        frm_run.pack(fill=tk.X, padx=10, pady=(5, 10))
        row_run = ctk.CTkFrame(frm_run, fg_color="transparent")
        row_run.pack(fill=tk.X, padx=12, pady=10)

        ctk.CTkLabel(
            row_run, text=T("Сезон:"), font=("Segoe UI", 11)
        ).pack(side=tk.LEFT)
        season_entry = ctk.CTkEntry(
            row_run, width=60, textvariable=self.season_var, corner_radius=10,
            fg_color=ENTRY, border_color="#3A3A3A", text_color=FG,
            font=("Segoe UI", 11), justify="center",
        )
        season_entry.pack(side=tk.LEFT, padx=(6, 16))
        season_entry.bind("<KeyRelease>", self._mark_season_touched)
        season_entry.bind("<FocusOut>", self._pad_season)

        ctk.CTkLabel(
            row_run, text=T("Серия:"), font=("Segoe UI", 11)
        ).pack(side=tk.LEFT)
        episode_entry = ctk.CTkEntry(
            row_run, width=60, textvariable=self.episode_var, corner_radius=10,
            fg_color=ENTRY, border_color="#3A3A3A", text_color=FG,
            font=("Segoe UI", 11), justify="center",
        )
        episode_entry.pack(side=tk.LEFT, padx=(6, 16))
        episode_entry.bind("<KeyRelease>", self._mark_episode_touched)
        episode_entry.bind("<FocusOut>", self._pad_episode)

        ctk.CTkButton(
            row_run, text=T("ПЕРЕИМЕНОВАТЬ"), width=180, corner_radius=10,
            fg_color=AMBER, hover_color="#FFD54F", text_color="#121212",
            font=("Segoe UI", 12, "bold"), command=self.rename,
        ).pack(side=tk.RIGHT)

        row_status = ctk.CTkFrame(frm_run, fg_color="transparent")
        row_status.pack(fill=tk.X, padx=12, pady=(0, 8))
        ctk.CTkLabel(
            row_status, textvariable=self.status_var, text_color=GREEN,
            font=("Segoe UI", 10),
        ).pack(side=tk.LEFT)

        # донат + переключатель языка (справа внизу, как в Title_by_KADLex)
        ctk.CTkButton(
            row_status, text="❤ " + T("Поддержать"), width=110,
            corner_radius=10, fg_color=AMBER, hover_color="#FFD54F",
            text_color="#121212", font=("Segoe UI", 11, "bold"),
            command=lambda: webbrowser.open(DONATE_URL),
        ).pack(side=tk.RIGHT)
        self.lang_seg = ctk.CTkSegmentedButton(
            row_status, values=["RU", "EN"],
            command=lambda v: self.set_language("en" if v == "EN" else "ru"),
            fg_color=ENTRY, selected_color=AMBER,
            selected_hover_color="#FFD54F", unselected_color=ENTRY,
            unselected_hover_color="#4A4A4A", text_color=FG,
            font=("Segoe UI", 11),
        )
        self.lang_seg.set("EN" if LANG == "en" else "RU")
        self.lang_seg.pack(side=tk.RIGHT, padx=(0, 10))

    def set_language(self, lang):
        """Переключение языка с перестройкой интерфейса и сохранением выбора."""
        global LANG
        if lang == LANG:
            return
        LANG = lang
        try:
            SETTINGS_FILE.write_text(
                json.dumps({"lang": lang}), encoding="utf-8"
            )
        except OSError:
            pass
        for w in self.winfo_children():
            w.destroy()
        self._build_ui()
        self.after(50, self._dark_titlebar)
        self.refresh()

    # ---------- оформление окна (как в Title_by_KADLex) ----------

    def _set_icon(self):
        """Значок окна: янтарный бейдж с чёрным знаком KADLEX."""
        try:
            ico = ASSETS / "icon.ico"
            if ico.exists():
                self.iconbitmap(str(ico))
        except Exception:
            pass

    def _dark_titlebar(self):
        """Тёмный заголовок окна в цвет темы вместо системного акцента."""
        if sys.platform != "win32":
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            dark = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 20, ctypes.byref(dark), 4)  # IMMERSIVE_DARK_MODE
            caption = ctypes.c_int(0x001E1E1E)    # COLORREF #1E1E1E
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 35, ctypes.byref(caption), 4)  # CAPTION_COLOR
            text = ctypes.c_int(0x00E4E4E4)       # текст заголовка
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 36, ctypes.byref(text), 4)  # TEXT_COLOR
            border = ctypes.c_int(0x0007C1FF)     # рамка #FFC107 (COLORREF BGR)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 34, ctypes.byref(border), 4)  # BORDER_COLOR
        except Exception:
            pass

    # ---------- список файлов ----------

    def _mark_season_touched(self, event=None):
        self.season_touched = True
        self.refresh()

    def _pad_season(self, event=None):
        # Дополняем номер сезона нулём слева (1 -> 01), только если его меняли.
        if not self.season_touched:
            return
        try:
            self.season_var.set(f"{int(self.season_var.get()):02d}")
        except ValueError:
            pass

    def _mark_episode_touched(self, event=None):
        self.episode_touched = True
        self.refresh()

    def _pad_episode(self, event=None):
        # Дополняем номер серии нулём слева (3 -> 03), только если его меняли.
        if not self.episode_touched:
            return
        try:
            self.episode_var.set(f"{int(self.episode_var.get()):02d}")
        except ValueError:
            pass

    def add_files(self, paths):
        existing = {str(p).lower() for p in self.files}
        for p in paths:
            path = Path(p)
            if path.is_file() and str(path).lower() not in existing:
                self.files.append(path)
                existing.add(str(path).lower())
        self.files.sort(key=lambda p: p.name.lower())
        self.update_first_title()
        self.refresh()

    def add_via_dialog(self):
        self.add_files(filedialog.askopenfilenames(title=T("Выберите файлы серий")))

    def on_drop(self, event):
        self.add_files(parse_drop_data(event.data))

    def clear(self):
        self.files.clear()
        self.raw_first_title = ""
        self.season_touched = False
        self.episode_touched = False
        self.title_var.set("")
        self.refresh()
        self.status_var.set("")

    def update_first_title(self):
        if self.files:
            self.raw_first_title = extract_title(self.files[0].name)
            self.title_var.set(self.raw_first_title)
        else:
            self.raw_first_title = ""
            self.title_var.set("")

    # ---------- формирование новых имён ----------

    def current_season(self):
        try:
            season = int(self.season_var.get())
            if not 1 <= season <= 99:
                raise ValueError
            return season
        except ValueError:
            return None

    def current_episode(self):
        try:
            episode = int(self.episode_var.get())
            if not 1 <= episode <= 999:
                raise ValueError
            return episode
        except ValueError:
            return None

    def build_new_names(self):
        """Возвращает (новые имена, сезоны_авто или None).

        Пока поле сезона не правили, сезон каждого файла определяется из его
        имени (2x01 -> сезон 2); пока не правили поле серии — номер серии
        тоже берётся из имени (2x04 -> серия 4), а для файлов без номера
        нумерация продолжается по порядку. Ручное поле серии задаёт точку
        отсчёта: нумерация каждого сезона начинается с этого номера.
        """
        season_field = self.current_season()
        episode_field = self.current_episode()
        if season_field is None or episode_field is None:
            return None, None

        edited = self.title_var.get().strip()
        if not edited and self.raw_first_title:
            # Поле названия очищено вручную — оставляем только коды SXXEXX.
            no_titles = True
            ops = []
        else:
            no_titles = False
            ops = compute_transform(self.raw_first_title, edited)

        if self.season_touched:
            seasons = [season_field] * len(self.files)
            auto_seasons = None
        else:
            seasons = [
                detect_season(src.name) or season_field for src in self.files
            ]
            auto_seasons = sorted(set(seasons))

        counters: dict[int, int] = {}
        names = []
        for src, season in zip(self.files, seasons):
            if self.episode_touched:
                # Ручная точка отсчёта: первый файл сезона = episode_field.
                counters[season] = counters.get(season, episode_field - 1) + 1
                episode = counters[season]
            else:
                detected_ep = detect_episode(src.name)
                if detected_ep is not None:
                    episode = detected_ep
                    counters[season] = max(counters.get(season, 0), detected_ep)
                else:
                    counters[season] = counters.get(season, 0) + 1
                    episode = counters[season]
            title = "" if no_titles else apply_transform(
                extract_title(src.name), ops
            )
            code = f"S{season:02d}E{episode:02d}"
            new_name = f"{code}_{title}{src.suffix}" if title else f"{code}{src.suffix}"
            names.append(new_name)
        return names, auto_seasons

    def refresh(self):
        self.listbox.delete(0, tk.END)
        if not self.files:
            return
        names, auto_seasons = self.build_new_names()
        for src, new in zip(self.files, names or [""] * len(self.files)):
            self.listbox.insert(tk.END, f"{new}   <-   {src.name}" if new else src.name)
        info = ""
        if auto_seasons and len(auto_seasons) > 1:
            detected = ", ".join(str(s) for s in auto_seasons)
            info = T("Сезоны определены автоматически: {}.").format(detected)
        self.status_var.set(info)

    # ---------- переименование ----------

    def rename(self):
        if not self.files:
            messagebox.showwarning(T("Нет файлов"), T("Сначала добавьте файлы серий."))
            return
        names, _ = self.build_new_names()
        if names is None:
            if self.current_season() is None:
                messagebox.showerror(
                    T("Ошибка"), T("Номер сезона должен быть числом от 1 до 99.")
                )
            else:
                messagebox.showerror(
                    T("Ошибка"), T("Номер серии должен быть числом от 1 до 999.")
                )
            return
        if len({n.lower() for n in names}) != len(names):
            messagebox.showerror(
                T("Конфликт имён"),
                T("Новые имена совпадают между собой — проверьте названия серий."),
            )
            return

        # Целевые имена не должны конфликтовать с файлами вне списка.
        own = {str(p).lower() for p in self.files}
        targets = [src.with_name(new) for src, new in zip(self.files, names)]
        for dst in targets:
            if str(dst).lower() not in own and dst.exists():
                messagebox.showerror(
                    T("Конфликт имён"),
                    f"{T('Файл уже существует и не в списке:')}\n{dst.name}",
                )
                return

        errors = []
        renamed = 0
        # Двухпроходное переименование через временные имена — защита от
        # коллизий, если новое имя совпадает со старым именем другого файла.
        temps = []
        try:
            for i, src in enumerate(self.files):
                tmp = src.with_name(f".__rename_tmp_{i}__{src.name}")
                src.rename(tmp)
                temps.append((tmp, targets[i]))
            for tmp, dst in temps:
                tmp.rename(dst)
                renamed += 1
        except OSError as e:
            errors.append(str(e))

        messagebox.showinfo(
            T("Готово"),
            T("Переименовано файлов: {} из {}").format(renamed, len(self.files))
            + (f"\n{T('Ошибки')}: {errors}" if errors else ""),
        )
        self.clear()


if __name__ == "__main__":
    App().mainloop()
