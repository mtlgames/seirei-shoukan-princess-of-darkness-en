-- Logs every string a menu, battle or talk screen draws, as the proof tools/menus.py turns into text coverage.
-- Needs --debugger on the interpreter. Lines in log.txt: DRAWN <address> <bytes in hex>, once per different text.
--   PROGRAM  MAIN, CAMP or VISUAL (addresses: docs/re/latin.md, HOOKS in tools/latin.py)
--   NAMES    addresses of the unit names, which go through FIELD/FONT.TIM and not the text function
local mem = PCSX.getMemPtr()
local DRAW = { CAMP = 0x8002412C, MAIN = 0x8002B4A4 } -- a2 = string
local FLUSH, STREAMS = 0x80039120, 0x800F69D8 -- VISUAL: a0 = text stream, 0x34 bytes each, buffer pointer at +0x24
local DEFAULT_STREAM = 0x8006B7FC -- used for a0 = -1
local seen = {}

local function off(a) return a % 0x200000 end
local function u32(a) a = off(a); return mem[a] + mem[a+1] * 256 + mem[a+2] * 65536 + mem[a+3] * 16777216 end
local function reg(n) return tonumber(PCSX.getRegisters().GPR.n[n]) % 4294967296 end
local function drawn(a)
  local t, i = {}, off(a)
  while mem[i] ~= 0 and #t < 400 do t[#t+1] = string.format("%02X", mem[i]); i = i + 1 end
  local text = table.concat(t)
  if text == "" or seen[text] then return end
  seen[text] = true
  L.log(string.format("DRAWN %08X %s", a, text))
end

if PROGRAM == "VISUAL" then
  L.on_exec(FLUSH, function()
    local id = reg("a0")
    if id >= 8 then id = u32(DEFAULT_STREAM) end
    drawn(u32(STREAMS + id * 0x34 + 0x24))
  end)
else
  L.on_exec(DRAW[PROGRAM], function() drawn(reg("a2")) end)
end
for _, name in ipairs(NAMES or {}) do -- the first letter of each
  L.on_read(name, name, function() drawn(name) end)
end
