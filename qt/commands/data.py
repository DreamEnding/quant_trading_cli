"""basic / quote 命令 — 基本资料与行情数据"""

import json
from ..api import query2data, get_api_key
from ..output import extract_datas, fmt_num, first_row, find_val


def cmd_basic(args):
    """基本资料查询"""
    api_key = get_api_key(args)
    kw = args.keyword
    q = f"{kw} 公司基本信息 所属行业 上市日期 主营业务 总股本 流通股本 实控人"
    result = query2data(q, "1", "5", api_key)
    if getattr(args, "json_raw", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    datas, _ = extract_datas(result)
    if not datas:
        print(f"  未找到「{kw}」的基本资料。")
        return
    row = first_row(datas)
    print(f"\n  ╔══ {row.get('股票简称', '')} ({row.get('股票代码', '')}) 基本资料 ══╗\n")
    for k, v in row.items():
        if "上市日期" in k:
            print(f"    上市日期: {v}")
        elif "实际控制人" in k:
            print(f"    实控人: {v}")
        elif "总股本" in k and isinstance(v, (int, float)):
            print(f"    总股本: {fmt_num(v, '股')}")
        elif "流通股本" in k and "流通a" not in k and isinstance(v, (int, float)):
            print(f"    流通股本: {fmt_num(v, '股')}")
    products = row.get("主营产品", [])
    if products and isinstance(products, list):
        print(f"    主营产品: {', '.join(str(p) for p in products)}")
    print(f"\n  数据来源：同花顺问财\n")


def cmd_quote(args):
    """行情数据查询"""
    api_key = get_api_key(args)
    kw = args.keyword
    q = f"{kw} 最新价 涨跌幅 成交量 成交额 换手率 市盈率PE 市净率PB 总市值 流通市值"
    result = query2data(q, "1", "5", api_key)
    if getattr(args, "json_raw", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    datas, _ = extract_datas(result)
    if not datas:
        print(f"  未找到「{kw}」的行情数据。")
        return
    row = first_row(datas)
    name, code = row.get("股票简称", ""), row.get("股票代码", "")
    print(f"\n  ╔══ {name} ({code}) 行情数据 ══╗\n")
    price = row.get("最新价", "-")
    chg = find_val(row, "涨跌幅")
    if isinstance(chg, (int, float)):
        chg = f"{'+' if chg > 0 else ''}{chg:.2f}%"
    else:
        chg = "-"
    print(f"    最新价: {price} 元  ({chg})")
    printed = set()
    for k, v in row.items():
        if not isinstance(v, (int, float)):
            continue
        if "总市值" in k and "流通" not in k and "mcap" not in printed:
            print(f"    总市值: {fmt_num(v)}"); printed.add("mcap")
        elif "流通市值" in k and "fcap" not in printed:
            print(f"    流通市值: {fmt_num(v)}"); printed.add("fcap")
        elif "市盈率" in k and "pe" not in printed:
            print(f"    PE(TTM): {v:.1f} 倍"); printed.add("pe")
        elif "市净率" in k and "pb" not in printed:
            print(f"    PB: {v:.2f} 倍"); printed.add("pb")
        elif "换手率" in k and "tr" not in printed:
            print(f"    换手率: {v:.2f}%"); printed.add("tr")
        elif "成交额" in k and "amt" not in printed:
            print(f"    成交额: {fmt_num(v)}"); printed.add("amt")
        elif "成交量" in k and "vol" not in printed:
            print(f"    成交量: {fmt_num(v, '股')}"); printed.add("vol")
    print(f"\n  数据来源：同花顺问财\n")
