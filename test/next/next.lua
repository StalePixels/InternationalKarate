-- A probe for pinesy-harness: logs the game on the Next as test/rules/original.c logs the
-- original, with the time in T-states of 3.5 MHz.
-- IK_MAP is the link map, IK_LOG the log, IK_PART the part, IK_PICTURES how many pictures.
-- IK_KEYS and IK_POKES are as in test/rules/plan.h, with row 8 for the joystick. IK_SHOTS has
-- the pictures that are saved as PNG, some frames after they come: "PICTURE+FRAMES PICTURE+FRAMES".
-- IK_SOUND logs each write to the AY (A register value) and to the speaker (O value).
-- IK_60 sets the display to 60 Hz before the game starts.
local pinesy = ...
local m = manager.machine
local cpu = m.devices[":maincpu"]
local mem, ports = cpu.spaces["program"], cpu.spaces["io"]
local out = assert(io.open(os.getenv("IK_LOG"), "w"))
local PICTURES, PART = tonumber(os.getenv("IK_PICTURES") or "300"), tonumber(os.getenv("IK_PART") or "1")
local BASE = { x = 0, y = 2, look = 4, front = 6, ask = 7, move = 9, step = 11, frame = 13, shown = 15, mode = 16, points = 17, digits = 19,
    tick = 31, ones = 32, tens = 33, rounds = 34, blocks = 35, room = 40, laps = 41, extra = 44, seed = 46 }

local address = {}
for l in io.lines(os.getenv("IK_MAP")) do
    local n, a = l:match("^(_[%w_]+)%s*= %$(%x+)")
    if n then address[n:sub(2)] = tonumber(a, 16) & 0xFFFF end
end
local game = assert(address.game)
local function b(n, i) return mem:read_u8(game + BASE[n] + (i or 0)) end
local function two(n) return string.format("%02x%02x", b(n), b(n, 1)) end
local function t() return math.floor(m.time:as_double() * 3500000 + .5) end

