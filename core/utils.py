from __future__ import annotations


def clamp(value: float, lo: float, hi: float) -> float:
    """Ограничить число диапазоном от lo до hi."""
    return max(lo, min(hi, value))


def lerp(x: float, xs: list[float], ys: list[float]) -> float:
    """Линейно интерполировать таблицу, используя крайнее значение вне её диапазона."""
    if not xs or len(xs) != len(ys):
        raise ValueError("Неверные размеры таблицы интерполяции")
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        x0 = xs[i]
        x1 = xs[i + 1]
        if x0 <= x <= x1:
            if x1 == x0:
                return ys[i]
            t = (x - x0) / (x1 - x0)
            return ys[i] + (ys[i + 1] - ys[i]) * t
    return ys[-1]


def parse_float_list(text: str) -> list[float]:
    """Разобрать список чисел, разделённых запятыми или точками с запятой."""
    parts = [p.strip() for p in text.replace(";", ",").split(",") if p.strip()]
    return [float(p.replace(" ", "").replace(",", ".")) for p in parts]


def format_float_list(values: list[float]) -> str:
    """Подготовить список чисел к показу в поле ввода."""
    return ", ".join(f"{v:g}" for v in values)
