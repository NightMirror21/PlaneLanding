from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ui.widgets import Tween

# Перевод моментов из Н·м в кгс·м для отображения (ядро считает в СИ).
KGF_TO_NEWTON = 9.80665
_TO_KGFM = 1.0 / KGF_TO_NEWTON


# Каждая колонка: (заголовок, ключ в series, формат, категория, масштаб).
# Масштаб применяется к числовому значению перед форматированием (по умолчанию 1.0).
# Все силы уже приходят из ядра в кгс; моменты переводятся здесь в кгс·м.
EXTENDED_OUTPUT_COLUMNS = [
    ("Yₐ, кгс", "lift_kgs", "{:.1f}", "Ключевые", 1.0),
    ("G, кгс", "weight_kgs", "{:.1f}", "Ключевые", 1.0),
    ("Yₐ − G, кгс", "lift_minus_weight_kgs", "{:.1f}", "Ключевые", 1.0),
    ("ΣR стоек, кгс", "normal_total_kgs", "{:.1f}", "Ключевые", 1.0),
    ("Контакт", "contact_state", "{}", "Ключевые", 1.0),
    ("t, с", "time", "{:.2f}", "Ключевые", 1.0),
    ("ΔS, м", "DS", "{:.3f}", "Ключевые", 1.0),
    ("Шасси", "shassi_state", "{}", "Ключевые", 1.0),
    ("Парашют", "chute_state", "{}", "Ключевые", 1.0),
    ("Vпут, км/ч", "speed_kmh", "{:.1f}", "Ключевые", 1.0),
    ("α, град", "alpha", "{:.3f}", "Ключевые", 1.0),
    ("nₓ", "nx", "{:.4f}", "Ключевые", 1.0),
    ("M", "M", "{:.4f}", "Основные доп.", 1.0),
    ("q, Па", "Q", "{:.1f}", "Основные доп.", 1.0),
    ("q, кгс/м²", "Q_kgf_m2", "{:.1f}", "Основные доп.", 1.0),
    ("Vвозд, км/ч", "airspeed_kmh", "{:.1f}", "Основные доп.", 1.0),
    ("Pₓ, кгс", "Xt", "{:.1f}", "Основные доп.", 1.0),

    ("Rнос, кгс", "nose_load_kgs", "{:.1f}", "Нагрузки на стойки", 1.0),
    ("Rосн.пр, кгс", "right_main_load_kgs", "{:.1f}", "Нагрузки на стойки", 1.0),
    ("Rосн.лев, кгс", "left_main_load_kgs", "{:.1f}", "Нагрузки на стойки", 1.0),
    ("ΔN от ветра, кгс", "lateral_load_transfer_kgs", "{:.1f}", "Нагрузки на стойки", 1.0),

    ("Бок. ветер, км/ч", "crosswind_mps", "{:.1f}", "Боковое движение", 3.6),
    ("Ветер откуда", "crosswind_from_text", "{}", "Боковое движение", 1.0),
    ("β, град", "Beta", "{:.3f}", "Боковое движение", 1.0),
    ("β исходн., град", "Beta_raw", "{:.3f}", "Боковое движение", 1.0),
    ("β расч., град", "Beta_used", "{:.3f}", "Боковое движение", 1.0),
    ("β достоверен", "Beta_valid", "{}", "Боковое движение", 1.0),
    ("ψ, град", "Kurs", "{:.3f}", "Боковое движение", 1.0),
    ("ωz, град/с", "Wz", "{:.3f}", "Боковое движение", 1.0),
    ("Y, м", "Y", "{:.3f}", "Боковое движение", 1.0),
    ("Vᵧ, км/ч", "Vy_lateral", "{:.2f}", "Боковое движение", 3.6),
    ("nᵧ", "Nz", "{:.4f}", "Боковое движение", 1.0),
    ("РН, град", "rudder_cmd_deg", "{:.2f}", "Боковое движение", 1.0),
    ("Цель РН, град", "rudder_target_deg", "{:.2f}", "Боковое движение", 1.0),
    ("Нос. колесо, град", "nose_wheel_cmd_deg", "{:.2f}", "Боковое движение", 1.0),
    ("Цель нос. колеса, град", "nose_wheel_target_deg", "{:.2f}", "Боковое движение", 1.0),
    ("Эфф. РН", "rudder_authority", "{:.3f}", "Боковое движение", 1.0),
    ("Эфф. нос. колеса", "nose_wheel_authority", "{:.3f}", "Боковое движение", 1.0),
    ("Yветра, кгс", "crosswind_force_kgs", "{:.1f}", "Боковое движение", 1.0),
    ("YВО, кгс", "vtail_force_kgs", "{:.1f}", "Боковое движение", 1.0),
    ("YРН, кгс", "rudder_force_kgs", "{:.1f}", "Боковое движение", 1.0),
    ("Yнос, кгс", "nose_wheel_force_kgs", "{:.1f}", "Боковое движение", 1.0),
    ("ΣY, кгс", "total_side_force_kgs", "{:.1f}", "Боковое движение", 1.0),
    ("M_z демпф., кгс·м", "yaw_damping_moment_nm", "{:.1f}", "Боковое движение", _TO_KGFM),
    ("ΣM_z, кгс·м", "total_yaw_moment_nm", "{:.1f}", "Боковое движение", _TO_KGFM),
    ("Запас μ осн.", "main_tire_lateral_reserve", "{:.3f}", "Боковое движение", 1.0),
    ("Запас μ нос.", "nose_tire_lateral_reserve", "{:.3f}", "Боковое движение", 1.0),
    ("Pлев, кгс", "Pdv_l", "{:.1f}", "Боковое движение", 1.0),
    ("Pправ, кгс", "Pdv_r", "{:.1f}", "Боковое движение", 1.0),

    ("X Ц.М., м", "X_CG", "{:.3f}", "Геометрия и центровка", 1.0),
    ("X нач. САХ, м", "X_MAC_LE", "{:.3f}", "Геометрия и центровка", 1.0),
    ("САХ, м", "MAC_LENGTH", "{:.3f}", "Геометрия и центровка", 1.0),
    ("Центровка, %", "CG_PERCENT_MAC", "{:.2f}", "Геометрия и центровка", 1.0),
    ("X нос. кас., м", "X_NOSE_CONTACT", "{:.3f}", "Геометрия и центровка", 1.0),
    ("X осн. кас., м", "X_MAIN_CONTACT", "{:.3f}", "Геометрия и центровка", 1.0),
    ("Плечо нос., м", "X_NOSE_ARM", "{:.3f}", "Геометрия и центровка", 1.0),
    ("Плечо осн., м", "X_MAIN_ARM", "{:.3f}", "Геометрия и центровка", 1.0),
    ("Z Ц.М., м", "Z_CG_UNCOMPRESSED", "{:.3f}", "Геометрия и центровка", 1.0),
    ("Z тяги, м", "Z_THRUST_AXIS_UNCOMPRESSED", "{:.3f}", "Геометрия и центровка", 1.0),
    ("h тяги, м", "H_THRUST", "{:.3f}", "Геометрия и центровка", 1.0),
    ("Плечо ВО, м", "VTAIL_ARM", "{:.3f}", "Геометрия и центровка", 1.0),
    ("S ВО, м²", "VTAIL_AREA", "{:.2f}", "Геометрия и центровка", 1.0),
    ("S РН, м²", "RUDDER_AREA", "{:.2f}", "Геометрия и центровка", 1.0),
]

