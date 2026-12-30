-- String Viewer for Yuugen Gaisha Chikyuu Boueitai (PS1, SLPS_020.24):
-- Renders any range of strings from any MESS.MPD block (0..36, 99) or EXE set_mess_base table
-- through the game's real dialogue box (open_mess_win / mess_update), taking a screenshot of every
-- page and logging "TEXT <blk>:<id> <hex_ptr>" for textcover.py.
--
-- Usage:
--   python -X utf8 tools/skill.py emu.py build/yuugen-gaisha-chikyuu-boueitai_en.cue --out work/qa/viewer_b01 \
--       --script tools/debug/viewer.lua --var "BLK=1" --var "FROM_ID=0" --var "TO_ID=5" --frames 4000 --debugger --sheet
--   # Or EXE static mess table (e.g. memcard prompts 0x800991A8):
--   python -X utf8 tools/skill.py emu.py build/yuugen-gaisha-chikyuu-boueitai_en.cue --out work/qa/viewer_exe \
--       --script tools/debug/viewer.lua --var "TABLE_ADDR=0x800991A8" --var "FROM_ID=0" --var "TO_ID=5" --frames 4000 --debugger --sheet
--
-- Variables (--var):
--   BLK        : MESS.MPD block index (0..36, 99; default 1)
--   TABLE_ADDR : Optional RAM pointer table address (overrides MESS.MPD base 0x800E0000)
--   FROM_ID    : First string ID (default 0)
--   TO_ID      : Last string ID inclusive (default FROM_ID + 3)
--   FAST_TYPE  : 1 (default) sets MsgWin fast-forward bit 1 so pages finish quickly

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function peek16(a) return peek(a) + peek(a + 1) * 256 end
local function peek32(a)
  return peek(a) + peek(a + 1) * 256 + peek(a + 2) * 65536 + peek(a + 3) * 16777216
end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function poke32(a, v)
  poke(a, v)
  poke(a + 1, math.floor(v / 256))
  poke(a + 2, math.floor(v / 65536))
  poke(a + 3, math.floor(v / 16777216))
end

local BLK = BLK or 1
local FROM_ID = FROM_ID or 0
local TO_ID = TO_ID or (FROM_ID + 3)
local FAST_TYPE = (FAST_TYPE == nil) and 1 or FAST_TYPE
local UNIQUE_ONLY = (UNIQUE_ONLY == nil) and 1 or UNIQUE_ONLY

local MODE_ADDR    = 0x800B9D48
local SKIP_OP_ADDR = 0x800B9B30
local MESS_BASE    = 0x800B9B6C  -- 0x174($gp)
local EV_PC_ADDR   = 0x800BB110
local EVENT_BUF    = 0x80110000
local MSGWIN_BASE  = 0x800BA5E8  -- slot * 0x44
local DIALOGUE_OFF = 0x00824     -- EVENT blk 1: portrait/box setup + op 0x31 @ 0x0082C
local OP31_ADDR    = EVENT_BUF + 0x0082C

local cur_id = FROM_ID
local active_slot = -1
local page = 0
local ready = false
local shot_pending = false
local wait_frames = 0
local last_ptr = -1
local stuck = 0
local done_all = false
local seen_ptrs = {}
local shown_count = 0
local patched_fffe_addr = nil

local function byte_mode() return peek32(0x80015904) == 0x90420000 end
local function token(ptr)
  if byte_mode() then return 0xff00 + peek(ptr) end
  return peek16(ptr)
end

local function patch_fffe(ptr)
  -- Restore any previous 0xFFFE -> 0xFFFF temporary patch
  if patched_fffe_addr then
    poke(patched_fffe_addr, 0xFE)
    patched_fffe_addr = nil
  end
  -- Scan up to 512 halfwords for terminator; if 0xFFFE (end without wait), turn it into 0xFFFF so viewer shoots it
  for i = 0, 511 do
    local a = ptr + i * (byte_mode() and 1 or 2)
    local c = token(a)
    if c == 0xFFFF or c == 0xFFFA then break end
    if c == 0xFFFE then
      poke(a, 0xFF)
      patched_fffe_addr = a
      break
    end
  end
end

local function next_valid_id(id)
  if TABLE_ADDR then poke32(MESS_BASE, TABLE_ADDR) end
  local tbl = peek32(MESS_BASE)
  local max_id = TO_ID
  if not TABLE_ADDR then
    local first = peek32(tbl)
    if first > tbl then
      local tbl_n = math.floor((first - tbl) / 4) - 1
      if max_id > tbl_n then max_id = tbl_n end
    end
  end
  while id <= max_id do
    local ptr = peek32(tbl + id * 4)
    if ptr >= 0x80010000 and ptr < 0x80200000 then
      if UNIQUE_ONLY == 0 or not seen_ptrs[ptr] then
        seen_ptrs[ptr] = true
        return id, ptr
      end
    end
    id = id + 1
  end
  return nil, nil
end

