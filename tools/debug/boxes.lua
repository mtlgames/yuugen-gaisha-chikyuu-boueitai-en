-- Use after warp.lua. Capture where each renderer actually receives text.
local ram = PCSX.getMemPtr()
local function word(p)
  p = p % 0x200000
  return ram[p]+ram[p+1]*256+ram[p+2]*65536+ram[p+3]*16777216
end
local seen = {}
if STOCK then
  -- Seed one researchable item and a non-empty loadout detail selection.
  L.on_exec(0x8004285C, function()
    ram[0xB9F00 + 0x398] = 2
    ram[0xB9F00 + 0x390] = 0
  end)
  L.on_exec(0x8004DD0C, function()
    PCSX.getRegisters().GPR.n.a2 = 1
  end)
end
local function note(kind, ptr, xy, caller)
  local s = string.format("BOX %s %08X %d %d %08X", kind, ptr, xy % 65536,
                          math.floor(xy / 65536) % 65536, caller)
  if not seen[s] then L.log(s); seen[s] = true end
end
L.on_exec(0x8001573C, function()
  local r = PCSX.getRegisters().GPR.n
  note("mess", word(word(0x800B9B6C) + (r.a1 % 65536)*4), r.a2*4, r.ra)
end)
L.on_exec(0x80017838, function()
  local r = PCSX.getRegisters().GPR.n
  note("static", r.a1, r.a2, r.ra)
end)
L.on_exec(0x80017A28, function()
  local r = PCSX.getRegisters().GPR.n
  note("small", r.a1, r.a2, r.ra)
end)
