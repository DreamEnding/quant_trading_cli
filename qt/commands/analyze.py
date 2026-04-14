"""analyze 命令 — 综合分析（多数据源聚合）"""

from ..api import get_api_key
from ..output import (
    first_row, fmt_num, safe_query, safe_search, find_val,
)


def _printed_row(row, keywords, label, fmt="{}"):
    """通用：按关键词集合从 row 中去重打印"""
    seen = set()
    for k, v in row.items():
        if not isinstance(v, (int, float)):
            continue
        for kw, tag in keywords:
            if kw in k and tag not in seen:
                if callable(fmt):
                    print(f"    {label.get(kw, kw)}: {fmt(v)}")
                else:
                    print(f"    {label.get(kw, kw)}: {fmt.format(v)}")
                seen.add(tag)
                break


def cmd_analyze(args):
    """综合分析一只股票"""
    api_key = get_api_key(args)
    kw = args.keyword

    print(f"\n{'='*60}")
    print(f"  综合分析: {kw}")
    print(f"{'='*60}")

    # ── 1. 基本资料 ──
    print("\n  ── 基本资料 ──")
    r = safe_query(api_key, f"{kw} 公司基本信息 所属行业 上市日期 主营业务 总股本 实控人", "基本资料")
    basic = first_row(r.get("datas", [])) if r else {}
    if basic:
        name = basic.get("股票简称", kw)
        code = basic.get("股票代码", "-")
        print(f"    {name} ({code})")
        for k, v in basic.items():
            if "上市日期" in k: print(f"    上市日期: {v}")
            elif "实际控制人" in k: print(f"    实控人: {v}")
            elif "总股本" in k and isinstance(v, (int, float)): print(f"    总股本: {fmt_num(v, '股')}")
        products = basic.get("主营产品", [])
        if products:
            print(f"    主营: {', '.join(str(p) for p in products)}")
    else:
        print("    未获取到基本资料")

    # ── 2. 行情数据 ──
    print("\n  ── 行情数据 ──")
    r = safe_query(api_key, f"{kw} 最新价 涨跌幅 成交量 成交额 换手率 市盈率PE 市净率PB 总市值", "行情")
    quote = first_row(r.get("datas", [])) if r else {}
    if quote:
        price = quote.get("最新价", "-")
        chg = find_val(quote, "涨跌幅")
        chg = f"{'+' if isinstance(chg, (int, float)) and chg > 0 else ''}{chg:.2f}%" if isinstance(chg, (int, float)) else "-"
        print(f"    最新价: {price} 元  ({chg})")
        printed = set()
        for k, v in quote.items():
            if not isinstance(v, (int, float)):
                continue
            if "总市值" in k and "流通" not in k and "m" not in printed:
                print(f"    总市值: {fmt_num(v)}"); printed.add("m")
            elif "市盈率" in k and "p" not in printed:
                print(f"    PE: {v:.1f} 倍"); printed.add("p")
            elif "市净率" in k and "b" not in printed:
                print(f"    PB: {v:.2f} 倍"); printed.add("b")
            elif "换手率" in k and "t" not in printed:
                print(f"    换手率: {v:.2f}%"); printed.add("t")
            elif "成交额" in k and "a" not in printed:
                print(f"    成交额: {fmt_num(v)}"); printed.add("a")
    else:
        print("    未获取到行情数据")

    # ── 3. 财务指标 ──
    print("\n  ── 财务指标（最新报告期） ──")
    r = safe_query(api_key, f"{kw} 营业收入 净利润 毛利率 净利率 ROE 资产负债率 经营现金流净额", "财务")
    fin = first_row(r.get("datas", [])) if r else {}
    if fin:
        for k, v in fin.items():
            if not isinstance(v, (int, float)):
                continue
            if "营业收入" in k and "增长" not in k: print(f"    营业收入: {fmt_num(v)}")
            elif "净利润" in k and "增长" not in k and "同比" not in k: print(f"    净利润: {fmt_num(v)}")
            elif "毛利率" in k: print(f"    毛利率: {v:.2f}%")
            elif "净利率" in k: print(f"    净利率: {v:.2f}%")
            elif "净资产收益率" in k: print(f"    ROE: {v:.2f}%")
            elif "资产负债率" in k: print(f"    资产负债率: {v:.2f}%")
            elif "营业收入同比增长" in k: print(f"    营收同比: {'+' if v > 0 else ''}{v:.2f}%")
            elif "净利润同比" in k: print(f"    净利同比: {'+' if v > 0 else ''}{v:.2f}%")
    else:
        print("    未获取到财务数据")

    # ── 4. 区间涨跌 ──
    print("\n  ── 区间涨跌 ──")
    r = safe_query(api_key, f"{kw} 5日涨跌幅 10日涨跌幅 20日涨跌幅 60日涨跌幅", "区间涨跌")
    perf = first_row(r.get("datas", [])) if r else {}
    if perf:
        for k, v in perf.items():
            if not isinstance(v, (int, float)) or "涨跌幅" not in k:
                continue
            if "[" in k:
                rng = k.split("[")[1].rstrip("]")
                label = rng if "-" in rng else "当日"
            else:
                label = k
            print(f"    {label}: {'+' if v > 0 else ''}{v:.2f}%")
        for k, v in perf.items():
            if isinstance(v, (int, float)):
                if "最高价最大" in k: print(f"    52周高: {v:.2f}")
                elif "最低价最小" in k: print(f"    52周低: {v:.2f}")
    else:
        print("    未获取到涨跌数据")

    # ── 5. 资金流向 ──
    print("\n  ── 资金流向 ──")
    r = safe_query(api_key, f"{kw} 主力净流入 大单净流入 中单净流入 小单净流入", "资金")
    flow = first_row(r.get("datas", [])) if r else {}
    if flow:
        for k, v in flow.items():
            if isinstance(v, (int, float)):
                if "主力资金" in k: print(f"    主力净流入: {fmt_num(v)}")
                elif "大单净" in k: print(f"    大单净额: {fmt_num(v)}")
                elif "中单净" in k: print(f"    中单净额: {fmt_num(v)}")
                elif "小单净" in k: print(f"    小单净额: {fmt_num(v)}")
    else:
        print("    未获取到资金流向数据")

    # ── 6. 研报 ──
    print("\n  ── 研究报告 ──")
    reports = safe_search(api_key, f"{kw} 研究报告", channel="report")
    if reports:
        seen = set()
        for item in reports:
            key = (item.get("title", ""), item.get("publish_date", ""))
            if key in seen:
                continue
            seen.add(key)
            if len(seen) > 5:
                break
            title = item.get("title", "无标题")
            date = item.get("publish_date", "")
            extra = item.get("extra", {})
            org = extra.get("organization", "") if isinstance(extra, dict) else ""
            rating = extra.get("rating", "") if isinstance(extra, dict) else ""
            print(f"    [{len(seen)}] {title}")
            if org or rating:
                print(f"        {org} | 评级: {rating} | {date}")
    else:
        print("    未找到相关研报")

    # ── 7. 新闻 ──
    print("\n  ── 最新新闻 ──")
    news = safe_search(api_key, f"{kw} 最新消息", channel="news")
    if news:
        for i, item in enumerate(news[:5], 1):
            title = item.get("title", "无标题")
            date = item.get("publish_date", "")
            source = ""
            extra = item.get("extra", {})
            if isinstance(extra, dict):
                source = extra.get("real_publish_source", "")
            print(f"    [{i}] {title}")
            if source or date:
                print(f"        {source} | {date}")
    else:
        print("    未找到相关新闻")

    print(f"\n{'='*60}")
    print(f"  数据来源：同花顺问财")
    print(f"{'='*60}\n")
