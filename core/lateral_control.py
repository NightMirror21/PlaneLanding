from __future__ import annotations

from dataclasses import dataclass
import math

from .params import SimulationParams

G0 = 9.81
EPS = 1e-9


def clamp(value: float, low: float, high: float) -> float:
    """Ограничить значение заданным диапазоном."""
    return max(low, min(high, value))


def rate_limit(current: float, target: float, max_delta: float) -> float:
    """Сдвинуть текущее значение к цели не более чем на один допустимый шаг."""
    if target > current + max_delta:
        return current + max_delta
    if target < current - max_delta:
        return current - max_delta
    return target


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    """Плавно перевести значение в диапазон 0…1; порядок границ не важен."""
    if abs(edge1 - edge0) < EPS:
        return 1.0 if x >= edge1 else 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def get_crosswind_component_mps(params: SimulationParams) -> float:
    """Вернуть знаковую составляющую бокового ветра вдоль оси Y ВПП.

    Положительная ось направлена вправо от оси ВПП: ветер слева сносит самолёт
    вправо, а ветер справа — влево. Значение «нет» всегда отключает ветер.
    """
    direction = str(getattr(params, "env_crosswind_from", "нет")).strip().lower()
    speed = abs(float(getattr(params, "env_crosswind_speed_mps", 0.0)))

    if direction == "слева":
        return speed
    if direction == "справа":
        return -speed
    return 0.0  # "нет" или неизвестное направление


def describe_crosswind(params: SimulationParams) -> str:
    """Коротко описать направление действующего бокового ветра для вывода."""
    component = get_crosswind_component_mps(params)
    if abs(component) < 1e-9:
        return "нет"
    if component > 0:
        return "слева → вправо, действует на левый борт"
    return "справа → влево, действует на правый борт"



def friction_ellipse_lateral_limit(mu_y: float, normal_n: float, longitudinal_n: float, mu_x: float, enabled: bool) -> tuple[float, float]:
    """Вернуть доступную боковую силу и запас сцепления с учётом торможения.

    Используется упрощённый круг сцепления шины:
        (Fx/(mu_x*N))^2 + (Fy/(mu_y*N))^2 <= 1
    Чем больше продольная тормозная сила, тем меньше остаётся для боковой.
    """
    pure_limit = max(0.0, mu_y * normal_n)
    if not enabled or normal_n <= 0.0 or mu_x <= 0.0:
        return pure_limit, 1.0

    long_limit = max(EPS, mu_x * normal_n)
    ratio = clamp(abs(longitudinal_n) / long_limit, 0.0, 1.0)
    reserve = math.sqrt(max(0.0, 1.0 - ratio * ratio))
    return pure_limit * reserve, reserve


@dataclass
class LateralState:
    y_m: float = 0.0
    vy_mps: float = 0.0
    heading_rad: float = 0.0
    yaw_rate_rad_s: float = 0.0
    rudder_deg: float = 0.0
    nose_wheel_deg: float = 0.0


@dataclass
class LateralStepResult:
    beta_deg: float
    beta_raw_deg: float
    beta_valid: bool
    beta_used_deg: float
    side_accel_mps2: float
    nz: float
    y_m: float
    vy_mps: float
    heading_deg: float
    yaw_rate_deg_s: float
    rudder_cmd_deg: float
    rudder_target_deg: float
    nose_wheel_cmd_deg: float
    nose_wheel_target_deg: float
    rudder_authority: float
    nose_wheel_authority: float
    crosswind_force_n: float
    vtail_force_n: float
    rudder_force_n: float
    nose_wheel_force_n: float
    main_lateral_force_n: float
    total_side_force_n: float
    yaw_moment_vtail_nm: float
    yaw_moment_nose_wheel_nm: float
    yaw_moment_diff_brake_nm: float
    yaw_moment_diff_thrust_nm: float
    yaw_damping_moment_nm: float
    total_yaw_moment_nm: float
    thrust_left_n: float
    thrust_right_n: float
    main_tire_lateral_reserve: float
    nose_tire_lateral_reserve: float
    crosswind_mps: float
    crosswind_from_text: str


