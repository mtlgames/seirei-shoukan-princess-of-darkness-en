-- Debug warp: a cold boot lands on one scene by name (tools/debug/scenes.tsv lists them). Needs exec hooks:
--   python -X utf8 tools/emu_run.py build/seirei_en.cue --out work/qa/warp --debugger --frames 1800 \
--     --script tools/debug/warp.lua --var "SCENE='intro_3'" --sheet --shot-every 120
-- Options: --var VIEW='C:/abs/script.bin' replaces the script VISUAL.EXE has just loaded (tools/debug/view.py);
--   --var STOP_AT_SCRIPT=1 ends the run there (with --state-out: the start of the scene as a state).
--
-- How it works (docs/re/flow.md): SLPS_012.71 stays resident and runs one program at a time; the stage number and
-- the flow flags sit at 0x80010000. Before the opening, the warp fills that block and then either jumps into the
-- main loop ("flow" scenes: camp, stage intro, battle) or swaps the first program's command line ("exec" scenes).
-- A scene is reached when PROOF holds 1: the wanted program is the one running (and, for VISUAL, it loaded the
-- wanted script). scene_states.py reads it as its flag.
local ffi = require("ffi")
local mem = PCSX.getMemPtr()

local COMMON, INIT, INIT_LEN = 0x80010000, 0x80018CD0, 0x1AC -- shared data, and the new-game copy inside SLPS
local CMD = 0x80011100    -- free RAM for our command line
local PROOF = 0x80011200  -- scenes.tsv flag
local MAIN_ENTRY, LOOP_BEFORE_OPENING, LOOP_TOP = 0x80012D00, 0x80012D40, 0x80012DFC
local EXEC_LINE, EXEC_ARGV = 0x80012A38, 0x8001299C
local SCRIPT_LOADED, SCRIPT_BUF = 0x8002FF24, 0x80101000 -- in VISUAL.EXE, after the MSG file is read

local function off(a) return a % 0x200000 end
local function u32(a) a = off(a); return mem[a] + mem[a+1] * 256 + mem[a+2] * 65536 + mem[a+3] * 16777216 end
local function w32(a, v)
  for i = 0, 3 do mem[off(a) + i] = math.floor(v / 256 ^ i) % 256 end
end
local function cstr(a)
  local s, i = {}, off(a)
  while mem[i] ~= 0 and #s < 120 do s[#s+1] = string.char(mem[i]); i = i + 1 end
  return table.concat(s)
end
local function reg(n) return tonumber(PCSX.getRegisters().GPR.n[n]) % 4294967296 end

-- ---- scenes ----
-- flow: stage (1-13), skip (1 = the intro was seen, go to the battle), camp (the party's size, 1-7:
-- >= 2 shows the camp first; above 7 both discs crash as soon as a camp menu lists the party)
-- exec: VISUAL.EXE arguments "number kind b0 b1 b2 b3 b4": kind 0 = script A, 1 = script B, 2 = after-battle talk
local SCENES = {}
local function visual(num, kind, party, msg)
  party = party or "0 0 0 0 0"
  return { exec = "\\BIN\\VISUAL.EXE;1 " .. num .. " " .. kind .. " " .. party, want = "VISUAL", msg = msg }
end
SCENES.opening = { want = "OPENING" }
SCENES.title = { exec = "\\BIN\\TITLE.EXE;1", want = "TITLE" }
SCENES.prologue = visual(0, 0, nil, "PROLOGUE.MSG")
for n = 1, 13 do
  local dir = "STAGE_" .. n .. "\\STAGE" .. n
  SCENES["intro_" .. n] = { stage = n, skip = 0, camp = 1, want = "VISUAL", msg = dir .. "A.MSG" }
  SCENES["after_" .. n] = visual(n, 1, nil, dir .. "B.MSG")
  SCENES["battle_" .. n] = { stage = n, skip = 1, camp = 1, want = "MAIN" }
  SCENES["camp_" .. n] = { stage = n, skip = 1, camp = math.min(7, math.max(2, n)), want = "CAMP" }
end
for i, name in ipairs({ "PRIM", "SHURA", "MARM", "SILUC", "GAIA" }) do
  SCENES["element_" .. name:lower()] = visual(29 + i, 0, nil, name .. "_A.MSG")
