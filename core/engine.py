from __future__ import annotations

import math
from .params import SimulationParams
from .utils import lerp


def compute_engine_thrust(mach: float, params: SimulationParams) -> float:
    """Интерполировать суммарную тягу по числу Маха и перевести её из кгс в Н."""
    if not params.engine_thrust_enabled:
        return 0.0
    thrust_kgf = lerp(mach, params.engine_thrust_mach, params.engine_thrust_kgf)
    return thrust_kgf * 9.80665


def get_thrust_components(thrust_n: float, alpha_deg: float, params: SimulationParams) -> tuple[float, float]:
    """Разложить тягу на продольную и вертикальную составляющие в системе самолёта."""
    total_angle_deg = alpha_deg + params.engine_installation_angle_deg
    angle_rad = math.radians(total_angle_deg)
    thrust_x = thrust_n * math.cos(angle_rad)
    thrust_y = thrust_n * math.sin(angle_rad)
    return thrust_x, thrust_y
