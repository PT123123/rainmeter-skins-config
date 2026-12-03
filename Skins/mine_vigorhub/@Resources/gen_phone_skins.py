# -*- coding: utf-8 -*-
"""
gen_phone_skins.py — 复刻 VigorHub 手机桌面组件的 Rainmeter 皮肤

三个组件（用户 2026-12-03 截图要求）：
  1. 昨晚睡眠  → Sleep.ini（替换原睡眠面板）
     大时长 + 评分 + 起止时刻 + 睡眠分期条(深睡蓝/浅睡紫/REM薄荷) + 分期时长 + 累计睡眠
  2. 健身搭子  → Fitness.ini（替换原训练面板）
     月历 7 列 × 6 行，练过的日子按部位着色：胸=蓝 背=紫 腿=橙 腹=青 肩=粉
  3. 今日碎片  → Fragment.ini（新增）+ Screen.ini 缩成屏幕面板
     7 行 × 8 列点阵热力图，颜色深浅 = 活动量，底部显示屏幕睡眠窗口

关键技术：Shape meter 的 `Fill Color [Measure]` + DynamicVariables=1
  bridge 输出每格 RGB 字符串，WebParser 读取后驱动 Shape 颜色。

所有色值对齐 VigorHub 手机 App（src/ui/theme.rs + app.rs 的 PART_COLORS）。
"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file:///C:/Users/ted/Documents/Rainmeter/Skins/mine_vigorhub/@Resources/metrics.txt"

BG = "22,34,52,96"
CARD = "255,255,255,16"
STROKE = "255,255,255,54"
TXT = "244,248,255,255"
MUTED = "196,210,228,255"
DIM = "158,175,198,255"
# 手机 App 原色
BLUE = "91,140,255,255"      # ACCENT / 胸
PURPLE = "167,139,250,255"   # PURPLE / 背
ORANGE = "245,180,85,255"    # ORANGE / 腿
CYAN = "76,201,240,255"      # CYAN / 腹
PINK = "242,123,168,255"     # PINK / 肩
MINT = "57,214,176,255"      # MINT
GREEN = "74,222,155,255"     # GREEN
FONT = "Microsoft YaHei UI"

# 热力图 5 级蓝色深浅（手机「今日碎片」的蓝色点阵）
HEAT = [
    "35,48,68,130",    # 0 无数据
    "45,80,128,190",   # 1
    "60,120,190,215",  # 2
    "85,160,225,235",  # 3
    "120,195,245,250", # 4
    "160,220,255,255", # 5
]


def head(w, h, x, y, update=1000):
    return ("[Rainmeter]\nUpdate=%d\nSkinWidth=%d\nSkinHeight=%d\n"
            "WindowX=%d\nWindowY=%d\nAlwaysOnTop=-2\nClickThrough=0\nDraggable=1\n\n"
            % (update, w, h, x, y))


def wp(name, key, url=URL, update=10000):
    return ("[%s]\nMeasure=WebParser\nURL=%s\nRegExp=(?m)^%s=(.*)$\n"
            "StringIndex=1\nUpdateRate=%d\n\n" % (name, url, key, update))


def bgsection(w, h):
    return ("[MeterBG]\nMeter=Shape\n"
            "Shape=Rectangle 0,0,%d,%d,12 | Fill Color %s | Stroke Color %s\n\n" % (w, h, BG, STROKE))


def text(name, x, y, w, h, size=11, color=TXT, weight=0, value=None, measure=None, align=None):
    s = "[%s]\nMeter=String\n" % name
    if measure:
        s += "MeasureName=%s\n" % measure
    if value is not None:
        s += "Text=%s\n" % value
    s += ("X=%d\nY=%d\nW=%d\nH=%d\nFontSize=%d\nFontColor=%s\nFontFace=%s\n"
          "Antialias=1\nClipString=1\n" % (x, y, w, h, size, color, FONT))
    if weight:
        s += "FontWeight=%d\n" % weight
    if align:
        s += "Align=%s\n" % align
    return s + "\n"


def write_skin(sub, content):
    d = os.path.join(ROOT, sub)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, sub + ".ini")
    with io.open(p, "w", encoding="utf-16-le", newline="") as f:
        f.write(u"\ufeff" + content)
    print("%-10s %5d bytes" % (sub, os.path.getsize(p)))


# ============================================================ 1. 昨晚睡眠 360x250
# 手机卡片：5.4h / 73分 / 睡眠分期条 / 深睡1h23分·浅睡3h30分 / 已睡424h34分
s = head(360, 250, 1880, 70)
s += "".join(wp("M_" + k, "VH_" + k) for k in (
    "SLP_H", "SLP_SCORE", "SLP_TIME", "SLP_DATE", "SLP_TOTAL",
    "SLP_DEEP_TXT", "SLP_LIGHT_TXT", "SLP_REM_TXT", "SLP_STAGES_TXT"))
s += bgsection(360, 250)
s += text("T", 18, 13, 200, 22, 12, TXT, 600, value="昨晚睡眠")
s += text("MScore", 268, 14, 74, 20, 11, ORANGE, 600, measure="M_SLP_SCORE", align="Right")
# 大时长
s += text("MH", 18, 42, 220, 46, 30, MINT, 600, measure="M_SLP_H")
s += text("MTime", 18, 92, 180, 20, 10, MUTED, measure="M_SLP_TIME")
s += text("MDate", 230, 94, 112, 18, 9, DIM, measure="M_SLP_DATE", align="Right")
# 睡眠分期条：三段按百分比宽度。bridge 输出每段的像素宽度（总宽 300px），
# Shape 用 [Measure] 驱动宽度；末段用 REM 色补满剩余，避免四舍五入留缝。
s += "".join(wp("BAR_" + k, "VH_SLP_" + k) for k in ("DEEP_W", "LIGHT_W", "REM_W", "LIGHT_X", "REM_X"))
s += "[BarDeep]\nMeter=Shape\n"
s += "Shape=Rectangle 18,124,[BAR_DEEP_W],10,5 | Fill Color %s | Stroke Color 0,0,0,0\n" % BLUE
s += "DynamicVariables=1\n\n"
s += "[BarLight]\nMeter=Shape\n"
s += "Shape=Rectangle [BAR_LIGHT_X],124,[BAR_LIGHT_W],10,5 | Fill Color %s | Stroke Color 0,0,0,0\n" % PURPLE
s += "DynamicVariables=1\n\n"
s += "[BarRem]\nMeter=Shape\n"
s += "Shape=Rectangle [BAR_REM_X],124,[BAR_REM_W],10,5 | Fill Color %s | Stroke Color 0,0,0,0\n" % MINT
s += "DynamicVariables=1\n\n"
# 分期时长文字
s += text("MDeep", 18, 146, 100, 20, 10, BLUE, 600, measure="M_SLP_DEEP_TXT")
s += text("MLight", 124, 146, 100, 20, 10, PURPLE, 600, measure="M_SLP_LIGHT_TXT")
s += text("MRem", 230, 146, 112, 20, 10, MINT, 600, measure="M_SLP_REM_TXT")
# 累计睡眠
s += "[CardTotal]\nMeter=Shape\n"
s += "Shape=Rectangle 18,176,324,58,8 | Fill Color %s | Stroke Color %s\n\n" % (CARD, STROKE)
s += text("LTotal", 30, 184, 200, 18, 9, DIM, value="累计睡眠")
s += text("MTotal", 30, 204, 300, 26, 18, TXT, 600, measure="M_SLP_TOTAL")
write_skin("Sleep", s)

# ============================================================ 2. 健身搭子 360x340
# 手机卡片：2026年12月 · 练0天 / 7列月历 / 底部「胸 27天前 · 背 25天前 · 腿 31天前」
s = head(360, 340, 1880, 340)
s += "".join(wp("M_" + k, "VH_" + k) for k in ("GYM_MONTH", "GYM_COUNT", "GYM_胸", "GYM_背", "GYM_腿"))
# 每格的颜色 + 日期数字：42 个 measure
s += "".join(wp("RGB%02d" % i, "VH_GYM_RGB%02d" % i) for i in range(1, 43))
s += "".join(wp("D%02d" % i, "VH_GYM_D%02d" % i) for i in range(1, 43))
s += bgsection(360, 340)
s += text("T", 18, 13, 200, 22, 12, TXT, 600, value="健身搭子")
s += text("MMonth", 18, 40, 200, 20, 11, BLUE, 600, measure="M_GYM_MONTH")
s += text("MCount", 230, 40, 112, 20, 11, MUTED, measure="M_GYM_COUNT", align="Right")
# 星期表头
for i, wd in enumerate(("一", "二", "三", "四", "五", "六", "日")):
    s += text("W%d" % i, 24 + i * 45, 68, 40, 16, 9, DIM, value=wd, align="Center")
# 月历 6 行 × 7 列：格子 38x32，间距 6
for idx in range(42):
    row, col = divmod(idx, 7)
    x = 22 + col * 45
    y = 88 + row * 34
    n = idx + 1
    s += "[G%02d]\nMeter=Shape\n" % n
    s += "Shape=Rectangle %d,%d,38,28,6 | Fill Color [RGB%02d] | Stroke Color 0,0,0,0\n" % (x, y, n)
    s += "DynamicVariables=1\n\n"
    s += text("GD%02d" % n, x, y + 3, 38, 22, 10, TXT, 600, measure="D%02d" % n, align="Center")
# 底部部位统计
s += text("MParts", 18, 300, 324, 20, 10, MUTED, value="")
s += text("LChest", 18, 302, 100, 18, 9, BLUE, value="胸 ")
s += text("MChest", 42, 302, 90, 18, 9, BLUE, measure="M_GYM_胸")
s += text("LBack", 134, 302, 100, 18, 9, PURPLE, value="背 ")
s += text("MBack", 158, 302, 90, 18, 9, PURPLE, measure="M_GYM_背")
s += text("LLeg", 250, 302, 100, 18, 9, ORANGE, value="腿 ")
s += text("MLeg", 274, 302, 80, 18, 9, ORANGE, measure="M_GYM_腿")
write_skin("Fitness", s)

# ============================================================ 3. 今日碎片 360x230
# 手机卡片：更新于 15:33 / 7行×8列蓝色点阵 / 底部「12:19起 03:28睡」
s = head(360, 230, 1420, 770)
s += "".join(wp("M_" + k, "VH_" + k) for k in ("FRAG_UPDATED", "FRAG_DAYS", "FRAG_SLEEP"))
s += "".join(wp("F%02d" % i, "VH_FRAG_%02d" % i) for i in range(56))
s += bgsection(360, 230)
s += text("T", 18, 13, 160, 22, 12, TXT, 600, value="今日碎片")
s += text("MUpd", 200, 15, 142, 18, 9, DIM, measure="M_FRAG_UPDATED", align="Right")
s += text("MDays", 18, 38, 200, 18, 9, MUTED, measure="M_FRAG_DAYS")
# 点阵 7 行 × 8 列，每点 12x12，间距 5，配 5 级颜色
for i in range(56):
    col, row = divmod(i, 7)
    x = 24 + col * 38
    y = 62 + row * 17
    s += "[F%02dC]\nMeter=Shape\n" % i
    # bridge 直接输出 RGBA 字符串（0..5 级蓝色），Shape 引用 measure 着色
    s += "Shape=Rectangle %d,%d,12,12,3 | Fill Color [F%02d] | Stroke Color 0,0,0,0\n" % (x, y, i)
    s += "DynamicVariables=1\n\n"
s += text("MSleep", 18, 192, 324, 20, 10, MINT, measure="M_FRAG_SLEEP")
write_skin("Fragment", s)

print("\n三个手机样式组件已生成")
