"""Сводка прогона и отличие от предыдущего. Без изменений расчётного ядра."""

from __future__ import annotations

import math

from core.params import SimulationParams
from ui.input_schema import FIELDS


def run_summary(series: dict, distance_m: float) -> dict[str, float]:
    """Четыре числа для карточек окна результатов."""
    times = series.get("time") or [0.0]
    speeds = series.get("speed_kmh") or [0.0]
    lateral = series.get("Y") or []
    return {
        "distance_m": float(distance_m),
        "stop_time_s": float(times[-1] if times else 0.0),
        "touchdown_kmh": float(speeds[0] if speeds else 0.0),
        "max_lateral_m": float(max((abs(v) for v in lateral), default=0.0)),
    }


def format_delta(current: float, previous: float, unit: str, digits: int = 1) -> str:
    """Подпись под карточкой: «+12.3 м к предыдущему» или «0.0 м», если разницы нет."""
    diff = current - previous
    eps = 0.5 * (10 ** (-digits))
    if abs(diff) < eps:
        return f"{0:.{digits}f} {unit}"
    sign = "+" if diff > 0 else "−"
    return f"{sign}{abs(diff):.{digits}f} {unit} к предыдущему"


def _close(left, right) -> bool:
    """Сравнение значений параметров с запасом на погрешность float."""
    if isinstance(left, bool) or isinstance(right, bool):
        return bool(left) == bool(right)
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return math.isclose(float(left), float(right), rel_tol=1e-9, abs_tol=1e-9)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(_close(a, b) for a, b in zip(left, right))
    return left == right


def changed_field_labels(current: SimulationParams, previous: SimulationParams) -> list[str]:
    """Подписи полей, чьи значения в двух прогонах различаются."""
    labels = []
    for field in FIELDS:
        if not _close(getattr(current, field.attr), getattr(previous, field.attr)):
            labels.append(field.label)
    return labels


def format_changed_fields(labels: list[str], limit: int = 6) -> str:
    """Одна строка для статус-бара. Подписи через точку с запятой — в них уже есть запятые."""
    if not labels:
        return ""
    if len(labels) <= limit:
        return "Изменены: " + "; ".join(labels) + "."
    shown = "; ".join(labels[:limit])
    rest = len(labels) - limit
    return f"Изменены: {shown} и ещё {rest}."
