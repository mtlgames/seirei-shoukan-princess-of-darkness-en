-- Plays a list of menu cases one after the other in one emulator, each from the same savestate (tools/menus.py). No exec
-- hooks, so it runs on either core. Globals:
--   START  the savestate
--   CASES  {{name =, route = {{frames, "key"}, ..}, shots = {[frame] = true}, and optionally:
--     pokes  {{at = frame, address, word, word ..}, ..}
--     blob   {file = path, addr = address, when = {address, word}}: data put in place once RAM holds that word, that is
--            once the program is loaded
--     unit   address of the name the active unit gets
--     fight  {char = 0-6, name = pointer, ally = true|nil}: the active unit becomes that character with full MP, and the
--            other units stand around it (as allies for a healing skill)
-- Shots: <name>@<frame of the case>.png. Log: CASE <name> and END <name> around the case's lines.
CASE = "" -- the running case, for drawn.lua
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local UNITS = 0x8009B520 -- pointers to the unit records; see docs/re/flow.md
local function off(a) return a % 0x200000 end
local function u32(a) a = off(a); return mem[a] + mem[a+1] * 256 + mem[a+2] * 65536 + mem[a+3] * 16777216 end
local function w32(a, v) for i = 0, 3 do mem[off(a) + i] = math.floor(v / 256 ^ i) % 256 end end

local function fight(f)
  local me = u32(UNITS)
  local x, y = u32(me + 0x48), u32(me + 0x4C)
  w32(me, f.name)
  w32(me + 8, f.char)
  w32(me + 0xC, 50)
  for _, o in ipairs({ 0x14, 0x18, 0x20, 0x24 }) do w32(me + o, 99) end
  for i, d in ipairs({ {1, 0}, {-1, 0}, {0, -1}, {0, 1}, {2, 0}, {0, -2}, {1, 1} }) do
    local p = u32(UNITS + 4 * i)
    w32(p + 0x48, x + d[1])
    w32(p + 0x4C, y + d[2])
    if f.ally then w32(p + 4, 1); w32(p + 8, 1); w32(p + 0x14, 1) end
  end
end

local at, c, t, blob = 0, nil, 0, nil
local function start()
  at = at + 1
  c = CASES[at]
  if not c then L.stop(); return end
  PCSX.loadSaveState(Support.File.open(START))
  CASE, t, blob = c.name, 0, c.blob
  L.log("CASE " .. c.name)
  for _, s in ipairs(c.route) do L.press(s[2], s[1]) end
end

L.on_frame(function()
  if at > #CASES then return end
  if not c then start(); return end
  t = t + 1
  if t == 2 then
    if c.fight then fight(c.fight) end
    if c.unit then w32(u32(UNITS), c.unit) end
  end
  for _, p in ipairs(c.pokes or {}) do
    if p.at == t then
      for i = 2, #p do w32(p[1] + 4 * (i - 2), p[i]) end
      PCSX.invalidateCache() -- a call site is code the recompiler may have compiled
    end
  end
  if blob and u32(blob.when[1]) == blob.when[2] then
    local f = Support.File.open(blob.file, "READ")
    local data = tostring(f:read(f:size()))
    f:close()
    ffi.copy(mem + off(blob.addr), data, #data)
    blob = nil
  end
  if c.shots[t] then L.shot(string.format("%s@%06d", c.name, t)) end
  if L.route_done() then
    L.log("END " .. c.name)
    start()
  end
end)
