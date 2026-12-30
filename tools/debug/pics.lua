-- Use after warp.lua (--debugger). Logs every EARTH.MPD picture the game loads: "PIC <slot> <slots> pc=<event offset>".
--   --var "SWAP={[1522]=1421,[1523]=1422}"  loads picture 1421 where the scene asks for 1522, and so on.
local ram = PCSX.getMemPtr()
local function word(p)
  p = p % 0x200000
  return ram[p] + ram[p+1]*256 + ram[p+2]*65536 + ram[p+3]*16777216
end
local seen = {}
L.on_exec(0x800150E8, function()  -- mpd_read(file, sector, sectors, buffer)
  local r = PCSX.getRegisters().GPR.n
  if r.a0 ~= 0 then return end
  local slot = math.floor(r.a1 / 33)
  if SWAP and SWAP[slot] then
    r.a1 = r.a1 + (SWAP[slot] - slot) * 33
    slot = SWAP[slot]
  end
  local s = string.format("PIC %d %.1f pc=%X", slot, r.a2 / 33, word(0x800BB110) % 0x10000)
  if not seen[s] then L.log(s); seen[s] = true end
end)
