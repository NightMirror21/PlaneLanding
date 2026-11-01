from __future__ import annotations

from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator

from core.params import SimulationParams

# Совпадает со светлой темой интерфейса (ui.theme), но без зависимости от tkinter.
PLOT_FACE = "#FFFFFF"
PLOT_AXES = "#FAFBFD"
PLOT_GRID = "#E4EAF1"
PLOT_SPINE = "#C5D0DB"
TEXT = "#1B2838"
TEXT_MUTED = "#5E6E80"
PLOT_COLORS = (
    "#1D4E89",
    "#C2410C",
    "#0F6B66",
    "#7C3AED",
    "#B45309",
    "#BE185D",
    "#365314",
    "#334155",
)

_STYLE_READY = False

# Перевод моментов из Н·м в кгс·м для отображения (ядро считает в СИ, на экран — в кгс).
KGF_TO_NEWTON = 9.80665

# На графике нет смысла рисовать каждую точку шага интегрирования: линии визуально
# совпадают, а matplotlib тратит время на path. Таблица по-прежнему использует полный ряд.
_PLOT_MAX_POINTS = 720


def configure_matplotlib() -> None:
    """Один раз настроить rcParams под светлую тему и быстрый рендер."""
    global _STYLE_READY
    import matplotlib as mpl
    from cycler import cycler
    if _STYLE_READY:
        return
    _STYLE_READY = True

    mpl.rcParams.update({
        "figure.max_open_warning": 0,
        "figure.facecolor": PLOT_FACE,
        "axes.facecolor": PLOT_AXES,
        "axes.edgecolor": PLOT_SPINE,
        "axes.labelcolor": TEXT_MUTED,
        "axes.prop_cycle": cycler(color=list(PLOT_COLORS)),
        "xtick.color": TEXT_MUTED,
        "ytick.color": TEXT_MUTED,
        "grid.color": PLOT_GRID,
        "grid.linewidth": 0.7,
        "legend.framealpha": 0.94,
        "legend.edgecolor": PLOT_SPINE,
        "legend.fontsize": 8,
        "font.size": 10,
        "path.simplify": True,
        "path.simplify_threshold": 0.9,
        "agg.path.chunksize": 20000,
        "axes.unicode_minus": False,
        "lines.antialiased": True,
        "lines.solid_joinstyle": "round",
        "lines.solid_capstyle": "round",
    })
    try:
        mpl.rcParams["font.family"] = "Segoe UI"
    except Exception:
        pass


def warmup() -> None:
    """Прогреть matplotlib: шрифты, backend и первый Agg-рендер.

    Первый график в сессии иначе платит эту цену в момент клика пользователя.
    """
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    configure_matplotlib()
    fig = Figure(figsize=(2.0, 1.0), dpi=80, facecolor=PLOT_FACE)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.plot([0.0, 1.0], [0.0, 1.0])
    fig.canvas.draw()
    fig.clear()


