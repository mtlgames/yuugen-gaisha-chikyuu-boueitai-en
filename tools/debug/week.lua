-- Use after warp.lua with SCENE='logos_desktop'. Fills every idol's week and starts it, so that real activity days
-- run, each with its scene and its result popup:
--   --var "ACTIVITIES={1,2,3,4,5,6,7}"   one a day, 1-23 (0x8009BDE4: a scene and a popup for each; 0 is a day off)
--   --var WEEK_AT=4000                   only fill the week, at this frame, on a desktop reached from a save; the route
--                                        then opens the schedule and starts it (tools/stress.py)
-- warp.lua's weekly_results starts the week the same way but jumps to its last day.
local ram = PCSX.getMemPtr()
local function word(p)
  p = p % 0x200000
  return ram[p] + ram[p+1]*256 + ram[p+2]*65536 + ram[p+3]*16777216
end
local function half(p, v)
  p = p % 0x200000
  ram[p], ram[p+1] = v % 256, math.floor(v / 256)
end
local START, SCHEDULE, MSGWIN = WEEK_AT or 2150, 0x800B9F00 + 0x484, 0xBA5E8  -- frame; idol * 8 + day; window * 0x44
L.on_frame(function(n)
  if n ~= START then return end
  for idol = 0, 7 do
    for day = 0, 6 do ram[SCHEDULE % 0x200000 + idol * 8 + day] = ACTIVITIES[day + 1] end
  end
  if WEEK_AT then return L.log("WEEK PLANNED") end
  for slot = 0, 6 do ram[MSGWIN + slot * 0x44], ram[MSGWIN + slot * 0x44 + 0x19] = 1, 2 end  -- the desktop's help line
  half(0x800B9D4A, 3)
  half(word(0x800B9BD8), 0x80)
  half(word(0x800B9BDC), 0)
  L.log("START WEEK")
end)
