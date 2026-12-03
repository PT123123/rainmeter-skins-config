# -*- coding: utf-8 -*-
"""
gen_skins.py — 生成 mine_vigorhub 的 7 个 Rainmeter 皮肤 ini

2026-12-03 第二版：视觉重排
  * 修掉总览底部「报告窗口 / 摘要」重叠并溢出面板的 bug
  * 修掉 KPI 数字、训练容量被卡片边框裁切的 bug
  * 状态报告正文改用 ClipString=2 自动换行
  * 统一字号层级，面板加宽加高，重排两列坐标

2026-12-03 第三版：毛玻璃 / 半透明
  * 背景改为雾蓝半透明 (alpha 96)，卡片淡白玻璃层 + 半透明白描边

2026-12-03 第四版：精简文字（用户："整体感觉字数太多太乱了"）
  * 修掉总览 4 个 KPI 卡片全空的 bug —— keys 漏定义了
    VH_REP_SLEEP / VH_REP_EX / VH_REP_HR / VH_REP_SCREEN 四个 measure
  * 砍掉所有描述性长句：报告 4 行明细（每行 40-80 字）、同步 3 条日志、
    总览的 LAN/自动同步/更新时间/数据较旧警告等重复信息
  * 每个面板只保留 1 个核心数字 + 1-2 行辅助信息
  * 面板整体缩小，桌面占用大幅减少
  * 长应用名用 Substitute 截短（VALORANT-Win64-Shipping -> VALORANT）

改布局/配色后重跑本脚本即可，不要手改生成产物。
"""
import io
import os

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
    print("%-10s %4dx%-4d @ (%4d,%4d)  %2d measures" % (sub, w, h, x, y, len(keys)))


# ============================================================ 1. 总览 440x240 @ (1420,70)
# 注意：4 个 KPI 的 measure 必须在这里定义，否则卡片全空（第四版修复）
keys = ["VH_STATUS", "VH_REP_SLEEP", "VH_REP_EX", "VH_REP_HR",
        "VH_REP_SCREEN", "VH_REP_SUMMARY"]
body = (
    bg(440, 240) + accent(18, 12, 34) +
    title("VIGORHUB  健康总览") +
    stat("MStatus", "VH_STATUS", 294, 15, 128, 20, size=10, color=MINT, align="Right") +
    card("C1", 18, 48, 196, 70) + card("C2", 226, 48, 196, 70) +
    card("C3", 18, 126, 196, 70) + card("C4", 226, 126, 196, 70) +
    label("L1", "睡眠", 30, 56, 170) +
    stat("K1", "VH_REP_SLEEP", 30, 76, 172, 34, size=18, color=MINT, weight=600) +
    label("L2", "训练", 238, 56, 170) +
    stat("K2", "VH_REP_EX", 238, 76, 172, 34, size=18, color=BLUE, weight=600) +
    label("L3", "心率", 30, 134, 170) +
    stat("K3", "VH_REP_HR", 30, 154, 172, 34, size=18, color=ROSE, weight=600) +
    label("L4", "屏幕", 238, 134, 170) +
    stat("K4", "VH_REP_SCREEN", 238, 154, 172, 34, size=18, color=AMBER, weight=600) +
    card("CSum", 18, 206, 404, 28) +
    stat("MSum", "VH_REP_SUMMARY", 28, 211, 384, 22, size=11, color=TXT)
)
write_skin("Overview", 440, 240, 1420, 70, keys, body)

# ============================================================ 2. 睡眠 360x190 @ (1880,70)
keys = ["VH_SLEEP_HOURS", "VH_SLEEP_SCORE", "VH_SLEEP_RANGE",
        "VH_SLEEP_DEEP", "VH_SLEEP_LIGHT", "VH_SLEEP_REM", "VH_SLEEP_AWAKE"]
