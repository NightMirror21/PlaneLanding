"""Сохранение набора полей и сравнение двух прогонов."""

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.params import SimulationParams
from ui.compare import changed_field_labels, format_changed_fields, format_delta, run_summary
from ui.preset import make_preset, parse_preset, read_preset, write_preset
from visualization.plots import (
    PREVIOUS_LINE_GID,
    build_figure,
    downsample_series,
    figure_catalog,
    set_overlay_visible,
)


def test_preset_roundtrip_keeps_filled_fields_only():
    fields = {"plane_mass_kg": "14500", "ground_type": "мокрая", "empty": "  "}
    data = make_preset(fields)
    assert data["format"] == "aero-preset"
    assert "empty" not in data["fields"]
    restored = parse_preset(data)
    assert restored == {"plane_mass_kg": "14500", "ground_type": "мокрая"}


def test_preset_file_roundtrip(tmp_path=None):
    fields = {"plane_mass_kg": "15000", "auto_touchdown_speed": "да"}
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "mig.json")
        write_preset(path, fields)
        raw = json.loads(open(path, encoding="utf-8").read())
        assert raw["fields"]["plane_mass_kg"] == "15000"
        loaded = read_preset(path)
        assert loaded["auto_touchdown_speed"] == "да"
        assert loaded["plane_mass_kg"] == "15000"


def test_preset_rejects_unknown_format():
    try:
        parse_preset({"format": "other", "fields": {}})
    except ValueError as exc:
        assert "не набор" in str(exc).casefold() or "не набор" in str(exc)
    else:
        raise AssertionError("ожидалась ошибка формата")


def test_delta_and_changed_fields():
    assert format_delta(783.5, 783.5, "м") == "0.0 м"
    assert format_changed_fields([]) == ""
    assert format_delta(747.6, 783.5, "м").startswith("−")
    assert format_delta(800.0, 783.5, "м").startswith("+")

    current = SimulationParams()
    previous = SimulationParams()
    assert changed_field_labels(current, previous) == []
    current.plane_mass_kg = 15000.0
    current.env_crosswind_speed_mps = 10.0
    labels = changed_field_labels(current, previous)
    assert any("Масса" in item for item in labels)
    assert any("Боковой ветер" in item for item in labels)
    text = format_changed_fields(labels)
    assert text.startswith("Изменены:")


def test_run_summary_and_overlay_figure():
    from core.simulator import compute_ground_roll

    params = SimulationParams()
    distance, series = compute_ground_roll(params)
    summary = run_summary(series, distance)
    assert summary["distance_m"] == distance
    assert summary["stop_time_s"] > 0

    other = SimulationParams()
    other.plane_mass_kg = 15000.0
    other.validate()
    other_distance, other_series = compute_ground_roll(other)
    title = figure_catalog()[0][1]
    fig = build_figure(
        downsample_series(series),
        params,
        title,
        overlay=(downsample_series(other_series), other),
    )
    labels = [line.get_label() for line in fig.axes[0].lines]
    assert any(label.endswith("(пред.)") for label in labels)
    previous_lines = [line for line in fig.axes[0].lines if line.get_gid() == PREVIOUS_LINE_GID]
    assert previous_lines
    set_overlay_visible(fig, False)
    assert all(not line.get_visible() for line in previous_lines)
    set_overlay_visible(fig, True)
    assert all(line.get_visible() for line in previous_lines)
    fig.clear()
    assert other_distance != distance


if __name__ == "__main__":
    test_preset_roundtrip_keeps_filled_fields_only()
    test_preset_file_roundtrip()
    test_preset_rejects_unknown_format()
    test_delta_and_changed_fields()
    test_run_summary_and_overlay_figure()
    print("OK: набор параметров и сравнение прогонов.")
