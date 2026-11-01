from __future__ import annotations

from pathlib import Path

import tkinter as tk
from tkinter import filedialog, ttk, messagebox

from core.params import SimulationParams
from core.simulator import compute_ground_roll
from core.utils import parse_float_list, format_float_list
from ui.input_schema import FIELDS, groups, InputField, is_advanced
from ui.help_window import HelpWindow
from ui.preset import read_preset, write_preset
from ui.theme import BG, FONT_SUBTITLE, FONT_TITLE, TEXT, TEXT_MUTED, apply_theme, show_maximized
from ui.widgets import BooleanChoice, ExpandPane, ScrollableFrame, Tween


GROUP_DESCRIPTIONS = {
    "Самолёт": "Основные характеристики самолёта и скорость в момент касания ВПП.",
    "Центровка и геометрия": "Положение центра масс, опор шасси, САХ и линии тяги.",
    "Среда и ВПП": "Ветер, плотность воздуха и состояние поверхности ВПП.",
    "Аэродинамика": "Табличные зависимости Cᵧ(α), Cₓ(α) и закон изменения угла атаки.",
    "Торможение": "Условия включения, нарастание и асимметрия колёсных тормозов.",
    "Двигатель": "Тяга P(M), её направление и возможная несимметрия двигателей.",
    "Парашют": "Параметры тормозного парашюта и задержка его раскрытия.",
    "Боковое управление": "Боковой уход, руль направления, носовое колесо и сцепление шин.",
    "Расчёт": "Численные настройки интегрирования до полной остановки.",
}


