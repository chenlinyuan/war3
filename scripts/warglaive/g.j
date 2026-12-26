
    boolean WGL_ITEM_ACTIVE = false
    boolean WGL_USE_EQUIPMENT_SLOTS = true
    boolean WGL_INITED = false
    boolean WGL_APPLYING_JUDGMENT_DAMAGE = false
    boolean WGL_ROUTE_DEBUG = false
    string WGL_ROUTE_LOG_FILE = "ALAS-WarglaiveRouteLog.txt"
    integer WGL_ROUTE_LOG_SIZE = 256
    integer WGL_ROUTE_LOG_COUNT = 0
    integer WGL_ROUTE_LOG_SEQ = 0
    string array WGL_ROUTE_LOG_LINES
    timer WGL_ROUTE_LOG_TIMER = null
    real WGL_ROUTE_LOG_FLUSH_DELAY = 0.75
    string WGL_EXCEPTION_LOG_FILE = "ALAS-WarglaiveExceptionLog.txt"
    integer WGL_EXCEPTION_LOG_SIZE = 64
    integer WGL_EXCEPTION_LOG_COUNT = 0
    integer WGL_EXCEPTION_LOG_SEQ = 0
    string array WGL_EXCEPTION_LOG_LINES
    string WGL_DAMAGE_LOG_FILE = "ALAS-WarglaiveDamageLog.txt"
    integer WGL_DAMAGE_LOG_SIZE = 512
    integer WGL_DAMAGE_LOG_COUNT = 0
    integer WGL_DAMAGE_LOG_SEQ = 0
    string array WGL_DAMAGE_LOG_LINES
    timer WGL_DAMAGE_LOG_TIMER = null
    real WGL_DAMAGE_LOG_FLUSH_DELAY = 0.75
    trigger WGL_CAST_TRIGGER = null
    trigger WGL_ORDER_TRIGGER = null
    trigger WGL_IMMEDIATE_ORDER_TRIGGER = null
    trigger WGL_GROWTH_TRIGGER = null
    trigger WGL_LEVEL_TRIGGER = null
    trigger WGL_JUDGMENT_TRIGGER = null
    trigger WGL_COMMAND_TRIGGER = null
    trigger WGL_TREE_COMMAND_TRIGGER = null
    trigger WGL_PHANTOM_COMMAND_TRIGGER = null
    trigger WGL_CONFIG_COMMAND_TRIGGER = null
    trigger WGL_CONFIG_TRIGGER = null
    hashtable WGL_FX_HT = null
    hashtable WGL_CHARGE_HT = null
    hashtable WGL_CASTER_HT = null
    hashtable WGL_DUMMY_HT = null
    hashtable WGL_STACK_HT = null
    hashtable WGL_STACK_TIMER_HT = null
    hashtable WGL_COOLDOWN_HT = null
    hashtable WGL_SKILL_GRANT_HT = null
    hashtable WGL_GROWTH_HT = null
    hashtable WGL_DEFERRED_HT = null
    hashtable WGL_PLAN_HT = null
    hashtable WGL_AGILITY_BUFF_HT = null
    hashtable WGL_ORDER_GUARD_HT = null
    hashtable WGL_JUDGMENT_HT = null
    hashtable WGL_JUDGMENT_CAST_HT = null
    hashtable WGL_CAST_REGISTER_HT = null
    timer WGL_COOLDOWN_CLOCK = null
    integer WGL_GROWTH_CHANCE_PERCENT = 2
    real WGL_GROWTH_ATTACK_GUARD = 0.12
    real WGL_CHARGE_BASE_DISTANCE = 200.0
    real WGL_CHARGE_AGI_MULT = 10.0
    real WGL_CHARGE_MAX_DISTANCE = 3000.0
    real WGL_CHARGE_PLANNING_DISTANCE = 1200.0
    real WGL_CHARGE_MIN_DISTANCE = 600.0
    real WGL_CHARGE_STEP = 20.0
    real WGL_CHARGE_INTERVAL = 0.02
    real WGL_CHARGE_PREFLIGHT_STEP = 50.0
    integer WGL_CHARGE_EFFECT_TICK_INTERVAL = 3
    real WGL_CHARGE_WALK_TIME_SCALE = 2.0
    real WGL_CHARGE_RADIUS = 150.0
    real WGL_HUNTING_STEP = 50.0
    real WGL_HUNTING_INTERVAL = 0.05
    real WGL_HUNTING_MAX_RADIUS = 160.0
    real WGL_HUNTING_MIN_RADIUS = 80.0
    real WGL_HUNTING_RADIUS_STEP = 20.0
    real WGL_HUNTING_CONTACT_SCAN_RADIUS = 320.0
    real WGL_HUNTING_CONTACT_PADDING = 8.0
    integer WGL_CHARGE_MANA_COST = 70
    integer WGL_SEALED_CHARGE_MANA_COST = 60
    real WGL_BUILDING_SCAN_RADIUS = 384.0
    integer WGL_BUILDING_GRID_MAX_CELLS = 60000
    integer WGL_BUILDING_FOOTPRINT_MAX_HEIGHT = 20
    integer WGL_BUILDING_FOOTPRINT_PATTERN_COUNT = 0
    integer array WGL_BUILDING_FOOTPRINT_WIDTH
    integer array WGL_BUILDING_FOOTPRINT_HEIGHT
    integer array WGL_BUILDING_FOOTPRINT_ROWS
    integer array WGL_BUILDING_BIT_VALUES
    hashtable WGL_BUILDING_FOOTPRINT_HT = null
    boolean WGL_BUILDING_BLOCK_ACTIVE = false
    integer WGL_BUILDING_GRID_STAMP = 0
    integer WGL_BUILDING_GRID_MIN_X = 0
    integer WGL_BUILDING_GRID_MIN_Y = 0
    integer WGL_BUILDING_GRID_WIDTH = 0
    integer WGL_BUILDING_GRID_HEIGHT = 0
    integer array WGL_BUILDING_BLOCK_GRID
    real WGL_CHARGE_COOLDOWN = 16.0
    real WGL_CHARGE_PLAN_WATCHDOG_DELAY = 1.00
    real WGL_CHARGE_PLAN_SOFT_DEADLINE = 0.45
    real WGL_CHARGE_PLAN_MID_DEADLINE = 0.70
    real WGL_CHARGE_RUNTIME_WATCHDOG_MARGIN = 1.0
    integer WGL_TERRAIN_MODE_STOP = 0
    integer WGL_TERRAIN_MODE_THROUGH = 1
    integer WGL_TERRAIN_MODE_ROUTE = 2
    integer WGL_CHARGE_STATE_NONE = 0
    integer WGL_CHARGE_STATE_CASTING = 1
    integer WGL_CHARGE_STATE_CHARGING = 2
    integer WGL_INTERNAL_ORDER_GUARD_UNIT = 0
    integer WGL_MAX_PLAYERS = 24
    integer array WGL_TERRAIN_MODES
    boolean array WGL_TREE_BREAKING
    boolean array WGL_PHANTOM_ENABLED
    boolean array WGL_STOP_AT_TARGET
    integer array WGL_PERF_MODES
    dialog array WGL_CONFIG_DIALOG
    button array WGL_CONFIG_BTN_MODE
    button array WGL_CONFIG_BTN_TREE
    button array WGL_CONFIG_BTN_PHANTOM
    button array WGL_CONFIG_BTN_STOP_TARGET
    button array WGL_CONFIG_BTN_PERF
    button array WGL_CONFIG_BTN_CONFIRM
    integer array WGL_CONFIG_MODE_TEMP
    boolean array WGL_CONFIG_TREE_TEMP
    boolean array WGL_CONFIG_PHANTOM_TEMP
    boolean array WGL_CONFIG_STOP_TARGET_TEMP
    integer array WGL_CONFIG_PERF_TEMP
    boolean WGL_TREE_BLOCK_ACTIVE = false
    real WGL_TREE_PATH_RADIUS = 64.0
    real WGL_TREE_SCAN_TILE = 1024.0
    integer WGL_TREE_GRID_MAX_CELLS = 8000
    integer WGL_TREE_GRID_STAMP = 0
    integer WGL_TREE_GRID_MIN_X = 0
    integer WGL_TREE_GRID_MIN_Y = 0
    integer WGL_TREE_GRID_WIDTH = 0
    integer WGL_TREE_GRID_HEIGHT = 0
    integer array WGL_TREE_BLOCK_GRID
    integer WGL_TREE_BLOCK_CELLS = 0
    real WGL_TREE_LOAD_CLEARANCE = 0.0
    real WGL_ROUTE_TANGENT_LOOKBACK = 96.0
    integer WGL_PATH_CELL_SIZE = 32
    integer WGL_PATH_BOUND_MARGIN = 8
    integer WGL_PATH_RETRY_BOUND_MARGIN = 16
    integer WGL_PATH_RETRY2_BOUND_MARGIN = 32
    integer WGL_PATH_GOAL_SNAP_CELLS = 8
    integer WGL_PATH_RETRY_GOAL_SNAP_CELLS = 16
    integer WGL_PATH_FALLBACK_GOAL_CELLS = 16
    integer WGL_PATH_FALLBACK_EARLY_NODES = 384
    integer WGL_PATH_RETRY_FALLBACK_EARLY_NODES = 768
    real WGL_PATH_FALLBACK_EARLY_DISTANCE = 128.0
    real WGL_PATH_PARTIAL_MIN_GAIN = 64.0
    real WGL_PATH_PARTIAL_EXTEND_MIN_GAIN = 96.0
    real WGL_PATH_PARTIAL_EXTEND_RATIO = 0.70
    real WGL_PATH_PARTIAL_EXTEND_NEXT_GAIN = 64.0
    integer WGL_PATH_MAX_NODES = 1024
    integer WGL_PATH_RETRY_MAX_NODES = 2048
    integer WGL_PATH_RETRY2_MAX_NODES = 4096
    integer WGL_PATH_FRONTIER_MAX_NODES = 256
    integer WGL_ROUTE_FRONTIER_MAX_PASSES = 4
    real WGL_ROUTE_DIRECTION_LATERAL_RATIO = 2.0
    real WGL_ROUTE_FRONTIER_MIN_PROGRESS = 8.0
    integer WGL_ROUTE_PLAN_NODE_BUDGET = 8192
    integer WGL_ROUTE_PLAN_NODES_LEFT = 0
    integer WGL_PATH_SLICE_NODES = 48
    integer WGL_PATH_INIT_SLICE_CELLS = 256
    integer WGL_PERF_MODE_AUTO = 0
    integer WGL_PERF_MODE_LOW = 1
    integer WGL_PERF_MODE_DEFAULT = 2
    integer WGL_PERF_MODE_HIGH = 3
    integer WGL_PERF_MODE_ULTRA = 4
    integer WGL_DEFAULT_PERF_MODE = WGL_PERF_MODE_HIGH
    integer WGL_PERF_LEVEL_LOW = 0
    integer WGL_PERF_LEVEL_DEFAULT = 1
    integer WGL_PERF_LEVEL_HIGH = 2
    integer WGL_PERF_LEVEL_ULTRA = 3
    integer WGL_PERF_LOW_SLICE_NODES = 32
    integer WGL_PERF_LOW_INIT_CELLS = 128
    integer WGL_PERF_DEFAULT_SLICE_NODES = 48
    integer WGL_PERF_DEFAULT_INIT_CELLS = 256
    integer WGL_PERF_HIGH_SLICE_NODES = 54
    integer WGL_PERF_ULTRA_SLICE_NODES = 72
    integer WGL_PERF_HIGH_INIT_CELLS = 256
    integer WGL_PERF_ACTIVE_SLICE_NODES = 32
    integer WGL_PERF_ACTIVE_INIT_CELLS = 128
    integer WGL_PERF_EFFECTIVE_LEVEL = 0
    integer WGL_PERF_JOB_LEVEL = WGL_PERF_LEVEL_LOW
    integer WGL_PERF_JOB_SLOW_TICKS = 0
    integer WGL_PERF_JOB_SAMPLES = 0
    integer WGL_PERF_STABLE_JOBS = 0
    real WGL_PERF_SLOW_TICK_THRESHOLD = 0.022
    real WGL_PERF_CHANGE_COOLDOWN = 30.0
    real WGL_PERF_LAST_CHANGE_TIME = -999.0
    real WGL_PERF_LAST_TICK_TIME = 0.0
    boolean WGL_PERF_JOB_AUTO = false
    boolean WGL_PERF_PREVIOUS_TICK_WORKED = false
    integer WGL_EDGE_CONTINUATION_MAX_LEGS = 8
    real WGL_EDGE_CONTINUATION_LEG_LENGTH = 128.0
    real WGL_EDGE_CONTINUATION_MIN_LEG = 16.0
    real WGL_EDGE_CONTINUATION_CLEARANCE = 12.0
    real WGL_ROUTE_JOB_INTERVAL = 0.01
    integer WGL_ROUTE_JOB_QUEUE_MAX = 64
    integer WGL_ROUTE_JOB_QUEUE_COUNT = 0
    timer array WGL_ROUTE_JOB_QUEUE
    timer WGL_ROUTE_JOB_TIMER = null
    boolean WGL_ROUTE_JOB_SCHEDULED = false
    timer WGL_ROUTE_ACTIVE_JOB = null
    integer WGL_ROUTE_JOB_PHASE = 0
    integer WGL_ASTAR_STATUS = 0
    integer WGL_ASTAR_EXPLORED = 0
    integer WGL_ASTAR_MAX_NODES = 0
    integer WGL_ASTAR_START_NODE = -1
    integer WGL_ASTAR_GOAL_NODE = -1
    integer WGL_ASTAR_START_GRID_X = 0
    integer WGL_ASTAR_START_GRID_Y = 0
    integer WGL_ASTAR_GOAL_GRID_X = 0
    integer WGL_ASTAR_GOAL_GRID_Y = 0
    integer WGL_ASTAR_OUTER_MIN_X = 0
    integer WGL_ASTAR_OUTER_MAX_X = 0
    integer WGL_ASTAR_OUTER_MIN_Y = 0
    integer WGL_ASTAR_OUTER_MAX_Y = 0
    integer WGL_ASTAR_BOUND_MIN_X = 0
    integer WGL_ASTAR_BOUND_MAX_X = 0
    integer WGL_ASTAR_BOUND_MIN_Y = 0
    integer WGL_ASTAR_BOUND_MAX_Y = 0
    integer WGL_ASTAR_CURRENT_MARGIN = 0
    integer WGL_ASTAR_OUTER_MARGIN = 0
    integer WGL_ASTAR_EXPANSION_COUNT = 0
    integer WGL_ASTAR_SNAP_RADIUS = 0
    integer WGL_ASTAR_REQUEST_SNAP_RADIUS = 0
    integer WGL_ASTAR_CLICK_GRID_X = 0
    integer WGL_ASTAR_CLICK_GRID_Y = 0
    integer WGL_ASTAR_CLICK_LAYER = 0
    integer WGL_ASTAR_FALLBACK_NODE = -1
    integer WGL_ASTAR_PARTIAL_NODE = -1
    real WGL_ASTAR_CLICK_X = 0.0
    real WGL_ASTAR_CLICK_Y = 0.0
    real WGL_ASTAR_FALLBACK_DISTANCE = 999999999.0
    real WGL_ASTAR_PARTIAL_DISTANCE_SQ = 999999999.0
    real WGL_ASTAR_START_CLICK_DISTANCE = 0.0
    real WGL_PLAN_BEST_PARTIAL_GAIN = 0.0
    boolean WGL_ASTAR_TARGET_BLOCKED = false
    real WGL_ASTAR_START_X = 0.0
    real WGL_ASTAR_START_Y = 0.0
    real WGL_ASTAR_TARGET_X = 0.0
    real WGL_ASTAR_TARGET_Y = 0.0
    real WGL_PLAN_START_X = 0.0
    real WGL_PLAN_START_Y = 0.0
    real WGL_PLAN_TARGET_X = 0.0
    real WGL_PLAN_TARGET_Y = 0.0
    real WGL_PLAN_CLICK_X = 0.0
    real WGL_PLAN_CLICK_Y = 0.0
    real WGL_PLAN_CHARGE_DISTANCE = 0.0
    real WGL_PLAN_PLANNING_DISTANCE = 0.0
    real WGL_PLAN_CLICK_DISTANCE = 0.0
    real WGL_PLAN_ANGLE = 0.0
    real WGL_PLAN_EXIT_ANGLE = 0.0
    real WGL_PLAN_DIRECTION_X = 0.0
    real WGL_PLAN_DIRECTION_Y = 0.0
    boolean WGL_PLAN_CLICK_BLOCKED = false
    real WGL_PLAN_INITIAL_FACING = 0.0
    real WGL_PLAN_START_TIME = 0.0
    real WGL_PLAN_ELAPSED = 0.0
    integer WGL_PLAN_OWNER = 0
    integer WGL_PLAN_SEARCH_RESULT = 0
    integer WGL_PLAN_PATH_COUNT = 0
    real WGL_PLAN_PATH_LENGTH = 0.0
    boolean WGL_PLAN_PATH_TO_TARGET = false
    boolean WGL_PLAN_PASSED_TARGET = false
    integer WGL_PATH_MAX_CELLS = 8000
    integer WGL_PATH_HEAP_CAP = 8192
    integer WGL_PATH_MIN_X = 0
    integer WGL_PATH_MIN_Y = 0
    integer WGL_PATH_WIDTH = 0
    integer WGL_PATH_HEIGHT = 0
    integer WGL_PATH_GOAL_X = 0
    integer WGL_PATH_GOAL_Y = 0
    integer WGL_PATH_HEAP_SIZE = 0
    integer WGL_PATH_WAYPOINT_COUNT = 0
    integer WGL_PATH_FAILURE = 0
    integer WGL_PATH_EXPLORED = 0
    real WGL_PATH_LENGTH = 0.0
    integer array WGL_PATH_G
    integer array WGL_PATH_PARENT
    integer array WGL_PATH_STATE
    integer array WGL_PATH_PASSABLE
    integer array WGL_PATH_STAMP
    integer WGL_PATH_SEARCH_STAMP = 0
    integer array WGL_PATH_HEAP_NODE
    integer array WGL_PATH_HEAP_F
    integer array WGL_PATH_RESULT_X
    integer array WGL_PATH_RESULT_Y
    integer array WGL_PATH_COMP_X
    integer array WGL_PATH_COMP_Y
    integer array WGL_PATH_DIR_X
    integer array WGL_PATH_DIR_Y
    integer array WGL_PATH_DIR_COST
    real array WGL_PATH_WAYPOINT_X
    real array WGL_PATH_WAYPOINT_Y
    integer WGL_ROUTE_PATH_COUNT = 0
    real WGL_ROUTE_PATH_LENGTH = 0.0
    real array WGL_ROUTE_PATH_X
    real array WGL_ROUTE_PATH_Y
    boolean WGL_ROUTE_PASSED_TARGET = false
    integer WGL_ROUTE_STAGE1_FAILURE = 0
    integer WGL_ROUTE_STAGE1_EXPLORED = 0
    integer WGL_ROUTE_STAGE1_MAX_NODES = 0
    integer WGL_ROUTE_STAGE1_MARGIN = 0
    integer WGL_ROUTE_STAGE1_MIN_X = 0
    integer WGL_ROUTE_STAGE1_MIN_Y = 0
    integer WGL_ROUTE_STAGE1_WIDTH = 0
    integer WGL_ROUTE_STAGE1_HEIGHT = 0
    integer WGL_ROUTE_STAGE1_EXPANSIONS = 0
    integer WGL_ROUTE_CONTINUATION_MODE = 0
    integer WGL_ROUTE_CONTINUATION_PARTIAL = 8
    real WGL_ROUTE_REMAINING_AFTER_B = 0.0
    integer WGL_SEALED_CHARGE_ABILITY = 'A190'
    integer WGL_SEALED_STUN_ABILITY = 'A192'
    integer WGL_SEALED_AGILITY_ABILITY = 'A183'
    real WGL_SEALED_CHARGE_BASE_DISTANCE = 400.0
    real WGL_SEALED_CHARGE_AGI_MULT = 5.0
    real WGL_SEALED_CHARGE_MAX_DISTANCE = 800.0
    real WGL_SEALED_CHARGE_DAMAGE_MULT = 1.5
    real WGL_SEALED_CHARGE_COOLDOWN = 20.0
    integer WGL_STUN_DUMMY_TYPE = 'n100'
    integer WGL_CHARGE_STUN_ABILITY = 'A11A'
    real WGL_TREE_CLEAR_RADIUS = 128.0
    real WGL_TRAIL_BACK_DISTANCE = 55.0
    real WGL_STACK_DURATION = 7.0
    integer WGL_STACK_MAX = 20
    real WGL_JUDGMENT_BASE_DAMAGE = 100.0
    real WGL_JUDGMENT_AGI_MULT = 1.0
    real WGL_JUDGMENT_DAMAGE_WINDOW = 1.0
    real WGL_JUDGMENT_PATH_LENGTH = 900.0
    real WGL_JUDGMENT_PATH_RADIUS = 300.0
    timer WGL_FADE_TIMER = null
    boolean WGL_FADE_RUNNING = false
    group WGL_CHARGE_CANDIDATE_GROUP = null
    rect WGL_BREAK_TREE_AREA = null
    boolexpr WGL_BREAK_TREE_FILTER = null
    unit array WGL_TRAIL_UNITS
    integer array WGL_TRAIL_ALPHA
    real WGL_SEG_X1 = 0.0
    real WGL_SEG_Y1 = 0.0
    real WGL_SEG_X2 = 0.0
    real WGL_SEG_Y2 = 0.0
