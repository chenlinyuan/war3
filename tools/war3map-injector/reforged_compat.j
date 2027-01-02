// Minimal Reforged stubs used only by the classic pjass syntax check.
type framehandle extends handle
type originframetype extends handle
type framepointtype extends handle
type frameeventtype extends handle
type textaligntype extends handle
constant native ConvertUnitRealField takes integer i returns integer
constant native ConvertAbilityStringLevelField takes integer i returns integer
constant native ConvertAbilityIntegerField takes integer i returns integer
constant native ConvertAbilityStringField takes integer i returns integer
constant native ConvertAbilityBooleanField takes integer i returns integer
constant native ConvertOriginFrameType takes integer i returns originframetype
constant native ConvertFramePointType takes integer i returns framepointtype
constant native ConvertFrameEventType takes integer i returns frameeventtype
constant native ConvertTextAlignType takes integer i returns textaligntype

globals
    constant playerunitevent EVENT_PLAYER_UNIT_DAMAGED = ConvertPlayerUnitEvent(308)
    constant integer UNIT_IF_DEFENSE_TYPE = 0
    constant integer UNIT_RF_SCALING_VALUE = ConvertUnitRealField('usca')
    constant integer UNIT_WEAPON_IF_ATTACK_ATTACK_TYPE = 0
    constant integer UNIT_WEAPON_IF_ATTACK_TARGETS_ALLOWED = 1
    constant integer UNIT_WEAPON_IF_ATTACK_AREA_OF_EFFECT_TARGETS = 2
    constant integer UNIT_WEAPON_RF_ATTACK_RANGE = 2
    constant integer UNIT_WEAPON_RF_ATTACK_PROJECTILE_SPEED = 3
    constant integer UNIT_WEAPON_RF_ATTACK_BASE_COOLDOWN = 4
    constant integer UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_FULL_DAMAGE = 4
    constant integer UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_MEDIUM_DAMAGE = 5
    constant integer UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_SMALL_DAMAGE = 6
    constant integer UNIT_WEAPON_RF_ATTACK_DAMAGE_FACTOR_MEDIUM = 7
    constant integer UNIT_WEAPON_RF_ATTACK_DAMAGE_FACTOR_SMALL = 8
    constant integer UNIT_WEAPON_SF_ATTACK_PROJECTILE_ART = 4
    constant integer UNIT_WEAPON_BF_ATTACKS_ENABLED = 5
    constant integer UNIT_WEAPON_BF_ATTACK_SHOW_UI = 6
    constant integer ABILITY_SLF_MISSILE_ART = ConvertAbilityStringLevelField('amat')
    constant integer ABILITY_IF_MISSILE_SPEED = ConvertAbilityIntegerField('amsp')
    constant integer ABILITY_ILF_LUMBER_CAPACITY = 2
    constant integer ABILITY_ILF_GOLD_CAPACITY = 3
    constant integer ABILITY_RLF_CAST_RANGE = 0
    constant originframetype ORIGIN_FRAME_GAME_UI = ConvertOriginFrameType(0)
    constant originframetype ORIGIN_FRAME_COMMAND_BUTTON = ConvertOriginFrameType(1)
    constant originframetype ORIGIN_FRAME_PORTRAIT = ConvertOriginFrameType(16)
    constant framepointtype FRAMEPOINT_TOPLEFT = ConvertFramePointType(0)
    constant framepointtype FRAMEPOINT_TOP = ConvertFramePointType(1)
    constant framepointtype FRAMEPOINT_TOPRIGHT = ConvertFramePointType(2)
    constant framepointtype FRAMEPOINT_LEFT = ConvertFramePointType(3)
    constant framepointtype FRAMEPOINT_CENTER = ConvertFramePointType(4)
    constant framepointtype FRAMEPOINT_RIGHT = ConvertFramePointType(5)
    constant framepointtype FRAMEPOINT_BOTTOMLEFT = ConvertFramePointType(6)
    constant framepointtype FRAMEPOINT_BOTTOM = ConvertFramePointType(7)
    constant frameeventtype FRAMEEVENT_CONTROL_CLICK = ConvertFrameEventType(1)
    constant frameeventtype FRAMEEVENT_MOUSE_ENTER = ConvertFrameEventType(2)
    constant frameeventtype FRAMEEVENT_MOUSE_LEAVE = ConvertFrameEventType(3)
    constant textaligntype TEXT_JUSTIFY_TOP = ConvertTextAlignType(0)
    constant textaligntype TEXT_JUSTIFY_LEFT = ConvertTextAlignType(3)
endglobals

function ConvertLoadoutSlot takes integer i returns integer
    return i
endfunction

function ConvertUnitIntegerField takes integer i returns integer
    return i
endfunction

