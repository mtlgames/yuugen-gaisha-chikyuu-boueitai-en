-- Debug warp (Yuugen Gaisha Chikyuu Boueitai, PS1 SLPS_020.24):
-- From a cold boot, skip the opening movie (unless keep_opening), wait for title_screen to load
-- DATA.MPD chunk 1 at 0x80110000, patch the entry event bytecode, and trigger the scene.
--
-- Usage:
--   python -X utf8 tools/skill.py emu.py build/yuugen-gaisha-chikyuu-boueitai_en.cue --out work/qa/warp \
--       --script tools/debug/warp.lua --var "SCENE='logos_desktop'" --frames 1800 --debugger --sheet
--   python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv \
--       --rom build/yuugen-gaisha-chikyuu-boueitai_en.cue --warp tools/debug/warp.lua --out work/states --debugger --jobs 4
--
-- Options (--var NAME=1):
--   GOD=1   : Battle survivability helper
--   FAST=1  : Instant text typewriter (MsgWin fast-forward), max funds, all 7 idols active, all 128 mails unlocked
--   NOENC=1 : No-op (game has no random encounters; battles are scripted)
--
-- Dynamic scene names (in addition to SCENES below):
--   ep01_card .. ep15_card   : Chapter title card 1..15 (TIM 1444..1458)
--   movie_0 .. movie_6       : MOVIE.STR stream 0..6
--   battle_m01 .. battle_m21 : Tactical mission 1..21 formation screen
--   basemap_00 .. basemap_17 : Base location map card 0..17 (TIM 1338..1355)

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function peek16(a) return peek(a) + peek(a + 1) * 256 end
local function peek32(a)
  return peek(a) + peek(a + 1) * 256 + peek(a + 2) * 65536 + peek(a + 3) * 16777216
end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function poke16(a, v) poke(a, v); poke(a + 1, math.floor(v / 256)) end
local function poke32(a, v)
  poke(a, v)
  poke(a + 1, math.floor(v / 256))
  poke(a + 2, math.floor(v / 65536))
  poke(a + 3, math.floor(v / 16777216))
end

-- Key RAM addresses (verified in docs/re/memory.md)
local MODE_ADDR       = 0x800B9D48  -- uint16 main game mode bitmask (1=event, 2=LOG.OS, 4=battle, 8=weekly, 0x20=title, 0x40=extras)
local SKIP_OP_ADDR    = 0x800B9B30  -- uint32 == 0x64 skips opening movie on title entry
local EV_PC_ADDR      = 0x800BB110  -- uint32 active EVENT.MPD PC
local EV_VARS_ADDR    = 0x800BB118  -- uint8[16] event script variables (+8 = episode 1..15, +14 = base room 0..17)
local SAVE_BASE       = 0x800B9F00  -- core save struct (0x580 bytes)
local MSGWIN_BASE     = 0x800BA5E8  -- 7 MsgWin structs (0x44 bytes each)
local EVENT_BUF       = 0x80110000  -- DATA.MPD chunk 1 / EVENT.MPD load buffer

