from __future__ import annotations

from .params import SimulationParams
from .utils import lerp, clamp


def get_braking_mu(speed_mps: float, params: SimulationParams) -> float:
    """Коэффициент сцепления для торможения по таблице выбранного покрытия ВПП."""
    if params.ground_type == "dry":
        return lerp(speed_mps, params.ground_dry_speed, params.ground_dry_mu)
    if params.ground_type == "wet":
        return lerp(speed_mps, params.ground_wet_speed, params.ground_wet_mu)
    if params.ground_type == "snow":
        return lerp(speed_mps, params.ground_snow_speed, params.ground_snow_mu)
    raise ValueError("Неизвестный тип покрытия")


def get_rolling_mu(params: SimulationParams) -> float:
    """Постоянный коэффициент сопротивления качению для выбранного покрытия."""
    if params.ground_type == "dry":
        return params.ground_rolling_mu_dry
    if params.ground_type == "wet":
        return params.ground_rolling_mu_wet
    if params.ground_type == "snow":
        return params.ground_rolling_mu_snow
    raise ValueError("Неизвестный тип покрытия")


def get_cg_height_by_mass(mass_kg: float, params: SimulationParams) -> float:
    """Высота центра масс с учётом заданной зависимости от посадочной массы."""
    m = clamp(mass_kg, params.plane_mass_kg, params.plane_max_landing_mass_kg)
    return lerp(m, [params.plane_mass_kg, params.plane_max_landing_mass_kg], [params.cg_height_max_m, params.cg_height_min_m])


def compute_pre_nose_touch_loads(total_normal_force: float) -> tuple[float, float, float, float]:
    """Распределить реакцию ВПП до касания носовой стойки: она вся на основных."""
    main_total = max(0.0, total_normal_force)
    nose = 0.0
    left_main = 0.5 * main_total
    right_main = 0.5 * main_total
    return nose, main_total, left_main, right_main


def compute_post_nose_touch_loads(
    total_normal_force: float,
    longitudinal_ground_force: float,
    aero_moment: float,
    thrust_x: float,
    mass_kg: float,
    params: SimulationParams,
) -> tuple[float, float, float, float]:
    """Распределить реакцию между стойками после касания, учитывая продольные моменты."""
    if total_normal_force <= 0.0:
        return 0.0, 0.0, 0.0, 0.0

    cg_height = get_cg_height_by_mass(mass_kg, params)
    wheelbase = params.x_nose_gear_m + params.x_main_gear_m
    if wheelbase <= 0.0:
        return 0.0, total_normal_force, 0.5 * total_normal_force, 0.5 * total_normal_force

    thrust_moment = thrust_x * params.h_thrust_m
    load_transfer_moment = max(0.0, longitudinal_ground_force) * cg_height

    main_total = (
        total_normal_force * params.x_nose_gear_m
        + aero_moment
        + thrust_moment
        - load_transfer_moment
    ) / wheelbase

    main_total = clamp(main_total, 0.0, total_normal_force)
    nose = total_normal_force - main_total
    left_main = 0.5 * main_total
    right_main = 0.5 * main_total
    return nose, main_total, left_main, right_main


def compute_brake_force(
    mu_long: float,
    left_main_load: float,
    right_main_load: float,
    brake_pedal_left: float,
    brake_pedal_right: float,
) -> tuple[float, float]:
    """Ограничить тормозные силы левого и правого колёс доступным сцеплением."""
    if brake_pedal_left > 0.0 and left_main_load > 0.0:
        max_force_left = mu_long * left_main_load
        brake_force_left = min(brake_pedal_left * max_force_left, max_force_left)
    else:
        brake_force_left = 0.0

    if brake_pedal_right > 0.0 and right_main_load > 0.0:
        max_force_right = mu_long * right_main_load
        brake_force_right = min(brake_pedal_right * max_force_right, max_force_right)
    else:
        brake_force_right = 0.0

    return brake_force_left, brake_force_right


def apply_brake_asymmetry(base_pedal: float, asymmetry: float) -> tuple[float, float]:
    """Получить отдельные команды тормозов при заданной асимметрии педалей."""
    if asymmetry >= 0:
        left_pedal = base_pedal
        right_pedal = base_pedal * (1.0 - asymmetry)
    else:
        left_pedal = base_pedal * (1.0 + asymmetry)
        right_pedal = base_pedal

    return clamp(left_pedal, 0.0, 1.0), clamp(right_pedal, 0.0, 1.0)


def smooth_brake_pedal(target: float, current: float, max_step_per_call: float) -> float:
    """Сместить педаль к цели не более чем на допустимый шаг за расчётный такт."""
    diff = target - current
    if abs(diff) <= max_step_per_call:
        return target
    return current + max_step_per_call * (1.0 if diff > 0 else -1.0)