def _engine_split(engine_thrust_total_n: float, params: SimulationParams) -> tuple[float, float]:
    """Разделить суммарную тягу между двигателями пропорционально их коэффициентам."""
    left_factor = max(0.0, params.left_engine_thrust_factor)
    right_factor = max(0.0, params.right_engine_thrust_factor)
    factor_sum = left_factor + right_factor
    if factor_sum <= 0.0:
        return 0.0, 0.0
    return (
        engine_thrust_total_n * left_factor / factor_sum,
        engine_thrust_total_n * right_factor / factor_sum,
    )


def _controller_targets(
    state: LateralState,
    *,
    params: SimulationParams,
    beta_control_deg: float,
    speed_kmh: float,
    nose_touching: bool,
) -> tuple[float, float, float, float]:
    """Вычислить команды руля и носового колеса с учётом доступной эффективности.

    Автоматический режим гасит уход от оси, курс, скорость рыскания и скольжение;
    ручной использует значения, введённые пользователем.
    """
    mode = params.directional_control_mode
    if (not params.directional_controller_enabled) or mode == "off":
        return 0.0, 0.0, 0.0, 0.0

    rudder_authority = smoothstep(
        params.rudder_zero_authority_speed_kmh,
        params.rudder_full_authority_speed_kmh,
        speed_kmh,
    )

    if nose_touching and params.nose_wheel_steering_enabled:
        # На малой скорости колесо эффективно, после порога его влияние сходит к нулю.
        nose_wheel_authority = 1.0 - smoothstep(
            params.nose_wheel_full_authority_speed_kmh,
            params.nose_wheel_control_speed_kmh,
            speed_kmh,
        )
    else:
        nose_wheel_authority = 0.0

    if mode == "manual":
        rudder_target = clamp(
            params.manual_rudder_deg,
            -params.rudder_max_deflection_deg,
            params.rudder_max_deflection_deg,
        ) * rudder_authority
        nose_target = clamp(
            params.manual_nose_wheel_deg,
            -params.nose_wheel_max_angle_deg,
            params.nose_wheel_max_angle_deg,
        ) * nose_wheel_authority
        return rudder_target, nose_target, rudder_authority, nose_wheel_authority

    # Интегральный член намеренно не используется: при насыщении он накапливает ошибку.
    heading_deg = math.degrees(state.heading_rad)
    yaw_rate_deg_s = math.degrees(state.yaw_rate_rad_s)

    rudder_raw = (
        -params.ctrl_beta_gain * beta_control_deg
        - params.ctrl_heading_gain * heading_deg
        - params.ctrl_yaw_rate_gain * yaw_rate_deg_s
        - params.ctrl_y_gain * state.y_m
        - params.ctrl_vy_gain * state.vy_mps
    )
    rudder_target = clamp(
        rudder_raw * rudder_authority,
        -params.rudder_max_deflection_deg,
        params.rudder_max_deflection_deg,
    )

    # Колесо расположено перед Ц.М., а руль — за ним, поэтому их команды зеркальны.
    nose_raw = (
        0.85 * params.ctrl_heading_gain * heading_deg
        + 0.70 * params.ctrl_yaw_rate_gain * yaw_rate_deg_s
        + 0.75 * params.ctrl_y_gain * state.y_m
        + 0.65 * params.ctrl_vy_gain * state.vy_mps
    )
    nose_target = clamp(
        nose_raw * nose_wheel_authority,
        -params.nose_wheel_max_angle_deg,
        params.nose_wheel_max_angle_deg,
    )
    return rudder_target, nose_target, rudder_authority, nose_wheel_authority


