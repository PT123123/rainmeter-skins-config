# -*- coding: utf-8 -*-
"""
gen_skins.py — 生成 mine_vigorhub 的 Rainmeter 皮肤 ini

2026-12-03 第五版：数据域去重（用户："数据不要重复，重新设计一下"）
  * 每个面板独占一个数据域，同一字段绝不在两个面板出现：
      连接状态 = STATUS / DEVICE / LAN / AUTOSYNC
      睡眠     = SLEEP_*
      训练     = FIT_*
      心率     = HR_*
      屏幕     = SCR_*
      状态报告 = REP_TITLE / REP_WINDOW / REP_AGE / REP_DELIVERY（纯元数据）
      同步日志 = LASTSYNC / UPDATED / STALE / LOG1
  * 删掉原总览的 4 个 KPI 和摘要 —— 它们和睡眠/训练/心率/屏幕面板重复
  * 报告面板不再显示摘要（睡眠/屏幕已在各自面板），只留报告元数据
  * 同步日志不再重复 STATUS / DEVICE / LAN / AUTOSYNC

历史：
  第二版 视觉重排；第三版 毛玻璃半透明；第四版 精简文字（修 KPI 空值 bug）

改布局/配色后重跑本脚本即可，不要手改生成产物。

注意：Sleep / Fitness 两个面板已由 gen_phone_skins.py 生成（复刻手机组件的
样式），本脚本默认跳过它们，只生成 Overview / Heart / Screen / Report / Sync。
如需恢复旧的简化版睡眠/训练面板，把 SKIP_PHONE_STYLE 改为 False。
"""
import io
import os

SKIP_PHONE_STYLE = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file:///C:/Users/ted/Documents/Rainmeter/Skins/mine_vigorhub/@Resources/metrics.txt"

# 配色：VigorHub 雾面玻璃（半透明，壁纸可透出）
BG = "22,34,52,96"
CARD = "255,255,255,16"
STROKE = "255,255,255,54"
TXT = "244,248,255,255"
MUTED = "196,210,228,255"
DIM = "158,175,198,255"
MINT = "94,234,212,255"
BLUE = "125,180,255,255"
ROSE = "244,114,182,255"
AMBER = "251,191,36,255"

FONT = "Microsoft YaHei UI"
SHORT_APP = '"VALORANT-Win64-Shipping":"VALORANT","Microsoft Edge":"Edge","msedge":"Edge"'


def head(w, h, x, y, update=1000):
    return (
        "[Rainmeter]\n"
        "Update=%d\n"
        "SkinWidth=%d\n"
        "SkinHeight=%d\n"
        "WindowX=%d\n"
        "WindowY=%d\n"
        "AlwaysOnTop=-2\n"
        "ClickThrough=0\n"
        "Draggable=1\n"
        "\n" % (update, w, h, x, y)
    )


def bg(w, h):
    return (
        "[MeterBG]\n"
        "Meter=Shape\n"
        "Shape=Rectangle 0,0,%d,%d,12 | Fill Color %s | Stroke Color %s\n"
        "\n" % (w, h, BG, STROKE)
    )


def accent(x, y, w, color=MINT):
    return (
        "[MeterAccent]\n"
        "Meter=Shape\n"
        "Shape=Rectangle %d,%d,%d,3,2 | Fill Color %s | Stroke Color 0,0,0,0\n"
        "\n" % (x, y, w, color)
    )


def card(name, x, y, w, h):
    return (
        "[%s]\n"
        "Meter=Shape\n"
        "Shape=Rectangle %d,%d,%d,%d,8 | Fill Color %s | Stroke Color %s\n"
        "\n" % (name, x, y, w, h, CARD, STROKE)
    )


def title(text, x=18, y=13, color=TXT, size=12):
    return (
        "[MeterTitle]\n"
        "Meter=String\n"
        "Text=%s\n"
        "X=%d\nY=%d\n"
        "FontSize=%d\nFontColor=%s\nFontFace=%s\nFontWeight=600\n"
        "Antialias=1\n\n" % (text, x, y, size, color, FONT)
    )


def label(name, text, x, y, w, color=MUTED, size=9, h=16, align=None):
    s = (
        "[%s]\n"
        "Meter=String\n"
        "Text=%s\n"
        "X=%d\nY=%d\nW=%d\nH=%d\n"
        "FontSize=%d\nFontColor=%s\nFontFace=%s\n"
        "Antialias=1\nClipString=1\n" % (name, text, x, y, w, h, size, color, FONT)
    )
    if align:
        s += "Align=%s\n" % align
    return s + "\n"


