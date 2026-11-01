from __future__ import annotations

from .params import SimulationParams
from .utils import lerp


def get_alpha_deg(
    time_s: float,
    params: SimulationParams,
    lift_n: float = None,
    weight_n: float = None
) -> float:
    """Заданный закон изменения угла атаки на пробеге.

    Параметры lift_n/weight_n оставлены в сигнатуре для обратной совместимости;
    режим выдерживания определяется моментом касания носовой стойки.
    """
    if params.hold_alpha_until_nose_touch:
        return (
            params.alpha_touchdown_deg
            if time_s < params.nose_gear_touch_time_s
            else params.alpha_roll_deg
        )

    if time_s <= 0.0:
        return params.alpha_touchdown_deg
    if time_s >= params.alpha_transition_time_s:
        return params.alpha_roll_deg
    return lerp(
        time_s,
        [0.0, params.alpha_transition_time_s],
        [params.alpha_touchdown_deg, params.alpha_roll_deg],
    )

def get_aero_coeffs(alpha_deg: float, params: SimulationParams) -> tuple[float, float]:
    """Взять Cᵧ и Cₓ из табличных зависимостей для текущего угла атаки."""
    cl = lerp(alpha_deg, params.aero_alpha_deg, params.aero_cl)
    cd = lerp(alpha_deg, params.aero_alpha_deg, params.aero_cd)
    return cl, cd


def compute_lift(rho: float, wing_area: float, speed: float, cl: float) -> float:
    """Рассчитать подъёмную силу по скоростному напору."""
    return 0.5 * rho * wing_area * speed * speed * cl


def compute_drag(rho: float, wing_area: float, speed: float, total_cd: float) -> float:
    """Рассчитать аэродинамическое сопротивление по полному Cₓ."""
    return 0.5 * rho * wing_area * speed * speed * total_cd


def compute_aero_moment(rho: float, speed: float, wing_area: float, params: SimulationParams) -> float:
    """Вернуть продольный аэродинамический момент относительно центра масс."""
    q = 0.5 * rho * speed * speed
    return params.mz_coeff * q * wing_area * params.ba_m


def get_chute_delta_cd(params: SimulationParams) -> float:
    """Добавка к Cₓ от полностью раскрытого тормозного парашюта."""
    if not params.plane_has_brake_chute:
        return 0.0
    return params.plane_brake_chute_cd * (params.plane_brake_chute_area / params.plane_wing_area)


def get_effective_chute_cd(time_s: float, nose_touch_time_s: float | None, params: SimulationParams) -> float:
    """Учесть наличие парашюта и задержку его выпуска после касания носовой стойки."""
    if not params.plane_has_brake_chute or nose_touch_time_s is None:
        return 0.0
    dt = time_s - nose_touch_time_s - max(0.0, params.chute_deploy_delay_after_nose_touch_s)
    if dt <= 0.0:
        return 0.0
    return get_chute_delta_cd(params)
