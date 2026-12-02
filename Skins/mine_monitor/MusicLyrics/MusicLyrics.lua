-- ============================================================================
--  MusicLyrics.lua  —  歌词组件的 Lua 端
--
--  【架构】
--  数据来源是同目录的 SmtcReader.exe（守护进程）：
--    它通过 Windows SMTC（系统媒体传输控制）读取当前播放会话 ——
--    这是 Windows 10/11 的系统级媒体总线，网易云/QQ音乐/Spotify/浏览器
--    全都往这条总线上注册，所以一次适配所有播放器。
--    （Rainmeter 自带的 NowPlaying measure 不支持 SMTC，
--      实测 PlayerName=Windows 报 "Invalid PlayerName=Windows"，
--      且 Rainmeter.dll 里 GlobalSystemMediaTransportControls 出现 0 次。）
--
--  SmtcReader 每 200ms 刷新一次这些文件：
--    state.txt    当前状态，key=value 格式
--    lyrics.tsv   全部歌词行：  时间(秒)<TAB>歌词文本
--    cover_*.jpg  封面图
--
--  为什么让 C# 那边输出 key=value 而不是 JSON：
--  Rainmeter 的 Lua 没有内置 JSON / LRC 解析库，
--  让数据端输出「已经解析好」的纯文本，Lua 端只需要 split，
--  省掉一整层解析代码，也省掉 JSON 转义问题。
--
--  【本脚本职责】
--  1. 读 state.txt，取出标题/歌手/进度/当前歌词行索引等。
--  2. 读 lyrics.tsv，解析成「时间 -> 文本」的表。
--  3. 根据进度算出当前该显示哪一行。
--  4. 通过 SKIN:Bang('!SetVariable', ...) 把结果写回，
--     让 ini 里的 meter 用 #变量# 显示。
--  5. 抓不到状态时（播放器没开/守护进程没跑），显示占位文案而不是空屏。
--
--  【踩过的坑】
--  - 不要用 SKIN:SetVariable / SKIN:QueueCommand，Rainmeter 4.5.28 上不存在。
--    正确写法是 SKIN:Bang('!SetVariable', 变量名, 值)。
--  - Rainmeter 的 Lua 没有 stat/mtime，只能靠「文件内容是否变化」判断要重新解析。
--  - local 函数必须在使用前定义好，否则运行到那里拿到的是 nil。
--  - 守护进程写文件用「先写 .tmp 再 Move」的方式，
--    理论上读不到半截内容，但文件可能刚好被替换，读失败要退回上次缓存。
-- ============================================================================

-- ---- 配置 -----------------------------------------------------------------
-- 守护进程的工作目录（state.txt / lyrics.tsv / cover_*.jpg 都在这）
--
-- 【坑：Lua 里的 Windows 路径必须用正斜杠】
-- Lua 5.1 的字符串字面量里 \ddd 是「十进制转义」（最多 3 位），
-- 所以 "C:\Users\ted\...\2026-..." 会被解析成：
--     \t  -> 制表符
--     \202 -> chr(202) = 'Ê'
-- 路径直接坏掉，io.open 必然失败。实测确认：
--     单反斜杠 -> OPEN FAILED
--     双反斜杠 -> OK（但可读性差，且改路径时容易写漏）
--     正斜杠   -> OK（Windows 全部 API 都接受）← 用这个
local STATE_DIR = "C:/Users/ted/WorkBuddy/2026-12-01-20-52-52/smtc_state"

-- ---- 缓存 -----------------------------------------------------------------
local cache = {}          -- state.txt 的键值缓存
local lyricLines = {}     -- 解析后的歌词行 { {t=秒, text=文本}, ... }
local lyricRaw = ""       -- lyrics.tsv 的原始内容，用来判断是否需要重新解析
local lastTitle = ""      -- 上一次的标题，用来检测换歌
local lastIndex = -1      -- 上一次的歌词行索引
local varCache = {}       -- Rainmeter 变量缓存，避免重复写
local parsedVersion = -1  -- 上次解析用的 PARSE_VERSION

-- 解析逻辑的版本号。改了 parseLyrics 的行为（比如过滤空行）就把这个 +1，
-- 强制重新解析一次 —— 否则文件内容没变，永远不会生效。
local PARSE_VERSION = 2

-- ---- 工具函数 -------------------------------------------------------------

-- 读一个 key=value 文件，返回表（失败返回 nil）
local function readKV(path)
    local fh = io.open(path, "r")
    if not fh then return nil end
    local tbl = {}
    for line in fh:lines() do
        local k, v = line:match("^([^=]+)=(.*)$")
        if k then tbl[k] = v end
    end
    fh:close()
    return tbl
end

-- 读整个文件为字符串（失败返回 nil）
local function readAll(path)
    local fh = io.open(path, "rb")
    if not fh then return nil end
    local data = fh:read("*a")
    fh:close()
    return data
end