local keys, pokes, shots = {}, {}, {}
for l in (os.getenv("IK_KEYS") or ""):gmatch("[^;]+") do
    local f, to, r, k = l:match("(%d+) (%d+) (%d+) (%d+)")
    keys[#keys + 1] = { tonumber(f), tonumber(to), tonumber(r), tonumber(k) }
end
local PLACE = { [0x684D] = "points", [0x684E] = "points1", [0x7366] = "extra", [0x6FAB] = "ones", [0x6FAC] = "tens", [0x6F20] = "room", [0x6F21] = "laps" }
for l in (os.getenv("IK_POKES") or ""):gmatch("[^;]+") do
    local p, a, v = l:match("(%d+) (%d+) (%d+)")
    p, a = tonumber(p), tonumber(a)
    local n = PLACE[a] or PLACE[a - 6]
    pokes[p] = pokes[p] or {}
    table.insert(pokes[p], { n == "points1" and game + BASE.points + 1 or game + BASE[assert(n, a)], tonumber(v) })
end
for p, f in (os.getenv("IK_SHOTS") or ""):gmatch("(%d+)%+(%d+)") do shots[#shots + 1] = { tonumber(p), tonumber(f) } end

local picture, waits, since, part_known, stopped = 0, 0, 0, false, false
local function down(row)
    local at, v = picture + waits * 1000000, 0
    if row == 3 and waits == 0 then return 0 end     -- the question for the part must see its key go up
    for _, k in ipairs(keys) do
        if k[3] == row and at >= k[1] and at < k[2] then v = v | (row == 8 and k[4] or 1 << k[4]) end
    end
    return v
end
local function finish()
    if stopped then return end
    stopped = true
    out:close()
    m:exit()
end

local function line()
    local s = {}
    for i = 0, 9 do s[#s + 1] = string.format("%x", b("digits", i)) end
    return string.format("D %d x=%02x%02x%02x%02x look=%s ask=%s move=%s step=%s frame=%s shown=%02x points=%s digits=%s clock=%02x%02x%02x rounds=%s room=%s time=%d\n",
        picture, b("x"), b("y"), b("x", 1), b("y", 1), two("look"), two("ask"), two("move"), two("step"), two("frame"), b("shown"), two("points"),
        table.concat(s), b("tick"), b("ones"), b("tens"), two("rounds"), two("room"), t())
end

local function started()
    local f = io.open(os.getenv("IK_LOG") .. ".rom", "wb")      -- the random numbers come from here
    for i = 0, 0x3FFF do f:write(string.char(mem:read_u8(i))) end
    f:close()
    taps = {
        mem:install_write_tap(address.tiles_half, address.tiles_half, "picture", function()
            if stopped then return end
            picture = picture + 1
            since = 0
            out:write("F ", b("front"), "\n", line())
            if picture >= PICTURES then return finish() end
            for _, p in ipairs(pokes[picture] or {}) do mem:write_u8(p[1], p[2]) end
        end),
        mem:install_write_tap(game + BASE.mode, game + BASE.mode, "options", function(_, v)
            if v == 2 and not stopped then
                waits = waits + 1
                local s = {}
                for i = 0, 39 do s[#s + 1] = string.char(mem:read_u8(address.best + i)) end
                out:write("T ", table.concat(s), "\nK time=", t(), "\n")
            end
        end),
        mem:install_write_tap(address.view_n, address.view_n, "view", function(_, v) out:write("V ", v, " time=", t(), "\n") end),
        ports:install_read_tap(0x00FE, 0xFFFE, "keys", function(a, v)
            if a & 0xFF ~= 0xFE then return end
            local d = 0
            for row = 0, 7 do
                if (a >> 8) & (1 << row) == 0 then d = d | down(row) end
            end
            return v & ~d
        end),
        os.getenv("IK_SOUND") and ports:install_write_tap(0x00FE, 0xFFFE, "speaker", function(a, v)
            if a & 0xFF == 0xFE then out:write("O ", v, " time=", t(), "\n") end
        end) or false,
        os.getenv("IK_SOUND") and ports:install_write_tap(0xFFFD, 0xFFFD, "register", function(_, v) register = v end) or false,
        os.getenv("IK_SOUND") and ports:install_write_tap(0xBFFD, 0xBFFD, "ay", function(_, v)
            out:write("A ", register, " ", v, " time=", t(), "\n")
        end) or false,
        ports:install_read_tap(0x001F, 0xFF1F, "stick", function(a, v) if a & 0xFF == 0x1F then return down(8) end end),
    }
end

-- The part is chosen when the question is there: page 31 of the program waits for the key.
done = emu.add_machine_frame_notifier(function()
    since = since + 1
    for _, s in ipairs(shots) do
        if not s.done and picture >= s[1] and since >= s[2] then
            s.done = true
            m.video:snapshot()
            if out and not stopped then out:write("SHOT ", s[1], "+", s[2], "\n") end
        end
    end
    if part_known or m.time:as_double() < 8 then return end
    local ok, v = pcall(function() return mem:read_u8(address.frame_time) | mem:read_u8(address.frame_time + 1) << 8 end)
    if os.getenv("IK_60") == "1" and not sixty and m.time:as_double() > 10 then      -- NextReg 5, bit 2
        sixty = true
        local old = ports:read_u8(0x243B)
        ports:write_u8(0x243B, 5)
        ports:write_u8(0x253B, ports:read_u8(0x253B) | 4)
        ports:write_u8(0x243B, old)
    end
    if v >= 900 and v <= 1130 then
        press = press or ports:install_read_tap(0xF7FE, 0xF7FE, "part", function(a, x)
            if not part_known then return x & ~(1 << (PART - 1)) end
        end)
        if mem:read_u8(address.part) == PART then
            part_known = true
            out:write("PART time=", t(), "\n")
            started()
        end
    end
end)
