-- A probe for look.sh: how many frames of the display had no new place for the sprites
-- because the program was late, while a fight goes on. IK_MAP is the link map, and the keys
-- of next.lua do not exist here: the demo runs. The last line of the log has the result.
local m = manager.machine
local mem, ports = m.devices[":maincpu"].spaces["program"], m.devices[":maincpu"].spaces["io"]
local address = {}
for l in io.lines(os.getenv("IK_MAP")) do
    local n, a = l:match("^(_[%w_]+)%s*= %$(%x+)")
    if n then address[n:sub(2)] = tonumber(a, 16) & 0xFFFF end
end
local frames, late, pictures, worst, sound = 0, 0, 0, 0, 0
local from
press = ports:install_read_tap(0x00FE, 0xFFFE, "keys", function(a, v)
    if m.time:as_double() < 12 then return end
    if a & 0xFF == 0xFE and a & 0x0800 == 0 and mem:read_u8(address.part) == 0 then return v & ~1 end      -- key 1: the part
    if a & 0xFF == 0xFE and a & 0x0200 == 0 then return v & ~0x10 end       -- G starts the demo
end)
taps = {
    mem:install_write_tap(address.tiles_half, address.tiles_half, "picture", function() pictures = pictures + 1 from = 0 end),
    mem:install_write_tap(address.view_n, address.view_n, "stop", function() from = nil end),
    mem:install_write_tap(address.ticks, address.ticks, "frame", function(_, v)
        if not from or v == 0 then return end
        from = from + 1
        if from > 14 then from = nil return end         -- something else than a pass
        frames = frames + 1
        if v > 1 then late = late + 1 end
        if v > worst then worst = v end
    end),
}
done = emu.add_machine_frame_notifier(function()
    if m.time:as_double() > 55 and not said then
        said = true
        print(string.format("harness: expect work: %d pictures, %d frames, %d late, %d at most waited MATCH", pictures, frames, late, worst))
    end
end)