CATEGORY_ORDER = ["Ключевые", "Основные доп.", "Нагрузки на стойки", "Боковое движение", "Геометрия и центровка"]
# По умолчанию показываем только компактный набор — так прокрутка остаётся плавной.
# Остальные группы включаются галочками (чем больше столбцов, тем тяжелее прокрутка).
DEFAULT_VISIBLE_CATEGORIES = {"Ключевые"}


# Короткое пояснение к каждому столбцу (показывается при наведении).
COLUMN_DESCRIPTIONS = {
    "lift_kgs": "Аэродинамическая подъёмная сила Yₐ = q·S·Cᵧ.",
    "weight_kgs": "Вес самолёта G = масса·g.",
    "lift_minus_weight_kgs": "Превышение подъёмной силы над весом. >0 — крыло держит больше веса.",
    "normal_total_kgs": "Суммарная вертикальная реакция всех стоек ΣR = max(0, G − Yₐ − Pᵧ).",
    "contact_state": "Состояние контакта стоек с ВПП. См. расшифровку значения при наведении на ячейку.",
    "time": "Время от касания ВПП, с.",
    "M": "Число Маха = воздушная скорость / скорость звука.",
    "Q": "Скоростной напор q = ½·ρ·V², Па.",
    "Q_kgf_m2": "Тот же скоростной напор в технических единицах, кгс/м².",
    "DS": "Приращение пути за один шаг расчёта, м.",
    "shassi_state": "Фаза шасси по времени и нагрузке. Расшифровка значения — при наведении на ячейку.",
    "chute_state": "Состояние тормозного парашюта. Расшифровка — при наведении на ячейку.",
    "Xt": "Продольная составляющая тяги двигателя (на пробеге мала, на малых M отрицательна).",
    "speed_kmh": "Путевая скорость (по земле), км/ч.",
    "airspeed_kmh": "Воздушная скорость (с учётом встречного ветра), км/ч.",
    "alpha": "Угол атаки, град (спадает с посадочного к пробежному).",
    "nx": "Продольная перегрузка, ед. g (отрицательная при торможении).",
    "nose_load_kgs": "Вертикальная нагрузка на носовую стойку, кгс.",
    "right_main_load_kgs": "Вертикальная нагрузка на правую основную стойку, кгс.",
    "left_main_load_kgs": "Вертикальная нагрузка на левую основную стойку, кгс.",
    "lateral_load_transfer_kgs": "Перенос нагрузки между основными стойками от бокового ветра, кгс.",
    "crosswind_mps": "Боковой ветер: + слева→справа, − справа→слева, км/ч.",
    "crosswind_from_text": "Сторона, откуда дует боковой ветер.",
    "Beta": "Угол скольжения β (на малой скорости показывается 0), град.",
    "Beta_raw": "Исходный угол скольжения без ограничения по скорости, град.",
    "Beta_used": "Угол β, ограниченный для расчёта боковых сил, град.",
    "Beta_valid": "Достоверность β (да при скорости ≥ порога).",
    "Kurs": "Курс / угол рыскания ψ, град.",
    "Wz": "Угловая скорость рыскания ωz, град/с.",
    "Y": "Боковое отклонение от оси ВПП, м.",
    "Vy_lateral": "Боковая скорость, км/ч.",
    "Nz": "Боковая перегрузка nᵧ, ед. g.",
    "rudder_cmd_deg": "Фактическое отклонение руля направления, град.",
    "rudder_target_deg": "Команда руля направления до ограничения скорости перекладки, град.",
    "nose_wheel_cmd_deg": "Фактический угол поворота носового колеса, град.",
    "nose_wheel_target_deg": "Команда носового колеса до ограничения скорости, град.",
    "rudder_authority": "Эффективность руля направления (0..1) по скорости.",
    "nose_wheel_authority": "Эффективность носового колеса (0..1) по скорости.",
    "crosswind_force_kgs": "Боковая сила от ветра, кгс.",
    "vtail_force_kgs": "Боковая сила вертикального оперения (флюгер + руль), кгс.",
    "rudder_force_kgs": "Боковая сила от отклонения руля направления, кгс.",
    "nose_wheel_force_kgs": "Боковая сила носового колеса, кгс.",
    "total_side_force_kgs": "Суммарная боковая сила, кгс.",
    "yaw_damping_moment_nm": "Демпфирующий момент рыскания (−C·ωz), кгс·м.",
    "total_yaw_moment_nm": "Суммарный момент рыскания, кгс·м.",
    "main_tire_lateral_reserve": "Запас бокового сцепления основных шин (0..1; падает при торможении).",
    "nose_tire_lateral_reserve": "Запас бокового сцепления носовой шины (0..1).",
    "Pdv_l": "Тяга левого двигателя, кгс.",
    "Pdv_r": "Тяга правого двигателя, кгс.",
    "X_CG": "Координата центра масс от носа, м.",
    "X_MAC_LE": "Координата начала САХ от носа, м.",
    "MAC_LENGTH": "Длина средней аэродинамической хорды (САХ), м.",
    "CG_PERCENT_MAC": "Центровка в процентах САХ.",
    "X_NOSE_CONTACT": "Координата касания носовой опоры от носа, м.",
    "X_MAIN_CONTACT": "Координата касания основных опор от носа, м.",
    "X_NOSE_ARM": "Плечо от Ц.М. до носовой опоры, м.",
    "X_MAIN_ARM": "Плечо от Ц.М. до основных опор, м.",
    "Z_CG_UNCOMPRESSED": "Высота Ц.М. над ВПП (стойки не обжаты), м.",
    "Z_THRUST_AXIS_UNCOMPRESSED": "Высота оси тяги над ВПП, м.",
    "H_THRUST": "Вертикальное плечо тяги относительно Ц.М., м.",
    "VTAIL_ARM": "Плечо вертикального оперения от Ц.М., м.",
    "VTAIL_AREA": "Площадь вертикального оперения, м².",
    "RUDDER_AREA": "Площадь руля направления, м².",
}