def downsample_series(series: dict, max_points: int = _PLOT_MAX_POINTS) -> dict:
    """Копия series, прореженная по оси времени. Полный ряд не меняется."""
    t = series.get("time") or []
    n = len(t)
    if n <= max_points:
        return series
    stride = max(1, (n + max_points - 1) // max_points)
    indices = list(range(0, n, stride))
    if indices[-1] != n - 1:
        indices.append(n - 1)

    out = {}
    for key, value in series.items():
        if isinstance(value, list) and len(value) == n:
            out[key] = [value[i] for i in indices]
        else:
            out[key] = value
    return out


def _values(series: dict, key: str, default: float = 0.0):
    t = series.get("time", [])
    return series.get(key, [default] * len(t))


def _moment_kgfm(series: dict, key: str):
    """Момент из series (в Н·м) в кгс·м."""
    return [v / KGF_TO_NEWTON for v in _values(series, key)]


def _kmh_values(series: dict, key: str):
    """Скорость из series (в м/с) в км/ч."""
    return [v * 3.6 for v in _values(series, key)]


def _sum_values(series: dict, left_key: str, right_key: str, fallback_key: str | None = None):
    t = series.get("time", [])
    if left_key in series and right_key in series:
        return [l + r for l, r in zip(series[left_key], series[right_key])]
    if fallback_key and fallback_key in series:
        return series[fallback_key]
    return [0.0] * len(t)


def _tick_label(value, _pos=None):
    """Подпись оси обычным числом, без 'научного' вида: 3110 -> '3 110'."""
    if abs(value) >= 1000:
        return f"{value:,.0f}".replace(",", " ")
    return f"{value:g}"


def _new_axes():
    """Новая фигура без pyplot: быстрее и без глобального реестра фигур."""
    configure_matplotlib()
    fig = Figure(figsize=(10.6, 4.15), dpi=100, facecolor=PLOT_FACE)
    ax = fig.add_subplot(111)
    ax.set_facecolor(PLOT_AXES)
    ax.grid(True, color=PLOT_GRID, linewidth=0.7, alpha=1.0)
    ax.set_axisbelow(True)
    ax.tick_params(colors=TEXT_MUTED, labelsize=9, length=3, width=0.8)
    for spine in ax.spines.values():
        spine.set_color(PLOT_SPINE)
        spine.set_linewidth(0.8)
    fig.subplots_adjust(left=0.075, right=0.985, top=0.86, bottom=0.18)
    return fig, ax


PREVIOUS_LINE_GID = "previous-run"


def _style_legend(ax):
    """Легенда только по видимым линиям — скрытый пунктир предыдущего прогона в неё не попадает."""
    handles = []
    labels = []
    for line in ax.lines:
        label = line.get_label() or ""
        if not label or label.startswith("_") or not line.get_visible():
            continue
        handles.append(line)
        labels.append(label)
    if handles:
        ax.legend(
            handles,
            labels,
            frameon=True,
            fancybox=False,
            framealpha=0.94,
            edgecolor=PLOT_SPINE,
            fontsize=8,
            borderpad=0.5,
        )
    else:
        legend = ax.get_legend()
        if legend is not None:
            legend.remove()


def _finish(fig, ax, title, xlabel, ylabel):
    ax.set_title(title, fontsize=12, color=TEXT, pad=10, loc="left")
    ax.set_xlabel(xlabel, fontsize=9, color=TEXT_MUTED)
    ax.set_ylabel(ylabel, fontsize=9, color=TEXT_MUTED)
    _style_legend(ax)
    ax.xaxis.set_major_formatter(FuncFormatter(_tick_label))
    ax.yaxis.set_major_formatter(FuncFormatter(_tick_label))
    ax.xaxis.set_major_locator(MaxNLocator(nbins=8, min_n_ticks=4))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=6, min_n_ticks=4))
    return fig


def _brake_start(params: SimulationParams) -> float:
    return params.nose_gear_touch_time_s


# --- Категория: Основные ------------------------------------------------------

def _fig_speed(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, series["speed_kmh"], label="Скорость по земле, км/ч", linewidth=1.8)
    ax.plot(t, series["airspeed_kmh"], label="Воздушная скорость, км/ч", linewidth=1.5, linestyle="--")
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Кинематика пробега", "Время, с", "Скорость, км/ч")


def _fig_distance(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, series["distance"], linewidth=1.8, label="Путь по ВПП")
    return _finish(fig, ax, "Накопленный путь", "Время, с", "Путь, м")


def _fig_brake_forces(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "rolling_force_kgs"), label="Трение качения (все стойки)", linewidth=1.7, linestyle=":")
    ax.plot(t, _sum_values(series, "brake_force_left_kgs", "brake_force_right_kgs", fallback_key="wheel_brake_kgs"), label="Торможение колодками (главные стойки)", linewidth=1.7)
    ax.plot(t, _values(series, "brake_force_nose_kgs"), label="Трение качения (носовая стойка)", linewidth=1.7, linestyle="--")
    ax.plot(t, _values(series, "total_aero_drag_kgs"), label="Аэродинамика (самолет + парашют)", linewidth=1.7)
    ax.plot(t, _values(series, "engine_thrust_x_kgs"), label="Тяга X", linewidth=1.7)
    ax.plot(t, _values(series, "total_brake_kgs"), label="Суммарная тормозящая сила", linewidth=2.0)
    return _finish(fig, ax, "Компоненты торможения", "Время, с", "Сила, кгс")


def _fig_nx(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, series["nx"], linewidth=2.0, label="nx")
    ax.axhline(0, linewidth=1.0, color=PLOT_SPINE)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Продольная перегрузка", "Время, с", "nx, ед. g")


def _fig_alpha(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, series["alpha"], linewidth=2.0, label="α, град")
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Изменение угла атаки", "Время, с", "Угол атаки, град")


def _fig_gear_loads(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, series["nose_load_kgs"], label="Передняя стойка", linewidth=1.8)
    ax.plot(t, series["left_main_load_kgs"], label="Левая основная", linewidth=1.8)
    ax.plot(t, series["right_main_load_kgs"], label="Правая основная", linewidth=1.8)
    return _finish(fig, ax, "Нагрузки на стойки шасси", "Время, с", "Нагрузка, кгс")


