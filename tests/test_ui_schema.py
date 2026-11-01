"""Проверки русских обозначений и маршрутов встроенной справки."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui.help_library import (
    CHAPTER_BY_ADDRESS,
    FIELD_DETAIL_HELP,
    GRAPH_HELP,
    HELP_DOCUMENTS,
    field_target,
    graph_target,
    result_target,
)
from ui.input_schema import FIELDS
from ui.output_table import EXTENDED_OUTPUT_COLUMNS
from visualization.plots import downsample_series, figure_catalog, build_figure


def test_every_field_opens_existing_help_section():
    for field in FIELDS:
        assert field_target(field.group, field.attr) in CHAPTER_BY_ADDRESS, field.attr


def test_visible_notation_is_russian():
    labels = [field.label for field in FIELDS]
    labels.extend(column[0] for column in EXTENDED_OUTPUT_COLUMNS)
    visible_text = "\n".join(labels)
    for foreign_symbol in ("Alpha", "Beta", "Wz", "Ry_nos", "Pdv_l", "Pdv_r"):
        assert foreign_symbol not in visible_text, foreign_symbol


def test_choice_lists_are_localized_but_keep_internal_values():
    fields = {field.attr: field for field in FIELDS}
    assert fields["ground_type"].choices == ("сухая", "мокрая", "снег")
    assert fields["ground_type"].choice_values == ("dry", "wet", "snow")
    assert fields["directional_control_mode"].choices == ("автоматический", "ручной", "выключен")
    assert fields["directional_control_mode"].choice_values == ("auto", "manual", "off")


def test_every_result_column_opens_help():
    for _label, key, _fmt, _category, _scale in EXTENDED_OUTPUT_COLUMNS:
        assert result_target(key) in CHAPTER_BY_ADDRESS, key


def test_every_graph_has_its_own_explanation():
    for _category, title in figure_catalog():
        assert title in GRAPH_HELP, title
        address = graph_target(title)
        assert address in CHAPTER_BY_ADDRESS, title
        assert CHAPTER_BY_ADDRESS[address].title == title


def test_help_is_a_document_tree_with_detailed_chapters():
    assert len(HELP_DOCUMENTS) >= 8
    assert all(":" not in document.title for document in HELP_DOCUMENTS)
    assert all(document.chapters for document in HELP_DOCUMENTS)
    assert all(len(item.body) >= 250 for document in HELP_DOCUMENTS for item in document.chapters)


def test_every_input_field_has_a_specific_explanation():
    from ui.help_content import FIELD_HELP
    for field in FIELDS:
        assert field.attr in FIELD_HELP or field.attr in FIELD_DETAIL_HELP, field.attr


def test_downsample_keeps_full_series_and_endpoints():
    series = {
        "time": list(range(2000)),
        "nx": [float(i) for i in range(2000)],
        "note": "scalar-like",
    }
    original_time = list(series["time"])
    out = downsample_series(series, max_points=200)
    assert series["time"] == original_time
    assert out["time"][0] == 0
    assert out["time"][-1] == 1999
    assert len(out["time"]) <= 201
    assert len(out["nx"]) == len(out["time"])
    assert out["note"] == "scalar-like"
    unchanged = downsample_series(series, max_points=5000)
    assert unchanged is series


def test_every_figure_builds_from_default_run():
    from core.params import SimulationParams
    from core.simulator import compute_ground_roll

    params = SimulationParams()
    _distance, series = compute_ground_roll(params)
    plot_series = downsample_series(series)
    for _category, title in figure_catalog():
        fig = build_figure(plot_series, params, title)
        assert fig.axes, title
        fig.clear()


if __name__ == "__main__":
    test_every_field_opens_existing_help_section()
    test_visible_notation_is_russian()
    test_choice_lists_are_localized_but_keep_internal_values()
    test_every_result_column_opens_help()
    test_every_graph_has_its_own_explanation()
    test_help_is_a_document_tree_with_detailed_chapters()
    test_every_input_field_has_a_specific_explanation()
    test_downsample_keeps_full_series_and_endpoints()
    test_every_figure_builds_from_default_run()
    print("OK: справка — дерево подробных документов; все поля, колонки и графики имеют адрес главы.")
