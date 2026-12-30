-- Is a stretch of RAM really free? Fills it with a pattern and reports whatever changes it. Unlike a write watch this
-- also sees CD and GPU transfers. Used by tools/freeram.py on the original disc.
--   FREE FROM..TO bytes set before the fill, then one "HIT frame lo hi" line per change, "SENTINEL ok|hit" at the end
local ffi = require("ffi")
local FROM, SIZE, FILL_AT = 0x100000, 0x10000, 900
local ram = ffi.cast("uint8_t*", PCSX.getMemPtr())
local pattern, hits = ffi.new("uint8_t[?]", SIZE), 0
for i = 0, SIZE - 1 do pattern[i] = bit.band(i * 7 + bit.rshift(i, 8) * 13 + 0x5A, 0xFF) end
ffi.cdef("int memcmp(const void *a, const void *b, size_t n);")

-- mpd_read(file, sector, sectors, destination): who loads into the range
L.on_exec(0x800150E8, function()
  local r = PCSX.getRegisters().GPR.n
  local to, size = bit.band(tonumber(r.a3), 0x1FFFFF), tonumber(r.a2) * 2048
  if to < FROM + SIZE and to + size > FROM then
    L.log(string.format("LOAD f%d file %d sector %X x%X to %06X from %08X", L.frame, tonumber(r.a0), tonumber(r.a1),
                        tonumber(r.a2), to, bit.band(tonumber(r.ra), 0x1FFFFFFF) + 0x80000000))
  end
end)
L.on_exec(0x80017F80, function() L.log("MOVIE f" .. L.frame) end)  -- play_movie
local function to_range(what) return function(addr)  -- the address of a DMA (CD, GPU) into the range
  local r = PCSX.getRegisters()
  for i = 1, 31 do
    local v = bit.band(tonumber(r.GPR.r[i]), 0x1FFFFF)
    if v >= FROM and v < FROM + SIZE then
      L.log(string.format("DMA %s f%d r%d=%06X pc=%08X ra=%08X", what, L.frame, i, v, r.pc, tonumber(r.GPR.n.ra)))
    end
  end
end end
L.on_write(0x1F8010B0, 0x1F8010B3, to_range("cd"))
L.on_write(0x1F8010A0, 0x1F8010A3, to_range("gpu"))
local wrote = {}
L.on_write(0x80000000 + FROM, 0x80000000 + FROM + SIZE - 1, function(addr)
  local pc = L.pc()
  if not wrote[pc] then
    wrote[pc] = true
    L.log(string.format("CPU f%d pc=%08X addr=%08X ra=%08X", L.frame, pc, addr or 0,
                        tonumber(PCSX.getRegisters().GPR.n.ra)))
  end
end)

L.on_frame(function(f)
  if f == FILL_AT then
    local set = 0
    for i = 0, SIZE - 1 do if ram[FROM + i] ~= 0 then set = set + 1 end end
    L.log(string.format("FREE %06X..%06X %d bytes set before the fill", FROM, FROM + SIZE - 1, set))
    ffi.copy(ram + FROM, pattern, SIZE)
  elseif f > FILL_AT then
    if ffi.string(ram + FROM, SIZE) ~= ffi.string(pattern, SIZE) then
      local lo, hi
      for i = 0, SIZE - 1 do if ram[FROM + i] ~= pattern[i] then lo = lo or i; hi = i end end
      hits = hits + 1
      L.log(string.format("HIT f%d %06X..%06X", f, FROM + lo, FROM + hi))
      ffi.copy(ram + FROM, pattern, SIZE)
    end
    if f % 100 == 0 then L.log("SENTINEL " .. f .. (hits == 0 and " ok" or " hit")) end
  end
end)
