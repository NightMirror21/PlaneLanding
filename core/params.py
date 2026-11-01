from __future__ import annotations

import math
from dataclasses import dataclass, asdict, field
import config
from .utils import lerp


@dataclass
class SimulationParams:
    # Среда
    env_headwind_mps: float = config.ENV_HEADWIND_MPS
    env_crosswind_speed_mps: float = config.ENV_CROSSWIND_SPEED_MPS
    env_crosswind_from: str = config.ENV_CROSSWIND_FROM
    env_air_density: float = config.ENV_AIR_DENSITY
    env_speed_of_sound: float = config.ENV_SPEED_OF_SOUND
    ground_type: str = config.GROUND_TYPE

    # Самолёт
    plane_mass_kg: float = config.PLANE_MASS_KG
    plane_max_landing_mass_kg: float = config.PLANE_MAX_LANDING_MASS_KG
    plane_wing_area: float = config.PLANE_WING_AREA
    plane_touchdown_speed_mps: float = config.PLANE_TOUCHDOWN_SPEED_MPS
    auto_touchdown_speed: bool = config.AUTO_TOUCHDOWN_SPEED
    touchdown_speed_factor: float = config.TOUCHDOWN_SPEED_FACTOR

    # Торможение
    main_brake_speed_kmh: float = config.MAIN_BRAKE_SPEED_KMH
    rolling_speed_kmh: float = config.ROLLING_SPEED_KMH
    brake_pedal_rate_per_second: float = config.BRAKE_PEDAL_RATE_PER_SECOND
    brake_asymmetry: float = config.BRAKE_ASYMMETRY

    # Угол атаки
    alpha_touchdown_deg: float = config.ALPHA_TOUCHDOWN_DEG
    alpha_roll_deg: float = config.ALPHA_ROLL_DEG
    alpha_transition_time_s: float = config.ALPHA_TRANSITION_TIME_S
    nose_gear_touch_time_s: float = config.NOSE_GEAR_TOUCH_TIME_S
    hold_alpha_until_nose_touch: bool = config.HOLD_ALPHA_UNTIL_NOSE_TOUCH

    # Двигатель
    engine_thrust_enabled: bool = config.ENGINE_THRUST_ENABLED
    engine_installation_angle_deg: float = config.ENGINE_INSTALLATION_ANGLE_DEG
    engine_thrust_mach: list[float] = field(default_factory=lambda: list(config.ENGINE_THRUST_MACH))
    engine_thrust_kgf: list[float] = field(default_factory=lambda: list(config.ENGINE_THRUST_KGF))

    # Парашют
    plane_has_brake_chute: bool = config.PLANE_HAS_BRAKE_CHUTE
    plane_brake_chute_area: float = config.PLANE_BRAKE_CHUTE_AREA
    plane_brake_chute_cd: float = config.PLANE_BRAKE_CHUTE_CD
    chute_deploy_delay_after_nose_touch_s: float = config.CHUTE_DEPLOY_DELAY_AFTER_NOSE_TOUCH_S

    # Аэродинамика
    aero_alpha_deg: list[float] = field(default_factory=lambda: list(config.AERO_ALPHA_DEG))
    aero_cl: list[float] = field(default_factory=lambda: list(config.AERO_CL))
    aero_cd: list[float] = field(default_factory=lambda: list(config.AERO_CD))

    # ВПП
    ground_dry_speed: list[float] = field(default_factory=lambda: list(config.GROUND_DRY_SPEED))
    ground_dry_mu: list[float] = field(default_factory=lambda: list(config.GROUND_DRY_MU))
    ground_wet_speed: list[float] = field(default_factory=lambda: list(config.GROUND_WET_SPEED))
    ground_wet_mu: list[float] = field(default_factory=lambda: list(config.GROUND_WET_MU))
    ground_snow_speed: list[float] = field(default_factory=lambda: list(config.GROUND_SNOW_SPEED))
    ground_snow_mu: list[float] = field(default_factory=lambda: list(config.GROUND_SNOW_MU))
    ground_rolling_mu_dry: float = config.GROUND_ROLLING_MU_DRY
    ground_rolling_mu_wet: float = config.GROUND_ROLLING_MU_WET
    ground_rolling_mu_snow: float = config.GROUND_ROLLING_MU_SNOW

    # Геометрия / центровка
    # Абсолютная система: X от носа назад, Z от ВПП вверх.
    use_absolute_geometry: bool = config.USE_ABSOLUTE_GEOMETRY
    x_cg_m: float = config.X_CG_M
    x_mac_le_m: float = config.X_MAC_LE_M
    x_nose_contact_m: float = config.X_NOSE_CONTACT_M
    x_main_contact_m: float = config.X_MAIN_CONTACT_M
    mac_length_m: float = config.MAC_LENGTH_M
    z_mac_uncompressed_m: float = config.Z_MAC_UNCOMPRESSED_M
    z_thrust_axis_uncompressed_m: float = config.Z_THRUST_AXIS_UNCOMPRESSED_M
    gear_full_compression_m: float = config.GEAR_FULL_COMPRESSION_M
    cg_percent_mac: float = 100.0 * (config.X_CG_M - config.X_MAC_LE_M) / config.MAC_LENGTH_M

    gear_half_track_m: float = config.GEAR_HALF_TRACK_M
    x_nose_gear_m: float = config.X_NOSE_GEAR_M
    x_main_gear_m: float = config.X_MAIN_GEAR_M
    cg_height_max_m: float = config.CG_HEIGHT_MAX_M
    cg_height_min_m: float = config.CG_HEIGHT_MIN_M

    # Моменты / САХ
    h_thrust_m: float = config.H_THRUST_M
    ba_m: float = config.BA_M
    mz_coeff: float = config.MZ_COEFF
    lateral_load_transfer_enabled: bool = config.LATERAL_LOAD_TRANSFER_ENABLED


    # Вертикальное оперение / боковое управление
    vtail_area_m2: float = config.VTAIL_AREA_M2
    rudder_area_m2: float = config.RUDDER_AREA_M2
    rudder_max_deflection_deg: float = config.RUDDER_MAX_DEFLECTION_DEG
    vtail_mac_m: float = config.VTAIL_MAC_M
    x_vtail_mac_m: float = config.X_VTAIL_MAC_M
    z_vtail_mac_m: float = config.Z_VTAIL_MAC_M
    vtail_x_is_aerodynamic_center: bool = config.VTAIL_X_IS_AERODYNAMIC_CENTER
    vtail_cy_beta_per_rad: float = config.VTAIL_CY_BETA_PER_RAD
    rudder_cy_delta_per_rad: float = config.RUDDER_CY_DELTA_PER_RAD
    vtail_arm_m: float = config.X_VTAIL_MAC_M - config.X_CG_M

    # Боковое движение по ВПП / управление курсом
    lateral_control_enabled: bool = config.LATERAL_CONTROL_ENABLED
    aircraft_side_area_m2: float = config.AIRCRAFT_SIDE_AREA_M2
    crosswind_side_force_coeff: float = config.CROSSWIND_SIDE_FORCE_COEFF
    izz_kgm2: float = config.I_ZZ_KGM2
    engine_half_spacing_m: float = config.ENGINE_HALF_SPACING_M
    left_engine_thrust_factor: float = config.LEFT_ENGINE_THRUST_FACTOR
    right_engine_thrust_factor: float = config.RIGHT_ENGINE_THRUST_FACTOR
    nose_wheel_steering_enabled: bool = config.NOSE_WHEEL_STEERING_ENABLED
    nose_wheel_max_angle_deg: float = config.NOSE_WHEEL_MAX_ANGLE_DEG
    nose_wheel_control_speed_kmh: float = config.NOSE_WHEEL_CONTROL_SPEED_KMH
    nose_wheel_lateral_mu: float = config.NOSE_WHEEL_LATERAL_MU
    main_gear_lateral_mu: float = config.MAIN_GEAR_LATERAL_MU
    tire_peak_grip_factor: float = config.TIRE_PEAK_GRIP_FACTOR
    directional_controller_enabled: bool = config.DIRECTIONAL_CONTROLLER_ENABLED
    directional_control_mode: str = config.DIRECTIONAL_CONTROL_MODE
    manual_rudder_deg: float = config.MANUAL_RUDDER_DEG
    manual_nose_wheel_deg: float = config.MANUAL_NOSE_WHEEL_DEG
    beta_valid_min_speed_mps: float = config.BETA_VALID_MIN_SPEED_MPS
    beta_force_limit_deg: float = config.BETA_FORCE_LIMIT_DEG
    rudder_full_authority_speed_kmh: float = config.RUDDER_FULL_AUTHORITY_SPEED_KMH
    rudder_zero_authority_speed_kmh: float = config.RUDDER_ZERO_AUTHORITY_SPEED_KMH
    nose_wheel_full_authority_speed_kmh: float = config.NOSE_WHEEL_FULL_AUTHORITY_SPEED_KMH
    ctrl_y_gain: float = config.CTRL_Y_GAIN
    ctrl_vy_gain: float = config.CTRL_VY_GAIN
    ctrl_heading_gain: float = config.CTRL_HEADING_GAIN
    ctrl_yaw_rate_gain: float = config.CTRL_YAW_RATE_GAIN
    ctrl_beta_gain: float = config.CTRL_BETA_GAIN
    rudder_rate_limit_deg_s: float = config.RUDDER_RATE_LIMIT_DEG_S
    nose_wheel_rate_limit_deg_s: float = config.NOSE_WHEEL_RATE_LIMIT_DEG_S
    use_tire_friction_ellipse: bool = config.USE_TIRE_FRICTION_ELLIPSE
    yaw_rate_damping_nm_per_rad_s: float = config.YAW_RATE_DAMPING_NM_PER_RAD_S
    side_velocity_damping_n_per_mps: float = config.SIDE_VELOCITY_DAMPING_N_PER_MPS

    # Расчёт
    time_step_s: float = config.TIME_STEP_S
    min_stop_speed_mps: float = config.MIN_STOP_SPEED_MPS
    brake_moment_transfer_enabled: bool = config.BRAKE_MOMENT_TRANSFER_ENABLED
    load_transfer_iterations: int = config.LOAD_TRANSFER_ITERATIONS
    brake_low_speed_taper_enabled: bool = config.BRAKE_LOW_SPEED_TAPER_ENABLED
    brake_low_speed_taper_start_kmh: float = config.BRAKE_LOW_SPEED_TAPER_START_KMH
    brake_low_speed_taper_end_kmh: float = config.BRAKE_LOW_SPEED_TAPER_END_KMH
    brake_low_speed_taper_power: float = config.BRAKE_LOW_SPEED_TAPER_POWER
    final_static_stop_point_enabled: bool = config.FINAL_STATIC_STOP_POINT_ENABLED

    def as_dict(self) -> dict:
        """Вернуть копию параметров в виде обычного словаря для сохранения и сравнения."""
        return asdict(self)

    def apply_derived_geometry(self) -> None:
        """Пересчитать плечи и высоты из абсолютной геометрии самолёта.

        Ось X отсчитывается от носа к хвосту, а Z — от ВПП вверх. Такой ввод
        позволяет задать координаты как на чертеже, а зависимые плечи получить автоматически.
        """
        if not self.use_absolute_geometry:
            return

        self.x_nose_gear_m = self.x_cg_m - self.x_nose_contact_m
        self.x_main_gear_m = self.x_main_contact_m - self.x_cg_m
        self.ba_m = self.mac_length_m
        self.cg_height_max_m = self.z_mac_uncompressed_m
        self.cg_height_min_m = self.z_mac_uncompressed_m - self.gear_full_compression_m
        self.h_thrust_m = self.z_thrust_axis_uncompressed_m - self.z_mac_uncompressed_m

        if self.mac_length_m > 0:
            self.cg_percent_mac = 100.0 * (self.x_cg_m - self.x_mac_le_m) / self.mac_length_m

        if self.vtail_x_is_aerodynamic_center:
            x_vtail_force_m = self.x_vtail_mac_m
        else:
            x_vtail_force_m = self.x_vtail_mac_m + 0.25 * self.vtail_mac_m
        self.vtail_arm_m = x_vtail_force_m - self.x_cg_m

    def validate(self) -> None:
        """Проверить параметры, перед расчётом обновив зависимые геометрические величины."""
        self.apply_derived_geometry()

        if self.plane_mass_kg <= 0:
            raise ValueError("Масса самолёта должна быть больше нуля")
        if self.plane_wing_area <= 0:
            raise ValueError("Площадь крыла должна быть больше нуля")
        if self.time_step_s <= 0:
            raise ValueError("Шаг времени должен быть больше нуля")
        if self.mac_length_m <= 0:
            raise ValueError("Длина САХ должна быть больше нуля")
        if self.gear_full_compression_m < 0:
            raise ValueError("Обжатие стоек не может быть отрицательным")
        if self.vtail_area_m2 <= 0:
            raise ValueError("Площадь вертикального оперения должна быть больше нуля")
        if self.rudder_area_m2 < 0:
            raise ValueError("Площадь руля направления не может быть отрицательной")
        if self.izz_kgm2 <= 0:
            raise ValueError("Момент инерции Izz должен быть больше нуля")
        if self.directional_control_mode not in {"auto", "manual", "off"}:
            raise ValueError("Режим путевого управления должен быть auto, manual или off")
        if self.beta_valid_min_speed_mps < 0:
            raise ValueError("Минимальная скорость достоверного Beta не может быть отрицательной")
        if self.beta_force_limit_deg <= 0:
            raise ValueError("Ограничение Beta для сил должно быть больше нуля")
        if self.use_absolute_geometry:
            if self.x_cg_m <= self.x_nose_contact_m:
                raise ValueError("Ц.М. должен быть позади точки касания носовой опоры: X_CG > X_NOSE_CONTACT")
            if self.x_main_contact_m <= self.x_cg_m:
                raise ValueError("Точка касания основных опор должна быть позади Ц.М.: X_MAIN_CONTACT > X_CG")
            if self.cg_height_min_m <= 0:
                raise ValueError("Высота Ц.М. при полном обжатии должна быть больше нуля")
        if self.x_nose_gear_m + self.x_main_gear_m <= 0:
            raise ValueError("База шасси должна быть больше нуля")
        if self.ground_type not in {"dry", "wet", "snow"}:
            raise ValueError("Тип покрытия должен быть dry, wet или snow")
        if self.env_crosswind_speed_mps < 0:
            raise ValueError("Модуль бокового ветра не может быть отрицательным")
        if self.env_crosswind_from not in {"слева", "справа", "нет"}:
            raise ValueError("Направление бокового ветра должно быть: слева, справа или нет")
        table_triplets = [
            (self.aero_alpha_deg, self.aero_cl, "AERO_ALPHA_DEG/AERO_CL"),
            (self.aero_alpha_deg, self.aero_cd, "AERO_ALPHA_DEG/AERO_CD"),
            (self.engine_thrust_mach, self.engine_thrust_kgf, "ENGINE_THRUST_MACH/ENGINE_THRUST_KGF"),
            (self.ground_dry_speed, self.ground_dry_mu, "GROUND_DRY_SPEED/GROUND_DRY_MU"),
            (self.ground_wet_speed, self.ground_wet_mu, "GROUND_WET_SPEED/GROUND_WET_MU"),
            (self.ground_snow_speed, self.ground_snow_mu, "GROUND_SNOW_SPEED/GROUND_SNOW_MU"),
        ]
        for xs, ys, name in table_triplets:
            if len(xs) != len(ys) or not xs:
                raise ValueError(f"Таблица {name} должна быть непустой и одинаковой длины")

        if self.touchdown_speed_factor <= 0:
            raise ValueError("Коэффициент скорости касания должен быть больше нуля")
        if self.tire_peak_grip_factor <= 0:
            raise ValueError("Коэффициент пикового сцепления шины должен быть больше нуля")

        # Автоскорость берётся из L = G при α касания; в модель записывается путевая,
        # поэтому из рассчитанной воздушной скорости вычитается встречный ветер.
        if self.auto_touchdown_speed:
            cy_td = lerp(self.alpha_touchdown_deg, self.aero_alpha_deg, self.aero_cl)
            denom = self.env_air_density * self.plane_wing_area * cy_td
            if cy_td <= 0.0 or denom <= 0.0:
                raise ValueError(
                    "Для авто-скорости касания нужны Cy(α касания) > 0 и положительные "
                    "плотность воздуха и площадь крыла"
                )
            v_airspeed = self.touchdown_speed_factor * math.sqrt(2.0 * self.plane_mass_kg * config.G / denom)
            self.plane_touchdown_speed_mps = max(0.0, v_airspeed - self.env_headwind_mps)
