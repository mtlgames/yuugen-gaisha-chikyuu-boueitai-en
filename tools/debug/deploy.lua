-- Lets any mission deploy from its formation screen: the crew each squad needs (0x800BB12E, a halfword a squad)
-- becomes the crew it has (the screen's own count on the stack, 0x801FFE40).
local ram = require("ffi").cast("uint16_t*", PCSX.getMemPtr())
L.on_frame(function(f)
  if f < 2200 or f > 2400 then return end
  for k = 0, 2 do
    local need, have = 0xBB12E / 2 + k, 0x1FFE40 / 2 + k
    if ram[need] > 0 and ram[need] <= 8 and ram[have] > 0 and ram[have] <= 8 and ram[need] ~= ram[have] then
      L.log(string.format("DEPLOY f%d squad %d needs %d, has %d", f, k + 1, ram[need], ram[have]))
      ram[need] = ram[have]
    end
  end
end)