end
for n = 1, 5 do -- after-battle talk with one element spirit: only its party byte is set
  local b = { 0, 0, 0, 0, 0 }
  b[n] = 1
  SCENES["talk_" .. n] = visual(1, 2, table.concat(b, " "))
end

-- ending narration and staff roll: the last script, played through by pressing circle now and then. Its roll is
-- drawn by the script itself, one long wait a page: proven once the reader is past the first such wait.
SCENES.credits = visual(13, 1, nil, "STAGE_13\\STAGE13B.MSG")
SCENES.credits.mash, SCENES.credits.past = true, "VSYNC( 1600"

-- menus and result screens: a battle (stage 2) or the camp, then buttons pressed once it is up.
-- result = 1 makes the win check after the next turn answer "no enemy left"; exp adds to the reward.
local function after_keys(base, keys, extra)
  local s = {}
  for k, v in pairs(SCENES[base]) do s[k] = v end
  s.keys = {}
  for k in keys:gmatch("%S+") do s.keys[#s.keys+1] = k end
  for k, v in pairs(extra or {}) do s[k] = v end
  return s
end
SCENES.camp_equip = after_keys("camp_2", "circle circle")
SCENES.camp_items = after_keys("camp_2", "down circle circle")
SCENES.camp_save = after_keys("camp_2", "down down circle")
SCENES.camp_load = after_keys("camp_2", "down down down circle")
SCENES.measure_start = after_keys("camp_2", "down down down down circle")
SCENES.measure_slot = after_keys("camp_2", "down down circle")
SCENES.measure_target = after_keys("camp_2", "down circle")
SCENES.measure_choice = after_keys("talk_1", "wait wait circle wait")
SCENES.measure_cost = after_keys("battle_2", "right right circle circle")
SCENES.measure_item = after_keys("battle_2", "right right right circle circle")
SCENES.measure_reward = after_keys("battle_2", "right right right right circle")
SCENES.measure_notice = after_keys("battle_2", "right right right right circle")
-- battle icons, left to right from the first: move, attack, special, items, end turn, guard, retreat
SCENES.battle_move = after_keys("battle_2", "circle circle")
SCENES.battle_attack = after_keys("battle_2", "right circle")
SCENES.battle_skill = after_keys("battle_2", "right right circle")
SCENES.battle_item = after_keys("battle_2", "right right right circle")
SCENES.battle_endturn = after_keys("battle_2", "right right right right circle")
SCENES.battle_retreat = after_keys("battle_2", "right right right right right right circle")
SCENES.battle_failed = after_keys("battle_2", "right right right right right right circle circle")
SCENES.battle_clear = after_keys("battle_2", "right right right right circle circle", { result = 1 })
SCENES.battle_levelup = after_keys("battle_2", "right right right right circle circle wait circle", { result = 1, exp = 40 })

local scene = nil
if SCENE and SCENE ~= "" then
  scene = SCENES[SCENE]
  if not scene then error("warp.lua: no scene " .. tostring(SCENE)) end
end

-- ---- hooks ----
local program, script, warped, swapped = "", "", false, false
local gp, past_at, passed = nil, nil, false
local forced = false

L.on_exec(EXEC_ARGV, function()
  local argc, argv = reg("a0"), reg("a1")
  local t = {}
  for i = 0, argc - 1 do t[#t+1] = cstr(u32(argv + 4 * i)) end
  program = (t[1] or ""):match("([%w_]+)%.EXE") or ""
  script = ""
  L.log("EXEC " .. L.frame .. " " .. table.concat(t, " "))
end)

L.on_exec(MAIN_ENTRY, function()
  if warped or not scene then return end
  warped = true
  if scene.stage or scene.exec then ffi.copy(mem + off(COMMON), mem + off(INIT), INIT_LEN) end
  if scene.stage then
    w32(COMMON, scene.stage)
    w32(COMMON + 4, scene.skip)
    w32(COMMON + 8, scene.camp)
    w32(LOOP_BEFORE_OPENING, 0x08000000 + (LOOP_TOP % 0x10000000) / 4) -- j LOOP_TOP
    w32(LOOP_BEFORE_OPENING + 4, 0)
  end
  L.log("WARP " .. SCENE .. " frame " .. L.frame)
end)

L.on_exec(EXEC_LINE, function()
  if swapped or not (scene and scene.exec) then return end
  swapped = true
  ffi.copy(mem + off(CMD), scene.exec .. "\0")
  PCSX.getRegisters().GPR.n.a0 = CMD
end)

-- the same address holds other code in the other programs
L.on_exec(SCRIPT_LOADED, function()
  if program ~= "VISUAL" or script ~= "" then return end
  script = cstr(reg("sp") + 0x18)
  L.log("SCRIPT " .. L.frame .. " " .. script)
  gp = reg("gp")
  L.log(string.format("GP %08X", gp))
  if STOP_AT_SCRIPT then L.stop() end -- tools/tour.py plays on from this state on the recompiler
  if scene and scene.past then
    local at = ffi.string(mem + off(SCRIPT_BUF), 0x10000):find(scene.past, 1, true)
    past_at = at and SCRIPT_BUF + at - 1
  end
  if VIEW then
    local f = Support.File.open(VIEW, "READ")
    local data = tostring(f:read(f:size()))
    f:close()
    ffi.copy(mem + off(SCRIPT_BUF), data .. "\0")
  end
end)

-- Width probes only. Exercise the real slot formatter without writing a card,
-- or call the reward / notice window instead of the end-turn confirmation.
if SCENE == "measure_cost" then
  L.on_exec(0x80031db0, function()
    if program ~= "MAIN" then return end
    w32(reg("a0") + 0xc, 30)
    w32(reg("a0") + 0x18, 99)
  end)
elseif SCENE == "measure_slot" then
  L.on_exec(0x80025a90, function()
    if program ~= "CAMP" or reg("s2") ~= 1 then return end
    w32(reg("s4"), 0)
    w32(reg("s3") + 0x10, 13)
    w32(reg("s3") + 0x1c, 99)
  end)
elseif SCENE == "measure_reward" or SCENE == "measure_notice" then
  L.on_exec(0x80032610, function()
    if program ~= "MAIN" then return end
    if SCENE == "measure_reward" then
      w32(0x80032620, 0x0c00c502) -- jal 80031408
      w32(0x80032624, 0x240403e7) -- 999 exp
    else
      w32(0x80032614, 0x24050064)
      w32(0x80032618, 0x24060028)
      w32(0x80032624, 0x24e70b38)
    end
  end)
  L.on_exec(0x80031408, function()
    if program ~= "MAIN" then return end
    local r = PCSX.getRegisters().GPR.n
    r.a0, r.a1, r.a2 = 999, 1, 0x80011180
    w32(0x80011180, 1)
  end)
end

if scene and scene.result then
  -- the win check's return (jr $ra): 1 = no enemy left, 2 = no friend left
  L.on_exec(0x80031D48, function()
    if program ~= "MAIN" then return end
    PCSX.getRegisters().GPR.n.v0 = scene.result
    forced = true
  end)
end
if scene and scene.exp then
  -- the result screen adds $s7 to each unit's exp (level up at 5 * level + 5)
  L.on_exec(0x800318B4, function()
    if program ~= "MAIN" then return end
    local r = PCSX.getRegisters().GPR.n
    L.log("EXP " .. L.frame .. " " .. tonumber(r.s7))
    r.s7 = tonumber(r.s7) + scene.exp
  end)
end

local KEYS_AT = 800 -- frames after the program starts: its screen is up and taking input
local last, started, sent
L.on_frame(function(n)
  if scene and scene.keys and program == scene.want then
    started = started or n
    if n - started >= KEYS_AT and not sent then
      sent = true
      for _, k in ipairs(scene.keys) do
        if k == "wait" then
          L.press("-", 240)
        else
          L.press(k, 6)
          L.press("-", 60)
        end
      end
    end
  end
  if scene and scene.mash and L.route_done() then
    L.press("circle", 6)
    L.press("-", 24)
  end
  -- gp + 0xC4 is the reader's pointer into the script; latched, as the buffer is reused after the last line
  if program == "VISUAL" and past_at then
    local p = u32(gp + 0xC4)
    if p > past_at and p < SCRIPT_BUF + 0x10000 then passed = true end
  end
  if not SCENE_FLAG then return end
  local ok = scene ~= nil and warped and program == scene.want
    and (not scene.msg or script:sub(-#scene.msg) == scene.msg)
    and (not scene.past or passed)
    and (not scene.keys or (sent and L.route_done()))
    and (not scene.result or forced)
  mem[off(PROOF)] = ok and 1 or 0
  ok = mem[off(SCENE_FLAG)] == SCENE_VAL
  if ok ~= last then
    L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
    last = ok
  end
end)