body = (
    bg(360, 190) + accent(18, 12, 32, BLUE) +
    title("睡眠", 18, 13) +
    stat("MScore", "VH_SLEEP_SCORE", 268, 15, 74, 20, size=12, color=AMBER, align="Right") +
    stat("MHours", "VH_SLEEP_HOURS", 18, 40, 240, 44, size=28, color=MINT, weight=600) +
    stat("MRange", "VH_SLEEP_RANGE", 18, 92, 324, 18, size=10, color=MUTED) +
    stat("MDeep", "VH_SLEEP_DEEP", 18, 124, 76, 26, size=15, color=MINT, weight=600) +
    stat("MLight", "VH_SLEEP_LIGHT", 100, 124, 76, 26, size=15, color=BLUE, weight=600) +
    stat("MRem", "VH_SLEEP_REM", 182, 124, 76, 26, size=15, color=AMBER, weight=600) +
    stat("MAwake", "VH_SLEEP_AWAKE", 264, 124, 78, 26, size=15, color=ROSE, weight=600) +
    label("LDeep", "深睡", 18, 152, 76) + label("LLight", "浅睡", 100, 152, 76) +
    label("LRem", "REM", 182, 152, 76) + label("LAwake", "清醒", 264, 152, 78)
)
write_skin("Sleep", 360, 190, 1880, 70, keys, body)

# ============================================================ 3. 训练 360x180 @ (1880,290)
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
write_skin("Fitness", 360, 180, 1880, 290, keys, body)

# ============================================================ 4. 心率 320x170 @ (1420,340)
keys = ["VH_HR_LATEST", "VH_HR_AVG7", "VH_HR_RANGE"]
body = (
    bg(320, 170) + accent(18, 12, 32, ROSE) +
    title("心率", 18, 13) +
    stat("MLatest", "VH_HR_LATEST", 18, 42, 190, 44, size=28, color=ROSE, weight=600) +
    card("CAvg", 18, 100, 284, 30) +
    stat("MAvg", "VH_HR_AVG7", 28, 105, 140, 22, size=12, color=TXT) +
    label("LAvg", "7 天均值", 168, 107, 70) +
    stat("MRange", "VH_HR_RANGE", 228, 105, 64, 22, size=10, color=MUTED, align="Right")
)
write_skin("Heart", 320, 170, 1420, 340, keys, body)

# ============================================================ 5. 屏幕 360x190 @ (1880,500)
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
write_skin("Screen", 360, 190, 1880, 500, keys, body)

# ============================================================ 6. 状态报告 450x160 @ (1420,540)
# 砍掉 LINE1-4 四行 40-80 字的长句，只留标题 + 摘要 + 窗口
keys = ["VH_REP_TITLE", "VH_REP_SUMMARY", "VH_REP_WINDOW", "VH_REP_DELIVERY"]
body = (
    bg(450, 160) + accent(18, 12, 34, MINT) +
    stat("MTitle", "VH_REP_TITLE", 18, 14, 260, 22, size=12, color=TXT, weight=600) +
    stat("MDelivery", "VH_REP_DELIVERY", 300, 16, 132, 18, size=9, color=MINT, align="Right") +
    card("CSum", 18, 46, 414, 48) +
    stat("MSummary", "VH_REP_SUMMARY", 28, 56, 394, 32, size=15, color=MINT, weight=600) +
    stat("MWindow", "VH_REP_WINDOW", 18, 112, 414, 18, size=9, color=DIM)
)
write_skin("Report", 450, 160, 1420, 540, keys, body)

# ============================================================ 7. 同步 420x130 @ (1420,730)
# 只留最新一条日志（LOG3 是 60+ 字的防火墙说明，不再显示）
keys = ["VH_STATUS", "VH_LASTSYNC", "VH_LOG1"]
body = (
    bg(420, 130) + accent(18, 12, 32, BLUE) +
    title("同步", 18, 13) +
    stat("MStatus", "VH_STATUS", 310, 15, 92, 18, size=10, color=MINT, align="Right") +
    stat("MLast", "VH_LASTSYNC", 18, 42, 384, 18, size=9, color=MUTED) +
    card("CLog", 18, 68, 384, 46) +
    stat("MLog1", "VH_LOG1", 26, 75, 368, 32, size=9, color=TXT, wrap=True)
)
write_skin("Sync", 420, 130, 1420, 730, keys, body)

print("\n生成完毕:", ROOT)
