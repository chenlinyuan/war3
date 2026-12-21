
    boolean WGL_ITEM_ACTIVE = false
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
    trigger WGL_CAST_TRIGGER = null
    trigger WGL_ORDER_TRIGGER = null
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
    hashtable WGL_GROWTH_HT = null
    hashtable WGL_DEFERRED_HT = null
    hashtable WGL_PLAN_HT = null
    hashtable WGL_JUDGMENT_HT = null
    hashtable WGL_JUDGMENT_CAST_HT = null
    hashtable WGL_CAST_REGISTER_HT = null
    timer WGL_COOLDOWN_CLOCK = null
    integer WGL_GROWTH_CHANCE_PERCENT = 2
    real WGL_GROWTH_ATTACK_GUARD = 0.12
    real WGL_CHARGE_BASE_DISTANCE = 200.0
    real WGL_CHARGE_AGI_MULT = 10.0
    real WGL_CHARGE_MAX_DISTANCE = 1200.0
    real WGL_CHARGE_PLANNING_DISTANCE = 1200.0
    real WGL_CHARGE_MIN_DISTANCE = 600.0
    real WGL_CHARGE_CAST_WINDOW = 1.17
    real WGL_CHARGE_MIN_CAST_TIME = 0.30
    real WGL_CHARGE_STEP = 50.0
    real WGL_CHARGE_INTERVAL = 0.05
    real WGL_CHARGE_RADIUS = 150.0
    integer WGL_CHARGE_MANA_COST = 70
    integer WGL_SEALED_CHARGE_MANA_COST = 60
    real WGL_STRUCTURE_SCAN_RADIUS = 256.0
    integer WGL_STRUCTURE_MAX_COUNT = 256
    integer WGL_STRUCTURE_COUNT = 0
    unit array WGL_STRUCTURE_UNITS
    real array WGL_STRUCTURE_X
    real array WGL_STRUCTURE_Y
    real array WGL_STRUCTURE_RADIUS
    real WGL_CHARGE_COOLDOWN = 16.0
    real WGL_CHARGE_PLAN_WATCHDOG_DELAY = 0.50
    real WGL_CHARGE_RUNTIME_WATCHDOG_MARGIN = 1.0
    integer WGL_TERRAIN_MODE_STOP = 0
    integer WGL_TERRAIN_MODE_THROUGH = 1
    integer WGL_TERRAIN_MODE_ROUTE = 2
    integer WGL_MAX_PLAYERS = 24
    integer array WGL_TERRAIN_MODES
    boolean array WGL_TREE_BREAKING
    boolean array WGL_PHANTOM_ENABLED
    dialog array WGL_CONFIG_DIALOG
    button array WGL_CONFIG_BTN_MODE
    button array WGL_CONFIG_BTN_TREE
    button array WGL_CONFIG_BTN_PHANTOM
    button array WGL_CONFIG_BTN_CONFIRM
    integer array WGL_CONFIG_MODE_TEMP
    boolean array WGL_CONFIG_TREE_TEMP
    boolean array WGL_CONFIG_PHANTOM_TEMP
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
    integer WGL_PATH_MAX_NODES = 512
    integer WGL_PATH_RETRY_MAX_NODES = 768
    integer WGL_PATH_FRONTIER_MAX_NODES = 256
    integer WGL_ROUTE_PLAN_NODE_BUDGET = 896
    integer WGL_ROUTE_PLAN_NODES_LEFT = 0
    integer WGL_ROUTE_FRONTIER_MAX_PASSES = 4
    real WGL_ROUTE_DIRECTION_LATERAL_RATIO = 2.0
    integer WGL_LOCAL_DIRECTION_COUNT = 11
    integer WGL_LOCAL_MAX_LEGS = 3
    real WGL_LOCAL_STEP = 16.0
    integer WGL_B2_MAX_RINGS = 4
    integer WGL_B2_HARD_MAX_RINGS = 16
    integer WGL_B2_MAX_ATTEMPTS = 2
    real WGL_B2_X = 0.0
    real WGL_B2_Y = 0.0
    real WGL_B2_SHIFT = 0.0
    integer WGL_B2_RING = 0
    integer WGL_B2_BEST_COUNT = 0
    real WGL_B2_BEST_LENGTH = 0.0
    integer WGL_B2_BEST_MIN_X = 0
    integer WGL_B2_BEST_MIN_Y = 0
    integer WGL_B2_BEST_WIDTH = 0
    integer WGL_B2_BEST_HEIGHT = 0
    integer WGL_B2_BEST_EXPLORED = 0
    real array WGL_B2_PATH_X
    real array WGL_B2_PATH_Y
    integer WGL_PATH_MAX_CELLS = 8000
    integer WGL_PATH_HEAP_CAP = 4096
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
    integer WGL_ROUTE_STAGE1_RETRY = 0
    integer WGL_ROUTE_CONTINUATION_MODE = 0
    real WGL_ROUTE_REMAINING_AFTER_B = 0.0
    integer WGL_SEALED_CHARGE_ABILITY = 'A190'
    integer WGL_SEALED_STUN_ABILITY = 'A192'
    integer WGL_SEALED_AGILITY_ABILITY = 'A183'
    real WGL_SEALED_CHARGE_BASE_DISTANCE = 400.0
    real WGL_SEALED_CHARGE_AGI_MULT = 4.0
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
    unit array WGL_TRAIL_UNITS
    integer array WGL_TRAIL_ALPHA
    real WGL_SEG_X1 = 0.0
    real WGL_SEG_Y1 = 0.0
    real WGL_SEG_X2 = 0.0
    real WGL_SEG_Y2 = 0.0