def compute_lateral_step(
    state: LateralState,
    *,
    params: SimulationParams,
    dt: float,
    speed_mps: float,
    dynamic_pressure_pa: float,
    nose_touching: bool,
    nose_load_n: float,
    main_total_load_n: float,
    brake_force_left_n: float,
    brake_force_right_n: float,
    engine_thrust_total_n: float,
    longitudinal_mu: float,
) -> LateralStepResult:
    """Выполнить один шаг упрощённой модели бокового движения по ВПП.

    В модели учитываются ветер, несимметрия тяги и тормозов, руль и носовое
    колесо. По их силам и моментам обновляются уход от оси, курс и рыскание.
    """
    thrust_left_n, thrust_right_n = _engine_split(engine_thrust_total_n, params)

    if not params.lateral_control_enabled:
        return LateralStepResult(
            beta_deg=0.0, beta_raw_deg=0.0, beta_valid=False, beta_used_deg=0.0,
            side_accel_mps2=0.0, nz=0.0,
            y_m=state.y_m, vy_mps=state.vy_mps,
            heading_deg=math.degrees(state.heading_rad),
            yaw_rate_deg_s=math.degrees(state.yaw_rate_rad_s),
            rudder_cmd_deg=0.0, rudder_target_deg=0.0,
            nose_wheel_cmd_deg=0.0, nose_wheel_target_deg=0.0,
            rudder_authority=0.0, nose_wheel_authority=0.0,
            crosswind_force_n=0.0, vtail_force_n=0.0, rudder_force_n=0.0,
            nose_wheel_force_n=0.0, main_lateral_force_n=0.0, total_side_force_n=0.0,
            yaw_moment_vtail_nm=0.0, yaw_moment_nose_wheel_nm=0.0,
            yaw_moment_diff_brake_nm=0.0, yaw_moment_diff_thrust_nm=0.0,
            yaw_damping_moment_nm=0.0, total_yaw_moment_nm=0.0,
            thrust_left_n=thrust_left_n, thrust_right_n=thrust_right_n,
            main_tire_lateral_reserve=1.0, nose_tire_lateral_reserve=1.0,
            crosswind_mps=get_crosswind_component_mps(params),
            crosswind_from_text=describe_crosswind(params),
        )

    speed_safe = max(1.0, abs(speed_mps))
    speed_kmh = speed_mps * 3.6
    crosswind = get_crosswind_component_mps(params)
    crosswind_text = describe_crosswind(params)

    # Поперечная составляющая воздушной скорости в связанной системе самолёта.
    lateral_air_velocity = state.vy_mps - crosswind - speed_mps * state.heading_rad
    beta_raw_rad = math.atan2(lateral_air_velocity, speed_safe)
    beta_raw_deg = math.degrees(beta_raw_rad)
    beta_valid = speed_mps >= params.beta_valid_min_speed_mps

    beta_limit_rad = math.radians(max(0.1, params.beta_force_limit_deg))
    beta_used_rad = clamp(beta_raw_rad, -beta_limit_rad, beta_limit_rad)
    beta_used_deg = math.degrees(beta_used_rad)
    beta_display_deg = beta_raw_deg if beta_valid else 0.0
    beta_control_deg = beta_used_deg if beta_valid else 0.0

    rudder_target_deg, nose_target_deg, rudder_authority, nose_wheel_authority = _controller_targets(
        state,
        params=params,
        beta_control_deg=beta_control_deg,
        speed_kmh=speed_kmh,
        nose_touching=nose_touching,
    )

    state.rudder_deg = rate_limit(state.rudder_deg, rudder_target_deg, params.rudder_rate_limit_deg_s * dt)
    state.nose_wheel_deg = rate_limit(state.nose_wheel_deg, nose_target_deg, params.nose_wheel_rate_limit_deg_s * dt)

    rudder_rad = math.radians(state.rudder_deg)
    nose_rad = math.radians(state.nose_wheel_deg)

    # Боковой ветер создаёт давление на боковую проекцию самолёта.
    crosswind_force_n = 0.5 * params.env_air_density * crosswind * abs(crosswind) * params.aircraft_side_area_m2 * params.crosswind_side_force_coeff

    # Сила киля включает стабилизирующую составляющую от скольжения и силу руля.
    vtail_beta_force_n = dynamic_pressure_pa * params.vtail_area_m2 * params.vtail_cy_beta_per_rad * beta_used_rad
    rudder_force_n = dynamic_pressure_pa * params.rudder_area_m2 * params.rudder_cy_delta_per_rad * rudder_rad * rudder_authority
    vtail_force_n = vtail_beta_force_n + rudder_force_n

    # Боковая сила носового колеса ограничена кругом сцепления шины.
    nose_wheel_force_n = 0.0
    nose_tire_lateral_reserve = 1.0
    if nose_touching and params.nose_wheel_steering_enabled:
        requested = nose_load_n * math.tan(nose_rad) * nose_wheel_authority
        limit, nose_tire_lateral_reserve = friction_ellipse_lateral_limit(
            params.nose_wheel_lateral_mu,
            nose_load_n,
            0.0,
            max(longitudinal_mu, 0.05),
            params.use_tire_friction_ellipse,
        )
        nose_wheel_force_n = clamp(requested, -limit, limit)

    # Основные стойки сопротивляются боковому скольжению; торможение уменьшает запас сцепления.
    requested_main = -0.50 * main_total_load_n * math.atan2(state.vy_mps, speed_safe)
    brake_main_total_n = abs(brake_force_left_n) + abs(brake_force_right_n)
    main_limit, main_tire_lateral_reserve = friction_ellipse_lateral_limit(
        params.main_gear_lateral_mu,
        main_total_load_n,
        brake_main_total_n,
        # Для круга сцепления берётся пиковое, а не рабочее тормозное μ.
        max(longitudinal_mu, 0.05) * params.tire_peak_grip_factor,
        params.use_tire_friction_ellipse,
    )
    main_lateral_force_n = clamp(requested_main, -main_limit, main_limit)

    # Дополнительное демпфирование боковой скорости по умолчанию отключено.
    side_damping_force_n = -params.side_velocity_damping_n_per_mps * state.vy_mps

    yaw_moment_vtail_nm = vtail_force_n * params.vtail_arm_m
    yaw_moment_nose_wheel_nm = -nose_wheel_force_n * params.x_nose_gear_m
    yaw_moment_diff_brake_nm = (brake_force_left_n - brake_force_right_n) * params.gear_half_track_m
    yaw_moment_diff_thrust_nm = (thrust_right_n - thrust_left_n) * params.engine_half_spacing_m
    # Дополнительное демпфирование скорости рыскания по умолчанию отключено.
    yaw_damping_moment_nm = -params.yaw_rate_damping_nm_per_rad_s * state.yaw_rate_rad_s

    total_side_force_n = crosswind_force_n + vtail_force_n + nose_wheel_force_n + main_lateral_force_n + side_damping_force_n
    total_yaw_moment_nm = (
        yaw_moment_vtail_nm
        + yaw_moment_nose_wheel_nm
        + yaw_moment_diff_brake_nm
        + yaw_moment_diff_thrust_nm
        + yaw_damping_moment_nm
    )

    side_accel_mps2 = total_side_force_n / params.plane_mass_kg
    yaw_accel_rad_s2 = total_yaw_moment_nm / params.izz_kgm2

    state.vy_mps += side_accel_mps2 * dt
    state.y_m += state.vy_mps * dt
    state.yaw_rate_rad_s += yaw_accel_rad_s2 * dt
    state.heading_rad += state.yaw_rate_rad_s * dt

    return LateralStepResult(
        beta_deg=beta_display_deg,
        beta_raw_deg=beta_raw_deg,
        beta_valid=beta_valid,
        beta_used_deg=beta_used_deg,
        side_accel_mps2=side_accel_mps2,
        nz=side_accel_mps2 / G0,
        y_m=state.y_m,
        vy_mps=state.vy_mps,
        heading_deg=math.degrees(state.heading_rad),
        yaw_rate_deg_s=math.degrees(state.yaw_rate_rad_s),
        rudder_cmd_deg=state.rudder_deg,
        rudder_target_deg=rudder_target_deg,
        nose_wheel_cmd_deg=state.nose_wheel_deg,
        nose_wheel_target_deg=nose_target_deg,
        rudder_authority=rudder_authority,
        nose_wheel_authority=nose_wheel_authority,
        crosswind_force_n=crosswind_force_n,
        vtail_force_n=vtail_force_n,
        rudder_force_n=rudder_force_n,
        nose_wheel_force_n=nose_wheel_force_n,
        main_lateral_force_n=main_lateral_force_n,
        total_side_force_n=total_side_force_n,
        yaw_moment_vtail_nm=yaw_moment_vtail_nm,
        yaw_moment_nose_wheel_nm=yaw_moment_nose_wheel_nm,
        yaw_moment_diff_brake_nm=yaw_moment_diff_brake_nm,
        yaw_moment_diff_thrust_nm=yaw_moment_diff_thrust_nm,
        yaw_damping_moment_nm=yaw_damping_moment_nm,
        total_yaw_moment_nm=total_yaw_moment_nm,
        thrust_left_n=thrust_left_n,
        thrust_right_n=thrust_right_n,
        main_tire_lateral_reserve=main_tire_lateral_reserve,
        nose_tire_lateral_reserve=nose_tire_lateral_reserve,
        crosswind_mps=crosswind,
        crosswind_from_text=crosswind_text,
    )
