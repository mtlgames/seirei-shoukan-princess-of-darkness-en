-- Beside warp.lua in a cold boot (tools/menus.py): sets shared data before the scene's program starts and stops there,
-- so --state-out holds the scene's first moment. Globals:
--   COMMON_POKES  {[offset from 0x80010000] = word}: party, levels, items (docs/re/flow.md)
--   STOP_AFTER    frames after the launch of the scene's program (0: before a byte of it is loaded)
--   STOP_PROGRAM  the program (MAIN, CAMP, VISUAL)
local mem = PCSX.getMemPtr()
local function off(a) return a % 0x200000 end
local function u32(a) a = off(a); return mem[a] + mem[a+1] * 256 + mem[a+2] * 65536 + mem[a+3] * 16777216 end
local function reg(n) return tonumber(PCSX.getRegisters().GPR.n[n]) % 4294967296 end

local poked, launched = false, nil
L.on_exec(0x80012DFC, function() -- the main loop's top: warp.lua has filled the block by now
  if poked then return end
  poked = true
  for o, v in pairs(COMMON_POKES or {}) do
    for i = 0, 3 do mem[off(0x80010000 + o) + i] = math.floor(v / 256 ^ i) % 256 end
  end
end)

L.on_exec(0x8001299C, function()
  local s, i = {}, off(u32(reg("a1")))
  while mem[i] ~= 0 and #s < 60 do s[#s+1] = string.char(mem[i]); i = i + 1 end
  if table.concat(s):find(STOP_PROGRAM .. ".EXE", 1, true) then launched = launched or L.frame end
end)

L.on_frame(function(n)
  if launched and n - launched >= STOP_AFTER then L.stop() end
end)
