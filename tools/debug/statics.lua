-- Use after warp.lua (--debugger). Shows every string of a table in the places where a scene draws one of them:
--   --var "SETS={{0x8009A514,0x8009A528,..},{..}}" --var SWAP_AT=1800
-- From frame SWAP_AT on, each place that draws a string of a set gets another one of it, all new on every page, and a
-- shot page_<n>.png is taken of each page. A screen that draws its text once is rewound for each page to a snapshot
-- from just before it did, and the pad steps since then are pressed again. Stops when every string has been drawn.
-- "BOX swap <address> <x> <y>" logs what was drawn, for tools/tour.py; "NOT DRAWN set <i>" names a set the scene never
-- draws.
local LIVE_PAGE, QUIET, EVERY, FADE = 16, 40, 30, 130  -- frames: a page of a live screen; between two screens' draws;
                                                      -- between snapshots; until a screen has faded in
-- Calls whose string the game then writes digits into, tiles 3 and 4 of the plan summary's date: a shorter string there
-- makes it write past the buffer and hang.
local KEEP = { [0x8003D31C] = true }
local member, places, count, todo = {}, {}, {}, {}
for i, set in ipairs(SETS or {}) do
  places[i], count[i], todo[i] = {}, 0, 0
  for _, ptr in ipairs(set) do
    member[ptr % 0x20000000] = i
    todo[i] = todo[i] + 1
  end
end

local steps, queued, press = {}, 0, L.press
function L.press(spec, frames)
  queued = math.max(queued, L.frame)
  steps[#steps + 1] = { spec = spec, from = queued, to = queued + frames }
  queued = queued + frames
  press(spec, frames)
end

local page, since, seen, shift = nil, 0, {}, {}
local recent, recent_at, before, before_at, first, last, length
local function swap()
  local r = PCSX.getRegisters().GPR.n
  local i = member[r.a1 % 0x20000000]
  if not i or KEEP[r.ra] then return end
  if not page then
    if not last or L.frame - last > QUIET then before, before_at, first = recent, recent_at, L.frame end
    last = L.frame
    return
  end
  local key = r.ra .. ":" .. r.a2
  if not places[i][key] then
    places[i][key] = count[i]
    count[i] = count[i] + 1
  end
  local set = SETS[i]
  local ptr = set[(page * (shift[i] or 0) + places[i][key]) % #set + 1]
  r.a1 = ptr
  if not seen[ptr] then seen[ptr] = true; todo[i] = todo[i] - 1 end
  local s = string.format("BOX swap %08X %d %d", ptr, r.a2 % 65536, math.floor(r.a2 / 65536) % 65536)
  if not seen[s] then L.log(s); seen[s] = true end
end
L.on_exec(0x80017838, swap)
L.on_exec(0x80017A28, swap)

local function gcd(a, b) while b > 0 do a, b = b, a % b end return a end

local function rewind()
  if not before then return end
  PCSX.loadSaveState(before)
  local at = before_at
  for _, s in ipairs(steps) do
    if s.to > before_at and s.from < last then
      if s.from > at then press("-", s.from - at); at = s.from end
      press(s.spec, s.to - at)
      at = s.to
    end
  end
end

L.on_frame(function(n)
  if not page then
    if n >= SWAP_AT then
      if last and n - last > 4 then
        length = first - before_at + math.min(n - first, last - first + FADE)
      else
        length, before = LIVE_PAGE, nil
      end
      page, since = 0, n
      rewind()
    elseif n % EVERY == 0 and n > SWAP_AT - 1200 then
      recent, recent_at = PCSX.createSaveState(), n
    end
    return
  end
  if n - since < length then return end
  L.shot(string.format("page_%03d.png", page))
  local left = 0
  for i in ipairs(SETS) do
    if page == 0 then
      -- No common factor with the set's size: a single place then goes through all of it as well.
      shift[i] = math.max(1, count[i])
      while gcd(shift[i], #SETS[i]) > 1 do shift[i] = shift[i] - 1 end
      if count[i] == 0 then L.log("NOT DRAWN set " .. i) end
    end
    if count[i] > 0 then left = left + todo[i] end
  end
  if left == 0 or page == 199 then L.log("STATICS_DONE pages " .. page + 1 .. " left " .. left); return L.finish(0) end
  page, since = page + 1, n
  rewind()
end)