# --- Категория: Аэродинамика и тормоза ---------------------------------------

def _fig_cx_coeffs(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, series["plane_cd"], label="Cₓ самолёта", linewidth=1.8)
    ax.plot(t, series["chute_cd"], label="ΔCₓ парашюта", linewidth=1.8)
    ax.plot(t, series["total_cd"], label="Суммарный Cₓ", linewidth=2.0)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Изменение коэффициентов аэродинамического сопротивления", "Время, с", "Коэффициент сопротивления Cₓ")


def _fig_brake_pedal(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, series["brake_pedal_left"], linewidth=2.0, label="Левый тормоз")
    ax.plot(t, series["brake_pedal_right"], linewidth=2.0, label="Правый тормоз")
    if "brake_effective_left" in series:
        ax.plot(t, series["brake_effective_left"], linewidth=1.6, linestyle="--", label="Левый тормоз фактически")
    if "brake_effective_right" in series:
        ax.plot(t, series["brake_effective_right"], linewidth=1.6, linestyle="--", label="Правый тормоз фактически")
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    ax.axhline(1.0, linestyle="--", linewidth=1.0, alpha=0.5, color=TEXT_MUTED, label="Полное обжатие")
    ax.set_ylim(-0.05, 1.05)
    return _finish(fig, ax, "Обжатие тормозов во времени", "Время, с", "Состояние тормоза, 0..1")


def _fig_mu(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, series["mu"], linewidth=2.0, label="μ покрытия / торможения (табличный)")
    if "brake_low_speed_factor" in series:
        ax.plot(t, series["brake_low_speed_factor"], linewidth=1.8, linestyle="--", label="Коэф. реализации тормозного усилия")
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Коэффициент трения и реализация торможения", "Время, с", "μ / kторм")


def _fig_moments(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _moment_kgfm(series, "aero_moment_nm"), label="Аэродинамический момент", linewidth=1.8)
    ax.plot(t, _moment_kgfm(series, "thrust_moment_nm"), label="Момент тяги", linewidth=1.8)
    ax.plot(t, _moment_kgfm(series, "load_transfer_moment_nm"), label="Момент переноса нагрузки", linewidth=1.8)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    ax.axhline(0, linewidth=0.8, color=PLOT_SPINE)
    return _finish(fig, ax, "Моменты во времени", "Время, с", "Момент, кгс·м")


def _fig_nose_load_percent(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "nose_load_percent"), linewidth=2.0, label="Rнос / ΣR, %")
    static_share = 100.0 * params.x_main_gear_m / (params.x_nose_gear_m + params.x_main_gear_m)
    ax.axhline(static_share, linestyle="--", linewidth=1.2, label=f"Статика по плечам ≈ {static_share:.1f}%")
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Доля нагрузки на носовую стойку", "Время, с", "Доля нагрузки, %")


def _fig_mach_q(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "M"), linewidth=2.0, label="M")
    ax.plot(t, [q / 1000.0 for q in _values(series, "Q")], linewidth=1.8, label="q, кПа")
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Число Маха и скоростной напор", "Время, с", "M / q, кПа")


def _fig_delta_distance(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "DS"), linewidth=2.0, label="ΔS, м")
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Приращение пути ΔS", "Время, с", "ΔS, м")


# --- Категория: Боковое движение ---------------------------------------------

def _fig_crosswind(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _kmh_values(series, "crosswind_mps"), linewidth=2.0, label="Боковой ветер: + слева→справа, - справа→слева")
    ax.axhline(0, linewidth=0.8, color=PLOT_SPINE)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Боковой ветер по направлению", "Время, с", "Составляющая ветра, км/ч")


def _fig_lateral_path(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "Y"), linewidth=2.0, label="Боковое отклонение Y, м")
    ax.plot(t, _kmh_values(series, "Vy_lateral"), linewidth=1.8, label="Боковая скорость Vy, км/ч")
    ax.axhline(0, linewidth=0.8, color=PLOT_SPINE)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Боковое отклонение от оси ВПП", "Время, с", "Y, м / Vy, км/ч")


def _fig_yaw_heading(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "Kurs"), linewidth=2.0, label="Курс ψ, град")
    ax.plot(t, _values(series, "Wz"), linewidth=1.8, label="ωz, град/с")
    ax.axhline(0, linewidth=0.8, color=PLOT_SPINE)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Курс и угловая скорость рыскания", "Время, с", "ψ / ωz")