-- 解析 lyrics.tsv 内容 -> { {t=秒, text=文本}, ... }
-- 【注意】网易云的 LRC 里会夹带「空文本行」（间奏标记），实测 51 行里有 6 行是空的。
-- 直接显示的话会出现「当前行是空白」的情况，所以这里把空行过滤掉。
local function parseLyrics(raw)
    local lines = {}
    for line in raw:gmatch("[^\r\n]+") do
        local t, text = line:match("^([%d%.%-]+)\t(.*)$")
        if t then
            local sec = tonumber(t)
            -- 只保留有实际文字的行
            if sec and text ~= nil and text:match("%S") then
                table.insert(lines, { t = sec, text = text })
            end
        end
    end
    return lines
end

-- 根据播放进度（秒）算出当前歌词行索引。
-- 返回【1-based】的序号（1 = 第一行），没有匹配返回 0。
-- 【坑】这里必须用 1-based，因为调用方是 lines[idx] 直接取值。
-- 早先写成 0-based 再用 lines[idx+1] 取，结果整体偏移一行 ——
-- 离线测试（10 个用例全 FAIL）把这个 bug 抓出来了。
local function findLineIndex(pos)
    local idx = 0
    for i = 1, #lyricLines do
        if lyricLines[i].t <= pos then
            idx = i
        else
            break
        end
    end
    return idx
end

-- 毫秒 -> mm:ss
local function formatTime(ms)
    local total = math.floor(ms / 1000)
    return string.format("%d:%02d", math.floor(total / 60), total % 60)
end

-- 写 Rainmeter 变量（值没变就不写，避免无谓触发重排）
local function setVar(name, value)
    value = value or ""
    if varCache[name] == value then return end
    varCache[name] = value
    SKIN:Bang('!SetVariable', name, value)
end

-- ---------------------------------------------------------------------------
--  主逻辑
-- ---------------------------------------------------------------------------
local function refresh(force)
    -- 1) 读状态
    local st = readKV(STATE_DIR .. "/state.txt")
    if st == nil then
        -- 守护进程还没起来，或者文件正在被替换
        if force or cache.title == nil then
            setVar('Title', '未检测到播放')
            setVar('Artist', '')
            setVar('Album', '')
            setVar('Cover', '')
            setVar('HasMedia', '0')
            setVar('Playing', '0')
            setVar('Duration', '0:00')
            setVar('Position', '0:00')
            setVar('Lyric1', '启动 SmtcReader 后开始显示歌词')
            setVar('Lyric2', '')
            setVar('Lyric3', '')
        end
        return
    end
    cache = st

    local title = st.title or ""
    local artist = st.artist or ""
    local album = st.album or ""
    local cover = st.cover or ""
    local hasmedia = st.hasmedia or "0"
    local playing = st.playing or "0"
    local duration = tonumber(st.duration or "0") or 0
    local position = tonumber(st.position or "0") or 0

    -- 2) 歌词文件：换歌了才重新解析（内容没变就不重复解析）
    --    PARSE_VERSION 递增时强制重解析 —— 改了解析逻辑（比如过滤空行）要靠它生效，
    --    因为文件内容本身没变，光靠「内容变了才重解析」是发现不了的。
    if title ~= lastTitle or PARSE_VERSION ~= parsedVersion then
        lastTitle = title
        parsedVersion = PARSE_VERSION
        lyricRaw = ""
    end
    local raw = readAll(STATE_DIR .. "/lyrics.tsv")
    if raw and raw ~= lyricRaw then
        lyricRaw = raw
        lyricLines = parseLyrics(raw)
        lastIndex = -1
    end

    -- 3) 算当前行
    local posSec = position / 1000.0
    local idx = findLineIndex(posSec)

    -- 4) 组装显示文本：当前行 + 后两行
    local l1, l2, l3 = "", "", ""
    if idx >= 1 then
        l1 = lyricLines[idx].text
        if idx + 1 <= #lyricLines then l2 = lyricLines[idx + 1].text end
        if idx + 2 <= #lyricLines then l3 = lyricLines[idx + 2].text end
    end

    -- 5) 写回 Rainmeter 变量
    setVar('Title', title)
    setVar('Artist', artist)
    setVar('Album', album)
    setVar('Cover', cover)
    setVar('HasMedia', hasmedia)
    setVar('Playing', playing)
    setVar('Duration', formatTime(duration))
    setVar('Position', formatTime(position))
    setVar('LyricIndex', tostring(idx))
    -- 进度条宽度：整条槽宽 × 百分比
    local progress = tonumber(st.progress or "0") or 0
    if progress < 0 then progress = 0 end
    if progress > 100 then progress = 100 end
    setVar('Progress', tostring(progress))

    if idx ~= lastIndex or force then
        lastIndex = idx
        setVar('Lyric1', l1)
        setVar('Lyric2', l2)
        setVar('Lyric3', l3)
    end
end

-- ---------------------------------------------------------------------------
--  对外接口
-- ---------------------------------------------------------------------------

function Initialize()
    -- 首次把状态写进去，避免皮肤刚加载时是全空的
    refresh(true)
    return ""
end

function Update()
    refresh(false)
    return ""
end

