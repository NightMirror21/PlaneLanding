"""Регресс-тесты эталонных результатов пробега.

Закрепляют ключевые числа, чтобы случайная правка ядра не изменила результат
незаметно. Запуск без зависимостей:

    python tests/test_reference.py

или через pytest, если установлен.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.params import SimulationParams
from core.simulator import compute_ground_roll


def test_auto_touchdown_speed_reference():
    """Авто-скорость касания (по умолчанию): V из условия L = G при α касания."""
    p = SimulationParams()  # auto_touchdown_speed=True по умолчанию
    distance, series = compute_ground_roll(p)
    # Скорость касания посчитана автоматически ≈ 71.98 м/с.
    assert abs(p.plane_touchdown_speed_mps - 71.98) < 0.1, p.plane_touchdown_speed_mps
    # На касании подъёмная сила равна весу (нет превышения Yаэр > G).
    assert series["lift_kgs"][0] / series["weight_kgs"][0] < 1.001
    # Эталонная дистанция при авто-скорости.
    assert abs(distance - 783.5) < 0.5, distance


def test_manual_touchdown_speed_reference():
    """Ручной режим со скоростью 80 м/с воспроизводит прежний эталон 899.6 м."""
    p = SimulationParams()
    p.auto_touchdown_speed = False
    p.plane_touchdown_speed_mps = 80.0
    distance, _ = compute_ground_roll(p)
    assert abs(distance - 899.6) < 0.5, distance


def test_factor_increases_speed():
    """Коэффициент > 1 увеличивает скорость касания."""
    p = SimulationParams()
    p.touchdown_speed_factor = 1.1
    compute_ground_roll(p)
    assert abs(p.plane_touchdown_speed_mps - 71.98 * 1.1) < 0.2, p.plane_touchdown_speed_mps


def test_main_gear_keeps_lateral_grip_while_braking():
    """Баг круга трения закрыт: при торможении у основных стоек остаётся боковое
    сцепление (запас > 0 и боковая сила ≠ 0), а не ноль."""
    p = SimulationParams()
    p.env_crosswind_speed_mps = 10.0
    p.env_crosswind_from = "слева"
    _, s = compute_ground_roll(p)
    # На участке торможения (после касания носовой) есть строки с ненулевым запасом
    reserves = [r for r in s["main_tire_lateral_reserve"] if r > 0.01]
    lateral = [abs(v) for v in s["main_lateral_force_kgs"] if abs(v) > 1.0]
    assert reserves, "запас бокового сцепления основных шин всюду ноль (баг не закрыт)"
    assert lateral, "боковая сила основных стоек всюду ноль (баг не закрыт)"


def test_lateral_does_not_change_rollout_distance():
    """Боковые правки не влияют на продольную дистанцию (только на боковое движение)."""
    base, _ = compute_ground_roll(SimulationParams())
    p = SimulationParams(); p.env_crosswind_speed_mps = 10.0; p.env_crosswind_from = "слева"
    cross, _ = compute_ground_roll(p)
    assert abs(base - cross) < 1e-6, (base, cross)


def test_hold_alpha_off_matches_reference():
    """Тумблер выдерживания угла ВЫКЛ (по умолчанию) не меняет эталон 783.5 м."""
    p = SimulationParams()
    assert p.hold_alpha_until_nose_touch is False, "по умолчанию выдерживание угла должно быть выключено"
    distance, _ = compute_ground_roll(p)
    assert abs(distance - 783.5) < 0.5, distance


def test_hold_alpha_on_holds_touchdown_angle_then_shortens_run():
    """Выдерживание угла ВКЛ: до касания носовой угол держится равным α касания,
    затем опускается на α пробега; пробег короче за счёт аэродинамического
    торможения, а скорость касания не меняется."""
    off = SimulationParams()
    on = SimulationParams(); on.hold_alpha_until_nose_touch = True

    # Скорость касания зависит только от α касания, а не от тумблера.
    assert abs(off.plane_touchdown_speed_mps - on.plane_touchdown_speed_mps) < 1e-9

    d_off, _ = compute_ground_roll(off)
    d_on, s_on = compute_ground_roll(on)

    # До касания носовой стойки угол держится равным α касания, после — α пробега.
    for t, a in zip(s_on["time"], s_on["alpha"]):
        if t < on.nose_gear_touch_time_s - 1e-9:
            assert abs(a - on.alpha_touchdown_deg) < 1e-9, (t, a)
        elif t > on.nose_gear_touch_time_s + 1e-9:
            assert abs(a - on.alpha_roll_deg) < 1e-9, (t, a)

    # Аэродинамическое торможение сокращает пробег (эталон ≈ 747.6 м).
    assert d_on < d_off, (d_on, d_off)
    assert abs(d_on - 747.6) < 0.5, d_on


if __name__ == "__main__":
    test_auto_touchdown_speed_reference()
    test_manual_touchdown_speed_reference()
    test_factor_increases_speed()
    test_main_gear_keeps_lateral_grip_while_braking()
    test_lateral_does_not_change_rollout_distance()
    test_hold_alpha_off_matches_reference()
    test_hold_alpha_on_holds_touchdown_angle_then_shortens_run()
    print("OK: авто-скорость 71.98 м/с -> 783.5 м; ручной 80 м/с -> 899.6 м; "
          "коэф. 1.1 учтён; боковое сцепление при торможении восстановлено; "
          "дистанция от боковых правок не зависит; выдерживание угла: выкл=783.5 м, "
          "вкл=747.6 м (угол держится до касания носовой).")