# Расшифровка конкретных текстовых значений (показывается при наведении на ячейку).
VALUE_HELP = {
    "contact_state": {
        "контакт": "стойки нормально нагружены (ΣR ≥ 5% веса), колёса работают.",
        "сильно разгружено": "ΣR < 5% веса — стойки почти разгружены, близко к отрыву.",
        "нет реакции": "ΣR = 0: подъёмная сила ≥ веса, колёса не нагружены и не тормозят (тормозит только аэродинамика).",
    },
    "shassi_state": {
        "нет реакции стоек": "стойки геометрически на ВПП, но не нагружены (Yₐ ≥ G).",
        "основные стойки": "касание на основные стойки, носовая ещё поднята.",
        "три стойки": "опора на все три стойки (носовая коснулась).",
        "остановка, три стойки": "самолёт остановлен, опора на три стойки.",
    },
    "chute_state": {
        "нет": "тормозной парашют не используется.",
        "не выпущен": "парашют ещё не выпущен (носовая не коснулась).",
        "задержка": "идёт задержка раскрытия после касания носовой.",
        "раскрыт": "парашют раскрыт и создаёт сопротивление.",
        "ожидание": "момент раскрытия (Cₓ парашюта ещё равен нулю).",
    },
    "Beta_valid": {
        "да": "скорость достаточна — β достоверен.",
        "нет": "скорость мала — β показывается как 0 и не используется регулятором.",
    },
}


