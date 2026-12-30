-- Use after warp.lua (--debugger) in a running battle. Shows the evacuation shouts (effect sheet 8, EARTH.MPD slot 919)
-- one after another: from frame SHOUT_AT on, every 60 frames, the effect drawing at 0x80073B90 first runs the game's own
-- start_effect(sheet, animation, x, y) at 0x80073E78 for the two lines of the next crew member.
-- Animations 0x50..0x67 are the 24 lines (table 0x800A17B4: 12 bytes a frame, u v w h at +2).
local DRAW, START = 0x80073B90, 0x80073E78
local line, back, due = 0, nil, 0
local frame = 0
L.on_frame(function(n) frame = n end)
L.on_exec(DRAW, function()
  local regs = PCSX.getRegisters()
  local r = regs.GPR.n
  if back then
    if line % 2 == 0 then r.ra = back; back = nil; return end
  elseif frame < SHOUT_AT or frame < due or line >= 24 then
    return
  else
    back, due = r.ra, frame + 60
  end
  r.a0, r.a1, r.a2, r.a3 = 8, 0x50 + line, 160, 90 + 16 * (line % 2)
  L.log(string.format("SHOUT %X", 0x50 + line))
  line = line + 1
  r.ra = DRAW
  regs.pc = START
end)