function ConvertUnitWeaponIntegerField takes integer i returns integer
    return i
endfunction

function ConvertUnitWeaponStringField takes integer i returns integer
    return i
endfunction

function ConvertAbilityIntegerLevelField takes integer i returns integer
    return i
endfunction

function ConvertAbilityRealLevelField takes integer i returns integer
    return i
endfunction

function BlzGetEventDamageTarget takes nothing returns unit
    return null
endfunction

function BlzGetEventIsAttack takes nothing returns boolean
    return false
endfunction

function BlzSetEventDamage takes real damage returns nothing
endfunction

function BlzGetUnitIntegerField takes unit whichUnit, integer whichField returns integer
    return 0
endfunction

function BlzGetUnitArmor takes unit whichUnit returns real
    return 0.0
endfunction

function BlzGroupGetSize takes group whichGroup returns integer
    return 0
endfunction

function BlzGetUnitRealField takes unit whichUnit, integer whichField returns real
    return 0.0
endfunction

function BlzSetUnitRealField takes unit whichUnit, integer whichField, real value returns boolean
    return false
endfunction

function BlzSetUnitIntegerField takes unit whichUnit, integer whichField, integer value returns boolean
    return false
endfunction

function BlzSetUnitSkin takes unit whichUnit, integer skinId returns nothing
endfunction

function BlzGetUnitWeaponIntegerField takes unit whichUnit, integer whichField, integer index returns integer
    return 0
endfunction

function BlzSetUnitWeaponIntegerField takes unit whichUnit, integer whichField, integer index, integer value returns boolean
    return false
endfunction

function BlzGetUnitWeaponBooleanField takes unit whichUnit, integer whichField, integer index returns boolean
    return false
endfunction

function BlzSetUnitWeaponBooleanField takes unit whichUnit, integer whichField, integer index, boolean value returns boolean
    return false
endfunction

function BlzGetUnitWeaponRealField takes unit whichUnit, integer whichField, integer index returns real
    return 0.0
endfunction

function BlzSetUnitWeaponRealField takes unit whichUnit, integer whichField, integer index, real value returns boolean
    return false
endfunction

function BlzGetUnitWeaponStringField takes unit whichUnit, integer whichField, integer index returns string
    return ""
endfunction

function BlzSetUnitWeaponStringField takes unit whichUnit, integer whichField, integer index, string value returns boolean
    return false
endfunction

function BlzGetUnitAbility takes unit whichUnit, integer abilId returns ability
    return null
endfunction

function BlzGetUnitAbilityByIndex takes unit whichUnit, integer index returns ability
    return null
endfunction

function BlzGetAbilityId takes ability whichAbility returns integer
    return 0
endfunction

function BlzGetAbilityIntegerField takes ability whichAbility, integer whichField returns integer
    return 0
endfunction

function BlzGetAbilityStringField takes ability whichAbility, integer whichField returns string
    return ""
endfunction

function BlzGetAbilityIcon takes integer abilCode returns string
    return ""
endfunction

function BlzGetOriginFrame takes originframetype frameType, integer index returns framehandle
    return null
endfunction

function BlzCreateFrameByType takes string typeName, string name, framehandle owner, string inherits, integer createContext returns framehandle
    return null
endfunction

function BlzFrameSetPoint takes framehandle frame, framepointtype point, framehandle relative, framepointtype relativePoint, real x, real y returns nothing
endfunction

function BlzFrameSetAbsPoint takes framehandle frame, framepointtype point, real x, real y returns nothing
endfunction

function BlzFrameSetAllPoints takes framehandle frame, framehandle relative returns nothing
endfunction

function BlzFrameSetEnable takes framehandle frame, boolean enabled returns nothing
endfunction

function BlzFrameSetAlpha takes framehandle frame, integer alpha returns nothing
endfunction

function BlzFrameSetTexture takes framehandle frame, string texFile, integer flag, boolean blend returns nothing
endfunction

function BlzFrameSetScale takes framehandle frame, real scale returns nothing
endfunction

function BlzFrameSetLevel takes framehandle frame, integer level returns nothing
endfunction

function BlzFrameSetSize takes framehandle frame, real width, real height returns nothing
endfunction

function BlzFrameSetText takes framehandle frame, string text returns nothing
endfunction

function BlzFrameSetTextAlignment takes framehandle frame, textaligntype vert, textaligntype horz returns nothing
endfunction

function BlzGetTriggerFrameEvent takes nothing returns frameeventtype
    return null
endfunction

function BlzTriggerRegisterFrameEvent takes trigger whichTrigger, framehandle frame, frameeventtype eventId returns event
    return null
endfunction

function BlzFrameSetTooltip takes framehandle frame, framehandle tooltip returns nothing
endfunction

