//============================================================================
// ALAS EQUIPMENT - unified startup acknowledgement
//============================================================================
function ALAS_StartupMessage takes nothing returns nothing
    call Preload("[ALAS-STATIC] |cff00ff00[ALAS 装备系统]|r 已加载：物品/技能浏览器、四翼、魔神之握、霜之哀伤、埃辛诺斯战刃。")
    call Preload("[ALAS-STATIC] 输入 qt 开全图")
    call Preload("[ALAS-STATIC] 输入 unitinfo 查看 movespeed / attackrange 命令")
endfunction
