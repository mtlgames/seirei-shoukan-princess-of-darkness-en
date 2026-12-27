-- One menu case of tools/menus.py, played from a savestate on the recompiler (no exec hooks). Globals:
--   POKES  {{at = frame, addr, word, word ..}, ..}; an entry with when = {addr, word} waits until RAM holds that word
--   BLOB   {file = path, addr = address, when = {addr, word}}: a block of data put in place once the program is loaded
--   NAME   address of the name the active unit gets
--   FIGHT  {char = 0-6, name = pointer, ally = true|nil}: the active unit becomes that character with full MP, and the other units stand
--          around it (as allies for a healing skill)
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local UNITS = 0x8009B520 -- pointers to the unit records; see docs/re/flow.md
local function off(a) return a % 0x200000 end
local function u32(a) a = off(a); return mem[a] + mem[a+1] * 256 + mem[a+2] * 65536 + mem[a+3] * 16777216 end
local function w32(a, v) for i = 0, 3 do mem[off(a) + i] = math.floor(v / 256 ^ i) % 256 end end
local function ready(p, n)
  if p.when then return u32(p.when[1]) == p.when[2] end
  return n >= (p.at or 2)
end

local function fight()
  local me = u32(UNITS)
  local x, y = u32(me + 0x48), u32(me + 0x4C)
  w32(me, FIGHT.name)
  w32(me + 8, FIGHT.char)
  w32(me + 0xC, 50)
  for _, o in ipairs({ 0x14, 0x18, 0x20, 0x24 }) do w32(me + o, 99) end
  for i, d in ipairs({ {1, 0}, {-1, 0}, {0, -1}, {0, 1}, {2, 0}, {0, -2}, {1, 1} }) do
    local p = u32(UNITS + 4 * i)
    w32(p + 0x48, x + d[1])
    w32(p + 0x4C, y + d[2])
    if FIGHT.ally then w32(p + 4, 1); w32(p + 8, 1); w32(p + 0x14, 1) end
  end
end

local blob = BLOB
L.on_frame(function(n)
  if n == 2 and FIGHT then fight() end
  if n == 2 and NAME then w32(u32(UNITS), NAME) end
  local code = false
  for _, p in ipairs(POKES or {}) do
    if not p.done and ready(p, n) then
      p.done = true
      for i = 2, #p do w32(p[1] + 4 * (i - 2), p[i]) end
      code = true
      L.log("POKE " .. n .. string.format(" %08X", p[1]))
    end
  end
  if code then PCSX.invalidateCache() end -- the call sites are code the recompiler may have compiled
  if blob and ready(blob, n) then
    local f = Support.File.open(blob.file, "READ")
    local data = tostring(f:read(f:size()))
    f:close()
    ffi.copy(mem + off(blob.addr), data, #data)
    blob = nil
    L.log("BLOB " .. n)
  end
end)
