-- StockTrend.lua - Eastmoney desktop ticker.
-- Encoding: ASCII ONLY. Do not add non-ASCII characters to this file.
-- All CJK text lives in the .ini (static text + #Var# interpolation).

local quoteRaw, intradayRaw, dailyRaw
local mode = 'intraday'
local W, H = 226, 44   -- must match the initial Path size in [MeterTrend]
local lastFetch = 0

local ST_METERS = {
    PRE    = 'MeterStPre',
    LIVE   = 'MeterStLive',
    LUNCH  = 'MeterStLunch',
    CLOSED = 'MeterStClosed',
}

function Initialize()
    quoteRaw    = SKIN:GetMeasure('MeasureQuoteRaw')
    intradayRaw = SKIN:GetMeasure('MeasureIntradayRaw')
    dailyRaw    = SKIN:GetMeasure('MeasureDailyRaw')
    mode = SKIN:GetVariable('TrendMode') or 'intraday'
    lastFetch = os.time()
end

function Update()
    Redraw()
    return 1
end

local function stateFile()
    local path = SKIN:GetVariable('CURRENTPATH') or ''
    return '"' .. path .. 'StockState.inc"'
end

local function writeState(key, value)
    SKIN:Bang('!WriteKeyValue', 'Variables', key, tostring(value), stateFile())
end

-- Persist mode + kline limit, then refetch the relevant series.
function SetMode(nextMode)
    if nextMode ~= 'intraday' and nextMode ~= 'daily' then return end
    mode = nextMode
    SKIN:Bang('!SetVariable', 'TrendMode', mode)
    writeState('TrendMode', mode)
    writeState('TrendLimit', (mode == 'daily') and '60' or '30')
    RefreshAll()
end

function CycleMode()
    SetMode((mode == 'intraday') and 'daily' or 'intraday')
end

-- Kept for compatibility with older skins.
function ToggleMode()
    CycleMode()
end

-- Left click: refetch everything immediately.
function RefreshAll()
    lastFetch = os.time()
    SKIN:Bang('!WebParser:Refetch', 'MeasureQuoteRaw')
    SKIN:Bang('!WebParser:Refetch', 'MeasureIntradayRaw')
    SKIN:Bang('!WebParser:Refetch', 'MeasureDailyRaw')
    SKIN:Bang('!WebParser:Refetch', 'MeasureStockMeta')
    Redraw()
end

-- Called by WebParser FinishAction: mark the moment fresh data arrived.
function OnData()
    lastFetch = os.time()
    Redraw()
end

-- Read a numeric field by name; JSON key order does not matter.
local function jnum(s, key)
    if not s or s == '' then return nil end
    local v = s:match('"' .. key .. '"%s*:%s*(%-?%d+%.?%d*)')
    return v and tonumber(v) or nil
end

-- HKEX session, assuming local timezone is UTC+8.
local function marketKey()
    local t  = os.date('*t')
    local wd = tonumber(os.date('%w'))
    local m  = t.hour * 60 + t.min
    if wd == 0 or wd == 6 then return 'CLOSED' end
    if m >= 540 and m < 570 then return 'PRE' end
    if m >= 570 and m < 720 then return 'LIVE' end
    if m >= 720 and m < 780 then return 'LUNCH' end
    if m >= 780 and m < 960 then return 'LIVE' end
    return 'CLOSED'
end

-- Price series: column 3 in both trends and klines rows.
local function extractPrices(raw)
    if not raw or raw == '' then return {} end
    local arr = raw:match('"trends"%s*:%s*%[(.-)%]')
             or raw:match('"klines"%s*:%s*%[(.-)%]')
    if not arr then return {} end
    local vals, lastTime = {}, nil
    for item in arr:gmatch('"([^"]+)"') do
        local parts = {}
        for p in item:gmatch('[^,]+') do parts[#parts + 1] = p end
        local v = tonumber(parts[3]) or tonumber(parts[2])
        if v and v > 0 then
            vals[#vals + 1] = v
            lastTime = parts[1]:match('(%d%d:%d%d)') or parts[1]
        end
    end
    return vals, lastTime
end

-- Downsample to 80 points max, keep first and last.
local function sample(vals)
    local n = #vals
    if n <= 80 then return vals end
    local step = math.ceil(n / 80)
    local out = {}
    for i = 1, n, step do out[#out + 1] = vals[i] end
    if out[#out] ~= vals[n] then out[#out + 1] = vals[n] end
    return out
end

local function setVar(name, value)
    -- Values here are numbers/times only, no spaces, so no quoting needed.
    -- Quoting made Rainmeter keep the quote marks in the displayed text.
    SKIN:Bang('!SetVariable', name, tostring(value))
end

local function setOpt(meter, key, value)
    SKIN:Bang('!SetOption', meter, key, value)
end

local function showOnly(map, key)
    for _, name in pairs(map) do SKIN:Bang('!HideMeter', name) end
    SKIN:Bang('!ShowMeter', map[key])
end

function Redraw()
    local q  = quoteRaw    and quoteRaw:GetStringValue()    or ''
    local ia = intradayRaw and intradayRaw:GetStringValue() or ''
    local dy = dailyRaw    and dailyRaw:GetStringValue()    or ''

    --------------------------------------------------------------
    -- 1) Quote -> numeric variables only
    --------------------------------------------------------------
    local price = jnum(q, 'f43')
    local prev  = jnum(q, 'f60')
    local pct   = jnum(q, 'f170')
    local chg   = jnum(q, 'f169')
    local open  = jnum(q, 'f46')
    local high  = jnum(q, 'f44')
    local low   = jnum(q, 'f45')
    local ts    = jnum(q, 'f86')

    local up   = SKIN:GetVariable('UpColor')   or '255,100,115'
    local down = SKIN:GetVariable('DownColor') or '45,215,160'
    local flat = SKIN:GetVariable('FlatColor') or '210,220,235'
    local c = flat
    if pct and pct > 0 then c = up end
    if pct and pct < 0 then c = down end

    if price then
        setVar('ValPrice', string.format('%.2f', price))
        local c2 = chg or (prev and (price - prev)) or 0
        local p2 = pct or ((prev and prev > 0) and ((price - prev) / prev * 100) or 0)
        setVar('ValChg', string.format('%+.2f', c2))
        setVar('ValPct', string.format('%+.2f%%', p2))
        setOpt('MeterPrice',  'FontColor', c)
        setOpt('MeterChange', 'FontColor', c)
    else
        setVar('ValPrice', '--')
        setVar('ValChg', 'connecting')
        setVar('ValPct', '')
        setOpt('MeterPrice',  'FontColor', flat)
        setOpt('MeterChange', 'FontColor', flat)
    end

    setVar('ValOpen', open and string.format('%.2f', open) or '--')
    setVar('ValHigh', high and string.format('%.2f', high) or '--')
    setVar('ValLow',  low  and string.format('%.2f', low)  or '--')

    --------------------------------------------------------------
    -- 2) Trend line
    --------------------------------------------------------------
    local raw = (mode == 'daily') and dy or ia
    local vals, lastTime = extractPrices(raw)
    local pts = sample(vals)

    -- Relative refresh age. CJK labels are read from skin variables so this
    -- file stays ASCII-only.
    local elapsed = (lastFetch > 0) and (os.time() - lastFetch) or 0
    local just = SKIN:GetVariable('UpdJust') or 'just'
    local minU = SKIN:GetVariable('UpdMin') or ' min ago'
    local hourU = SKIN:GetVariable('UpdHour') or ' h ago'
    local dayU = SKIN:GetVariable('UpdDay') or ' d ago'
    local timeText
    if elapsed < 60 then
        timeText = just
    elseif elapsed < 3600 then
        timeText = math.floor(elapsed / 60) .. minU
    elseif elapsed < 86400 then
        timeText = math.floor(elapsed / 3600) .. hourU
    else
        timeText = math.floor(elapsed / 86400) .. dayU
    end
    setVar('ValUpd', timeText)

    showOnly(ST_METERS, marketKey())

    if #pts >= 2 then
        local lo, hi = math.huge, -math.huge
        for _, v in ipairs(pts) do
            if v < lo then lo = v end
            if v > hi then hi = v end
        end
        -- include prev close so the baseline is visible
        if prev and prev > 0 then
            if prev < lo then lo = prev end
            if prev > hi then hi = prev end
        end
        local pad = (hi - lo) * 0.15
        if pad < 0.3 then pad = 0.3 end
        lo, hi = lo - pad, hi + pad
        local span = (hi - lo) > 0 and (hi - lo) or 1

        local function xy(i, v)
            local x = (i - 1) / (#pts - 1) * W
            local y = H - (v - lo) / span * H
            if y < 0 then y = 0 end
            if y > H then y = H end
            return x, y
        end

        local x0, y0 = xy(1, pts[1])
        local path = string.format('%.1f,%.1f', x0, y0)
        for i = 2, #pts do
            local x, y = xy(i, pts[i])
            path = path .. string.format(' | LineTo %.1f,%.1f', x, y)
        end
        path = path .. string.format(' | LineTo %.1f,%.1f | LineTo 0,%.1f | ClosePath 1', W, H, H)

        setOpt('MeterTrend', 'TrendPath', path)
        setOpt('MeterTrend', 'TrendFill', '90 | ' .. c .. ',75 ; 0.0 | ' .. c .. ',0 ; 1.0')
        setOpt('MeterTrend', 'Shape',
            'Path TrendPath | StrokeWidth 1.6 | Stroke Color ' .. c .. ',240 | Fill LinearGradient TrendFill')

        local base = prev or pts[1]
        local by = H - (base - lo) / span * H
        if by < 0 then by = 0 end
        if by > H then by = H end
        setOpt('MeterTrend', 'Shape2', string.format(
            'Line 0,%.1f,%.1f,%.1f | StrokeWidth 0.7 | Stroke Color 255,255,255,75', by, W, by))
    else
        setOpt('MeterTrend', 'TrendPath',
            string.format('0,%.1f | LineTo %.1f,%.1f | ClosePath 1', H/2, W, H/2))
        setOpt('MeterTrend', 'TrendFill', '90 | ' .. flat .. ',25 ; 0.0 | ' .. flat .. ',0 ; 1.0')
        setOpt('MeterTrend', 'Shape',
            'Path TrendPath | StrokeWidth 1 | Stroke Color ' .. flat .. ',90')
        setOpt('MeterTrend', 'Shape2', 'Line 0,0,0,0 | StrokeWidth 0')
    end

    SKIN:Bang('!UpdateMeter', '*')
    SKIN:Bang('!Redraw')
end
