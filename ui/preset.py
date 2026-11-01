"""Сохранение и загрузка набора полей ввода. Ядро расчёта не затрагивается.

В файле хранятся строки так, как они видны в форме (км/ч, «да»/«нет»).
Поля, которых нет в файле, при загрузке очищаются и снова берутся из базы.
"""

from __future__ import annotations

import json
from pathlib import Path

PRESET_FORMAT = "aero-preset"
PRESET_VERSION = 1


def make_preset(fields: dict[str, str]) -> dict:
    """Собрать JSON-объект набора. Пустые строки в файл не пишем."""
    cleaned = {key: str(value) for key, value in fields.items() if str(value).strip() != ""}
    return {
        "format": PRESET_FORMAT,
        "version": PRESET_VERSION,
        "note": "Поля, которых нет в списке, при загрузке остаются пустыми и берутся из базового набора.",
        "fields": cleaned,
    }


def parse_preset(data) -> dict[str, str]:
    """Проверить формат файла и вернуть словарь attr → строка поля."""
    if not isinstance(data, dict):
        raise ValueError("Файл набора параметров должен содержать объект JSON.")
    fmt = data.get("format")
    if fmt is not None and fmt != PRESET_FORMAT:
        raise ValueError("Это не набор параметров этой программы.")
    fields = data.get("fields")
    if fields is None and isinstance(data.get("params"), dict):
        raise ValueError(
            "Файл похож на внутренние параметры расчёта, а не на набор полей формы. "
            "Сохраните набор заново через «Сохранить набор»."
        )
    if not isinstance(fields, dict):
        raise ValueError("В файле нет списка полей «fields».")
    parsed: dict[str, str] = {}
    for key, value in fields.items():
        if not isinstance(key, str) or not key.strip():
            continue
        if value is None:
            continue
        text = str(value).strip()
        if text == "":
            continue
        parsed[key] = text
    return parsed


def write_preset(path: str | Path, fields: dict[str, str]) -> Path:
    """Сохранить набор в UTF-8 JSON с отступами, чтобы файл можно было править руками."""
    path = Path(path)
    path.write_text(
        json.dumps(make_preset(fields), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def read_preset(path: str | Path) -> dict[str, str]:
    """Прочитать набор с диска. Ошибки файла превращаем в ValueError с понятным текстом."""
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Не удалось прочитать JSON: {exc.msg}") from exc
    except OSError as exc:
        raise ValueError(f"Не удалось открыть файл: {exc}") from exc
    return parse_preset(data)
