-- ============================================================================
--  SystemDashFit.lua  —  屏幕自适应：计算面板缩放系数 Fit
--
--  【背景：为什么需要这个脚本】
--  SystemDash.ini 的 [Variables] 里原本是：
--      Fit=Clamp(Min(((#WORKAREAWIDTH#-16)/900),((#WORKAREAHEIGHT#-16)/1140)),0.5,1.5)
--
--  坑在 Rainmeter 的求值时序：[Variables] 是在皮肤「被定位到目标显示器」
--  之前求值的，此时 #WORKAREAWIDTH# / #WORKAREAHEIGHT# 取到的是
--  「主显示器」的值，而不是皮肤实际所在屏的值。
--
--  本机实测（三块屏，竖屏是第 3 块 DISPLAY3，逻辑分辨率 960x1446）：
--      冷启动 Initialize 阶段：
--          #CURRENTCONFIGX#   = -4400   <- 皮肤位置已正确
--          #WORKAREAWIDTH#    = 2560    <- 却是主屏的值（错！）
--          #WORKAREAWIDTH@3#  = 960     <- 指定屏索引可以直接拿到（对）
--      之后 Initialize 里写回 Fit=1.048889，首次 Update 时：
--          skinW = 944, skinH = 1195     <- 恰好完整落在竖屏工作区内
--
--  也就是说：内置变量在稳态下是对的，唯独「首次加载」这一帧算错。
--  而 Fit 是静态展开值，一旦算错就固化进 404 个 meter 的几何参数里，
--  除非用 DynamicVariables=1 + 运行时改写变量来纠正。
--
--  【本脚本做什么】
--  1. 枚举 1..8 号显示器，逐个取其工作区区间
--     (#WORKAREAX@N# / #WORKAREAY@N# / #WORKAREAWIDTH@N# / #WORKAREAHEIGHT@N#)，
--     与皮肤当前原点 (#CURRENTCONFIGX# / #CURRENTCONFIGY#) 比对，
--     找出皮肤真正所在的那块屏。
--     —— 注意这里不用 #WORKAREAWIDTH#，因为它在首帧是主屏的值，不可靠。
--     实测逐屏索引 @1/@2/@3 在 [Variables] 段就能正确求值
--     (W1=1600 W2=2560 W3=960)，是可靠的数据源。
--  2. 用该屏工作区算出缩放系数：
--         Fit = Clamp( Min( (W-16)/900 , (H-16)/1140 ) , 0.5 , 1.5 )
--     900x1140 是面板设计基准尺寸（ini 里所有 meter 的坐标都是这个基准
--     乘以 #Fit# 得到的）；16 是四周留边；Clamp 限制缩放范围。
--  3. 若结果与当前 #Fit# 不同，用 SKIN:Bang('!SetVariable', ...) 写回。
--     带 DynamicVariables=1 的 meter 会立刻按新尺寸重排。
--
--  【为什么 ini 里不能写 SkinWidth=(900*#Fit#)】
--  [Rainmeter] 段的 SkinWidth/SkinHeight 是【一次性静态求值】的，
--  实测：Fit 从 1.5 改到 0.5，窗口尺寸纹丝不动地停在 1350x1710。
--  它会变成窗口尺寸的硬下限，导致面板永远缩不下去。
--  所以 [Rainmeter] 段里不能有 SkinWidth/SkinHeight，
--  必须靠 DynamicWindowSize=1 + 所有 meter 都带 DynamicVariables=1
--  让窗口尺寸完全由 meter 实际内容撑出来（实测 Fit 0.5 时窗口正确缩到 450x570）。
--
--  【为什么 Initialize 里就要算一次】
--  Rainmeter 的加载顺序是：
--      解析 [Rainmeter]/[Variables] → 逐段创建 measure 并调用 Initialize()
--      → 创建 meter → 首次渲染
--  实测 Initialize() 阶段 #CURRENTCONFIGX# 已经是最终位置（-4400），
--  所以在这一步就能算出正确 Fit 并写回；等 meter 创建时读到的已经是对的，
--  首帧就不会出现「面板超出竖屏」的闪一下。
--
--  【几个走不通的写法（供后人参考，别再试）】
--   - #WORKAREAWIDTH@#TargetScreen## 这种「变量里再套变量」Rainmeter 不展开，
--     实测会原样输出字面量，所以屏幕号不能靠变量间接引用。
--     但「写死」的 @1/@2/@3 直接写是可行的（实测 W1=1600 W2=2560 W3=960）。
--   - 在 [Rainmeter] 段写 AutoSelectScreen=1 无效，实测冷启动时内置变量
--     依然返回主屏尺寸（该选项只管「拖动换屏时跟随」，管不到首帧求值）。
--   - SKIN:SetVariable / SKIN:QueueCommand 在 Rainmeter 4.5.28 上不存在，
--     写变量的正确方式是 SKIN:Bang('!SetVariable', 变量名, 值)。
--
--  【返回值】Fit 的数值（字符串），供 ini 中其它 measure 引用。
-- ============================================================================

-- ---- 设计常量 ---------------------------------------------------------------
local BASE_W = 900      -- 面板设计基准宽（ini 中 meter 坐标的基准单位）
local BASE_H = 1140     -- 面板设计基准高
local MARGIN = 16       -- 四周留边（像素），避免贴边/被任务栏压住
local FIT_MIN = 0.5     -- 缩放下限：再小内容就挤成一团
local FIT_MAX = 1.5     -- 缩放上限：再大就超出屏幕
local MAX_MONITORS = 8  -- 最多探测的显示器数量
local EPS = 0.0001      -- 变化阈值：小于它就不写回，避免无谓重排 404 个 meter

-- 记住上次检测时的皮肤位置，用来判断「皮肤有没有被拖到别的屏」
local lastX, lastY = nil, nil

-- ---- 工具函数 ---------------------------------------------------------------
-- 读取内置变量并转成数字；失败返回 nil
local function num(expr)
    local ok, val = pcall(function() return SKIN:ReplaceVariables(expr) end)
    if not ok or val == nil then return nil end
    return tonumber(val)
end

local function clamp(v, lo, hi)
    if v < lo then return lo end
    if v > hi then return hi end
    return v
end

-- 找出皮肤当前落在哪块屏上，返回 (显示器序号, 工作区宽, 工作区高)
local function findCurrentMonitor()
    local cx = num('#CURRENTCONFIGX#')
    local cy = num('#CURRENTCONFIGY#')
    if cx == nil or cy == nil then return nil, nil, nil end

    for n = 1, MAX_MONITORS do
        local x = num('#WORKAREAX@' .. n .. '#')
        local y = num('#WORKAREAY@' .. n .. '#')
        local w = num('#WORKAREAWIDTH@' .. n .. '#')
        local h = num('#WORKAREAHEIGHT@' .. n .. '#')
        -- 皮肤原点落在该屏工作区内 -> 就是它
        if x and y and w and h and cx >= x and cx < x + w and cy >= y and cy < y + h then
            return n, w, h
        end
    end
    return nil, nil, nil
end

-- 由工作区尺寸算出缩放系数
local function calcFit(w, h)
    return clamp(math.min((w - MARGIN) / BASE_W, (h - MARGIN) / BASE_H), FIT_MIN, FIT_MAX)
end

-- 核心：算出应有 Fit 并在需要时写回。返回 (fit, mon, w, h)
local function applyFit()
    local mon, w, h = findCurrentMonitor()

    -- 探测不到所在屏时退回内置值；宁可偏小也不能超出屏幕
    if mon == nil then
        w = num('#WORKAREAWIDTH#') or (BASE_W * 2)
        h = num('#WORKAREAHEIGHT#') or (BASE_H * 2)
        mon = 0
    end

    local fit = calcFit(w, h)
    local cur = num('#Fit#')

    -- 只在确实需要改变时才写回，避免每帧无谓地重排 404 个 meter
    if cur == nil or math.abs(cur - fit) > EPS then
        SKIN:Bang('!SetVariable', 'Fit', string.format('%.6f', fit))
        SKIN:Bang('!Redraw')
        SKIN:Bang('!Log', string.format(
            '[SystemDash] Fit corrected: %s -> %.4f (monitor=%d, work=%dx%d)',
            tostring(cur), fit, mon, w, h))
    end

    return fit, mon, w, h
end

-- ---- 对外接口 ---------------------------------------------------------------
function Initialize()
    -- 首帧就把 Fit 算对：此时 #CURRENTCONFIGX# 已是最终位置，
    -- 但 #WORKAREAWIDTH# 还是主屏的值，必须用 @N 枚举法绕过。
    applyFit()
    lastX = num('#CURRENTCONFIGX#')
    lastY = num('#CURRENTCONFIGY#')
    return ''
end

function Update()
    -- 运行时兜底：皮肤被拖到别的屏幕后，Fit 需要跟着变。
    -- 皮肤静止时位置变量不变，这里只在位置变化后才重新枚举显示器，
    -- 避免每秒做 8x4 次变量替换。
    local cx = num('#CURRENTCONFIGX#')
    local cy = num('#CURRENTCONFIGY#')
    if cx ~= lastX or cy ~= lastY then
        lastX, lastY = cx, cy
        applyFit()
    end
    return ''
end
