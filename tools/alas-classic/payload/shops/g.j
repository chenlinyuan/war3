// ALAS_CLASSIC_SHOPS_V1
boolean ACS_INITED = false
boolean ACS_FORMULA_QUEST_CREATED = false
trigger ACS_USE_TRIGGER = null
trigger ACS_SPELL_TRIGGER = null
hashtable ACS_STATE_TABLE = null

integer ACS_STONE_ITEM_ID = 'I10F'
integer ACS_WORKSHOP_CORE_ITEM_ID = 'I1FA'
integer ACS_WORKSHOP_MENU_OPEN_ABILITY_ID = 'A1FA'
integer ACS_WORKSHOP_PLANNER_UNIT_ID = 'hBF0'

string ACS_FORMULA_TITLE = "四翼合成公式"
string ACS_FORMULA_DESCRIPTION = "ACS_FORMULA_DESCRIPTION"
string ACS_FORMULA_ICON = "ReplaceableTextures\\CommandButtons\\BTNManual2.blp"

integer ACS_RECIPE_COUNT = 0
integer array ACS_RECIPE_PRIORITY
integer array ACS_RECIPE_INPUT_TOTAL
integer array ACS_RECIPE_ING_COUNT
integer array ACS_RECIPE_ING_ID
integer array ACS_RECIPE_ING_NEED
integer array ACS_RECIPE_RESULT_ID
integer array ACS_RECIPE_RESULT_COUNT
integer array ACS_RECIPE_UNIQUE
string array ACS_RECIPE_ID
string array ACS_RECIPE_LABEL

integer ACS_CONSUME_COUNT = 0
item array ACS_CONSUME_ITEMS
integer array ACS_CONSUME_IDS
integer ACS_CREATED_COUNT = 0
item array ACS_CREATED_ITEMS

string ACS_MSG_NO_RECIPES = "|cffffcc00[秘石]|r 当前没有可用配方。"
string ACS_MSG_CHANGED = "|cffffcc00[秘石]|r 材料状态已变化，请再试一次。"
string ACS_MSG_SUCCESS = "|cff32cd32[秘石]|r 秘石轻鸣，合成成功："
string ACS_MSG_WING_SUCCESS = "|cffffcc00[秘石]|r 赫拉迪克方块虚影一闪，「"
string ACS_MSG_FAILED = "|cffff4444[秘石]|r 合成失败，材料已恢复或放回脚下。"
string ACS_MSG_NO_MATCH = "|cffffcc00[秘石]|r 没有可用配方。"