def _fig_beta(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "Beta"), linewidth=2.0, label="β достоверный, град")
    if "Beta_used" in series:
        ax.plot(t, _values(series, "Beta_used"), linewidth=1.5, linestyle="--", label="β для расчёта сил, град")
    ax.axhline(0, linewidth=0.8, color=PLOT_SPINE)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Угол скольжения β", "Время, с", "β, град")


def _fig_lateral_nz(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "Nz"), linewidth=2.0, label="nᵧ")
    ax.axhline(0, linewidth=0.8, color=PLOT_SPINE)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Боковая перегрузка", "Время, с", "nᵧ")


def _fig_directional_control(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "rudder_cmd_deg"), linewidth=2.0, label="Руль направления, град")
    if "rudder_target_deg" in series:
        ax.plot(t, _values(series, "rudder_target_deg"), linewidth=1.3, linestyle="--", label="Команда РН до ограничения скорости, град")
    ax.plot(t, _values(series, "nose_wheel_cmd_deg"), linewidth=1.8, label="Носовое колесо, град")
    if "nose_wheel_target_deg" in series:
        ax.plot(t, _values(series, "nose_wheel_target_deg"), linewidth=1.3, linestyle="--", label="Команда носового колеса, град")
    ax.axhline(0, linewidth=0.8, color=PLOT_SPINE)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Управление направлением", "Время, с", "Отклонение, град")


def _fig_control_blending(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "rudder_authority"), linewidth=2.0, label="Коэф. эффективности РН")
    ax.plot(t, _values(series, "nose_wheel_authority"), linewidth=2.0, label="Коэф. эффективности носового колеса")
    if "main_tire_lateral_reserve" in series:
        ax.plot(t, _values(series, "main_tire_lateral_reserve"), linewidth=1.7, linestyle="--", label="Запас бокового сцепления основных шин")
    ax.set_ylim(-0.05, 1.05)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Смешивание органов управления и запас сцепления", "Время, с", "Коэффициент")


def _fig_side_forces(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _values(series, "crosswind_force_kgs"), linewidth=1.8, label="Боковая сила ветра, кгс")
    ax.plot(t, _values(series, "vtail_force_kgs"), linewidth=1.8, label="Сила ВО, кгс")
    ax.plot(t, _values(series, "rudder_force_kgs"), linewidth=1.8, label="Сила РН, кгс")
    ax.plot(t, _values(series, "nose_wheel_force_kgs"), linewidth=1.8, label="Боковая сила носовой стойки, кгс")
    ax.plot(t, _values(series, "main_lateral_force_kgs"), linewidth=1.8, label="Боковая сила основных стоек, кгс")
    ax.plot(t, _values(series, "total_side_force_kgs"), linewidth=2.0, label="Суммарная боковая сила, кгс")
    ax.axhline(0, linewidth=0.8, color=PLOT_SPINE)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Боковые силы", "Время, с", "Сила, кгс")


def _fig_yaw_moments(series, params):
    t = series["time"]
    fig, ax = _new_axes()
    ax.plot(t, _moment_kgfm(series, "yaw_moment_vtail_nm"), linewidth=1.8, label="Момент ВО, кгс·м")
    ax.plot(t, _moment_kgfm(series, "yaw_moment_nose_wheel_nm"), linewidth=1.8, label="Момент носовой стойки, кгс·м")
    ax.plot(t, _moment_kgfm(series, "yaw_moment_diff_brake_nm"), linewidth=1.8, label="Момент разности тормозов, кгс·м")
    ax.plot(t, _moment_kgfm(series, "yaw_moment_diff_thrust_nm"), linewidth=1.8, label="Момент разности тяги, кгс·м")
    if "yaw_damping_moment_nm" in series:
        ax.plot(t, _moment_kgfm(series, "yaw_damping_moment_nm"), linewidth=1.6, linestyle="--", label="Демпфирующий момент по ωz, кгс·м")
    ax.plot(t, _moment_kgfm(series, "total_yaw_moment_nm"), linewidth=2.0, label="Суммарный момент рыскания, кгс·м")
    ax.axhline(0, linewidth=0.8, color=PLOT_SPINE)
    ax.axvline(_brake_start(params), linestyle=":", linewidth=1.2, color=TEXT_MUTED, label="Касание носовой стойки")
    return _finish(fig, ax, "Моменты рыскания", "Время, с", "Момент, кгс·м")


# --- Реестр графиков: (категория, заголовок, slug-для-файла, builder) ---------