function BlzFrameIsVisible takes framehandle frame returns boolean
    return false
endfunction

function BlzFrameSetVisible takes framehandle frame, boolean visible returns nothing
endfunction

function BlzFrameGetAlpha takes framehandle frame returns integer
    return 0
endfunction

function BlzDestroyFrame takes framehandle frame returns nothing
endfunction

function BlzFrameGetName takes framehandle frame returns string
    return ""
endfunction

function BlzFrameGetText takes framehandle frame returns string
    return ""
endfunction

function BlzGetFrameByName takes string name, integer createContext returns framehandle
    return null
endfunction

function BlzFrameGetChildrenCount takes framehandle frame returns integer
    return 0
endfunction

function BlzFrameGetChild takes framehandle frame, integer index returns framehandle
    return null
endfunction

function BlzGetAbilityBooleanField takes ability whichAbility, integer whichField returns boolean
    return false
endfunction

function BlzSetAbilityStringLevelField takes ability whichAbility, integer whichField, integer level, string value returns boolean
    return false
endfunction

function BlzSetAbilityIntegerField takes ability whichAbility, integer whichField, integer value returns boolean
    return false
endfunction

function BlzBitOr takes integer x, integer y returns integer
    return 0
endfunction

function BlzUnitItemInEquipmentSlot takes unit whichUnit, integer loadoutSlot returns item
    return null
endfunction

function UnitExtendedInventorySize takes unit whichUnit returns integer
    return 0
endfunction

function UnitItemInBagSlot takes unit whichUnit, integer itemSlot returns item
    return null
endfunction

function UnitEquipItem takes unit whichUnit, item whichItem returns boolean
    return false
endfunction

function BlzGetItemAbility takes item whichItem, integer abilCode returns ability
    return null
endfunction

function BlzSetAbilityRealLevelField takes ability whichAbility, integer whichField, integer level, real value returns boolean
    return false
endfunction

function BlzGetAbilityRealLevelField takes ability whichAbility, integer whichField, integer level returns real
    return 0.0
endfunction

function BlzGetAbilityIntegerLevelField takes ability whichAbility, integer whichField, integer level returns integer
    return 0
endfunction

function BlzSetAbilityIntegerLevelField takes ability whichAbility, integer whichField, integer level, integer value returns boolean
    return false
endfunction

function BlzGetUnitAttackCooldown takes unit whichUnit, integer weaponIndex returns real
    return 0.0
endfunction

function BlzGetUnitSkin takes unit whichUnit returns integer
    return 0
endfunction

function BlzSetUnitAttackCooldown takes unit whichUnit, real cooldown, integer weaponIndex returns nothing
endfunction

function BlzSetUnitFacingEx takes unit whichUnit, real facingAngle returns nothing
endfunction

function BlzIsUnitInvulnerable takes unit whichUnit returns boolean
    return false
endfunction

function BlzUnitHideAbility takes unit whichUnit, integer abilId, boolean flag returns nothing
endfunction

function BlzUnitDisableAbility takes unit whichUnit, integer abilId, boolean flag, boolean hideUI returns nothing
endfunction

function BlzStartUnitAbilityCooldown takes unit whichUnit, integer abilCode, real cooldown returns nothing
endfunction

function BlzEndUnitAbilityCooldown takes unit whichUnit, integer abilCode returns nothing
endfunction

function BlzGetAbilityCooldown takes integer abilId, integer level returns real
    return 0.0
endfunction

function BlzGetUnitAbilityCooldown takes unit whichUnit, integer abilCode, integer level returns real
    return 0.0
endfunction

function BlzGetUnitAbilityCooldownRemaining takes unit whichUnit, integer abilId returns real
    return 0.0
endfunction

function BlzSetSpecialEffectScale takes effect whichEffect, real scale returns nothing
endfunction

function BlzSetSpecialEffectPosition takes effect whichEffect, real x, real y, real z returns nothing
endfunction

function BlzSetSpecialEffectColor takes effect whichEffect, integer r, integer g, integer b returns nothing
endfunction

function BlzSetSpecialEffectAlpha takes effect whichEffect, integer alpha returns nothing
endfunction

function BlzSetSpecialEffectYaw takes effect whichEffect, real yaw returns nothing
endfunction

function BlzSetSpecialEffectZ takes effect whichEffect, real z returns nothing
endfunction

function BlzGetUnitCollisionSize takes unit whichUnit returns real
    return 0.0
endfunction

function BlzCreateItemWithSkin takes integer itemid, real x, real y, integer skinId returns item
    return null
endfunction

function BlzCreateUnitWithSkin takes integer id, player whichPlayer, real x, real y, real face, integer skinId returns unit
    return null
endfunction

function BlzResetUnitTalents takes unit whichUnit returns nothing
endfunction

