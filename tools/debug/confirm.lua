-- Use after warp.lua (--debugger) in a battle. Opens the confirmation window that needs a rare situation (a vehicle on
-- another one's square, a towed one let go): the unit menu's first read of the pad goes there instead.
--   --var CONFIRM=3   "crush the empty vehicle"; 7: "will be detached"
-- The call is changed before the menu first opens: later the CPU runs it from its instruction cache.
local ram, SITE, JAL = PCSX.getMemPtr(), 0x5FB80, 0x0C000000 + 0x617A4 / 4
L.on_exec(0x800617A4, function()
  local r = PCSX.getRegisters().GPR.n
  r.a0, r.a1 = CONFIRM, CONFIRM + 1  -- its two lines in the table at 0x8009FAE4
  L.log("CONFIRM " .. CONFIRM)
end)
L.on_frame(function(n)
  if n == 1500 then for i = 0, 3 do ram[SITE + i] = math.floor(JAL / 256 ^ i) % 256 end end
end)
