-- Logs every string a menu, battle or talk screen draws, as the proof tools/menus.py turns into text coverage.
-- Lines in log.txt: DRAWN <address> <bytes in hex>, once per different text.
--   PROGRAM  MAIN, CAMP or VISUAL (addresses: docs/re/latin.md, HOOKS in tools/latin.py)
--   NAMES    addresses of strings that don't go through the text function themselves: a read of the first letter counts
--            (unit names, drawn with FIELD/FONT.TIM, and formats that sprintf fills in)
-- MAIN and CAMP are hooked at the text function, which needs --debugger and the interpreter. VISUAL prints its window
-- into a text stream every frame, so its buffer is read once a frame, on any core. The flush that draws the stream
-- empties it by clearing the first letter: these lines hold the text from its second letter on.
local mem = PCSX.getMemPtr()
local DRAW = { CAMP = 0x8002412C, MAIN = 0x8002B4A4 } -- a2 = string
local STREAMS, DEFAULT_STREAM = 0x800F69D8, 0x8006B7FC -- 0x34 bytes a stream, buffer pointer at +0x24
local seen = {}

local function off(a) return a % 0x200000 end
local function u32(a) a = off(a); return mem[a] + mem[a+1] * 256 + mem[a+2] * 65536 + mem[a+3] * 16777216 end
local function drawn(a)
  local t, i = {}, off(a)
  while mem[i] ~= 0 and #t < 400 do t[#t+1] = string.format("%02X", mem[i]); i = i + 1 end
  local text = table.concat(t)
  local key = CASE .. a .. text -- CASE: cases.lua
  if text == "" or seen[key] then return end
  seen[key] = true
  L.log(string.format("DRAWN %08X %s", a, text))
end

if PROGRAM == "VISUAL" then
  L.on_frame(function()
    local id = u32(DEFAULT_STREAM)
    if id < 8 then drawn(u32(STREAMS + id * 0x34 + 0x24) + 1) end
  end)
else
  L.on_exec(DRAW[PROGRAM], function() drawn(tonumber(PCSX.getRegisters().GPR.n.a2) % 4294967296) end)
  for _, name in ipairs(NAMES) do
    L.on_read(name, name, function() drawn(name) end)
  end
end
