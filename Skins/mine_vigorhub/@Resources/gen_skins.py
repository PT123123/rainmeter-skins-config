# -*- coding: utf-8 -*-
"""
gen_skins.py — 生成 mine_vigorhub 的 7 个 Rainmeter 皮肤 ini

2026-12-03 第二版：视觉重排
  * 修掉总览底部「报告窗口 / 摘要」重叠并溢出面板的 bug
  * 修掉 KPI 数字、训练容量被卡片边框裁切的 bug
  * 状态报告正文改用 ClipString=2 自动换行，不再全是 "..."
  * 统一字号层级（标题 12 / 大数 22-28 / 正文 10-11 / 标签 9）
  * 面板加宽加高，重排两列坐标

2026-12-03 第三版：毛玻璃 / 半透明
  * 背景从近不透明深色 (alpha 238) 改为雾蓝半透明 (alpha 96)，壁纸透出
  * 卡片改为淡白玻璃层 + 半透明白描边，形成分层玻璃质感
  * 次要文字调亮，保证在透出壁纸后仍然可读
  * 注：Rainmeter 无法做 Windows DWM 那种动态背景模糊，这里用
    「低 alpha + 淡白高光层 + 亮边」模拟磨砂玻璃观感

改布局/配色后重跑本脚本即可，不要手改生成产物。
"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file:///C:/Users/ted/Documents/Rainmeter/Skins/mine_vigorhub/@Resources/metrics.txt"

# 配色：VigorHub 雾面玻璃（半透明，壁纸可透出）
# Rainmeter 的 Shape meter 支持 RGBA 的 alpha 通道；
# 背景压到 96/255 让壁纸透出，卡片用更淡的白雾层制造玻璃分层。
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


def stat(name, key, x, y, w, h, size=11, color=TXT, weight=0, align=None, wrap=False):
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
    # ClipString=2 = 自动换行（长中文报告行必须用它，否则全是 ...）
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
    print("%-10s %4dx%-4d @ (%4d,%4d)  %2d measures" % (sub, w, h, x, y, len(keys)))


# ============================================================ 1. 总览 440x316 @ (1420,70)
keys = ["VH_STATUS", "VH_DEVICE", "VH_LAN", "VH_AUTOSYNC", "VH_STALE", "VH_UPDATED",
        "VH_REP_SUMMARY", "VH_REP_WINDOW"]
body = (
    bg(440, 316) + accent(18, 12, 34) +
    title("VIGORHUB  ·  健康总览") +
    stat("MStatus", "VH_STATUS", 18, 38, 120, 22, size=13, color=MINT, weight=600) +
    stat("MDevice", "VH_DEVICE", 250, 40, 172, 20, size=10, color=TXT, align="Right") +
    stat("MLan", "VH_LAN", 18, 62, 120, 18, size=9, color=DIM) +
    stat("MAuto", "VH_AUTOSYNC", 148, 62, 100, 18, size=9, color=BLUE) +
    stat("MUpdated", "VH_UPDATED", 270, 62, 152, 18, size=9, color=DIM, align="Right") +
    stat("MStale", "VH_STALE", 18, 84, 404, 18, size=9, color=AMBER) +
    # 2x2 KPI：卡片高 60，标签 y+10，数值 y+26（H=30，绝不裁切）
    card("C1", 18, 112, 196, 60) + card("C2", 226, 112, 196, 60) +
    card("C3", 18, 182, 196, 60) + card("C4", 226, 182, 196, 60) +
    label("L1", "睡眠 / 晚", 30, 120, 170) +
    stat("K1", "VH_REP_SLEEP", 30, 138, 172, 30, size=19, color=MINT, weight=600) +
    label("L2", "训练", 238, 120, 170) +
    stat("K2", "VH_REP_EX", 238, 138, 172, 30, size=19, color=BLUE, weight=600) +
    label("L3", "心率", 30, 190, 170) +
    stat("K3", "VH_REP_HR", 30, 208, 172, 30, size=19, color=ROSE, weight=600) +
    label("L4", "屏幕", 238, 190, 170) +
    stat("K4", "VH_REP_SCREEN", 238, 208, 172, 30, size=19, color=AMBER, weight=600) +
    # 底部报告区：独占三行，彼此不重叠
    card("CReport", 18, 252, 404, 54) +
    label("LReport", "最新状态报告", 30, 258, 150) +
    stat("MWindow", "VH_REP_WINDOW", 190, 258, 220, 16, size=9, color=DIM, align="Right") +
    stat("MSummary", "VH_REP_SUMMARY", 30, 278, 380, 24, size=12, color=TXT, weight=600)
)
write_skin("Overview", 440, 316, 1420, 70, keys, body)

# ============================================================ 2. 睡眠 360x250 @ (1880,70)
keys = ["VH_SLEEP_DATE", "VH_SLEEP_HOURS", "VH_SLEEP_SCORE", "VH_SLEEP_RANGE",
        "VH_SLEEP_DEEP", "VH_SLEEP_LIGHT", "VH_SLEEP_REM", "VH_SLEEP_AWAKE",
        "VH_SLEEP_AVG7", "VH_SLEEP_N", "VH_SLEEP_FRESH"]
body = (
    bg(360, 250) + accent(18, 12, 32, BLUE) +
    title("睡眠", 18, 13) +
    stat("MFresh", "VH_SLEEP_FRESH", 270, 16, 72, 18, size=9, color=DIM, align="Right") +
    stat("MDate", "VH_SLEEP_DATE", 18, 42, 200, 20, size=10, color=MUTED) +
    stat("MHours", "VH_SLEEP_HOURS", 18, 62, 220, 42, size=28, color=MINT, weight=600) +
    stat("MScore", "VH_SLEEP_SCORE", 250, 72, 92, 28, size=15, color=AMBER, align="Right") +
    stat("MRange", "VH_SLEEP_RANGE", 18, 112, 324, 20, size=10, color=TXT) +
    label("LStage", "睡眠阶段", 18, 140, 100) +
    # 数值与标签同列：x 对齐 18 / 100 / 182 / 264
    stat("MDeep", "VH_SLEEP_DEEP", 18, 158, 76, 24, size=15, color=MINT, weight=600) +
    stat("MLight", "VH_SLEEP_LIGHT", 100, 158, 76, 24, size=15, color=BLUE, weight=600) +
    stat("MRem", "VH_SLEEP_REM", 182, 158, 76, 24, size=15, color=AMBER, weight=600) +
    stat("MAwake", "VH_SLEEP_AWAKE", 264, 158, 78, 24, size=15, color=ROSE, weight=600) +
    label("LDeep", "深睡", 18, 184, 76) + label("LLight", "浅睡", 100, 184, 76) +
    label("LRem", "REM", 182, 184, 76) + label("LAwake", "清醒", 264, 184, 78) +
    card("CAvg", 18, 210, 324, 30) +
    stat("MAvg7", "VH_SLEEP_AVG7", 28, 216, 120, 20, size=12, color=TXT) +
    label("LAvg7", "近 7 晚均值", 148, 218, 130) +
    stat("MN", "VH_SLEEP_N", 264, 216, 68, 20, size=11, color=DIM, align="Right")
)
write_skin("Sleep", 360, 250, 1880, 70, keys, body)

# ============================================================ 3. 训练 360x250 @ (1880,340)
keys = ["VH_FIT_DATE", "VH_FIT_FRESH", "VH_FIT_SETS", "VH_FIT_REPS", "VH_FIT_VOL",
        "VH_FIT_TOP", "VH_FIT_TOTAL", "VH_FIT_LAST", "VH_FIT_STAIR", "VH_FIT_HIIT"]
body = (
    bg(360, 250) + accent(18, 12, 32, BLUE) +
    title("训练", 18, 13) +
    stat("MFresh", "VH_FIT_FRESH", 270, 16, 72, 18, size=9, color=AMBER, align="Right") +
    stat("MDate", "VH_FIT_DATE", 18, 42, 200, 20, size=10, color=MUTED) +
    stat("MSets", "VH_FIT_SETS", 18, 62, 160, 40, size=25, color=MINT, weight=600) +
    stat("MVol", "VH_FIT_VOL", 180, 70, 162, 28, size=16, color=BLUE, align="Right") +
    stat("MRep", "VH_FIT_REPS", 18, 108, 160, 20, size=10, color=TXT) +
    stat("MTop", "VH_FIT_TOP", 18, 132, 324, 20, size=10, color=MUTED) +
    card("CLast", 18, 158, 324, 30) +
    stat("MLast", "VH_FIT_LAST", 28, 164, 304, 20, size=10, color=TXT) +
    stat("MStair", "VH_FIT_STAIR", 18, 198, 160, 20, size=10, color=TXT) +
    stat("MHiit", "VH_FIT_HIIT", 190, 198, 152, 20, size=10, color=TXT, align="Right") +
    stat("MTotal", "VH_FIT_TOTAL", 18, 224, 324, 18, size=9, color=DIM)
)
write_skin("Fitness", 360, 250, 1880, 340, keys, body)

# ============================================================ 4. 心率 320x204 @ (1420,402)
keys = ["VH_HR_LATEST", "VH_HR_TIME", "VH_HR_AVG7", "VH_HR_RANGE", "VH_HR_SAMPLES",
        "VH_HR_FRESH", "VH_HR_MEASURE"]
body = (
    bg(320, 204) + accent(18, 12, 32, ROSE) +
    title("心率", 18, 13) +
    stat("MFresh", "VH_HR_FRESH", 230, 16, 72, 18, size=9, color=DIM, align="Right") +
    stat("MLatest", "VH_HR_LATEST", 18, 40, 190, 42, size=28, color=ROSE, weight=600) +
    stat("MTime", "VH_HR_TIME", 210, 52, 92, 22, size=10, color=DIM, align="Right") +
    card("CAvg", 18, 92, 284, 30) +
    stat("MAvg", "VH_HR_AVG7", 28, 98, 110, 20, size=12, color=TXT) +
    label("LAvg", "7 天均值", 138, 100, 70) +
    stat("MRange", "VH_HR_RANGE", 208, 98, 84, 20, size=11, color=MUTED, align="Right") +
    stat("MSamples", "VH_HR_SAMPLES", 18, 134, 180, 20, size=10, color=TXT) +
    stat("MMeasure", "VH_HR_MEASURE", 200, 134, 102, 20, size=10, color=DIM, align="Right") +
    label("LHint", "数据来源：VigorHub 手环心率样本", 18, 168, 284, size=9, color=DIM)
)
write_skin("Heart", 320, 204, 1420, 402, keys, body)

# ============================================================ 5. 屏幕 360x240 @ (1880,610)
keys = ["VH_SCR_TOTAL", "VH_SCR_DAYS", "VH_SCR_AVG", "VH_SCR_TOP1", "VH_SCR_TOP2",
        "VH_SCR_TOP3", "VH_SCR_FRESH"]
body = (
    bg(360, 240) + accent(18, 12, 32, AMBER) +
    title("屏幕使用", 18, 13) +
    stat("MFresh", "VH_SCR_FRESH", 270, 16, 72, 18, size=9, color=DIM, align="Right") +
    stat("MTotal", "VH_SCR_TOTAL", 18, 42, 200, 40, size=24, color=AMBER, weight=600) +
    label("LTotal", "近 7 天", 226, 56, 60) +
    stat("MDays", "VH_SCR_DAYS", 286, 54, 56, 20, size=10, color=DIM, align="Right") +
    card("CAvg", 18, 92, 324, 30) +
    stat("MAvg", "VH_SCR_AVG", 28, 98, 130, 20, size=12, color=TXT) +
    label("LAvg", "日均", 158, 100, 80) +
    label("LTop", "使用最多", 18, 134, 100) +
    stat("MT1", "VH_SCR_TOP1", 18, 154, 324, 20, size=11, color=MINT) +
    stat("MT2", "VH_SCR_TOP2", 18, 178, 324, 20, size=11, color=BLUE) +
    stat("MT3", "VH_SCR_TOP3", 18, 202, 324, 20, size=11, color=TXT)
)
write_skin("Screen", 360, 240, 1880, 610, keys, body)

# ============================================================ 6. 状态报告 450x330 @ (1420,622)
# 正文行会很长，改为 ClipString=2 自动换行，每行给 38px 高度
keys = ["VH_REP_TITLE", "VH_REP_WINDOW", "VH_REP_AGE", "VH_REP_SUMMARY", "VH_REP_DELIVERY",
        "VH_REP_LINE1", "VH_REP_LINE2", "VH_REP_LINE3", "VH_REP_LINE4"]
body = (
    bg(450, 330) + accent(18, 12, 34, MINT) +
    stat("MTitle", "VH_REP_TITLE", 18, 13, 240, 22, size=12, color=TXT, weight=600) +
    stat("MAge", "VH_REP_AGE", 350, 16, 82, 18, size=9, color=DIM, align="Right") +
    stat("MWindow", "VH_REP_WINDOW", 18, 38, 260, 18, size=9, color=DIM) +
    stat("MDelivery", "VH_REP_DELIVERY", 300, 38, 132, 18, size=9, color=MINT, align="Right") +
    card("CSummary", 18, 62, 414, 38) +
    stat("MSummary", "VH_REP_SUMMARY", 28, 68, 394, 28, size=14, color=MINT, weight=600) +
    stat("ML1", "VH_REP_LINE1", 18, 110, 414, 40, size=10, color=TXT, wrap=True) +
    stat("ML2", "VH_REP_LINE2", 18, 152, 414, 38, size=10, color=MUTED, wrap=True) +
    stat("ML3", "VH_REP_LINE3", 18, 192, 414, 38, size=10, color=TXT, wrap=True) +
    stat("ML4", "VH_REP_LINE4", 18, 232, 414, 38, size=10, color=MUTED, wrap=True) +
    card("CHint", 18, 278, 414, 36) +
    label("LHint", "来源：VigorHub 状态报告 · 定期生成，电脑 + 手机双端推送",
          28, 288, 394, size=9, color=DIM)
)
write_skin("Report", 450, 330, 1420, 622, keys, body)

# ============================================================ 7. 同步 420x190 @ (1420,968)
keys = ["VH_STATUS", "VH_DEVICE", "VH_LASTSYNC", "VH_UPDATED", "VH_LAN", "VH_AUTOSYNC",
        "VH_LOG1", "VH_LOG2", "VH_LOG3"]
body = (
    bg(420, 190) + accent(18, 12, 32, BLUE) +
    title("同步与日志", 18, 13) +
    stat("MStatus", "VH_STATUS", 316, 16, 86, 18, size=10, color=MINT, align="Right") +
    stat("MDevice", "VH_DEVICE", 18, 38, 180, 20, size=10, color=TXT) +
    stat("MLan", "VH_LAN", 200, 40, 90, 18, size=9, color=BLUE) +
    stat("MAuto", "VH_AUTOSYNC", 300, 40, 102, 18, size=9, color=DIM, align="Right") +
    stat("MLast", "VH_LASTSYNC", 18, 60, 180, 18, size=9, color=MUTED) +
    stat("MUpdated", "VH_UPDATED", 300, 60, 102, 18, size=9, color=DIM, align="Right") +
    card("CLog", 18, 84, 384, 94) +
    stat("MLog1", "VH_LOG1", 26, 90, 368, 26, size=9, color=TXT, wrap=True) +
    stat("MLog2", "VH_LOG2", 26, 120, 368, 26, size=9, color=MUTED, wrap=True) +
    stat("MLog3", "VH_LOG3", 26, 150, 368, 26, size=9, color=DIM, wrap=True)
)
write_skin("Sync", 420, 190, 1420, 968, keys, body)

print("\n生成完毕:", ROOT)
