# config.py
# Базовые параметры самолёта и посадочного пробега.
# Пользовательский интерфейс может переопределять любой параметр, оставляя остальные базовыми.

G = 9.81
KGF_TO_NEWTON = 9.80665

# Среда
ENV_HEADWIND_MPS = 0.0

# Боковой ветер:
# Принята ось Y: +Y вправо от оси ВПП.
# "слева"  = ветер ДУЕТ СЛЕВА НАПРАВО, действует на левый борт/левое полукрыло и толкает самолёт вправо (+Y).
# "справа" = ветер ДУЕТ СПРАВА НАЛЕВО, действует на правый борт/правое полукрыло и толкает самолёт влево (-Y).
ENV_CROSSWIND_SPEED_MPS = 0.0
ENV_CROSSWIND_FROM = "слева"  # "слева", "справа", "нет"
ENV_AIR_DENSITY = 1.225
ENV_SPEED_OF_SOUND = 340.0

# Самолёт
PLANE_MASS_KG = 13900.0
PLANE_MAX_LANDING_MASS_KG = 14200.0
PLANE_WING_AREA = 38.06
PLANE_TOUCHDOWN_SPEED_MPS = 80.0
# Скорость касания по умолчанию считается автоматически из условия равенства
# подъёмной силы весу при угле атаки касания (½·ρ·S·V²·Cy = m·g). Снимите флаг,
# чтобы задать скорость касания вручную через PLANE_TOUCHDOWN_SPEED_MPS.
AUTO_TOUCHDOWN_SPEED = True
TOUCHDOWN_SPEED_FACTOR = 1.0  # множитель к скорости касания (1.0 = ровно L = G)

# Торможение шасси
MAIN_BRAKE_SPEED_KMH = 350.0
ROLLING_SPEED_KMH = 300.0
BRAKE_PEDAL_RATE_PER_SECOND = 1.0
BRAKE_ASYMMETRY = 0.0

# Угол атаки: от касания ВПП до пробега
ALPHA_TOUCHDOWN_DEG = 13.0
ALPHA_ROLL_DEG = 1.45
ALPHA_TRANSITION_TIME_S = 3.0

# Режим выдерживания угла атаки (аэродинамическое торможение).
# False (по умолчанию) — прежнее поведение: угол плавно снижается с α касания до
#   α пробега за ALPHA_TRANSITION_TIME_S.
# True — после касания основных стоек угол держится равным α касания (больший
#   Cy/Cx, аэродинамическое торможение), пока не коснётся носовая стойка
#   (NOSE_GEAR_TOUCH_TIME_S), и лишь затем опускается на α пробега.
HOLD_ALPHA_UNTIL_NOSE_TOUCH = False

# Двигатель
ENGINE_THRUST_ENABLED = True
ENGINE_INSTALLATION_ANGLE_DEG = 4 + 8 / 60
ENGINE_THRUST_MACH = [0.0, 0.1, 0.2, 0.3, 0.4]
ENGINE_THRUST_KGF = [-125.0, -50.0, 35.0, 135.0, 235.0]

# Парашют
PLANE_HAS_BRAKE_CHUTE = True
PLANE_BRAKE_CHUTE_AREA = 18.0
PLANE_BRAKE_CHUTE_CD = 0.70
CHUTE_DEPLOY_DELAY_AFTER_NOSE_TOUCH_S = 0.0

# Момент касания носовой стойки
NOSE_GEAR_TOUCH_TIME_S = ALPHA_TRANSITION_TIME_S

# Аэродинамика
AERO_ALPHA_DEG = [0, 2, 4, 6, 8, 10, 12, 14, 16]
AERO_CL = [0.203, 0.363, 0.497, 0.646, 0.783, 0.93, 1.067, 1.191, 1.279]
AERO_CD = [0.0783, 0.0873, 0.0983, 0.1213, 0.1513, 0.2103, 0.2613, 0.3143, 0.5163]

# ВПП: табличные коэффициенты торможения
GROUND_DRY_SPEED = [0, 5, 10, 15, 20, 25, 30, 35, 40]
GROUND_DRY_MU = [0.65, 0.51, 0.45, 0.42, 0.41, 0.39, 0.38, 0.38, 0.38]
GROUND_WET_SPEED = [0, 5, 10, 15, 20, 25, 30, 35, 40]
GROUND_WET_MU = [0.42, 0.34, 0.30, 0.28, 0.27, 0.26, 0.25, 0.25, 0.25]
GROUND_SNOW_SPEED = [0, 5, 10, 15, 20, 25, 30, 35, 40]
GROUND_SNOW_MU = [0.22, 0.17, 0.15, 0.14, 0.14, 0.13, 0.13, 0.13, 0.13]
GROUND_TYPE = "dry"
GROUND_ROLLING_MU_DRY = 0.030
GROUND_ROLLING_MU_WET = 0.020
GROUND_ROLLING_MU_SNOW = 0.015

# Геометрия шасси / центровка
# Система координат:
# X = 0 в носу самолёта, X направлена назад к хвосту;
# Z = 0 на уровне ВПП, Z направлена вверх.
GEAR_HALF_TRACK_M = 1.545

# Абсолютные координаты, м. Значения переведены из миллиметров.
USE_ABSOLUTE_GEOMETRY = True
X_CG_M = 10.380                 # положение Ц.М. от носа, соответствует примерно 29.5% САХ
X_MAC_LE_M = 9.267              # начало САХ от носа
X_NOSE_CONTACT_M = 7.203        # точка касания носовой опоры с ВПП от носа
X_MAIN_CONTACT_M = 10.847       # точка касания основных опор с ВПП от носа
MAC_LENGTH_M = 3.768            # длина САХ, м