COLUMN_PIXEL_WIDTH = 112


def _row_indices_for_display(row_count: int, max_rows: int = 350) -> tuple[list[int], int]:
    """Какие шаги расчёта показать в таблице: не больше max_rows, всегда с первой и последней точкой."""
    if row_count <= 0:
        return [], 1
    stride = max(1, (row_count + max_rows - 1) // max_rows)
    indices = list(range(0, row_count, stride))
    if indices[-1] != row_count - 1:
        indices.append(row_count - 1)
    return indices, stride


def _format_value(value, fmt: str, scale: float = 1.0) -> str:
    if isinstance(value, bool):
        return "да" if value else "нет"
    if isinstance(value, (int, float)):
        try:
            return fmt.format(value * scale)
        except Exception:
            return str(value)
    return str(value)


class _CellTooltip:
    """Подсказка над заголовком или ячейкой.

    Показывается только когда курсор задержался (~0.45 с). Одно окно
    переиспользуется: при прокрутке не создаются новые Toplevel.
    """

    def __init__(self, tree: ttk.Treeview, columns, delay_ms: int = 450):
        self.tree = tree
        self.columns = columns
        self.delay_ms = delay_ms
        self.tipwin = None
        self.label = None
        self._after = None
        self._key = None
        self._pos = (0, 0)
        tree.bind("<Motion>", self._on_motion, add="+")
        tree.bind("<Leave>", lambda _e: self.hide(), add="+")

    def _text_for(self, region, colid, y):
        """Текст подсказки: описание столбца и, для ячейки, расшифровка значения."""
        if not colid or colid == "#0":
            return None
        spec = None
        try:
            name = str(self.tree.column(colid, "id"))
        except tk.TclError:
            name = ""
        if name and name != "__empty__":
            for item in self.columns:
                if item[0] == name:
                    spec = item
                    break
        if spec is None:
            try:
                idx = int(str(colid).replace("#", "")) - 1
            except (ValueError, AttributeError):
                return None
            if idx < 0 or idx >= len(self.columns):
                return None
            spec = self.columns[idx]
        label, key, _fmt, _cat, _scale = spec
        desc = COLUMN_DESCRIPTIONS.get(key)
        text = label if not desc else f"{label}\n{desc}"
        if region == "cell":
            rowid = self.tree.identify_row(y)
            value_help = VALUE_HELP.get(key)
            if rowid and value_help:
                try:
                    val = str(self.tree.set(rowid, label)).strip()
                except Exception:
                    val = ""
                meaning = value_help.get(val)
                if meaning:
                    text += f"\n\n«{val}» — {meaning}"
        return text

    def _on_motion(self, event):
        """Пока курсор в той же ячейке — ничего не делаем, это дёшево при движении мыши."""
        region = self.tree.identify_region(event.x, event.y)
        colid = self.tree.identify_column(event.x)
        rowid = self.tree.identify_row(event.y) if region == "cell" else ""
        key = (region, colid, rowid)
        if key == self._key:
            return  # та же ячейка — ничего не делаем (дёшево, без работы при движении в пределах ячейки)
        self._key = key
        self.hide()  # скрыть текущее окно и отменить отложенный показ
        if region not in ("cell", "heading"):
            return
        text = self._text_for(region, colid, event.y)
        if not text:
            return
        self._pos = (event.x_root + 14, event.y_root + 18)
        self._after = self.tree.after(self.delay_ms, lambda: self._show(text))

    def _show(self, text):
        self._after = None
        if self.tipwin is None:
            self.tipwin = tk.Toplevel(self.tree)
            self.tipwin.wm_overrideredirect(True)
            self.label = tk.Label(
                self.tipwin, justify="left", background="#FFFFFF",
                foreground="#1B2838",
                relief="solid", borderwidth=1, highlightbackground="#D5DDE6",
                font=("Segoe UI", 9),
                wraplength=380, padx=8, pady=6,
            )
            self.label.pack()
        self.label.configure(text=text)
        self.tipwin.wm_geometry(f"+{self._pos[0]}+{self._pos[1]}")
        self.tipwin.deiconify()

    def hide(self):
        """Спрятать окно и отменить отложенный показ."""
        if self._after is not None:
            try:
                self.tree.after_cancel(self._after)
            except Exception:
                pass
            self._after = None
        if self.tipwin is not None:
            self.tipwin.withdraw()


def build_extended_output_table(parent, series: dict, help_callback=None) -> ttk.Frame:
    """Расширенная таблица расчётного вывода.

    Все колонки сохранены и доступны: по умолчанию показаны практичные группы,
    остальные включаются галочками категорий, поиск находит любой столбец по
    названию. При наведении на заголовок/ячейку всплывает пояснение (в т.ч.
    расшифровка значения «Контакт»). Строки вставляются синхронно (быстро),
    длинные ряды прореживаются.
    """
    frame = ttk.Frame(parent)

    row_count = len(series.get("time", []))
    display_indices, stride = _row_indices_for_display(row_count)

    controls = ttk.Frame(frame)
    controls.pack(fill="x", padx=4, pady=(0, 6))

    base_info = (
        f"Показано {len(display_indices)} из {row_count} строк (прорежено для скорости)"
        if stride > 1 else
        f"{row_count} строк"
    )
    info_var = tk.StringVar()
    ttk.Label(controls, textvariable=info_var, style="Field.TLabel").pack(side="left")
    search_var = tk.StringVar()

    filter_bar = ttk.Frame(frame)
    filter_bar.pack(fill="x", padx=4, pady=(0, 4))

    ttk.Label(filter_bar, text="Группы столбцов:").pack(side="left", padx=(0, 6))
    group_vars: dict[str, tk.BooleanVar] = {}

    search_row = ttk.Frame(frame)
    search_row.pack(fill="x", padx=4, pady=(0, 8))
    ttk.Label(search_row, text="Поиск столбца").pack(side="left")
    ttk.Entry(search_row, textvariable=search_var, width=28).pack(side="left", padx=(8, 0))

    table_container = ttk.Frame(frame)
    table_container.pack(fill="both", expand=True)

    state: dict = {
        "apply_job": None,
        "suspend": False,
        "ready": False,
        "display": [],
        "count": 0,
        "tween": Tween(frame),
    }

    def visible_columns():
        """Столбцы, которые нужно показать: поиск по имени или включённые группы."""
        query = search_var.get().strip().lower()
        cols = []
        for col in EXTENDED_OUTPUT_COLUMNS:
            label, _key, _fmt, category, _scale = col
            if query:
                if query in label.lower():
                    cols.append(col)
            elif group_vars[category].get():
                cols.append(col)
        return cols

    def row_values(columns, idx: int) -> list[str]:
        """Одна строка таблицы: значения уже отформатированы для ячеек."""
        values = []
        for _label, key, fmt, _category, scale in columns:
            column_values = series.get(key, [])
            value = column_values[idx] if idx < len(column_values) else ""
            values.append(_format_value(value, fmt, scale))
        return values

    # Treeview не любит пустой displaycolumns — скрытый столбец-заглушка на этот случай.
    empty_col = "__empty__"
    all_labels = [label for label, _k, _f, _c, _s in EXTENDED_OUTPUT_COLUMNS]
    tree = ttk.Treeview(table_container, columns=all_labels + [empty_col], show="headings")
    vsb = ttk.Scrollbar(table_container, orient="vertical", command=tree.yview)
    hsb = ttk.Scrollbar(table_container, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    table_container.rowconfigure(0, weight=1)
    table_container.columnconfigure(0, weight=1)

    for label, key, _fmt, category, _scale in EXTENDED_OUTPUT_COLUMNS:
        heading_options = {"text": label}
        if help_callback:
            description = COLUMN_DESCRIPTIONS.get(key, "Расчётная выходная величина.")
            heading_options["command"] = (
                lambda k=key, lbl=label, cat=category, desc=description:
                help_callback(k, lbl, cat, desc)
            )
        tree.heading(label, **heading_options)
        tree.column(label, width=COLUMN_PIXEL_WIDTH, minwidth=72, anchor="center", stretch=False)
    tree.heading(empty_col, text="")
    tree.column(empty_col, width=0, minwidth=0, stretch=False)

    for idx in display_indices:
        tree.insert("", "end", values=row_values(EXTENDED_OUTPUT_COLUMNS, idx) + [""])

    tip = _CellTooltip(tree, EXTENDED_OUTPUT_COLUMNS)

    def _on_wheel(event, _t=tree, _tip=tip):
        _tip.hide()
        _t.yview_scroll(int(-event.delta / 120), "units")
        return "break"

    def _on_shift_wheel(event, _t=tree, _tip=tip):
        _tip.hide()
        _t.xview_scroll(int(-event.delta / 120), "units")
        return "break"

    tree.bind("<MouseWheel>", _on_wheel)
    tree.bind("<Shift-MouseWheel>", _on_shift_wheel)

    def set_info(count: int) -> None:
        info_var.set(f"{base_info} · столбцов: {count} из {len(EXTENDED_OUTPUT_COLUMNS)}")

    def snap_columns(labels: list[str], count: int) -> None:
        """Включить набор столбцов сразу, без анимации ширины."""
        state["tween"].cancel()
        tree.configure(displaycolumns=labels if labels else (empty_col,))
        for label in all_labels:
            tree.column(label, width=COLUMN_PIXEL_WIDTH, minwidth=72)
        state["display"] = labels
        state["count"] = count
        set_info(count)

    def animate_columns(new_labels: list[str], show: list[str], hide: list[str], start_count: int, end_count: int) -> None:
        """Появляющиеся столбцы растут по ширине, скрываемые сжимаются; счётчик едет вместе с ними."""
        display_order = list(new_labels) + hide
        tree.configure(displaycolumns=display_order if display_order else (empty_col,))
        start_show = {label: max(1, int(tree.column(label, "width") or 1)) for label in show}
        start_hide = {label: max(1, int(tree.column(label, "width") or COLUMN_PIXEL_WIDTH)) for label in hide}
        for label in show:
            tree.column(label, width=start_show[label], minwidth=0)

        def on_update(t):
            for label in show:
                width = start_show[label] + (COLUMN_PIXEL_WIDTH - start_show[label]) * t
                tree.column(label, width=max(1, int(round(width))), minwidth=0)
            for label in hide:
                tree.column(label, width=max(1, int(round(start_hide[label] * (1.0 - t)))), minwidth=0)
            state["count"] = int(round(start_count + (end_count - start_count) * t))
            set_info(state["count"])

        def on_done():
            snap_columns(new_labels, end_count)

        state["tween"].start(260, on_update, on_done)
        state["display"] = display_order

    def apply_display(*_, animate: bool | None = None):
        """Обновить видимые группы. Данные в дереве уже есть — меняется только набор столбцов."""
        if state["suspend"]:
            return
        if animate is None:
            animate = bool(state["ready"])
        columns = visible_columns()
        new_labels = [label for label, _k, _f, _c, _s in columns]
        old_labels = list(state["display"])
        tip.columns = columns
        end_count = len(new_labels)
        show = [label for label in new_labels if label not in old_labels]
        hide = [label for label in old_labels if label not in new_labels]
        if not animate or (not show and not hide):
            snap_columns(new_labels, end_count)
            return
        animate_columns(new_labels, show, hide, state["count"], end_count)

    def schedule_apply(*_):
        """Поиск столбца: подождать паузу в наборе, чтобы не дёргать таблицу на каждую букву."""
        if state["suspend"]:
            return
        if state["apply_job"] is not None:
            try:
                frame.after_cancel(state["apply_job"])
            except Exception:
                pass
        state["apply_job"] = frame.after(160, apply_display)

    for category in CATEGORY_ORDER:
        var = tk.BooleanVar(value=category in DEFAULT_VISIBLE_CATEGORIES)
        group_vars[category] = var
        ttk.Checkbutton(filter_bar, text=category, variable=var, command=apply_display).pack(
            side="left", padx=(0, 8)
        )

    def show_all():
        """Включить все группы и сбросить поиск столбца."""
        if state["apply_job"] is not None:
            try:
                frame.after_cancel(state["apply_job"])
            except Exception:
                pass
            state["apply_job"] = None
        state["suspend"] = True
        for var in group_vars.values():
            var.set(True)
        search_var.set("")
        state["suspend"] = False
        apply_display()

    ttk.Button(filter_bar, text="Показать все", command=show_all).pack(side="left", padx=(8, 4))
    search_var.trace_add("write", schedule_apply)

    apply_display(animate=False)
    state["ready"] = True
    return frame
