# -*- coding: utf-8 -*-
"""
vigorhub_bridge.py — VigorHub -> Rainmeter 数据桥

【为什么需要这个进程】
VigorHub 把全部健康数据写在单个巨大的 state.json（约 900 KB）里，而
Rainmeter 的 Lua 没有 JSON 解析器；即使写了，Lua 的 SKIN:Bang('!SetVariable')
会按系统 ANSI 代码页（GBK）转码，中文必然乱码（2026-12-02 天气组件踩过）。

所以走和 SmtcReader 一样的路线：
    本脚本读 state.json -> 按 VigorHub 自己的口径聚合 -> 输出 UTF-8 的
    metrics.txt（每行 KEY=value）；Rainmeter 皮肤用 WebParser 直接读该文件。
WebParser 是 Rainmeter 内部 C++ 路径，UTF-8 中文不经过 Lua 边界，
已用 IfMatch 实测验证（ProbeOK=YES）。

【运行】
    pythonw vigorhub_bridge.py          # 后台常驻，无黑框
    python  vigorhub_bridge.py          # 调试用，带控制台

默认每 10 秒检查一次 state.json 的修改时间，只有变化时才重算并原子替换
metrics.txt。退出：任务管理器结束 pythonw.exe（或按进程命令行过滤本文件）。

【输出位置】
    <本皮肤目录>/@Resources/metrics.txt
皮肤内 WebParser URL 用绝对路径引用它；#@# 在本机 Rainmeter 上不展开，
所以不能写成相对 include。
"""

import datetime
import io
import json
import os
import sys
import time
from collections import Counter

STATE_PATH = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local")),
    "vigorhub",
    "state.json",
)
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(OUT_DIR, "metrics.txt")
TMP_PATH = OUT_PATH + ".tmp"

INTERVAL_SEC = 10
EPOCH = datetime.date(1970, 1, 1)

# 新皮肤目录刚建好时，Rainmeter 可能还没扫描到；本脚本不碰 Rainmeter，
# 只负责把数据文件写好，加载皮肤交给用户/命令行 bang。


def epoch_day_to_date(day):
    return EPOCH + datetime.timedelta(days=int(day))


def iso(day):
    return epoch_day_to_date(day).isoformat()


def md(day):
    d = epoch_day_to_date(day)
    return "%02d-%02d" % (d.month, d.day)


def hours_label(minutes):
    """复刻 VigorHours 的 hours_label(): 整数小时不带小数点。"""
    h = float(minutes) / 60.0
    if abs(h - round(h)) < 0.05:
        return "%.0f 小时" % round(h)
    return "%.1f 小时" % h