local function title_to_newgame(extra)
  local p = { {"-", 150}, {"start", 8}, {"-", 75}, {"circle", 8} }
  if extra then
    for _, step in ipairs(extra) do p[#p + 1] = step end
  end
  return p
end

local function mash_circle(count, gap)
  local t = {}
  for _ = 1, count do
    t[#t + 1] = {"circle", 6}
    t[#t + 1] = {"-", gap or 18}
  end
  return t
end

local function concat_presses(...)
  local out = {}
  for _, list in ipairs({...}) do
    for _, step in ipairs(list) do out[#out + 1] = step end
  end
  return out
end

local SCENES = {
  -- Title & Extras
  title = {
    stay_title = true,
    presses = { {"-", 180}, {"start", 8} },
  },
  title_extras = {
    stay_title = true,
    unlock_extras = true,
    presses = { {"-", 180}, {"start", 8} },
  },
  title_load = {
    op = { 0x56, 0x00, 0xFE, 0x00 },
    presses = title_to_newgame(),
  },
  extras_menu = {
    stay_title = true,
    unlock_extras = true,
    presses = {
      {"-", 160}, {"start", 8}, {"-", 60},
      {"down", 6}, {"-", 20}, {"down", 6}, {"-", 20}, {"down", 6}, {"-", 20},
      {"circle", 8},
    },
  },
  extras_movie = {
    stay_title = true,
    unlock_extras = true,
    presses = {
      {"-", 160}, {"start", 8}, {"-", 60},
      {"down", 6}, {"-", 20}, {"down", 6}, {"-", 20}, {"down", 6}, {"-", 20},
      {"circle", 8}, {"-", 260}, {"circle", 8},
    },
  },
  extras_sound = {
    stay_title = true,
    unlock_extras = true,
    presses = {
      {"-", 160}, {"start", 8}, {"-", 60},
      {"down", 6}, {"-", 20}, {"down", 6}, {"-", 20}, {"down", 6}, {"-", 20},
      {"circle", 8}, {"-", 260}, {"down", 6}, {"-", 30}, {"circle", 8},
    },
  },
  extras_song = {
    stay_title = true,
    unlock_extras = true,
    presses = {
      {"-", 160}, {"start", 8}, {"-", 60},
      {"down", 6}, {"-", 20}, {"down", 6}, {"-", 20}, {"down", 6}, {"-", 20},
      {"circle", 8}, {"-", 260}, {"down", 6}, {"-", 30}, {"down", 6}, {"-", 30}, {"circle", 8},
    },
  },

  -- New Game & Setup
  opening_narration = {
    op = { 0x5A, 0x00, 12, 12 },
    ev_jump = 0x01A84,
    presses = title_to_newgame(),
  },
  name_entry = {
    op = { 0x56, 0x00, 0xFF, 0x00 },
    setup_save = "skip_intro",
    presses = title_to_newgame(),
  },
  name_entry_alpha = {
    op = { 0x56, 0x00, 0xFF, 0x00 },
    setup_save = "skip_intro",
    presses = title_to_newgame({ {"-", 520}, {"r1", 8} }),
  },
  idol_select = {
    op = { 0x59, 0x00, 0x00, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame(),
  },

  -- LOG.OS Desktop & Applications (blk 37 returns immediately from EVENT.MPD)
  logos_desktop = {
    op = { 0x56, 0x00, 0x25, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame(),
  },
  logos_mail = {
    op = { 0x56, 0x00, 0x25, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame({ {"-", 400}, {"up", 6}, {"-", 25}, {"up", 6}, {"-", 25}, {"circle", 8} }),
  },
  logos_mail_open = {
    op = { 0x56, 0x00, 0x25, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame({
      {"-", 400}, {"up", 6}, {"-", 25}, {"up", 6}, {"-", 25}, {"circle", 8},
      {"-", 260}, {"circle", 8},
    }),
  },
  logos_system_saveload = {
    op = { 0x56, 0x00, 0x25, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame({ {"-", 400}, {"up", 6}, {"-", 25}, {"circle", 8} }),
  },
  logos_system_config = {
    op = { 0x56, 0x00, 0x25, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame({ {"-", 400}, {"up", 6}, {"-", 25}, {"circle", 8}, {"-", 260}, {"l1", 8} }),
  },
  logos_schedule = {
    op = { 0x56, 0x00, 0x25, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame({ {"-", 400}, {"circle", 8} }),
  },
  logos_database_status = {
    op = { 0x56, 0x00, 0x25, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame({ {"-", 400}, {"down", 6}, {"-", 25}, {"circle", 8} }),
  },
  logos_database_profile = {
    op = { 0x56, 0x00, 0x25, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame({ {"-", 400}, {"down", 6}, {"-", 25}, {"circle", 8}, {"-", 300}, {"right", 8} }),
  },
  logos_database_vehicle = {
    op = { 0x56, 0x00, 0x25, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame({ {"-", 400}, {"down", 6}, {"-", 25}, {"circle", 8}, {"-", 300}, {"r1", 8} }),
  },
  logos_activity_plan = {
    op = { 0x57, 0x00, 0x00, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame(),
  },
  lineup_summary = {
    op = { 0x57, 0x00, 0x00, 0x00 },
    setup_save = "logos",
    budget = 5000,  -- ten thousands, so triangle accepts the plan
    presses = title_to_newgame(),
  },
  logos_activity_confirm = {
    op = { 0x57, 0x00, 0x00, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame(),
    force_act_confirm = true,
  },
  logos_equip_dev = {
    op = { 0x58, 0x00, 0x00, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame(),
  },

  -- Weekly Execution / Results & Base Map / Quota
  weekly_results = {
    op = { 0x56, 0x00, 0x25, 0x00 },
    setup_save = "logos",
    presses = title_to_newgame({ {"-", 400}, {"circle", 8} }),
    force_week_end = true,
  },
  quota_eval = {
    op = { 0x5A, 0x00, 3, 3 },
    ev_jump = 0x040C0,
    setup_save = "logos",
    presses = title_to_newgame(),
  },
  base_map = {
    op = { 0x5A, 0x00, 0, 0 },
    ev_jump = 0x0AFBC,
    ev_vars = { [14] = 0 },
    presses = title_to_newgame(),
  },

  -- Story Dialogue, Choices, Special Events & Game Over
  dialogue_story = {
    op = { 0x5A, 0x00, 1, 1 },
    ev_jump = 0x00824,
    presses = title_to_newgame(),
  },
  dialogue_choice = {
    op = { 0x5A, 0x00, 1, 1 },
    ev_jump = 0x00460,
    presses = title_to_newgame(),
  },
  tv_news = {
    op = { 0x5A, 0x00, 5, 11 },
    ev_jump = 0x01250,
    presses = title_to_newgame(),
  },
  newspaper = {
    op = { 0x5A, 0x00, 5, 11 },
    ev_jump = 0x04E40,
    presses = title_to_newgame(),
  },
  schematic = {
    op = { 0x5A, 0x00, 11, 11 },
    ev_jump = 0x090E4,
    presses = title_to_newgame(),
  },
  game_over = {
    op = { 0x5A, 0x00, 36, 36 },
    ev_jump = 0x05A24,
    presses = title_to_newgame(),
  },

  -- Tactical Battles & Results
  battle_safe = {
    op = { 0x4D, 0x00, 0x14, 0x00 },
    presses = title_to_newgame(),
  },
  battle_formation = {
    op = { 0x4D, 0x00, 0x14, 0x00 },
    presses = title_to_newgame({ {"-", 240}, {"cross", 8} }),
  },
  battle_loadout = {
    op = { 0x4D, 0x00, 0x14, 0x00 },
    presses = title_to_newgame({ {"-", 240}, {"cross", 8}, {"-", 650}, {"circle", 8} }),
  },
  battle_map_m01 = {
    op = { 0x4D, 0x00, 0x14, 0x00 },
    presses = title_to_newgame({ {"-", 240}, {"cross", 8}, {"-", 650}, {"triangle", 8}, {"-", 60}, {"circle", 8} }),
  },
  battle_action_m01 = {
    op = { 0x4D, 0x00, 0x14, 0x00 },
    presses = title_to_newgame({ {"-", 240}, {"cross", 8}, {"-", 650}, {"triangle", 8}, {"-", 60}, {"circle", 8} }),
    skip_battle_intro = true,
  },
  battle_formation_m07 = {
    op = { 0x4D, 0x00, 0x1A, 0x00 },
    presses = title_to_newgame({ {"-", 240}, {"cross", 8} }),
  },
  battle_results = {
    op = { 0x4D, 0x00, 0x14, 0x00 },
    presses = title_to_newgame({ {"-", 240}, {"cross", 8}, {"-", 650}, {"triangle", 8}, {"-", 60}, {"circle", 8} }),
    skip_to_battle_results = true,
  },

  -- Ending Credits
  ending_credits = {
    op = { 0x4F, 0x00, 0x00, 0x00 },
    presses = title_to_newgame(),
  },
}

-- Dynamic scene resolver: ep01_card..ep15_card, movie_0..movie_6, battle_m01..battle_m21, basemap_00..basemap_17
local function resolve_scene(name)
  if name then
    local event, block, off = name:match("^event_(%d+)_(%d+)_(%x+)$")
    if event then
      return {op = {0x5A, 0, tonumber(event), tonumber(block)},
              ev_jump = tonumber(off, 16), presses = title_to_newgame(), fast_text = true}
    end
  end
  if not name or name == "" then return nil end
  if SCENES[name] then return SCENES[name] end
  local ep = name:match("^ep(%d%d)_card$")
  if ep then
    local n = tonumber(ep)
    if n >= 1 and n <= 15 then
      return {
        op = { 0x5A, 0x00, 1, 1 },
        ev_jump = 0x11A54,
        ev_vars = { [8] = n },
        presses = title_to_newgame(),
      }
    end
  end
  local mv = name:match("^movie_(%d)$")
  if mv then
    local n = tonumber(mv)
    if n >= 0 and n <= 6 then
      if n == 0 then
        return { keep_opening = true, stay_title = true }
      end
      return {
        op = { 0x4E, 0x00, n, 0x00 },
        presses = title_to_newgame(),
      }
    end
  end
  local bm = name:match("^battle_m(%d%d)$")
  if bm then
    local n = tonumber(bm)
    if n >= 1 and n <= 21 then
      return {
        op = { 0x4D, 0x00, 0x13 + n, 0x00 },
        presses = title_to_newgame({ {"-", 240}, {"cross", 8} }),
      }
    end
  end
  local rm = name:match("^basemap_(%d%d)$")
  if rm then
    local n = tonumber(rm)
    if n >= 0 and n <= 17 then
      return {
        op = { 0x5A, 0x00, 0, 0 },
        ev_jump = 0x0AFBC,
        ev_vars = { [14] = n },
        presses = title_to_newgame(),
      }
    end
  end
  error("warp.lua: no scene " .. tostring(name))
end

local cfg = resolve_scene(SCENE)
if cfg and EXTRA then
  cfg.presses = concat_presses(cfg.presses, EXTRA)
end
local warped = (cfg == nil) -- no SCENE: --sav-cases mode (only cheats & SCENE_FLAG)

-- Register exec hooks at script load (PCSX-Redux requires L.on_exec before L.on_frame)
local ev_jumped = false
local save_seeded = false
if DEBUGGER and cfg then
  if cfg.unlock_extras then
    -- At 0x8004420C (title_screen), return value $v0 of 0x80044890 controls おまけ unlock ($s6)
    L.on_exec(0x8004420C, function()
      PCSX.getRegisters().GPR.n.v0 = 1
    end)
  end
  if cfg.setup_save then
    -- At 0x80014718 (epilogue of New Game init 0x800142BC), seed save struct BEFORE DATA.MPD ch 1 executes!
    L.on_exec(0x80014718, function()
      if not save_seeded then
        save_seeded = true
        poke(SAVE_BASE + 0x3FA, 0x80) -- event flag 506 bit 7: intro already seen
        if cfg.setup_save == "logos" then
          poke(SAVE_BASE + 0x40A, 1); poke(SAVE_BASE + 0x40B, 1); poke(SAVE_BASE + 0x40C, 1)
          poke16(SAVE_BASE + 0x41C, 5); poke16(SAVE_BASE + 0x41E, 2500)
          poke(SAVE_BASE + 0x460, 0xFF); poke(SAVE_BASE + 0x461, 0xFF)
        end
      end
    end)
  end
  if cfg.skip_to_battle_results then
    -- Patch jal 0x80046380 (battle_loop) to nop before battle_entry runs so execution falls straight into jal 0x80047f18 (Mission Results)
    L.on_exec(0x80046040, function()
      poke32(0x80046044, 0)
      poke(SAVE_BASE + 0x351, 0)
      poke(SAVE_BASE + 0x420, 0x60)       -- 96% mission rating
      poke16(SAVE_BASE + 0x422, 1)        -- reward: 1 oku
      poke16(SAVE_BASE + 0x424, 2500)     --         2500 man
      poke16(SAVE_BASE + 0x426, 0)        -- repair: 0 oku
      poke16(SAVE_BASE + 0x428, 1500)     --         1500 man
      L.log("SKIP_TO_BATTLE_RESULTS")
    end)
  end
  if cfg.ev_jump then
    -- At 0x80036364 (epilogue of op 0x5A after mpd_read + 0x800314E8 reset_event_pc)
    L.on_exec(0x80036364, function()
      if not ev_jumped then
        ev_jumped = true
        poke32(EV_PC_ADDR, EVENT_BUF + cfg.ev_jump)
        if cfg.ev_vars then
          for idx, val in pairs(cfg.ev_vars) do
            poke(EV_VARS_ADDR + idx, val)
          end
        end
        L.log(string.format("EV_JUMP %s -> 0x%08X", SCENE, EVENT_BUF + cfg.ev_jump))
      end
    end)
  end
end

local function fast_forward_text()
  for i = 0, 6 do
    local base = MSGWIN_BASE + i * 0x44
    local st = peek(base)
    if (st % 16) == 8 then poke(base, st + 2) end
  end
end

-- PROJECT 4: Opt-in cheats, applied every frame
local function cheats()
  if FAST or (cfg and cfg.fast_text) then
    fast_forward_text()
  end
  if FAST and peek(SAVE_BASE + 0x3FC) ~= 0 then
    poke16(SAVE_BASE + 0x41C, 99)
    poke16(SAVE_BASE + 0x41E, 9999)
    for i = 0, 6 do poke(SAVE_BASE + 0x40A + i, 1) end
    for i = 0, 15 do poke(SAVE_BASE + 0x460 + i, 0xFF) end
  end
end

local week_forced = false
local win_forced = false
local act_forced = false
local last_ok = nil

L.on_frame(function(n)
  cheats()

  -- Skip opening movie unless watching movie_0 or running --sav-cases (cfg == nil)
  if cfg and not cfg.keep_opening then
    if peek16(MODE_ADDR) == 0x20 and peek32(SKIP_OP_ADDR) ~= 0x64 then
      poke32(SKIP_OP_ADDR, 0x64)
    end
  end

  -- Trigger warp once title_screen has loaded DATA.MPD chunk 1 into 0x80110000
  if not warped and cfg then
    if cfg.keep_opening then
      if peek16(MODE_ADDR) == 0x01 then
        warped = true
        L.log("WARP " .. SCENE .. " frame " .. n)
      end
    elseif peek(EVENT_BUF) == 0x66 and peek(EVENT_BUF + 1) == 0x00 and peek(EVENT_BUF + 2) == 0xFC then
      if cfg.op then
        for i = 1, 4 do poke(EVENT_BUF + i - 1, cfg.op[i]) end
      end
      if cfg.skip_to_battle_results then
        -- Patch both jal 0x80046380 calls in battle_entry to nop BEFORE battle_entry is JIT-compiled
        poke32(0x80046044, 0)
        poke32(0x80046198, 0)
      end
      if cfg.budget then
        poke16(0x800BB12E, cfg.budget)  -- the plan's budget (event variables; +0x1C is the oku part)
      end
      if cfg.presses then
        for _, step in ipairs(cfg.presses) do L.press(step[1], step[2]) end
      end
      warped = true
      L.log("WARP " .. SCENE .. " frame " .. n)
    end
  end

  -- Fallback save seeding when running without --debugger
  if not DEBUGGER and warped and cfg and cfg.setup_save and not save_seeded and peek(SAVE_BASE + 0x3FC) == 1 then
    save_seeded = true
    poke(SAVE_BASE + 0x3FA, 0x80)
    if cfg.setup_save == "logos" then
      poke(SAVE_BASE + 0x40A, 1); poke(SAVE_BASE + 0x40B, 1); poke(SAVE_BASE + 0x40C, 1)
      poke16(SAVE_BASE + 0x41C, 5); poke16(SAVE_BASE + 0x41E, 2500)
      poke(SAVE_BASE + 0x460, 0xFF); poke(SAVE_BASE + 0x461, 0xFF)
    end
  end

  -- Activity Confirm shortcut: switch op 0x57 state (gp+0x244 = 0x800B9C3C) to 0xF7 with flag 0x800BA32A=0x80 -> これでいいかしら？
  if warped and cfg and cfg.force_act_confirm and not act_forced and n == 1750 then
    local stp = peek32(0x800B9C3C)
    if stp >= 0x80010000 and stp < 0x80200000 then
      poke(SAVE_BASE + 0x42A, 0x80)
      poke16(stp, 0xF7)
      act_forced = true
      L.log("FORCE_ACT_CONFIRM frame " .. n)
    end
  end

  -- Weekly Results shortcut: trigger desktop fadeout (desk[0]=0, next_mode=3) -> mode 8, then jump day counter to 7 -> 結果報告 (941-942)
  if warped and cfg and cfg.force_week_end and not week_forced then
    if n == 2150 and peek16(MODE_ADDR) == 0x02 then
      poke16(0x800B9D4A, 3)
      local sched = peek32(0x800B9BD8)
      local desk  = peek32(0x800B9BDC)
      if sched >= 0x80010000 and sched < 0x80200000 then poke16(sched, 0x80) end
      if desk  >= 0x80010000 and desk  < 0x80200000 then poke16(desk, 0) end
      L.log("TRIGGER_MODE8 frame " .. n)
    elseif peek16(MODE_ADDR) == 0x08 then
      poke16(SAVE_BASE + 0x4F8, 7)
      if peek16(SAVE_BASE + 0x4F4) >= 1 then
        week_forced = true
        L.log("FORCE_WEEK_END frame " .. n)
      end
    end
  end

  -- Battle Action shortcut: end Mission 1 intro dialogue event (0x800BB14D = 0xFF) so live tactical battle HUD appears
  if warped and cfg and cfg.skip_battle_intro and not win_forced and n == 2800 and peek16(MODE_ADDR) == 0x04 then
    poke(0x800BB14D, 0xFF)
    for i = 0, 6 do poke(MSGWIN_BASE + i * 0x44, 1); poke(MSGWIN_BASE + i * 0x44 + 0x19, 2) end
    win_forced = true
    L.log("SKIP_BATTLE_INTRO frame " .. n)
  end

  -- Scene proof flag check (required by scene_states.py regen)
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
