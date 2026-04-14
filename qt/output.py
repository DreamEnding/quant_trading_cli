"""输出格式化工具"""

import sys


# ── 编码修复（Windows） ──────────────────────────────────────────────
if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _col_width(value, max_w=40):
    """计算显示宽度（中文算2格）"""
    s = str(value) if value is not None else ""
    w = sum(2 if ord(c) > 127 else 1 for c in s)
    return min(w, max_w)


def _pad(value, width):
    """按显示宽度右填充空格"""
    s = str(value) if value is not None else ""
    w = sum(2 if ord(c) > 127 else 1 for c in s)
    if w > 40:
        out, cw = "", 0
        for c in s:
            cw += 2 if ord(c) > 127 else 1
            if cw > 38:
                out += ".."
                break
            out += c
        s = out
        w = sum(2 if ord(c) > 127 else 1 for c in s)
    return s + " " * max(0, width - w)


def print_table(datas, columns=None):
    """将 datas 列表打印为对齐表格"""
    if not datas:
        print("  (无数据)")
        return
    if columns is None:
        columns = list(datas[0].keys())
    headers = {}
    for col in columns:
        display = col.split("[")[0] if "[" in col else col
        headers[col] = display
    widths = {}
    for col in columns:
        widths[col] = max(_col_width(headers[col]), _col_width(datas[0].get(col, "")))
        for row in datas[:20]:
            widths[col] = max(widths[col], _col_width(row.get(col, "")))
        widths[col] = min(widths[col], 40)
    header_line = "  ".join(_pad(headers[col], widths[col]) for col in columns)
    print("  " + header_line)
    print("  " + "-" * (len(header_line) + 2))
    for row in datas:
        print("  " + "  ".join(_pad(row.get(col, ""), widths[col]) for col in columns))
    print()


def print_articles(items, kind="文章"):
    """格式化打印搜索结果列表"""
    if not items:
        print(f"  未找到相关{kind}。")
        return
    for i, item in enumerate(items, 1):
        title = item.get("title", "无标题")
        date = item.get("publish_date", "")
        source = ""
        extra = item.get("extra", {})
        if isinstance(extra, dict):
            source = extra.get("real_publish_source") or extra.get("publish_source", "")
        summary = item.get("summary", "")
        if summary and len(summary) > 120:
            summary = summary[:120] + "..."
        print(f"  [{i}] {title}")
        if source or date:
            print(f"      来源: {source}  |  日期: {date}")
        if summary:
            print(f"      {summary}")
        rating = ""
        org = ""
        if isinstance(extra, dict):
            rating = extra.get("rating", "")
            org = extra.get("organization", "")
        if rating or org:
            print(f"      机构: {org}  |  评级: {rating}")
        print()
    print(f"  共 {len(items)} 条结果（数据来源：同花顺问财）")


def fmt_num(val, unit=""):
    """格式化数字：亿/万/元"""
    if val is None:
        return "-"
    v = float(val)
    if abs(v) >= 1e8:
        return f"{v/1e8:.2f}亿{unit}"
    elif abs(v) >= 1e4:
        return f"{v/1e4:.2f}万{unit}"
    else:
        return f"{v:.2f}{unit}"


# ── 通用数据提取辅助 ──────────────────────────────────────────────────

def extract_datas(result):
    """从 query2data 结果中提取 datas"""
    return result.get("datas", []), result.get("code_count", 0)


def auto_columns(datas, max_cols=8):
    """自动选取有意义的列"""
    SKIP = {"经营范围", "主营产品", "类型", "大股东类型"}
    if not datas:
        return []
    cols = []
    for k in datas[0].keys():
        if k in SKIP:
            continue
        cols.append(k)
        if len(cols) >= max_cols:
            break
    return cols


def first_row(datas):
    """安全取第一行"""
    if datas and isinstance(datas, list) and len(datas) > 0:
        return datas[0]
    return {}


def find_val(row, keyword):
    """按关键词在 key 中模糊匹配取第一个非 None 值"""
    for k, v in row.items():
        if keyword in k and v is not None:
            return v
    return None


def safe_query(api_key, query_text, label=""):
    """安全执行一次 query2data 调用，失败返回 None"""
    from .api import query2data, APIError
    try:
        return query2data(query_text, "1", "5", api_key)
    except APIError as e:
        if label:
            print(f"  [!] {label}查询失败: {e}")
        return None
    except Exception:
        return None


def safe_search(api_key, query_text, channel="news"):
    """安全执行一次搜索调用，失败返回空列表"""
    from .api import comprehensive_search
    try:
        result = comprehensive_search(query_text, channel=channel, api_key=api_key)
        return result.get("data", [])
    except Exception:
        return []