# Высоты от ВПП при необжатых амортизаторах и пневматиках, м.
Z_MAC_UNCOMPRESSED_M = 1.974
Z_THRUST_AXIS_UNCOMPRESSED_M = 1.763
GEAR_FULL_COMPRESSION_M = 0.431

# Производные параметры для старой расчётной схемы.
# При USE_ABSOLUTE_GEOMETRY=True они автоматически пересчитываются и в интерфейсе тоже.
X_NOSE_GEAR_M = X_CG_M - X_NOSE_CONTACT_M
X_MAIN_GEAR_M = X_MAIN_CONTACT_M - X_CG_M
CG_HEIGHT_MAX_M = Z_MAC_UNCOMPRESSED_M
CG_HEIGHT_MIN_M = Z_MAC_UNCOMPRESSED_M - GEAR_FULL_COMPRESSION_M

# Моменты
H_THRUST_M = Z_THRUST_AXIS_UNCOMPRESSED_M - Z_MAC_UNCOMPRESSED_M
BA_M = MAC_LENGTH_M
MZ_COEFF = -0.05

# Подъёмная сила НЕ ограничивается искусственно: если Yаэр > G, суммарная
# реакция стоек становится нулевой, а таблица показывает "нет реакции".

# Боковой перенос нагрузки между основными стойками.
# Боковая сила, приложенная выше ВПП, создаёт кренящий момент и перераспределяет
# нагрузки между левой и правой основной стойкой.
LATERAL_LOAD_TRANSFER_ENABLED = True

# Вертикальное оперение и путевое управление
VTAIL_AREA_M2 = 10.1
RUDDER_AREA_M2 = 1.25
RUDDER_MAX_DEFLECTION_DEG = 25.0
VTAIL_MAC_M = 2.209
X_VTAIL_MAC_M = 13.306
Z_VTAIL_MAC_M = 3.768
VTAIL_X_IS_AERODYNAMIC_CENTER = True
VTAIL_CY_BETA_PER_RAD = 1.75
RUDDER_CY_DELTA_PER_RAD = 1.10

# Боковое движение по ВПП / управление курсом
LATERAL_CONTROL_ENABLED = True
AIRCRAFT_SIDE_AREA_M2 = 18.0
CROSSWIND_SIDE_FORCE_COEFF = 0.85
I_ZZ_KGM2 = 240000.0
ENGINE_HALF_SPACING_M = 1.65
LEFT_ENGINE_THRUST_FACTOR = 1.0
RIGHT_ENGINE_THRUST_FACTOR = 1.0
NOSE_WHEEL_STEERING_ENABLED = True
NOSE_WHEEL_MAX_ANGLE_DEG = 7.0
NOSE_WHEEL_CONTROL_SPEED_KMH = 220.0
NOSE_WHEEL_LATERAL_MU = 0.45
MAIN_GEAR_LATERAL_MU = 0.35
# Пиковое сцепление шины относительно рабочего тормозного μ для круга сцепления.
# Тормоз работает на μ из таблицы покрытия, а полный запас шины немного больше,
# поэтому при полном торможении на боковое держание остаётся доля
# sqrt(1 - (1/TIRE_PEAK_GRIP_FACTOR)^2) бокового сцепления (а не ноль).
TIRE_PEAK_GRIP_FACTOR = 1.25
DIRECTIONAL_CONTROLLER_ENABLED = True
# Режим управления направлением:
# auto   - автоматическое парирование бокового ухода;
# manual - постоянные ручные команды;
# off    - органы управления удерживаются около нуля.
DIRECTIONAL_CONTROL_MODE = "auto"
MANUAL_RUDDER_DEG = 0.0
MANUAL_NOSE_WHEEL_DEG = 0.0

# Расчёт Beta и ограничение малоскоростного участка.
BETA_VALID_MIN_SPEED_MPS = 25.0
BETA_FORCE_LIMIT_DEG = 18.0

# Скоростное смешивание органов управления.
RUDDER_FULL_AUTHORITY_SPEED_KMH = 180.0
RUDDER_ZERO_AUTHORITY_SPEED_KMH = 65.0
NOSE_WHEEL_FULL_AUTHORITY_SPEED_KMH = 80.0

# Настройки регулятора. Знаки заданы в core/lateral_control.py.
CTRL_Y_GAIN = 0.38
CTRL_VY_GAIN = 0.95
CTRL_HEADING_GAIN = 1.55
CTRL_YAW_RATE_GAIN = 4.80
CTRL_BETA_GAIN = 0.55
RUDDER_RATE_LIMIT_DEG_S = 28.0
NOSE_WHEEL_RATE_LIMIT_DEG_S = 16.0

# Дополнительные физические ограничения.
USE_TIRE_FRICTION_ELLIPSE = True

# Дополнительное линейное демпфирование отключено по умолчанию.
# В реальности демпфирование создаётся аэродинамикой, шинами, приводами и управлением,
# а не отдельной магической силой. Эти два коэффициента оставлены только как
# исследовательская настройка для проверки устойчивости модели.
YAW_RATE_DAMPING_NM_PER_RAD_S = 0.0
SIDE_VELOCITY_DAMPING_N_PER_MPS = 0.0

# Расчёт
TIME_STEP_S = 0.1
MIN_STOP_SPEED_MPS = 0.1

# Модель переноса нагрузки от торможения
BRAKE_MOMENT_TRANSFER_ENABLED = True
LOAD_TRANSFER_ITERATIONS = 8
BRAKE_LOW_SPEED_TAPER_ENABLED = False
BRAKE_LOW_SPEED_TAPER_START_KMH = 25.0
BRAKE_LOW_SPEED_TAPER_END_KMH = 0.0
BRAKE_LOW_SPEED_TAPER_POWER = 1.0
FINAL_STATIC_STOP_POINT_ENABLED = True