def clock(minutes):
    """手机端存的是当天第几分钟，可能跨天（>1440 或负），归一到一天内。"""
    m = int(minutes) % 1440
    return "%02d:%02d" % (m // 60, m % 60)


def sleep_range(s):
    """复刻 SleepNight::range_label()。"""
    if not ((s.get("bed_minutes", 0) or 0) != 0 or (s.get("wake_minutes", 0) or 0) != 0):
        return "起止时刻未记录"
    bed = int(s.get("bed_minutes", 0))
    wake = int(s.get("wake_minutes", 0))
    if bed == wake:
        return "起止时刻未记录"
    day = int(s.get("epoch_day", 0))
    bed_day = day - 1 if bed > wake else day
    return "%s %s → %s %s" % (
        md(bed_day), clock(bed), md(day), clock(wake)
    )


def age_label(millis=None, day=None, iso_date=None):
    """把最后更新时间转成「N 天前 / 今天 / 刚刚」。"""
    if millis is not None:
        try:
            # VigorHub 的 now_string() 写的是 UTC 时刻（见 state.json 的 log.at），
            # 这里也用 UTC，保证桌面组件与 vigorhub 界面上的时间一致。
            dt = datetime.datetime.utcfromtimestamp(millis / 1000.0)
            return dt.strftime("%m-%d %H:%M")
        except Exception:
            return "未知"
    if day is not None:
        delta = (datetime.date.today() - epoch_day_to_date(day)).days
    elif iso_date:
        try:
            delta = (datetime.date.today() - datetime.date.fromisoformat(iso_date[:10])).days
        except Exception:
            return "未知"
    else:
        return "未知"
    if delta <= 0:
        return "今天"
    if delta == 1:
        return "1 天前"
    return "%d 天前" % delta


def build_metrics(d, stat):
    m = {}
    today = datetime.date.today()
    today_day = (today - EPOCH).days

    # ---------------------------------------------------------------- 连接 / 同步
    status = d.get("status") or ""
    m["VH_STATUS"] = status if status else ("已连接" if d.get("connected") else "未连接")
    m["VH_DEVICE"] = d.get("device_name") or "未绑定手环"
    last_sync = d.get("last_sync_at")
    m["VH_LASTSYNC"] = last_sync if last_sync else datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%m-%d %H:%M")
    m["VH_LAN"] = (" LAN :%s" % d.get("lan_port", "")) if d.get("lan_enabled") else " LAN 已关闭"
    m["VH_AUTOSYNC"] = "自动同步" if d.get("auto_sync") else "手动同步"
    m["VH_UPDATED"] = datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%m-%d %H:%M")

    logs = d.get("log") or []
    for i in range(1, 4):
        e = logs[-i] if len(logs) >= i else None
        if e:
            m["VH_LOG%d" % i] = "%s  %s" % (e.get("at", ""), e.get("msg", ""))
        else:
            m["VH_LOG%d" % i] = "（暂无日志）"

    # ---------------------------------------------------------------- 状态报告
    r = d.get("report_last") or {}
    m["VH_REP_TITLE"] = r.get("title") or "暂无状态报告"
    if r.get("window_start"):
        m["VH_REP_WINDOW"] = "%s → %s" % (r.get("window_start", ""), r.get("window_end", ""))
    else:
        m["VH_REP_WINDOW"] = "—"
    m["VH_REP_SUMMARY"] = r.get("summary") or "这个窗口还没有数据"
    lines = r.get("lines") or []
    for i in range(1, 5):
        m["VH_REP_LINE%d" % i] = lines[i - 1] if len(lines) >= i else ""
    m["VH_REP_AGE"] = age_label(millis=r.get("generated_at") * 1000 if r.get("generated_at") else None)
    m["VH_REP_DELIVERY"] = d.get("report_last_delivery") or "未推送"

    if r:
        rs = r.get("sleep") or {}
        rex = r.get("exercise") or {}
        rh = r.get("heart") or {}
        ru = r.get("usage") or {}
        m["VH_REP_SLEEP"] = "%.1f 小时/晚" % rs.get("avg_hours", 0) if rs.get("nights") else "无数据"
        m["VH_REP_EX"] = "%d 组" % rex.get("sets", 0) if rex.get("sets") else "无训练"
        m["VH_REP_HR"] = "%.0f BPM" % rh.get("avg_bpm", 0) if rh.get("samples") else "无数据"
        m["VH_REP_SCREEN"] = "%.1f 小时" % ru.get("total_hours", 0) if ru.get("days") else "无数据"
    else:
        for k in ("VH_REP_SLEEP", "VH_REP_EX", "VH_REP_HR", "VH_REP_SCREEN"):
            m[k] = "无数据"

    # ---------------------------------------------------------------- 睡眠（最近一晚 + 近 7 晚）
    sleeps = [s for s in (d.get("sleeps") or []) if isinstance(s, dict) and s.get("epoch_day") is not None]
    if sleeps:
        last = max(sleeps, key=lambda s: s["epoch_day"])
        m["VH_SLEEP_DATE"] = iso(last["epoch_day"])
        m["VH_SLEEP_HOURS"] = hours_label(last.get("total_minutes", 0))
        m["VH_SLEEP_SCORE"] = "%d 分" % int(last.get("score", 0))
        m["VH_SLEEP_RANGE"] = sleep_range(last)
        mins = last.get("total_minutes", 0) or 1
        for name, key in (("DEEP", "deep_minutes"), ("LIGHT", "light_minutes"), ("REM", "rem_minutes"), ("AWAKE", "awake_minutes")):
            m["VH_SLEEP_" + name] = "%.0f%%" % (100.0 * (last.get(key, 0) or 0) / mins)
        m["VH_SLEEP_STAGES"] = "深睡 %s · 浅睡 %s · REM %s · 清醒 %s" % (
            m["VH_SLEEP_DEEP"], m["VH_SLEEP_LIGHT"], m["VH_SLEEP_REM"], m["VH_SLEEP_AWAKE"]
        )
        recent7 = [s for s in sleeps if today_day - int(s["epoch_day"]) <= 7]
        m["VH_SLEEP_AVG7"] = hours_label(sum(s.get("total_minutes", 0) for s in recent7) / len(recent7)) if recent7 else "无数据"
        m["VH_SLEEP_N"] = "%d 晚" % len(recent7)
        m["VH_SLEEP_FRESH"] = age_label(day=max(s["epoch_day"] for s in sleeps))
    else:
        for k in ("VH_SLEEP_DATE", "VH_SLEEP_HOURS", "VH_SLEEP_SCORE", "VH_SLEEP_RANGE",
                  "VH_SLEEP_DEEP", "VH_SLEEP_LIGHT", "VH_SLEEP_REM", "VH_SLEEP_AWAKE",
                  "VH_SLEEP_STAGES", "VH_SLEEP_AVG7", "VH_SLEEP_N", "VH_SLEEP_FRESH"):
            m[k] = "无数据" if k not in ("VH_SLEEP_DEEP", "VH_SLEEP_LIGHT", "VH_SLEEP_REM", "VH_SLEEP_AWAKE") else "0%"

    # ---------------------------------------------------------------- 训练
    recs = [x for x in (d.get("records") or []) if isinstance(x, dict) and x.get("date")]
    if recs:
        newest = max(x["date"] for x in recs)
        m["VH_FIT_DATE"] = newest
        m["VH_FIT_FRESH"] = age_label(iso_date=newest)
        same = [x for x in recs if x["date"] == newest]
        m["VH_FIT_SETS"] = "%d 组" % len(same)
        m["VH_FIT_REPS"] = "%d 次" % sum(int(x.get("reps", 0) or 0) for x in same)
        volume = sum(float(x.get("reps", 0) or 0) * float(x.get("weight", 0) or 0) for x in same)
        m["VH_FIT_VOL"] = "%.0f kg" % volume
        parts = Counter(x.get("part", "") for x in same if x.get("part"))
        acts = Counter(x.get("action", "") for x in same if x.get("action"))
        top_items = []
        if parts:
            label, count = parts.most_common(1)[0]
            top_items.append("%s %d组" % (label, count))
        if acts:
            label, count = acts.most_common(1)[0]
            top_items.append("%s %d组" % (label, count))
        m["VH_FIT_TOP"] = " · ".join(top_items) if top_items else "无记录"
        m["VH_FIT_TOTAL"] = "累计 %d 条记录" % len(recs)
        m["VH_FIT_LAST"] = "%s %s · %s %skg × %s" % (
            newest, same[-1].get("t", ""), same[-1].get("action", ""),
            same[-1].get("weight", ""), same[-1].get("reps", "")
        )
    else:
        for k in ("VH_FIT_DATE", "VH_FIT_FRESH", "VH_FIT_SETS", "VH_FIT_REPS", "VH_FIT_VOL",
                  "VH_FIT_TOP", "VH_FIT_TOTAL", "VH_FIT_LAST"):
            m[k] = "无数据"

    stairs = d.get("stair_sessions") or []
    hiits = d.get("hiit_sessions") or []
    m["VH_FIT_STAIR"] = "%d 次 · %d 层" % (len(stairs), sum(int(x.get("floors", 0) or 0) for x in stairs)) if stairs else "无记录"
    m["VH_FIT_HIIT"] = "%d 次" % len(hiits) if hiits else "无记录"

    # ---------------------------------------------------------------- 心率
    hrs = [h for h in (d.get("hr_samples") or []) if isinstance(h, dict) and h.get("at_millis") is not None and h.get("bpm") is not None]
    if hrs:
        last = max(hrs, key=lambda h: h["at_millis"])
        m["VH_HR_LATEST"] = "%d BPM" % int(last["bpm"])
        t = datetime.datetime.utcfromtimestamp(last["at_millis"] / 1000.0)
        m["VH_HR_TIME"] = t.strftime("%m-%d %H:%M")
        cutoff = time.time() * 1000 - 7 * 86400 * 1000
        recent = [h for h in hrs if h["at_millis"] >= cutoff]
        pool = recent or hrs
        vals = [int(h["bpm"]) for h in pool]
        m["VH_HR_AVG7"] = "%.0f BPM" % (sum(vals) / float(len(vals)))
        m["VH_HR_RANGE"] = "%d – %d" % (min(vals), max(vals))
        m["VH_HR_SAMPLES"] = "%d 个样本" % len(pool)
        m["VH_HR_FRESH"] = age_label(millis=last["at_millis"])
    else:
        for k in ("VH_HR_LATEST", "VH_HR_TIME", "VH_HR_AVG7", "VH_HR_RANGE", "VH_HR_SAMPLES", "VH_HR_FRESH"):
            m[k] = "无数据"
    measures = d.get("measures") or []
    m["VH_HR_MEASURE"] = "%d 次测量" % len(measures) if measures else "无测量"

    # ---------------------------------------------------------------- 屏幕使用（近 7 天）
    usage = [u for u in (d.get("usage") or []) if isinstance(u, dict) and u.get("day") is not None]
    if usage:
        recent = [u for u in usage if today_day - int(u["day"]) <= 7]
        pool = recent or usage
        total_sec = sum(float(u.get("active_sec", 0) or 0) for u in pool)
        days = len(set(int(u["day"]) for u in pool))
        m["VH_SCR_TOTAL"] = hours_label(total_sec / 60.0)
        m["VH_SCR_DAYS"] = "%d 天" % days
        m["VH_SCR_AVG"] = hours_label(total_sec / 60.0 / days) if days else "无数据"
        by_app = Counter()
        for u in pool:
            app = u.get("app")
            if app:
                by_app[app] += float(u.get("active_sec", 0) or 0)
        top = by_app.most_common(3)
        for i in range(1, 4):
            if len(top) >= i:
                name, secs = top[i - 1]
                m["VH_SCR_TOP%d" % i] = "%s  %s" % (name, hours_label(secs / 60.0))
            else:
                m["VH_SCR_TOP%d" % i] = "—"
        m["VH_SCR_FRESH"] = age_label(day=max(int(u["day"]) for u in usage))
    else:
        for k in ("VH_SCR_TOTAL", "VH_SCR_DAYS", "VH_SCR_AVG", "VH_SCR_TOP1", "VH_SCR_TOP2", "VH_SCR_TOP3", "VH_SCR_FRESH"):
            m[k] = "无数据"

    # 数据新鲜度总提示：只提醒「确实很久没同步」的源
    stale = []
    for label, key in (("睡眠", "VH_SLEEP_FRESH"), ("训练", "VH_FIT_FRESH"),
                       ("心率", "VH_HR_FRESH"), ("屏幕", "VH_SCR_FRESH")):
        v = m.get(key, "")
        if "天前" in v and v != "1 天前":
            stale.append("%s %s" % (label, v))
    m["VH_STALE"] = ("数据较旧：" + " · ".join(stale)) if stale else "数据已同步"

    return m


def write_metrics(m):
    # 先写临时文件再原子替换，避免 Rainmeter 读到半截内容
    with io.open(TMP_PATH, "w", encoding="utf-8", newline="\n") as f:
        for k in sorted(m):
            # value 里不能有换行，否则 WebParser 的 (?m)^KEY=(.*)$ 会错乱
            v = str(m[k]).replace("\r", " ").replace("\n", " ")
            f.write(u"%s=%s\n" % (k, v))
    os.replace(TMP_PATH, OUT_PATH)


def main():
    last_key = None
    # 首次必定写一次，哪怕 state.json 不存在也要给出占位文案
    while True:
        try:
            stat = os.stat(STATE_PATH)
            key = (stat.st_mtime_ns, stat.st_size)
            if key != last_key:
                with io.open(STATE_PATH, "r", encoding="utf-8") as f:
                    d = json.load(f)
                write_metrics(build_metrics(d, stat))
                last_key = key
                print("[%s] metrics updated" % datetime.datetime.now().strftime("%H:%M:%S"))
        except FileNotFoundError:
            if last_key is None:
                write_metrics({"VH_STATUS": "VigorHub 未运行", "VH_STALE": "找不到 state.json"})
                last_key = ("missing", 0)
        except Exception as ex:
            print("[%s] ERROR: %s" % (datetime.datetime.now().strftime("%H:%M:%S"), ex), file=sys.stderr)
        time.sleep(INTERVAL_SEC)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
