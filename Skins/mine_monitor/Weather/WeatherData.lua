-- WeatherData.lua - Open-Meteo JSON parser for Rainmeter.
-- Encoding: ASCII ONLY. All CJK text is defined in the skin ini files.
--
-- 2026-12-02 changes
--   * shortDate() fixed.
--     The old pattern '^(%d%d%-%d%d)' matched the YEAR digits of "2026-12-02"
--     and rendered "20-26", so the forecast date column looked broken.
--     Month and day are now pulled out explicitly and rendered as MM/DD.
--   * Added daily precipitation_sum -> ValRainSum (rainfall total of today).
--   * Added the "next 2 hours" precipitation chart.
--     The API is queried with minutely_15 (15 minute steps). We take 8
--     consecutive slots starting from the one that contains "now" (converted
--     into the city timezone through utc_offset_seconds), so 8 * 15min = 2h.
--       bar height  = precipitation amount (mm)
--       label above = precipitation probability (%)
--       label below = slot start time (HH:MM)
--
-- 2026-12-02 (second pass) changes
--   1) The lone "%" characters under the chart are gone.
--      Root cause: the ini said Text=#PPn#% -- that "%" was a literal in the
--      ini file. Whenever the API reported a 0 % probability and Lua blanked
--      #PPn#, the meter still painted a lonely "%".
--      Lua now writes the COMPLETE label ("35%", "0%", or nothing at all
--      when the slot has no data) into #PPn# and the ini only prints #PPn#.
--   2) "Peak 0.0 mm" and "No precipitation expected" no longer overlap.
--      They used to be two meters placed on the very same spot, and the
--      runtime Visible toggle did not hide the inactive one, so both
--      sentences were painted over each other and looked like garbage.
--      There is now a single meter; Lua writes the whole sentence into
--      #PrecipPeak#.
--   3) Every shape is now "exactly one rectangle per meter".
--      Proof of the old bug: the probability gauge of the FIRST row was
--      painted as a full width blue bar while the number right next to it
--      read "0 %". WeatherData.lua never emitted anything blue for that row
--      -- the generated string only contained a 28 px pale background slot
--      for row 1 and a 2.24 px blue bar on row 3. The extra blue bar could
--      therefore not come from the Lua logic: Rainmeter mixes up the styles
--      of a Shape option that holds several rectangles with several
--      "Fill Color" entries, and only the first rectangle survives.
--      The gauge is now split into MeterGauge1..3 and the bars into
--      MeterBar1..8, so every Shape option carries one rectangle and one
--      Fill Color and there is nothing left to mix up.
--   4) numberArray() used a pattern that silently skipped "null" entries,
--      which shifted every later value of a daily array to the left (day 2
--      could show day 3's precipitation probability). The daily arrays are
--      now parsed with splitArray(), which keeps empty slots in place.

local rawMeasure
local lastChartShapes = {}
local lastGaugeShapes = {}
local hasChart = false

local CITIES = {
    gz = {23.1291, 113.2644},
    bj = {39.9042, 116.4074},
    sh = {31.2304, 121.4737},
    sz = {22.5431, 114.0579},
}

-- Chart geometry (skin coordinates, must match WeatherDetailed.ini)
local CHART_SLOTS    = 8      -- 8 slots * 15 min = 2 hours
local CHART_LEFT     = 16
local CHART_RIGHT    = 304
local CHART_BAR_W    = 18
local CHART_TOP      = 294
local CHART_BASELINE = 330
-- The three forecast rows carry a probability bar right underneath the
-- percentage. One meter per row, one rectangle per meter.
local GAUGE_LEFT     = 272
local GAUGE_W        = 32
local GAUGE_H        = 3
local GAUGE_ROWS     = {131, 157, 183}

function Initialize()
    rawMeasure = SKIN:GetMeasure('WeatherRaw')
    -- The 2 hour chart only exists in the detailed layout. The switch is read
    -- from an option of this very measure (SELF:GetOption), so the compact and
    -- standard layouts simply never build the chart.
    hasChart = SELF:GetOption('HasPrecipChart', '0') == '1'
end

function Update()
    Parse()
    return 1
end

-- Called from WeatherMenu via !CommandMeasure WeatherData "SetCity('bj')" "sideCat\Weather"
function SetCity(key)
    local c = CITIES[key]
    if not c then return end
    SKIN:Bang('!SetVariable', 'Latitude', tostring(c[1]))
    SKIN:Bang('!SetVariable', 'Longitude', tostring(c[2]))
    SKIN:Bang('!SetVariable', 'CityKey', key)
    SKIN:Bang('!UpdateMeasure', 'MeasureCity')
    SKIN:Bang('!WebParser:Refetch', 'WeatherRaw')
    SKIN:Bang('!Redraw')
end

local function field(obj, key)
    if not obj then return nil end
    return obj:match('"' .. key .. '"%s*:%s*(%-?[0-9]+%.?[0-9]*)')
end

local function stringField(obj, key)
    if not obj then return nil end
    return obj:match('"' .. key .. '"%s*:%s*"([^"]+)"')
end

-- Split a raw JSON array body on commas, keeping empty pieces so that a
-- "null" entry keeps its slot instead of shifting every later value.
local function splitArray(arr)
    local out = {}
    local pos = 1
    local len = #arr
    while true do
        local comma = arr:find(',', pos, true)
        if comma then
            out[#out + 1] = arr:sub(pos, comma - 1)
            pos = comma + 1
        else
            out[#out + 1] = arr:sub(pos)
            break
        end
    end
    return out
end

-- Positional number array: index N always maps to element N.
-- A "null" entry becomes nil instead of 0 so the caller can tell
-- "unknown" apart from "zero".
local function numArray(obj, key)
    local out = {}
    if not obj then return out end
    local arr = obj:match('"' .. key .. '"%s*:%s*%[(.-)%]')
    if not arr then return out end
    local pieces = splitArray(arr)
    for i = 1, #pieces do
        out[i] = tonumber((pieces[i]:gsub('%s', '')))
    end
    return out
end

local function stringArray(obj, key)
    local out = {}
    if not obj then return out end
    local arr = obj:match('"' .. key .. '"%s*:%s*%[(.-)%]')
    if not arr then return out end
    local pieces = splitArray(arr)
    for i = 1, #pieces do
        out[i] = pieces[i]:match('"([^"]*)"')
    end
    return out
end

local function sv(name, value)
    -- All values are numbers/times with no spaces; quotes would show up literally.
    SKIN:Bang('!SetVariable', name, tostring(value or ''))
end

local function fmt(v, digits)
    if v == nil then return '--' end
    local n = tonumber(v)
    if not n then return '--' end
    return string.format('%.' .. digits .. 'f', n)
end

local function clock(iso)
    if not iso then return '--:--' end
    return iso:match('T(%d%d:%d%d)') or '--:--'
end

-- Render "2026-12-02" as "12/02".
-- The previous implementation used '^(%d%d%-%d%d)', which matched the year
-- ("20-26" for 2026-12-02) instead of the month/day.
local function shortDate(iso)
    if not iso then return '--' end
    local y, m, d = iso:match('^(%d%d%d%d)%-(%d%d)%-(%d%d)')
    if not m or not d then return '--' end
    return m .. '/' .. d
end

-- Trim trailing zeros so shape coordinates stay short ("21.875" -> "21.88").
local function num(v)
    local s = string.format('%.2f', v)
    s = s:gsub('0+$', '')
    s = s:gsub('%.$', '')
    return s
end

-- Round a rain total up to a friendly axis ceiling so the bars do not jump
-- around on every refresh.
local function niceCeiling(v)
    if v <= 0 then return 0.1 end
    local steps = {0.2, 0.5, 1, 2, 3, 5, 8, 10, 15, 20, 30, 50, 100}
    for i = 1, #steps do
        if v <= steps[i] then return steps[i] end
    end
    return 100
end

-- Probability text for the three forecast rows.
-- nil (no data from the API) -> "--", a real number -> "NN%".
local function popText(p)
    if p == nil then return '--' end
    return tostring(math.floor(p + 0.5)) .. '%'
end

-- Probability text for the 15 minute slots of the chart.
-- nil (no data) -> empty string, so the slot simply shows nothing instead
-- of a lonely "%".
local function slotProbText(p)
    if p == nil then return '' end
    return tostring(math.floor(p + 0.5)) .. '%'
end

-- One probability bar per forecast row.
-- NOTE: Rainmeter's Rectangle shape is "X,Y,Width,Height" (position + size),
-- while Line is "StartX,StartY,EndX,EndY" (two end points). Mixing the two up
-- makes the skin window balloon, because the meter's bounding box follows the
-- shape.
-- Every meter here carries exactly ONE rectangle: a Shape option with
-- several rectangles gets its styles mixed up by Rainmeter (see the header
-- comment), which is exactly what produced the ghost blue bar.
local function buildGauges(pops)
    if not hasChart then return end
    for i = 1, 3 do
        local meter = 'MeterGauge' .. i
        local y = GAUGE_ROWS[i]
        local p = pops[i]
        local s = ''
        if y then
            local w = 0
            if p ~= nil and p > 0 then
                w = GAUGE_W * p / 100
                if w < 2 then w = 2 end
                if w > GAUGE_W then w = GAUGE_W end
            end
            if w > 0 then
                s = 'Rectangle ' .. GAUGE_LEFT .. ',' .. y .. ',' .. num(w) .. ',' .. GAUGE_H
                    .. ' | Fill Color 126,203,255,220 | StrokeWidth 0'
            else
                -- Empty track. It is drawn in the same pale colour as the
                -- unused part of a bar, so a 0 % row reads as "empty" and
                -- never as a stray blue block.
                s = 'Rectangle ' .. GAUGE_LEFT .. ',' .. y .. ',' .. GAUGE_W .. ',' .. GAUGE_H
                    .. ' | Fill Color 255,255,255,30 | StrokeWidth 0'
            end
        end
        if s ~= lastGaugeShapes[i] then
            lastGaugeShapes[i] = s
            SKIN:Bang('!SetOption', meter, 'Shape', s)
            SKIN:Bang('!UpdateMeter', meter)
        end
    end
end

-- "Next 2 hours" precipitation bar chart.
local function buildPrecipChart(raw)
    if not hasChart then return end

    local m15 = raw:match('"minutely_15"%s*:%s*{(.-)}')
    if not m15 then return end

    local times = stringArray(m15, 'time')
    local mm    = numArray(m15, 'precipitation')
    local prob  = numArray(m15, 'precipitation_probability')
    if #times < CHART_SLOTS then return end

    local function findSlot(key)
        if not key then return nil end
        for i = 1, #times do
            if times[i] == key then return i end
        end
        return nil
    end

    -- "now" in the city timezone: utc epoch + the offset reported by the API.
    local idx = nil
    local ok, epoch = pcall(os.time)
    if ok and epoch then
        local tzoff = tonumber(field(raw, 'utc_offset_seconds')) or 0
        local e = epoch + tzoff
        e = e - (e % 900)
        local ok2, stamp = pcall(os.date, '!%Y-%m-%dT%H:%M', e)
        if ok2 and stamp then idx = findSlot(stamp) end
    end
    -- Fallback: the observation time reported by the API.
    if not idx then
        local cur = raw:match('"current"%s*:%s*{(.-)}') or ''
        idx = findSlot(cur:match('"time"%s*:%s*"([^"]+)"'))
    end
    if not idx then return end

    local slots = {}
    local maxMM = 0
    for k = 0, CHART_SLOTS - 1 do
        local i = idx + k
        local t, v, p = '', nil, nil
        if i <= #times then
            t = times[i] or ''
            v = mm[i]
            p = prob[i]
        end
        slots[#slots + 1] = { t = t, mm = v, prob = p }
        if v and v > maxMM then maxMM = v end
    end

    -- Labels consumed by the ini meters.
    -- The percentage sign is part of the string now, so a slot without data
    -- renders nothing at all instead of a lonely "%".
    for k = 1, CHART_SLOTS do
        local sl = slots[k]
        sv('PP' .. k, slotProbText(sl.prob))
        sv('PT' .. k, clock(sl.t))
    end
    sv('PrecipMM', fmt(maxMM, 1))

    -- One sentence, one meter. The old setup used two meters on the same
    -- spot plus a runtime Visible toggle, and both sentences ended up drawn
    -- on top of each other.
    --
    -- ASCII ONLY. Rainmeter hands the strings passed to SKIN:Bang to the
    -- system ANSI code page (GBK on a Chinese Windows), so a UTF-8 CJK
    -- literal in this file is NOT rendered as the characters that were
    -- written here: the UTF-8 bytes are decoded as GBK and the meter shows
    -- mojibake. The Chinese wording therefore lives in the skin ini file
    -- ([MeasurePrecipPeak]) and Lua only emits a plain ASCII token:
    --   "PK 0.0 mm"  ->  ini substitutes "PK"  ->  the Chinese label
    --   "NONE"       ->  ini substitutes "NONE" ->  the other Chinese label
    if maxMM > 0 then
        sv('PrecipPeak', 'PK ' .. fmt(maxMM, 1) .. ' mm')
    else
        sv('PrecipPeak', 'NONE')
    end

    local ceiling = niceCeiling(maxMM)
    local pitch = (CHART_RIGHT - CHART_LEFT) / CHART_SLOTS

    for k = 1, CHART_SLOTS do
        local meter = 'MeterBar' .. k
        local sl = slots[k]
        local cx = CHART_LEFT + pitch * (k - 0.5)
        local x1 = cx - CHART_BAR_W / 2
        local s = ''
        if sl.mm and sl.mm > 0 then
            local ratio = sl.mm / ceiling
            local h = (CHART_BASELINE - CHART_TOP) * ratio
            if h < 2 then h = 2 end
            local alpha = 120 + math.floor(135 * ratio)
            if alpha > 255 then alpha = 255 end
            s = 'Rectangle ' .. num(x1) .. ',' .. num(CHART_BASELINE - h) .. ','
                .. CHART_BAR_W .. ',' .. num(h)
                .. ' | Fill Color 126,203,255,' .. alpha .. ' | StrokeWidth 0'
        else
            -- dry slot: keep a faint stub so the slot is still readable
            s = 'Rectangle ' .. num(x1) .. ',' .. (CHART_BASELINE - 2) .. ','
                .. CHART_BAR_W .. ',2'
                .. ' | Fill Color 198,214,234,70 | StrokeWidth 0'
        end
        if s ~= lastChartShapes[k] then
            lastChartShapes[k] = s
            SKIN:Bang('!SetOption', meter, 'Shape', s)
            SKIN:Bang('!UpdateMeter', meter)
        end
    end
end

function Parse()
    local s = rawMeasure and rawMeasure:GetStringValue() or ''
    if not s or s == '' then return end

    local current = s:match('"current"%s*:%s*{(.-)}') or ''
    local daily   = s:match('"daily"%s*:%s*{(.-)}') or ''

    local temp   = field(current, 'temperature_2m')
    local hum    = field(current, 'relative_humidity_2m')
    local feels  = field(current, 'apparent_temperature')
    local precip = field(current, 'precipitation')
    local code   = field(current, 'weather_code')
    local wind   = field(current, 'wind_speed_10m')
    local dir    = field(current, 'wind_direction_10m')
    local isday  = field(current, 'is_day')

    sv('ValTemp',   fmt(temp, 1))
    sv('ValHum',    fmt(hum, 0))
    sv('ValFeels',  fmt(feels, 1))
    sv('ValPrecip', fmt(precip, 1))
    sv('ValCode',   code or '0')
    sv('ValWind',   fmt(wind, 1))
    sv('ValDir',    fmt(dir, 0))
    sv('ValIsDay',  isday or '1')
    sv('ValTime',   clock(stringField(current, 'time')))

    local codes    = numArray(daily, 'weather_code')
    local highs    = numArray(daily, 'temperature_2m_max')
    local lows     = numArray(daily, 'temperature_2m_min')
    local rises    = stringArray(daily, 'sunrise')
    local sets     = stringArray(daily, 'sunset')
    local pops     = numArray(daily, 'precipitation_probability_max')
    local sums     = numArray(daily, 'precipitation_sum')
    local uvs      = numArray(daily, 'uv_index_max')
    local dates    = stringArray(daily, 'time')

    for i = 1, 3 do
        sv('ValCode' .. i,  codes[i]  or '0')
        sv('ValHi' .. i,    fmt(highs[i], 1))
        sv('ValLo' .. i,    fmt(lows[i], 1))
        sv('ValDate' .. i,  shortDate(dates[i]))
        sv('ValPop' .. i,   fmt(pops[i], 0))
        -- Full "NN%" string for the meter; the "%" must not live in the ini.
        sv('ValPopText' .. i, popText(pops[i]))
    end

    sv('ValRise', clock(rises[1]))
    sv('ValSet',  clock(sets[1]))
    sv('ValUV',   fmt(uvs[1], 1))
    sv('ValRainSum', fmt(sums[1], 1))

    buildGauges(pops)
    buildPrecipChart(s)

    SKIN:Bang('!UpdateMeter', '*')
    SKIN:Bang('!Redraw')
end