def stat(name, key, x, y, w, h, size=11, color=TXT, weight=0,
         align=None, wrap=False, substitute=None):
    s = (
        "[%s]\n"
        "Meter=String\n"
        "MeasureName=%s\n"
        "X=%d\nY=%d\nW=%d\nH=%d\n"
        "FontSize=%d\nFontColor=%s\nFontFace=%s\n"
        "Antialias=1\n" % (name, key, x, y, w, h, size, color, FONT)
    )
    if weight:
        s += "FontWeight=%d\n" % weight
    if align:
        s += "Align=%s\n" % align
    if substitute:
        s += "Substitute=%s\n" % substitute
    s += "ClipString=%d\n\n" % (2 if wrap else 1)
    return s


def measures(keys):
    out = []
    for k in keys:
        out.append(
            "[%s]\n"
            "Measure=WebParser\n"
            "URL=%s\n"
            "RegExp=(?m)^%s=(.*)$\n"
            "StringIndex=1\n"
            "UpdateRate=10000\n"
            "\n" % (k, URL, k)
        )
    return "".join(out)


def write_skin(sub, w, h, x, y, keys, body):
    d = os.path.join(ROOT, sub)
    os.makedirs(d, exist_ok=True)
    content = head(w, h, x, y) + measures(keys) + body
    p = os.path.join(d, sub + ".ini")
    with io.open(p, "w", encoding="utf-16-le", newline="") as f:
        f.write(u"\ufeff" + content)
    print("%-10s %4dx%-4d @ (%4d,%4d)  %2d measures  %s" %
          (sub, w, h, x, y, len(keys), ",".join(keys)))


# ============================================================ 1. 连接状态 360x140 @ (1420,70)
# 只管连接：不显示任何健康数据
keys = ["VH_STATUS", "VH_DEVICE", "VH_LAN", "VH_AUTOSYNC"]
body = (
    bg(360, 140) + accent(18, 12, 32) +
    title("连接状态") +
    stat("MStatus", "VH_STATUS", 240, 14, 102, 20, size=10, color=MINT, align="Right") +
    label("LDevice", "设备", 18, 48, 62) +
    stat("MDevice", "VH_DEVICE", 88, 46, 254, 20, size=11, color=TXT) +
    label("LLan", "局域网", 18, 76, 62) +
    stat("MLan", "VH_LAN", 88, 74, 254, 20, size=10, color=BLUE) +
    label("LAuto", "自动同步", 18, 104, 62) +
    stat("MAuto", "VH_AUTOSYNC", 88, 102, 254, 20, size=10, color=MUTED)
)
write_skin("Overview", 360, 140, 1420, 70, keys, body)

# ============================================================ 2. 睡眠 360x220 @ (1880,70)
keys = ["VH_SLEEP_DATE", "VH_SLEEP_HOURS", "VH_SLEEP_SCORE", "VH_SLEEP_RANGE",
        "VH_SLEEP_DEEP", "VH_SLEEP_LIGHT", "VH_SLEEP_REM", "VH_SLEEP_AWAKE",
        "VH_SLEEP_AVG7"]
body = (
    bg(360, 220) + accent(18, 12, 32, BLUE) +
    title("睡眠", 18, 13) +
    stat("MDate", "VH_SLEEP_DATE", 230, 16, 112, 18, size=9, color=DIM, align="Right") +
    stat("MHours", "VH_SLEEP_HOURS", 18, 40, 240, 44, size=28, color=MINT, weight=600) +
    stat("MScore", "VH_SLEEP_SCORE", 250, 72, 92, 28, size=15, color=AMBER, align="Right") +
    stat("MRange", "VH_SLEEP_RANGE", 18, 92, 324, 18, size=10, color=MUTED) +
    label("LStage", "睡眠阶段", 18, 120, 100) +
    stat("MDeep", "VH_SLEEP_DEEP", 18, 140, 76, 26, size=15, color=MINT, weight=600) +
    stat("MLight", "VH_SLEEP_LIGHT", 100, 140, 76, 26, size=15, color=BLUE, weight=600) +
    stat("MRem", "VH_SLEEP_REM", 182, 140, 76, 26, size=15, color=AMBER, weight=600) +
    stat("MAwake", "VH_SLEEP_AWAKE", 264, 140, 78, 26, size=15, color=ROSE, weight=600) +
    label("LDeep", "深睡", 18, 168, 76) + label("LLight", "浅睡", 100, 168, 76) +
    label("LRem", "REM", 182, 168, 76) + label("LAwake", "清醒", 264, 168, 78) +
    card("CAvg", 18, 190, 324, 26) +
    stat("MAvg7", "VH_SLEEP_AVG7", 28, 194, 304, 20, size=11, color=TXT)
)
if not SKIP_PHONE_STYLE:
    write_skin("Sleep", 360, 220, 1880, 70, keys, body)

