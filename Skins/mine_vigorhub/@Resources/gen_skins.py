# -*- coding: utf-8 -*-
"""
gen_skins.py — 生成 mine_vigorhub 的 7 个 Rainmeter 皮肤 ini

为什么要生成器：7 个皮肤共用 59 个 WebParser measure 的相同样板，
手抄极易漏字段或写错 RegExp。这里集中定义一次，输出 UTF-16 LE + BOM
（Rainmeter 对中文最稳的编码）。

改布局/配色后重跑本脚本即可，不要手改生成产物。
"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file:///C:/Users/ted/Documents/Rainmeter/Skins/mine_vigorhub/@Resources/metrics.txt"

# 配色：对齐 VigorHub 的深空玻璃（墨蓝近黑 + 薄荷青 / 电光蓝）
BG = "16,24,39,242"
CARD = "23,33,54,255"
STROKE = "51,65,85,255"
TXT = "226,232,240,255"
MUTED = "148,163,184,255"
MINT = "94,234,212,255"
BLUE = "96,165,250,255"
AMBER = "251,191,36,255"
ROSE = "251,113,133,255"

FONT = "Microsoft YaHei UI"


def head(w, h, update=1000):
    return (
        "[Rainmeter]\n"
        "Update=%d\n"
        "SkinWidth=%d\n"
        "SkinHeight=%d\n"
        "WindowX=1440\n"
        "WindowY=80\n"
        "AlwaysOnTop=-2\n"
        "ClickThrough=0\n"
        "Draggable=1\n"
        "\n" % (update, w, h)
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


def title(text, x=16, y=14, color=TXT, size=12):
    return (
        "[MeterTitle]\n"
        "Meter=String\n"
        "Text=%s\n"
        "X=%d\nY=%d\n"
        "FontSize=%d\nFontColor=%s\nFontFace=%s\nFontWeight=600\n"
        "Antialias=1\n\n" % (text, x, y, size, color, FONT)
    )


def stat(name, key, x, y, w=300, size=11, color=TXT, h=18, weight=0, align=None):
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
    s += "ClipString=1\n\n"
    return s


def label(name, text, x, y, w=300, size=9, color=MUTED, h=15):
    return (
        "[%s]\n"
        "Meter=String\n"
        "Text=%s\n"
        "X=%d\nY=%d\nW=%d\nH=%d\n"
        "FontSize=%d\nFontColor=%s\nFontFace=%s\n"
        "Antialias=1\nClipString=1\n\n" % (name, text, x, y, w, h, size, color, FONT)
    )


def card(x, y, w, h):
    return (
        "[MeterCard%d%d]\n"
        "Meter=Shape\n"
        "Shape=Rectangle %d,%d,%d,%d,8 | Fill Color %s | Stroke Color %s\n"
        "\n" % (x, y, x, y, w, h, CARD, STROKE)
    )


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


def write_skin(sub, ini_name, w, h, keys, body, update=1000):
    d = os.path.join(ROOT, sub)
    os.makedirs(d, exist_ok=True)
    content = head(w, h, update) + measures(keys) + body
    p = os.path.join(d, ini_name)
    with io.open(p, "w", encoding="utf-16-le", newline="") as f:
        f.write(u"\ufeff" + content)
    print("%-28s %4dx%-4d %2d measures" % (sub + "/" + ini_name, w, h, len(keys)))


# ================================================================ 1. 总览
keys = ["VH_STATUS", "VH_DEVICE", "VH_LAN", "VH_AUTOSYNC", "VH_STALE", "VH_UPDATED",
        "VH_REP_SUMMARY", "VH_REP_WINDOW", "VH_REP_AGE", "VH_REP_SLEEP", "VH_REP_EX",
        "VH_REP_HR", "VH_REP_SCREEN"]
body = (
    bg(420, 272) + accent(16, 12, 32) +
    title("VIGORHUB  ·  健康总览") +
    stat("MStatus", "VH_STATUS", 16, 40, 200, size=12, color=MINT, weight=600) +
    stat("MDevice", "VH_DEVICE", 220, 42, 180, size=10, color=MUTED) +
    stat("MLan", "VH_LAN", 16, 60, 160, size=9, color=MUTED) +
    stat("MAuto", "VH_AUTOSYNC", 180, 60, 120, size=9, color=BLUE) +
    stat("MUpdated", "VH_UPDATED", 300, 60, 100, size=9, color=MUTED, align="Right") +
    stat("MStale", "VH_STALE", 16, 82, 388, size=9, color=AMBER) +
    card(16, 104, 188, 62) + card(216, 104, 188, 62) +
    card(16, 176, 188, 62) + card(216, 176, 188, 62) +
    label("L1", "睡眠 / 晚", 26, 110) +
    stat("K1", "VH_REP_SLEEP", 26, 128, 168, size=17, color=MINT, weight=600) +
    label("L2", "训练", 226, 110) +
    stat("K2", "VH_REP_EX", 226, 128, 168, size=17, color=BLUE, weight=600) +
    label("L3", "心率", 26, 182) +
    stat("K3", "VH_REP_HR", 26, 200, 168, size=17, color=ROSE, weight=600) +
    label("L4", "屏幕", 226, 182) +
    stat("K4", "VH_REP_SCREEN", 226, 200, 168, size=17, color=AMBER, weight=600) +
    label("LWin", "状态报告窗口", 16, 246) +
    stat("MWindow", "VH_REP_WINDOW", 120, 244, 180, size=9, color=MUTED) +
    stat("MSummary", "VH_REP_SUMMARY", 16, 252, 388, size=11, color=TXT)
)
write_skin("Overview", "Overview.ini", 420, 272, keys, body)

# ================================================================ 2. 睡眠
keys = ["VH_SLEEP_DATE", "VH_SLEEP_HOURS", "VH_SLEEP_SCORE", "VH_SLEEP_RANGE",
        "VH_SLEEP_DEEP", "VH_SLEEP_LIGHT", "VH_SLEEP_REM", "VH_SLEEP_AWAKE",
        "VH_SLEEP_AVG7", "VH_SLEEP_N", "VH_SLEEP_FRESH"]
body = (
    bg(340, 222) + accent(16, 12, 32, BLUE) +
    title("睡眠", 16, 14) +
    stat("MFresh", "VH_SLEEP_FRESH", 250, 17, 74, size=9, color=MUTED, align="Right") +
    stat("MDate", "VH_SLEEP_DATE", 16, 42, 150, size=10, color=MUTED) +
    stat("MHours", "VH_SLEEP_HOURS", 16, 58, 200, size=30, color=MINT, weight=600, h=40) +
    stat("MScore", "VH_SLEEP_SCORE", 240, 70, 84, size=15, color=AMBER, align="Right") +
    stat("MRange", "VH_SLEEP_RANGE", 16, 104, 308, size=10, color=TXT) +
    label("LStage", "睡眠阶段", 16, 128) +
    stat("MDeep", "VH_SLEEP_DEEP", 16, 146, 70, size=13, color=MINT, weight=600) +
    stat("MLight", "VH_SLEEP_LIGHT", 96, 146, 70, size=13, color=BLUE, weight=600) +
    stat("MRem", "VH_SLEEP_REM", 176, 146, 70, size=13, color=AMBER, weight=600) +
    stat("MAwake", "VH_SLEEP_AWAKE", 256, 146, 68, size=13, color=ROSE, weight=600) +
    label("LStage2", "深睡        浅睡        REM      清醒", 16, 164) +
    card(16, 186, 308, 28) +
    stat("MAvg7", "VH_SLEEP_AVG7", 26, 192, 110, size=12, color=TXT) +
    label("LAvg7", "近 7 晚均值", 136, 194) +
    stat("MN", "VH_SLEEP_N", 250, 192, 64, size=11, color=MUTED, align="Right")
)
write_skin("Sleep", "Sleep.ini", 340, 222, keys, body)

# ================================================================ 3. 训练
keys = ["VH_FIT_DATE", "VH_FIT_FRESH", "VH_FIT_SETS", "VH_FIT_REPS", "VH_FIT_VOL",
        "VH_FIT_TOP", "VH_FIT_TOTAL", "VH_FIT_LAST", "VH_FIT_STAIR", "VH_FIT_HIIT"]
body = (
    bg(340, 228) + accent(16, 12, 32, BLUE) +
    title("训练", 16, 14) +
    stat("MFresh", "VH_FIT_FRESH", 250, 17, 74, size=9, color=AMBER, align="Right") +
    stat("MDate", "VH_FIT_DATE", 16, 42, 150, size=10, color=MUTED) +
    stat("MSets", "VH_FIT_SETS", 16, 58, 150, size=26, color=MINT, weight=600, h=36) +
    stat("MVol", "VH_FIT_VOL", 176, 66, 148, size=18, color=BLUE, weight=600, align="Right") +
    stat("MRep", "VH_FIT_REPS", 16, 98, 150, size=11, color=TXT) +
    stat("MTop", "VH_FIT_TOP", 16, 118, 308, size=10, color=MUTED) +
    card(16, 140, 308, 26) +
    stat("MLast", "VH_FIT_LAST", 24, 145, 292, size=10, color=TXT) +
    stat("MStair", "VH_FIT_STAIR", 16, 176, 150, size=10, color=TXT) +
    stat("MHiit", "VH_FIT_HIIT", 176, 176, 148, size=10, color=TXT, align="Right") +
    stat("MTotal", "VH_FIT_TOTAL", 16, 198, 308, size=9, color=MUTED)
)
write_skin("Fitness", "Fitness.ini", 340, 228, keys, body)

# ================================================================ 4. 心率
keys = ["VH_HR_LATEST", "VH_HR_TIME", "VH_HR_AVG7", "VH_HR_RANGE", "VH_HR_SAMPLES",
        "VH_HR_FRESH", "VH_HR_MEASURE"]
body = (
    bg(300, 190) + accent(16, 12, 32, ROSE) +
    title("心率", 16, 14) +
    stat("MFresh", "VH_HR_FRESH", 200, 17, 84, size=9, color=MUTED, align="Right") +
    stat("MLatest", "VH_HR_LATEST", 16, 40, 180, size=30, color=ROSE, weight=600, h=40) +
    stat("MTime", "VH_HR_TIME", 190, 56, 94, size=10, color=MUTED, align="Right") +
    card(16, 88, 268, 26) +
    stat("MAvg", "VH_HR_AVG7", 24, 93, 120, size=12, color=TXT) +
    label("LAvg", "近 7 天均值", 144, 95) +
    stat("MRange", "VH_HR_RANGE", 210, 93, 66, size=11, color=MUTED, align="Right") +
    stat("MSamples", "VH_HR_SAMPLES", 16, 126, 180, size=10, color=TXT) +
    stat("MMeasure", "VH_HR_MEASURE", 196, 126, 88, size=10, color=MUTED, align="Right") +
    label("LHint", "数据来源：小米手环 5 · 近 7 天心率样本", 16, 152, 268, size=9)
)
write_skin("Heart", "Heart.ini", 300, 190, keys, body)

# ================================================================ 5. 屏幕
keys = ["VH_SCR_TOTAL", "VH_SCR_DAYS", "VH_SCR_AVG", "VH_SCR_TOP1", "VH_SCR_TOP2",
        "VH_SCR_TOP3", "VH_SCR_FRESH"]
body = (
    bg(340, 214) + accent(16, 12, 32, AMBER) +
    title("屏幕使用", 16, 14) +
    stat("MFresh", "VH_SCR_FRESH", 250, 17, 74, size=9, color=MUTED, align="Right") +
    stat("MTotal", "VH_SCR_TOTAL", 16, 40, 180, size=26, color=AMBER, weight=600, h=36) +
    label("LTotal", "近 7 天", 190, 52) +
    stat("MDays", "VH_SCR_DAYS", 250, 49, 74, size=10, color=MUTED, align="Right") +
    card(16, 84, 308, 26) +
    stat("MAvg", "VH_SCR_AVG", 24, 89, 130, size=12, color=TXT) +
    label("LAvg", "日均", 154, 91) +
    label("LTop", "使用最多", 16, 120) +
    stat("MT1", "VH_SCR_TOP1", 16, 138, 308, size=11, color=MINT) +
    stat("MT2", "VH_SCR_TOP2", 16, 158, 308, size=11, color=BLUE) +
    stat("MT3", "VH_SCR_TOP3", 16, 178, 308, size=11, color=TXT)
)
write_skin("Screen", "Screen.ini", 340, 214, keys, body)

# ================================================================ 6. 状态报告
keys = ["VH_REP_TITLE", "VH_REP_WINDOW", "VH_REP_AGE", "VH_REP_SUMMARY", "VH_REP_DELIVERY",
        "VH_REP_LINE1", "VH_REP_LINE2", "VH_REP_LINE3", "VH_REP_LINE4"]
body = (
    bg(430, 260) + accent(16, 12, 32, MINT) +
    stat("MTitle", "VH_REP_TITLE", 16, 14, 250, size=12, color=TXT, weight=600) +
    stat("MAge", "VH_REP_AGE", 330, 16, 84, size=9, color=MUTED, align="Right") +
    stat("MWindow", "VH_REP_WINDOW", 16, 34, 280, size=9, color=MUTED) +
    stat("MDelivery", "VH_REP_DELIVERY", 300, 34, 114, size=9, color=MINT, align="Right") +
    card(16, 52, 398, 34) +
    stat("MSummary", "VH_REP_SUMMARY", 24, 58, 382, size=14, color=MINT, weight=600, h=24) +
    stat("ML1", "VH_REP_LINE1", 16, 98, 398, size=10, color=TXT, h=30) +
    stat("ML2", "VH_REP_LINE2", 16, 132, 398, size=10, color=MUTED, h=16) +
    stat("ML3", "VH_REP_LINE3", 16, 154, 398, size=10, color=TXT, h=16) +
    stat("ML4", "VH_REP_LINE4", 16, 176, 398, size=10, color=MUTED, h=16) +
    card(16, 206, 398, 40) +
    label("LHint", "来源：VigorHub 状态报告 · 定期生成，电脑 + 手机双端推送", 24, 216, 380, size=9)
)
write_skin("Report", "Report.ini", 430, 260, keys, body)

# ================================================================ 7. 同步 / 日志
keys = ["VH_STATUS", "VH_DEVICE", "VH_LASTSYNC", "VH_UPDATED", "VH_LAN", "VH_AUTOSYNC",
        "VH_LOG1", "VH_LOG2", "VH_LOG3"]
body = (
    bg(400, 184) + accent(16, 12, 32, BLUE) +
    title("同步与日志", 16, 14) +
    stat("MStatus", "VH_STATUS", 290, 17, 94, size=10, color=MINT, align="Right") +
    stat("MDevice", "VH_DEVICE", 16, 38, 180, size=10, color=TXT) +
    stat("MLan", "VH_LAN", 200, 38, 90, size=9, color=BLUE) +
    stat("MAuto", "VH_AUTOSYNC", 290, 38, 94, size=9, color=MUTED, align="Right") +
    stat("MLast", "VH_LASTSYNC", 16, 56, 180, size=9, color=MUTED) +
    stat("MUpdated", "VH_UPDATED", 290, 56, 94, size=9, color=MUTED, align="Right") +
    card(16, 76, 368, 94) +
    stat("MLog1", "VH_LOG1", 24, 82, 352, size=9, color=TXT, h=26) +
    stat("MLog2", "VH_LOG2", 24, 112, 352, size=9, color=MUTED, h=26) +
    stat("MLog3", "VH_LOG3", 24, 142, 352, size=9, color=MUTED, h=26)
)
write_skin("Sync", "Sync.ini", 400, 184, keys, body)

print("\n生成完毕:", ROOT)