FIGURE_SPECS = [
    ("Основные", "Кинематика пробега", "speed", _fig_speed),
    ("Основные", "Накопленный путь", "distance", _fig_distance),
    ("Основные", "Компоненты торможения", "brake_forces", _fig_brake_forces),
    ("Основные", "Продольная перегрузка", "nx", _fig_nx),
    ("Основные", "Изменение угла атаки", "alpha", _fig_alpha),
    ("Основные", "Нагрузки на стойки шасси", "gear_loads", _fig_gear_loads),
    ("Аэродинамика и тормоза", "Изменение коэффициентов аэродинамического сопротивления", "cx_coeffs", _fig_cx_coeffs),
    ("Аэродинамика и тормоза", "Обжатие тормозов во времени", "brake_pedal", _fig_brake_pedal),
    ("Аэродинамика и тормоза", "Коэффициент трения и реализация торможения", "mu", _fig_mu),
    ("Аэродинамика и тормоза", "Моменты во времени", "moments", _fig_moments),
    ("Аэродинамика и тормоза", "Доля нагрузки на носовую стойку", "nose_load_percent", _fig_nose_load_percent),
    ("Аэродинамика и тормоза", "Число Маха и скоростной напор", "mach_q", _fig_mach_q),
    ("Аэродинамика и тормоза", "Приращение пути ΔS", "delta_distance", _fig_delta_distance),
    ("Боковое движение", "Боковой ветер по направлению", "crosswind", _fig_crosswind),
    ("Боковое движение", "Боковое отклонение от оси ВПП", "lateral_path", _fig_lateral_path),
    ("Боковое движение", "Курс и угловая скорость рыскания", "yaw_heading", _fig_yaw_heading),
    ("Боковое движение", "Угол скольжения β", "beta", _fig_beta),
    ("Боковое движение", "Боковая перегрузка", "lateral_nz", _fig_lateral_nz),
    ("Боковое движение", "Управление направлением", "directional_control", _fig_directional_control),
    ("Боковое движение", "Смешивание органов управления и запас сцепления", "control_blending", _fig_control_blending),
    ("Боковое движение", "Боковые силы", "side_forces", _fig_side_forces),
    ("Боковое движение", "Моменты рыскания", "yaw_moments", _fig_yaw_moments),
]


def figure_catalog() -> list[tuple[str, str]]:
    """Список (категория, заголовок) без построения фигур — для группировки в UI."""
    return [(category, title) for category, title, _slug, _fn in FIGURE_SPECS]


def overlay_previous_lines(fig, previous_fig) -> None:
    """Скопировать линии с фигуры прошлого прогона пунктиром того же цвета."""
    """Пунктиром наложить линии предыдущего прогона. Цвет совпадает с текущей линией."""
    for ax, prev_ax in zip(fig.axes, previous_fig.axes):
        for line in list(prev_ax.lines):
            label = line.get_label() or ""
            if not label or label.startswith("_"):
                continue
            drawn, = ax.plot(
                line.get_xdata(),
                line.get_ydata(),
                linestyle="--",
                linewidth=max(1.0, float(line.get_linewidth()) * 0.85),
                alpha=0.72,
                color=line.get_color(),
                label=f"{label} (пред.)",
            )
            drawn.set_gid(PREVIOUS_LINE_GID)
        _style_legend(ax)


def set_overlay_visible(fig, visible: bool) -> None:
    """Включить или выключить пунктир прошлого прогона. Фигуру заново не строим."""
    for ax in fig.axes:
        for line in ax.lines:
            if line.get_gid() == PREVIOUS_LINE_GID:
                line.set_visible(visible)
        _style_legend(ax)


def build_figure(series: dict, params: SimulationParams, title: str, overlay=None):
    """Построить одну фигуру по заголовку.

    overlay — необязательная пара (series, params) предыдущего прогона.
    """
    for _category, fig_title, _slug, builder in FIGURE_SPECS:
        if fig_title == title:
            fig = builder(series, params)
            if overlay is not None:
                overlay_series, overlay_params = overlay
                extra = builder(overlay_series, overlay_params)
                try:
                    overlay_previous_lines(fig, extra)
                finally:
                    extra.clear()
            return fig
    raise KeyError(f"Неизвестный график: {title}")


def build_figures(series: dict, params: SimulationParams):
    """Построить все фигуры (для совместимости и пакетного экспорта)."""
    return [(title, builder(series, params)) for _category, title, _slug, builder in FIGURE_SPECS]


def save_figures(series: dict, params: SimulationParams, output_dir: str | Path, prefix: str) -> list[Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    plot_series = downsample_series(series)
    paths = []
    for _category, title, slug, builder in FIGURE_SPECS:
        fig = builder(plot_series, params)
        path = output_dir / f"{prefix}_{slug}.png"
        fig.savefig(path, dpi=150, facecolor=fig.get_facecolor())
        paths.append(path)
    return paths
