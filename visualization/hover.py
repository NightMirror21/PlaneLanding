from __future__ import annotations

import math

import numpy as np

SURFACE = "#FFFFFF"
TEXT = "#1B2838"
TEXT_MUTED = "#5E6E80"


def _fmt_value(v: float) -> str:
    """Читаемое число в подсказке: без 'научного' вида (3.11e+3 -> '3 110')."""
    a = abs(v)
    if a >= 1000:
        return f"{v:,.0f}".replace(",", " ")
    if a >= 100:
        return f"{v:.0f}"
    if a >= 10:
        return f"{v:.1f}"
    if a >= 1:
        return f"{v:.2f}"
    return f"{v:.3f}"


def _neighbor_indices(xs, x_value) -> tuple[int, ...]:
    """Два соседних отсчёта вокруг x_value. Для одной точки — только она."""
    if xs.size == 1:
        return (0,)
    idx = int(np.searchsorted(xs, x_value))
    idx = max(1, min(idx, xs.size - 1))
    return (idx - 1, idx)


def attach_hover_annotations(figure):
    """Подсказки время/значение по ближайшей точке линии.

    Ищет точку через searchsorted по оси X (время монотонно), а не перебором
    всех точек на каждое движение мыши — иначе график с сотнями шагов подтормаживает.
    """
    if getattr(figure, "_hover_attached", False):
        return
    figure._hover_attached = True

    annotations = []
    markers = []
    cached_lines: list[tuple] = []

    for ax in figure.axes:
        annotation = ax.annotate(
            "",
            xy=(0, 0),
            xytext=(12, 12),
            textcoords="offset points",
            bbox={
                "boxstyle": "round,pad=0.35",
                "fc": SURFACE,
                "ec": TEXT_MUTED,
                "alpha": 0.94,
            },
            arrowprops={"arrowstyle": "->", "color": TEXT_MUTED},
            color=TEXT,
            fontsize=9,
        )
        annotation.set_visible(False)

        marker, = ax.plot([], [], marker="o", markersize=7, linestyle="None", zorder=5)
        marker.set_visible(False)

        annotations.append((ax, annotation))
        markers.append((ax, marker))

        for line in ax.lines:
            if line is marker:
                continue
            label = line.get_label() or ""
            if label.startswith("_"):
                continue
            xs = np.asarray(line.get_xdata(orig=False), dtype=float)
            ys = np.asarray(line.get_ydata(orig=False), dtype=float)
            if xs.size == 0 or ys.size == 0:
                continue
            cached_lines.append((ax, line, xs, ys, marker))

    last_key = [None]

    def hide_all():
        changed = False
        for _, ann in annotations:
            if ann.get_visible():
                ann.set_visible(False)
                changed = True
        for _, marker in markers:
            if marker.get_visible():
                marker.set_visible(False)
                changed = True
        last_key[0] = None
        if changed:
            figure.canvas.draw_idle()

    def nearest_point(event):
        if event.inaxes is None or event.xdata is None or event.ydata is None:
            hide_all()
            return

        ax = event.inaxes
        annotation = next((ann for axis, ann in annotations if axis is ax), None)
        marker = next((m for axis, m in markers if axis is ax), None)
        if annotation is None or marker is None:
            return

        best = None
        best_score = math.inf

        for axis, line, xs, ys, _marker in cached_lines:
            if axis is not ax:
                continue
            if not line.get_visible():
                continue
            for i in _neighbor_indices(xs, event.xdata):
                fx = float(xs[i])
                fy = float(ys[i])
                try:
                    px, py = ax.transData.transform((fx, fy))
                except Exception:
                    continue
                score = (px - event.x) ** 2 + (py - event.y) ** 2
                if score < best_score:
                    best_score = score
                    best = (line, fx, fy)

        if best is None or best_score > 900:  # Радиус поиска — 30 пикселей.
            hide_all()
            return

        line, time_value, y_value = best
        key = (id(line), time_value, y_value)
        if key == last_key[0] and annotation.get_visible():
            return
        last_key[0] = key

        characteristic = line.get_label()
        if not characteristic or characteristic.startswith("_"):
            characteristic = ax.get_ylabel() or "значение"

        annotation.xy = (time_value, y_value)
        annotation.set_text(f"t = {time_value:.2f} с\n{characteristic} = {_fmt_value(y_value)}")
        annotation.set_visible(True)

        marker.set_data([time_value], [y_value])
        marker.set_markerfacecolor(line.get_color())
        marker.set_markeredgecolor(SURFACE)
        marker.set_visible(True)

        figure.canvas.draw_idle()

    figure.canvas.mpl_connect("motion_notify_event", nearest_point)
    figure.canvas.mpl_connect("axes_leave_event", lambda _e: hide_all())