-- Hook 1: At op 0x5A epilogue (0x80036364), jump to EVENT blk 1 dialogue box setup (0x00824)
local ev_jumped = false
L.on_exec(0x80036364, function()
  if not ev_jumped then
    ev_jumped = true
    poke32(EV_PC_ADDR, EVENT_BUF + DIALOGUE_OFF)
    L.log(string.format("VIEWER_START blk=%d from=%d to=%d unique=%d", BLK, FROM_ID, TO_ID, UNIQUE_ONLY))
  end
end)

-- Hook 2: At open_mess_win(slot, msg_id, packed_xy) entry (0x8001573C), inject cur_id!
L.on_exec(0x8001573C, function()
  if not ev_jumped or done_all then return end
  local regs = PCSX.getRegisters().GPR.n
  local nid, ptr = next_valid_id(cur_id)
  if not nid then
    done_all = true
    L.log(string.format("VIEWER_DONE blk=%d shown=%d", BLK, shown_count))
    L.stop()
    return
  end
  cur_id = nid
  shown_count = shown_count + 1
  patch_fffe(ptr)
  regs.a1 = cur_id
  active_slot = regs.a0 % 7
  poke(MSGWIN_BASE + active_slot * 0x44, 1)         -- a kept window ({wait_keep}) would end the next string unseen
  poke(MSGWIN_BASE + active_slot * 0x44 + 0x19, 0)
  page = 0
  ready = true
  shot_pending = false
  wait_frames = 0
  last_ptr = -1
  L.log(string.format("TEXT %08X blk=%d id=%d", ptr, BLK, cur_id))
end)

-- Hook 3: At op 0x31 completion (0x800345DC: sw $v0, -0x4ef0($a3) — ONLY reached when done==2!),
-- advance cur_id & rewrite $v0 back to OP31_ADDR so op 0x31 loops to the next string!
L.on_exec(0x800345DC, function()
  if not ready or done_all then return end
  ready = false
  cur_id = cur_id + 1
  if cur_id > TO_ID then
    done_all = true
    L.log(string.format("VIEWER_DONE blk=%d shown=%d", BLK, shown_count))
    L.stop()
  else
    PCSX.getRegisters().GPR.n.v0 = OP31_ADDR
  end
end)

local patched = false
L.on_frame(function(n)
  -- Skip opening movie
  if peek16(MODE_ADDR) == 0x20 and peek32(SKIP_OP_ADDR) ~= 0x64 then
    poke32(SKIP_OP_ADDR, 0x64)
  end

  -- Patch DATA.MPD chunk 1 -> op 0x5A load EVENT blk 1 + MESS blk BLK
  if not patched and peek(EVENT_BUF) == 0x66 and peek(EVENT_BUF + 1) == 0x00 and peek(EVENT_BUF + 2) == 0xFC then
    patched = true
    poke(EVENT_BUF + 0, 0x5A)
    poke(EVENT_BUF + 1, 0x00)
    poke(EVENT_BUF + 2, 1)    -- EVENT.MPD blk 1 (contains dialogue box setup at 0x00824)
    poke(EVENT_BUF + 3, BLK)  -- MESS.MPD blk BLK
    L.press("-", 150)
    L.press("start", 8)
    L.press("-", 75)
    L.press("circle", 8)
  end

  -- Drive active MsgWin: fast-forward typing, shoot each completed page, then advance
  if ready and not done_all and active_slot >= 0 then
    local base = MSGWIN_BASE + active_slot * 0x44
    local st_word = peek(base)
    local st = st_word % 16
    local ptr = peek32(base + 4)
    local done_flag = peek(base + 0x19)

    if FAST_TYPE ~= 0 and st == 8 then
      poke(base, st_word + 2) -- bit 1 = fast-forward
    end

    local code = (ptr >= 0x80010000 and ptr < 0x80200000) and token(ptr) or 0
    local is_wait = (code == 0xFFF8 or code == 0xFFFD or code == 0xFFFA or code == 0xFFFF)
    local is_end_keep = (st == 4 or done_flag == 2)

    if is_wait and ptr == last_ptr then  -- the game missed the press: press again
      stuck = stuck + 1
      if stuck == 40 then
        stuck = 0
        L.press("circle", 4)
        L.press("-", 4)
      end
    end

    if (is_wait or is_end_keep) and ptr ~= last_ptr then
      stuck = 0
      if not shot_pending then
        shot_pending = true
        wait_frames = 3 -- allow GPU to finish presenting full page
      elseif wait_frames > 0 then
        wait_frames = wait_frames - 1
      else
        page = page + 1
        local prefix = TABLE_ADDR and string.format("t%08X", TABLE_ADDR) or string.format("b%02d", BLK)
        L.shot(string.format("%s_%04d_p%d.png", prefix, cur_id, page))
        last_ptr = ptr
        shot_pending = false
        if is_wait then
          L.press("circle", 4)
          L.press("-", 4)
        elseif is_end_keep then
          -- 0xFFFE / 0xFFFA ended without closing: mark done=2 and close slot so op 0x31 completes
          poke(base, 1)
          poke(base + 0x19, 2)
        end
      end
    end
  end
end)
