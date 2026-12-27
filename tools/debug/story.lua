-- Plays one MSG script to its end and shoots every page as the player reads it (tools/tour.py starts it from a state
-- made at the script's load). It polls the reader's pointer (gp + 0xC4, docs/re/flow.md), so it needs no exec hooks
-- and runs on the recompiler. Globals from tour.py:
--   READER_GP  the gp of VISUAL.EXE
--   STOPS      {[offset just past a WK] = shot name}: the reader waits there for a button with the page complete
--   PASSING    {[offset] = shot name}: rows that scroll away or are wiped before the button wait, shot in passing
--   LAST       offset where the script ends
-- Pictures and cards have no WK: a reader held elsewhere for HOLD frames is shot too (hold_<offset>_<n>.png).
local mem = PCSX.getMemPtr()
local BUF, SETTLE, HOLD, HOLD_EVERY = 0x80101000, 10, 45, 180
local at = (READER_GP + 0xC4) % 0x200000
local LAG, passing = 2, {} -- a letter shows two frames after the pointer has passed it
local last, held, done, ended, stuck = -1, 0, {}, nil, 0

L.on_frame(function(n)
  local p = mem[at] + mem[at+1] * 256 + mem[at+2] * 65536 + mem[at+3] * 16777216
  local o = p - BUF
  if o ~= last then last, held, stuck = o, 0, 0 else held, stuck = held + 1, stuck + 1 end
  if ended then
    if n - ended > 90 then L.stop() end
    return
  end
  if o >= LAST and o < 0x10000 then
    ended = n
    L.log("END " .. n)
    return
  end
  if PASSING[o] and not done[o] then
    done[o] = true
    passing[#passing + 1] = { n + LAG, PASSING[o] }
  end
  if passing[1] and n >= passing[1][1] then
    L.shot(passing[1][2])
    L.log("PART " .. n .. " " .. passing[1][2])
    table.remove(passing, 1)
  end
  local name = STOPS[o]
  if name then
    if held == SETTLE and not done[o] then
      done[o] = true
      L.shot(name)
      L.log("PAGE " .. n .. " " .. name)
    end
    if held >= SETTLE + 2 and L.route_done() then
      L.press("circle", 5)
      L.press("-", 25)
    end
  elseif held == HOLD or (held > HOLD and held % HOLD_EVERY == 0) then
    L.shot(string.format("hold_%05x_%04d", o % 0x100000, held))
    L.log(string.format("HOLD %d %05x %d", n, o % 0x100000, held))
  end
  if stuck > 2500 then -- the credits hold a page for 1600
    L.log(string.format("STUCK %d at %x", n, o))
    L.stop()
  end
end)