class MainWindow(tk.Tk):
    """Окно ввода: вкладки параметров, запуск расчёта, сохранение набора полей.

    Пустое поле означает «взять базовое значение», а не ноль. После расчёта
    предыдущий прогон запоминается, чтобы окно результатов могло сравнить.
    """

    def __init__(self):
        super().__init__()
        self.title("Расчёт посадочного пробега")
        self.geometry("1240x720")
        self.minsize(1020, 540)
        show_maximized(self)

        apply_theme(self)

        self.defaults = SimulationParams()
        self.vars: dict[str, tk.Variable] = {}
        self.widgets: dict[str, tk.Widget] = {}
        self.base_labels: dict[str, ttk.Label] = {}
        # Виджеты строки каждого параметра, чтобы прятать/показывать без пересоздания.
        self.field_rows: dict[str, dict] = {}
        self.group_contents: dict[str, ttk.Frame] = {}
        self.group_fields: dict[str, list[InputField]] = {}
        self.group_tabs: dict[str, tk.Widget] = {}
        self.group_headers: dict[str, ttk.Label] = {}
        self.group_essential_frames: dict[str, ttk.Frame] = {}
        self.group_extra_panes: dict[str, ExpandPane] = {}
        self.fields_by_attr: dict[str, InputField] = {f.attr: f for f in FIELDS}

        self.show_advanced_var = tk.BooleanVar(value=False)
        self.search_var = tk.StringVar()
        self._relayout_job = None
        self._count_shown = 0
        self._count_tween: Tween | None = None
        self.help_window: HelpWindow | None = None
        self.results_window = None
        self.last_run: dict | None = None
        self._preset_dir = str(Path.cwd())

        self._build_ui()
        self._relayout()

        # Авто-скорость касания: при изменении влияющих полей пересчитываем превью
        # и блокируем/разблокируем поле «Скорость касания».
        for _attr in ("auto_touchdown_speed", "plane_mass_kg", "plane_wing_area",
                      "env_air_density", "alpha_touchdown_deg", "env_headwind_mps",
                      "touchdown_speed_factor", "aero_cl", "aero_alpha_deg"):
            self.vars[_attr].trace_add("write", self._refresh_auto_speed)
        self._refresh_auto_speed()

        # Выдерживание угла: когда оно включено, «Время перехода α» не используется —
        # гасим это поле, чтобы было видно, что оно неактивно в этом режиме.
        self.vars["hold_alpha_until_nose_touch"].trace_add("write", self._refresh_hold_alpha)
        self._refresh_hold_alpha()
        self.bind("<Control-Return>", lambda _e: self.run_simulation())
        self.after(80, self.warmup_runtime)

    def warmup_runtime(self):
        """Прогреть matplotlib в простое, чтобы первый график не ждал инициализации."""
        try:
            from visualization.plots import warmup
            warmup()
        except Exception:
            pass

    def _build_ui(self):
        """Шапка, панель действий, вкладки групп и строка состояния."""
        header = ttk.Frame(self, padding=(18, 14, 18, 8))
        header.pack(fill="x")
        heading = ttk.Frame(header)
        heading.pack(side="left", fill="x", expand=True)
        tk.Label(
            heading,
            text="Расчёт посадочного пробега",
            bg=BG,
            fg=TEXT,
            font=FONT_TITLE,
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            heading,
            text="Базовый самолёт — МиГ-29. Пустое поле не ноль: подставляется базовое значение.",
            bg=BG,
            fg=TEXT_MUTED,
            font=FONT_SUBTITLE,
            anchor="w",
        ).pack(anchor="w", pady=(4, 0))
        ttk.Button(
            header, text="Рассчитать пробег", command=self.run_simulation, style="Primary.TButton"
        ).pack(side="right")
        ttk.Button(header, text="Справка", command=self.open_help, style="Ghost.TButton").pack(
            side="right", padx=(0, 8)
        )

        toolbar = ttk.Frame(self, style="Toolbar.TFrame", padding=(18, 8, 18, 8))
        toolbar.pack(fill="x", padx=18, pady=(0, 8))
        ttk.Button(toolbar, text="Показать базовые значения", command=self.fill_defaults).pack(side="left")
        ttk.Button(toolbar, text="Вернуть пустые поля", command=self.clear_fields).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text="Сохранить набор", command=self.save_preset).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text="Загрузить набор", command=self.load_preset).pack(side="left", padx=(8, 0))
        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=14, pady=2)
        ttk.Checkbutton(
            toolbar,
            text="Все параметры",
            variable=self.show_advanced_var,
            command=lambda: self._relayout(animate=True),
            style="Toolbar.TCheckbutton",
        ).pack(side="left")
        self.count_var = tk.StringVar()
        ttk.Label(toolbar, textvariable=self.count_var, style="Toolbar.TLabel").pack(side="right", padx=(12, 0))
        search = ttk.Frame(toolbar, style="Toolbar.TFrame")
        search.pack(side="right")
        ttk.Label(search, text="Поиск", style="Toolbar.TLabel").pack(side="left", padx=(0, 6))
        ttk.Entry(search, textvariable=self.search_var, width=24).pack(side="left")
        self.search_var.trace_add("write", self._schedule_relayout)

        status = ttk.Frame(self, style="Status.TFrame", padding=(18, 7, 18, 8))
        status.pack(fill="x", side="bottom")
        self.status_var = tk.StringVar(value="")
        ttk.Label(status, textvariable=self.status_var, style="Status.TLabel").pack(side="left")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=18, pady=(0, 8))

        for group in groups():
            fields_in_group = [f for f in FIELDS if f.group == group]
            tab = ScrollableFrame(self.notebook, height=420)
            self.notebook.add(tab, text=group)
            self.group_tabs[group] = tab
            self.group_contents[group] = tab.content
            self.group_fields[group] = fields_in_group
            self._create_group_widgets(tab.content, fields_in_group)

    def _create_group_widgets(self, parent, fields_in_group: list[InputField]):
        """Создать виджеты всех полей группы (без размещения — раскладка в _relayout)."""
        group = fields_in_group[0].group if fields_in_group else ""
        parent.columnconfigure(0, weight=1)
        intro = ttk.Label(
            parent,
            text=GROUP_DESCRIPTIONS.get(group, ""),
            style="SectionIntro.TLabel",
            wraplength=1040,
            justify="left",
        )
        intro.grid(row=0, column=0, sticky="we", padx=10, pady=(10, 12))
        self.group_headers[group] = intro

        ess = ttk.Frame(parent)
        ess.grid(row=1, column=0, sticky="nsew")
        extra = ExpandPane(parent)
        extra.grid(row=2, column=0, sticky="nsew")
        self.group_essential_frames[group] = ess
        self.group_extra_panes[group] = extra
        for host in (ess, extra.inner):
            host.columnconfigure(1, weight=1, minsize=120)
            host.columnconfigure(5, weight=1, minsize=120)

        for field in fields_in_group:
            host = extra.inner if is_advanced(field) else ess
            self._make_field_row(host, field)

    def _make_field_row(self, host, field: InputField) -> None:
        """Одна строка: подпись, ввод, подсказка «база» и кнопка справки."""
        label = ttk.Label(host, text=field.label, style="Field.TLabel", anchor="w")
        hint = self._display_value(field, getattr(self.defaults, field.attr))
        var = tk.StringVar(value="")

        if field.field_type == "bool":
            widget = BooleanChoice(host, var)
        elif field.field_type == "choice":
            widget = ttk.Combobox(host, textvariable=var, values=field.choices, width=18, state="readonly")
        else:
            widget = ttk.Entry(host, textvariable=var, width=28)

        base = ttk.Label(host, text=f"база  {hint}", style="Hint.TLabel", wraplength=220, justify="left")
        help_button = ttk.Button(
            host,
            text="?",
            width=2,
            style="Help.TButton",
            command=lambda f=field, h=hint: self.open_field_help(f, h),
        )
        self.vars[field.attr] = var
        self.widgets[field.attr] = widget
        self.base_labels[field.attr] = base
        self.field_rows[field.attr] = {
            "label": label, "input": widget, "base": base, "help": help_button,
            "field": field, "slot": None,
        }

    def _ungrid_field(self, field: InputField) -> None:
        """Убрать строку с сетки. slot=None значит, что поле сейчас скрыто."""
        row_widgets = self.field_rows[field.attr]
        if row_widgets.get("slot") is None:
            return
        for key in ("label", "input", "base", "help"):
            row_widgets[key].grid_forget()
        row_widgets["slot"] = None

    def _grid_field(self, field: InputField, visible_index: int) -> None:
        """Поставить поле в двухколоночную сетку. Индекс 0 — левая ячейка первой строки."""
        row = visible_index // 2
        block_col = (visible_index % 2) * 4
        slot = (row, block_col)
        row_widgets = self.field_rows[field.attr]
        if row_widgets.get("slot") == slot:
            return
        row_widgets["label"].grid(row=row, column=block_col, sticky="w", padx=(10, 8), pady=6)
        sticky = "we" if field.field_type != "bool" else "w"
        row_widgets["input"].grid(row=row, column=block_col + 1, sticky=sticky, padx=(0, 8), pady=6)
        row_widgets["base"].grid(row=row, column=block_col + 2, sticky="w", padx=(0, 10), pady=6, ipadx=6, ipady=2)
        row_widgets["help"].grid(row=row, column=block_col + 3, sticky="w", padx=(0, 10), pady=6)
        row_widgets["slot"] = slot

    def _place_fields(self, fields: list[InputField], keep: list[InputField]) -> None:
        """Оставить на сетке только keep, в этом порядке; остальные скрыть."""
        keep_attrs = {field.attr for field in keep}
        for field in fields:
            if field.attr not in keep_attrs:
                self._ungrid_field(field)
        for index, field in enumerate(keep):
            self._grid_field(field, index)

    def _set_count_text(self, shown: int, total: int, *, found: bool) -> None:
        """Текст счётчика на панели: обычный режим или результаты поиска."""
        prefix = "Найдено полей" if found else "Показано полей"
        self.count_var.set(f"{prefix}: {shown} из {total}")

    def _animate_count(self, shown: int, total: int, *, found: bool, animate: bool) -> None:
        """Плавно довести число в счётчике до shown. Без animate — сразу."""
        if self._count_tween is None:
            self._count_tween = Tween(self)
        if not animate:
            self._count_tween.cancel()
            self._count_shown = shown
            self._set_count_text(shown, total, found=found)
            return
        start = self._count_shown
        end = shown

        def on_update(t):
            n = int(round(start + (end - start) * t))
            self._count_shown = n
            self._set_count_text(n, total, found=found)

        def on_done():
            self._count_shown = end
            self._set_count_text(end, total, found=found)

        self._count_tween.start(260, on_update, on_done)

    def _field_matches(self, field: InputField, query: str) -> bool:
        return query in field.label.lower() or query in field.attr.lower()

    def _relayout_group(self, group: str, fields_in_group: list[InputField], query: str, animate: bool) -> int:
        """Обновить одну вкладку. Возвращает, сколько полей на ней сейчас видно."""
        tab = self.group_tabs[group]
        extra = self.group_extra_panes[group]
        essentials = [field for field in fields_in_group if not is_advanced(field)]
        advanced = [field for field in fields_in_group if is_advanced(field)]

        if query:
            ess_keep = [field for field in essentials if self._field_matches(field, query)]
            adv_keep = [field for field in advanced if self._field_matches(field, query)]
            self._place_fields(essentials, ess_keep)
            self._place_fields(advanced, adv_keep)
            extra.set_expanded(bool(adv_keep), animate=False)
            shown = len(ess_keep) + len(adv_keep)
            self.notebook.tab(tab, text=f"{group} ({shown})")
        else:
            self._place_fields(essentials, essentials)
            self._place_fields(advanced, advanced)
            extra.set_expanded(self.show_advanced_var.get(), animate=animate)
            shown = len(essentials) + (len(advanced) if self.show_advanced_var.get() else 0)
            self.notebook.tab(tab, text=group)

        self.notebook.tab(tab, state="normal" if shown else "hidden")
        return shown

    def _relayout(self, animate: bool = False):
        """Пересчитать видимость полей по поиску или тумблеру «Все параметры»."""
        query = self.search_var.get().strip().lower()
        total = 0
        shown = 0
        first_match_group = None

        for group, fields_in_group in self.group_fields.items():
            group_shown = self._relayout_group(group, fields_in_group, query, animate)
            total += len(fields_in_group)
            shown += group_shown
            if query and group_shown and first_match_group is None:
                first_match_group = group

        self._animate_count(shown, total, found=bool(query), animate=animate)
        if query and first_match_group is not None:
            self.notebook.select(self.group_tabs[first_match_group])

    def _schedule_relayout(self, *_):
        """Отложить пересчёт на 200 мс, пока пользователь печатает в поиске."""
        if self._relayout_job is not None:
            try:
                self.after_cancel(self._relayout_job)
            except Exception:
                pass
        self._relayout_job = self.after(200, lambda: self._relayout(animate=True))

    def _display_value(self, field: InputField, value) -> str:
        """Хранимое значение → строка для показа (с учётом единицы отображения)."""
        factor = field.display_factor
        if isinstance(value, bool):
            return "да" if value else "нет"
        if field.field_type == "choice" and field.choice_values:
            try:
                return field.choices[field.choice_values.index(str(value))]
            except ValueError:
                return str(value)
        if isinstance(value, list):
            return format_float_list([v * factor for v in value] if factor != 1.0 else value)
        if isinstance(value, float):
            return f"{value * factor:g}"
        return str(value)

    def clear_fields(self):
        """Очистить форму. Пустые поля при расчёте снова возьмутся из базы."""
        for field in FIELDS:
            var = self.vars[field.attr]
            widget = self.widgets[field.attr]
            if field.field_type == "bool" and isinstance(widget, BooleanChoice):
                widget.clear()
            else:
                var.set("")
        self.status_var.set("Поля очищены. Пустые значения будут взяты из базовых параметров.")

    def _get_help_window(self) -> HelpWindow:
        """Одно окно справки на сессию: создаём при первом открытии, дальше только показываем."""
        if self.help_window is None or not self.help_window.winfo_exists():
            self.help_window = HelpWindow(self)
        return self.help_window

    def open_help(self):
        """Открыть справку с главы «быстрый расчёт»."""
        self._get_help_window().open("manual", "quick_start")

    def open_field_help(self, field: InputField, default_value: str):
        """Справка по конкретному входному полю, сразу с его базовым значением."""
        self._get_help_window().open_for_field(field, default_value)

    def open_result_help(self, key: str, label: str, category: str, description: str):
        """Справка по столбцу таблицы результатов (подпись и категория нужны вызывающему)."""
        self._get_help_window().open_for_result(key)

    def open_graph_help(self, title: str, category: str):
        """Справка по графику: как читать линии и с какими параметрами он связан."""
        self._get_help_window().open_for_graph(title)

    def fill_defaults(self):
        """Подставить базовые значения во все поля, чтобы их было видно и можно править."""
        for field in FIELDS:
            value = getattr(self.defaults, field.attr)
            var = self.vars[field.attr]
            widget = self.widgets[field.attr]
            if field.field_type == "bool" and isinstance(widget, BooleanChoice):
                widget.set_bool(bool(value))
            else:
                var.set(self._display_value(field, value))
        self.status_var.set("Поля заполнены базовыми значениями. Их можно менять выборочно.")

    def collect_form_state(self) -> dict[str, str]:
        """Строки заполненных полей так, как они видны в форме."""
        state = {}
        for field in FIELDS:
            raw = str(self.vars[field.attr].get()).strip()
            if raw == "":
                continue
            if field.field_type == "bool":
                state[field.attr] = "да" if raw == "yes" else "нет"
            else:
                state[field.attr] = raw
        return state

    def apply_form_state(self, fields: dict[str, str]) -> tuple[int, list[str]]:
        """Очистить форму и подставить сохранённые поля."""
        self.clear_fields()
        applied = 0
        unknown = []
        for attr, raw in fields.items():
            field = self.fields_by_attr.get(attr)
            if field is None:
                unknown.append(attr)
                continue
            widget = self.widgets[attr]
            text = str(raw).strip()
            if field.field_type == "bool":
                normalized = text.casefold()
                if normalized in {"yes", "да", "true", "1"}:
                    widget.set_bool(True)
                elif normalized in {"no", "нет", "false", "0"}:
                    widget.set_bool(False)
                else:
                    continue
            else:
                self.vars[attr].set(text)
            applied += 1
        self._refresh_auto_speed()
        self._refresh_hold_alpha()
        return applied, unknown

    def save_preset(self):
        """Записать заполненные поля в JSON. Незаполненные в файл не попадают."""
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Сохранить набор параметров",
            defaultextension=".json",
            filetypes=[("Набор параметров", "*.json"), ("Все файлы", "*.*")],
            initialdir=self._preset_dir,
        )
        if not path:
            return
        try:
            write_preset(path, self.collect_form_state())
        except Exception as exc:
            messagebox.showerror("Не удалось сохранить набор", str(exc))
            return
        self._preset_dir = str(Path(path).parent)
        filled = len(self.collect_form_state())
        if filled:
            self.status_var.set(f"Набор сохранён ({filled} полей): {Path(path).name}")
        else:
            self.status_var.set(f"Набор сохранён: все поля из базы. Файл {Path(path).name}")

    def load_preset(self):
        """Очистить форму и восстановить поля из JSON-набора."""
        path = filedialog.askopenfilename(
            parent=self,
            title="Загрузить набор параметров",
            filetypes=[("Набор параметров", "*.json"), ("Все файлы", "*.*")],
            initialdir=self._preset_dir,
        )
        if not path:
            return
        try:
            fields = read_preset(path)
        except Exception as exc:
            messagebox.showerror("Не удалось загрузить набор", str(exc))
            return
        self._preset_dir = str(Path(path).parent)
        applied, unknown = self.apply_form_state(fields)
        extra = f" Пропущены неизвестные: {', '.join(unknown[:6])}." if unknown else ""
        self.status_var.set(f"Загружен набор «{Path(path).name}»: заполнено полей {applied}.{extra}")

    def _preview_params(self) -> SimulationParams:
        """Собрать параметры из текущей формы терпимо к ошибкам (для превью)."""
        params = SimulationParams()
        for field in FIELDS:
            raw = str(self.vars[field.attr].get()).strip()
            if raw == "":
                continue
            try:
                setattr(params, field.attr, self._parse_field(field, []))
            except Exception:
                pass  # некорректное поле — оставляем базовое значение
        params.validate()
        return params

    def _refresh_auto_speed(self, *_):
        """Если включена авто-скорость касания — показать расчётное значение и
        заблокировать ручной ввод; иначе разрешить ручной ввод."""
        if "auto_touchdown_speed" not in self.vars:
            return
        raw = str(self.vars["auto_touchdown_speed"].get()).strip()
        auto = (raw != "no") if raw != "" else bool(self.defaults.auto_touchdown_speed)
        entry = self.widgets.get("plane_touchdown_speed_mps")
        if entry is None:
            return
        if not auto:
            entry.configure(state="normal")
            return
        try:
            factor = self.fields_by_attr["plane_touchdown_speed_mps"].display_factor
            value = self._preview_params().plane_touchdown_speed_mps * factor
            self.vars["plane_touchdown_speed_mps"].set(f"{value:.1f}")
        except Exception:
            pass  # форма временно невалидна — оставляем как есть
        entry.configure(state="readonly")

    def _refresh_hold_alpha(self, *_):
        """Когда выдерживание угла включено, поле «Время перехода α» не влияет на
        расчёт (угол держится до касания носовой стойки), поэтому гасим его. Когда
        выключено — поле снова доступно, так как именно оно задаёт время плавного
        снижения угла."""
        if "hold_alpha_until_nose_touch" not in self.vars:
            return
        entry = self.widgets.get("alpha_transition_time_s")
        if entry is None:
            return
        raw = str(self.vars["hold_alpha_until_nose_touch"].get()).strip()
        hold_on = (raw == "yes") if raw != "" else bool(self.defaults.hold_alpha_until_nose_touch)
        entry.configure(state="disabled" if hold_on else "normal")

    def _parse_field(self, field: InputField, used_defaults: list[str]):
        """Строка из формы → значение для ядра. Пустая строка даёт базу и попадает в used_defaults."""
        default = getattr(self.defaults, field.attr)
        var = self.vars[field.attr]

        raw = str(var.get()).strip()

        if field.field_type == "bool":
            if raw == "":
                used_defaults.append(field.label)
                return default
            return raw == "yes"

        if raw == "":
            used_defaults.append(field.label)
            return default

        if field.field_type == "float":
            return float(raw.replace(" ", "").replace(",", ".")) / field.display_factor
        if field.field_type == "int":
            return int(float(raw.replace(" ", "").replace(",", ".")))
        if field.field_type == "list":
            values = parse_float_list(raw)
            if field.display_factor != 1.0:
                values = [v / field.display_factor for v in values]
            return values
        if field.field_type == "choice":
            if raw not in field.choices:
                raise ValueError(f"Для поля '{field.label}' допустимо только: {', '.join(field.choices)}")
            if field.choice_values:
                return field.choice_values[field.choices.index(raw)]
            return raw
        return default

    def collect_params(self) -> tuple[SimulationParams, list[str]]:
        """Собрать SimulationParams из формы и список подписей, для которых взята база."""
        params = SimulationParams()
        used_defaults = []
        explicitly_set = set()

        for field in FIELDS:
            raw = str(self.vars[field.attr].get()).strip()
            if raw != "":
                explicitly_set.add(field.attr)
            value = self._parse_field(field, used_defaults)
            setattr(params, field.attr, value)

        # Удобный режим: можно изменить только центровку в % САХ.
        # Тогда абсолютная координата Ц.М. пересчитается автоматически.
        if (
            params.use_absolute_geometry
            and "cg_percent_mac" in explicitly_set
            and "x_cg_m" not in explicitly_set
        ):
            params.x_cg_m = params.x_mac_le_m + params.mac_length_m * params.cg_percent_mac / 100.0

        params.validate()
        return params, used_defaults

    def run_simulation(self):
        """Считать пробег и открыть окно результатов. Старое окно закрывается."""
        try:
            self.configure(cursor="watch")
            self.update_idletasks()
            params, used_defaults = self.collect_params()
            distance, series = compute_ground_roll(params)
        except Exception as exc:
            self.configure(cursor="")
            messagebox.showerror("Ошибка", str(exc))
            return
        self.configure(cursor="")
        self._set_run_status(used_defaults)
        self._open_results(params, series, distance)

    def _set_run_status(self, used_defaults: list[str]) -> None:
        if used_defaults:
            self.status_var.set(
                f"Расчёт выполнен. Для {len(used_defaults)} пустых полей использованы базовые значения."
            )
        else:
            self.status_var.set("Расчёт выполнен по введённым значениям.")

    def _open_results(self, params: SimulationParams, series: dict, distance: float) -> None:
        try:
            from ui.results_window import ResultsWindow
        except ModuleNotFoundError as exc:
            if exc.name == "matplotlib" or str(exc.name).startswith("matplotlib."):
                messagebox.showerror(
                    "Не установлен модуль построения графиков",
                    "Для окна результатов требуется matplotlib. Установите зависимости командой:\n\n"
                    "python -m pip install -r requirements.txt",
                )
                return
            raise

        previous = self.last_run
        self.last_run = {"series": series, "params": params, "distance_m": distance}
        if self.results_window is not None:
            try:
                if self.results_window.winfo_exists():
                    self.results_window._on_close()
            except tk.TclError:
                pass
            self.results_window = None
        self.results_window = ResultsWindow(
            self, "Результаты расчёта", series, params, distance, previous=previous
        )