# ============================================================ 3. 训练 360x180 @ (1880,310)
keys = ["VH_FIT_DATE", "VH_FIT_SETS", "VH_FIT_VOL", "VH_FIT_REPS", "VH_FIT_TOTAL"]
body = (
    bg(360, 180) + accent(18, 12, 32, BLUE) +
    title("训练", 18, 13) +
    stat("MDate", "VH_FIT_DATE", 222, 16, 120, 18, size=9, color=DIM, align="Right") +
    stat("MSets", "VH_FIT_SETS", 18, 42, 160, 44, size=26, color=MINT, weight=600) +
    stat("MVol", "VH_FIT_VOL", 170, 52, 172, 30, size=15, color=BLUE, align="Right") +
    stat("MRep", "VH_FIT_REPS", 18, 102, 160, 20, size=10, color=TXT) +
    stat("MTotal", "VH_FIT_TOTAL", 190, 102, 152, 20, size=9, color=DIM, align="Right")
)
if not SKIP_PHONE_STYLE:
    write_skin("Fitness", 360, 180, 1880, 310, keys, body)

# ============================================================ 4. 心率 320x170 @ (1420,240)
keys = ["VH_HR_LATEST", "VH_HR_AVG7", "VH_HR_RANGE", "VH_HR_SAMPLES"]
body = (
    bg(320, 170) + accent(18, 12, 32, ROSE) +
    title("心率", 18, 13) +
    stat("MLatest", "VH_HR_LATEST", 18, 42, 190, 44, size=28, color=ROSE, weight=600) +
    card("CAvg", 18, 100, 284, 30) +
    stat("MAvg", "VH_HR_AVG7", 28, 105, 140, 22, size=12, color=TXT) +
    label("LAvg", "7 天均值", 168, 107, 70) +
    stat("MRange", "VH_HR_RANGE", 228, 105, 64, 22, size=10, color=MUTED, align="Right") +
    stat("MSamples", "VH_HR_SAMPLES", 18, 140, 284, 20, size=9, color=DIM)
)
write_skin("Heart", 320, 170, 1420, 240, keys, body)

# ============================================================ 5. 屏幕 360x190 @ (1880,520)
keys = ["VH_SCR_TOTAL", "VH_SCR_AVG", "VH_SCR_TOP1", "VH_SCR_TOP2", "VH_SCR_TOP3"]
body = (
    bg(360, 190) + accent(18, 12, 32, AMBER) +
    title("屏幕使用", 18, 13) +
    stat("MTotal", "VH_SCR_TOTAL", 18, 42, 200, 40, size=24, color=AMBER, weight=600) +
    label("LTotal", "近 7 天", 226, 56, 54) +
    stat("MAvg", "VH_SCR_AVG", 280, 54, 62, 20, size=10, color=MUTED, align="Right") +
    stat("MT1", "VH_SCR_TOP1", 18, 96, 324, 22, size=10, color=MINT, substitute=SHORT_APP) +
    stat("MT2", "VH_SCR_TOP2", 18, 122, 324, 22, size=10, color=BLUE, substitute=SHORT_APP) +
    stat("MT3", "VH_SCR_TOP3", 18, 148, 324, 22, size=10, color=TXT, substitute=SHORT_APP)
)
write_skin("Screen", 360, 190, 1880, 520, keys, body)

# ============================================================ 6. 状态报告 420x120 @ (1420,440)
# 只显示报告元数据；摘要里的睡眠/屏幕已由专属面板展示，不再重复
keys = ["VH_REP_TITLE", "VH_REP_WINDOW", "VH_REP_AGE", "VH_REP_DELIVERY"]
body = (
    bg(420, 120) + accent(18, 12, 34, MINT) +
    title("状态报告", 18, 13) +
    stat("MTitle", "VH_REP_TITLE", 18, 42, 384, 22, size=13, color=MINT, weight=600) +
    stat("MWindow", "VH_REP_WINDOW", 18, 72, 240, 18, size=9, color=MUTED) +
    stat("MAge", "VH_REP_AGE", 258, 72, 144, 18, size=9, color=DIM, align="Right") +
    stat("MDelivery", "VH_REP_DELIVERY", 18, 96, 384, 18, size=9, color=TXT)
)
write_skin("Report", 420, 120, 1420, 440, keys, body)

# ============================================================ 7. 同步日志 420x140 @ (1420,600)
# 只管同步新鲜度与日志；STATUS/DEVICE/LAN/AUTOSYNC 已归连接状态面板
keys = ["VH_LASTSYNC", "VH_UPDATED", "VH_STALE", "VH_LOG1"]
body = (
    bg(420, 140) + accent(18, 12, 32, BLUE) +
    title("同步日志", 18, 13) +
    stat("MLast", "VH_LASTSYNC", 18, 42, 180, 18, size=9, color=MUTED) +
    stat("MUpdated", "VH_UPDATED", 230, 42, 172, 18, size=9, color=DIM, align="Right") +
    stat("MStale", "VH_STALE", 18, 64, 384, 18, size=9, color=AMBER) +
    card("CLog", 18, 88, 384, 40) +
    stat("MLog1", "VH_LOG1", 26, 94, 368, 30, size=9, color=TXT, wrap=True)
)
write_skin("Sync", 420, 140, 1420, 600, keys, body)

print("\n生成完毕:", ROOT)
