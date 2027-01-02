# -*- coding: utf-8 -*-
"""Repair the stuck Darley garden transition in Lordaeron bandits."""
from __future__ import annotations

import re


PROFILE = "lordaeron-bandits"
CHAPTER = "Part 8.w3x"
STALE_TRIGGER = "gg_trg_Darley_Def_3"
COMMAND = "skip8"

RX_ACT2_START = re.compile(
    r"(?m)^(?P<func>[ \t]*function[ \t]+Trig_Act_2_Start_Actions"
    r"[ \t]+takes[ \t]+nothing[ \t]+returns[ \t]+nothing"
    r"[ \t]*(?P<eol>\r\n|\n|\r))"
    r"(?P<indent>[ \t]*)call[ \t]+TriggerSleepAction\([ \t]*1\.00[ \t]*\)"
)
RX_ACT2_START_FUNC = re.compile(
    r"(?m)^[ \t]*function[ \t]+Trig_Act_2_Start_Actions"
    r"[ \t]+takes[ \t]+nothing[ \t]+returns[ \t]+nothing[ \t]*"
    r"(?:\r\n|\n|\r)"
)
RX_INIT_QUEST = re.compile(
    r"(?m)^(?P<func>[ \t]*function[ \t]+InitTrig_Initialization_Quest"
    r"[ \t]+takes[ \t]+nothing[ \t]+returns[ \t]+nothing"
    r"[ \t]*(?P<eol>\r\n|\n|\r))"
    r"(?P<body>(?:^[ \t]+[^\r\n]*(?P=eol))*?)"
    r"(?P<end>^endfunction[ \t]*(?:\r\n|\n|\r|$))",
    re.MULTILINE,
)
RX_OLD_ORDER_MARKER = (
    "// LDB: stop the early Darley order before the Act 2 transition"
)
RX_RECOVERY_MARKER = "// LDB: recover the stuck Darley garden transition"

RECOVERY_HELPERS = """// LDB: recover the stuck Darley garden transition
function LDB_SkipGardenGap takes nothing returns nothing
    if GetTriggerPlayer() != Player(0) then
        return
    endif
    if udg_Quest_step[8] == null then
        call DisplayTextToPlayer(Player(0), 0.0, 0.0, "当前不在达利移动卡住的任务阶段。")
        return
    endif
    if IsQuestItemCompleted(udg_Quest_step[8]) then
        call DisplayTextToPlayer(Player(0), 0.0, 0.0, "当前任务阶段无需跳过。")
        return
    endif
    if udg_C_UNIT[4] == null then
        call DisplayTextToPlayer(Player(0), 0.0, 0.0, "达利当前不在场，无法跳过。")
        return
    endif
    if udg_Hero_1 == null then
        call DisplayTextToPlayer(Player(0), 0.0, 0.0, "尼古拉斯当前不在场，无法跳过。")
        return
    endif
    call DisableTrigger(gg_trg_Darley_Def_3)
    call SetUnitPosition(udg_C_UNIT[4], GetRectCenterX(gg_rct_Move_038), GetRectCenterY(gg_rct_Move_038))
    call SetUnitPosition(udg_Hero_1, GetRectCenterX(gg_rct_Move_039), GetRectCenterY(gg_rct_Move_039))
    call DisplayTextToPlayer(Player(0), 0.0, 0.0, "已跳过达利移动卡死阶段，剧情将继续。")
endfunction

function LDB_RegisterSkipGardenGap takes nothing returns nothing
    local trigger t = CreateTrigger()
    call TriggerRegisterPlayerChatEvent(t, Player(0), "skip8", true)
    call TriggerAddAction(t, function LDB_SkipGardenGap)
    set t = null
endfunction

"""


def _chapter_key(chapter: str) -> str:
    return chapter.replace("\\", "/").rsplit("/", 1)[-1].casefold()


def _patch_old_order(text: str, chapter: str) -> tuple[str, int]:
    if _chapter_key(chapter) != CHAPTER.casefold():
        return text, 0
    if RX_OLD_ORDER_MARKER in text:
        return text, 0
    match = RX_ACT2_START.search(text)
    if match is None:
        return text, 0
    eol = match.group("eol")
    indent = match.group("indent")
    replacement = (
        match.group("func")
        + indent
        + "call DisableTrigger("
        + STALE_TRIGGER
        + ") "
        + RX_OLD_ORDER_MARKER
        + eol
        + match.group(0)[len(match.group("func")) :]
    )
    return text[: match.start()] + replacement + text[match.end() :], 1


def _patch_recovery_command(text: str, chapter: str) -> tuple[str, int]:
    if _chapter_key(chapter) != CHAPTER.casefold():
        return text, 0
    if RX_RECOVERY_MARKER in text:
        return text, 0
    anchor = (
        "function InitTrig_Initialization_Quest takes nothing returns nothing"
    )
    if text.count(anchor) != 1:
        return text, 0
    match = RX_INIT_QUEST.search(text)
    if match is None:
        return text, 0
    eol = match.group("eol")
    body = match.group("body")
    if "call LDB_RegisterSkipGardenGap()" in body:
        return text, 0
    helpers = RECOVERY_HELPERS.replace("\n", eol)
    replacement = (
        helpers
        + match.group("func")
        + body
        + "    call LDB_RegisterSkipGardenGap()"
        + eol
        + match.group("end")
    )
    return text[: match.start()] + replacement + text[match.end() :], 1


def patch(text: str, chapter: str) -> tuple[str, dict[str, object]]:
    records: list[dict[str, object]] = []
    output, count = _patch_old_order(text, chapter)
    if count:
        records.append(
            {
                "rule": "lordaeron-stop-stale-darley-order",
                "chapter": CHAPTER,
                "trigger": STALE_TRIGGER,
                "count": count,
            }
        )
    output, count = _patch_recovery_command(output, chapter)
    if count:
        records.append(
            {
                "rule": "lordaeron-skip8-garden-recovery",
                "chapter": CHAPTER,
                "command": COMMAND,
                "count": count,
            }
        )
    return output, {
        "campaign_patch": PROFILE,
        "campaign_patch_chapter": _chapter_key(chapter),
        "campaign_patch_count": len(records),
        "campaign_patch_records": records,
    }


def verify(text: str, stats: dict[str, object]) -> list[str]:
    key = str(stats.get("campaign_patch_chapter") or "")
    if key != CHAPTER.casefold():
        return []
    problems: list[str] = []
    match = RX_ACT2_START_FUNC.search(text)
    if match is None:
        problems.append("act2-start-actions-missing")
    elif (
        "call DisableTrigger("
        + STALE_TRIGGER
        + ")"
        not in text[match.start() : match.start() + 500]
    ):
        problems.append("stale-darley-order-not-disabled")
    required = (
        "function LDB_SkipGardenGap takes nothing returns nothing",
        "function LDB_RegisterSkipGardenGap takes nothing returns nothing",
        'TriggerRegisterPlayerChatEvent(t, Player(0), "skip8", true)',
        "call DisableTrigger(gg_trg_Darley_Def_3)",
        "SetUnitPosition(udg_C_UNIT[4], GetRectCenterX(gg_rct_Move_038), GetRectCenterY(gg_rct_Move_038))",
        "SetUnitPosition(udg_Hero_1, GetRectCenterX(gg_rct_Move_039), GetRectCenterY(gg_rct_Move_039))",
        "call LDB_RegisterSkipGardenGap()",
    )
    for token in required:
        if token not in text:
            problems.append("recovery-command-token-missing:" + token)
    return problems
