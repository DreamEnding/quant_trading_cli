"""value / growth / factor / sentiment 命令 — 策略选股与分析"""

import json
from ..api import query2data, get_api_key
from ..output import (
    extract_datas, auto_columns, print_table, fmt_num,
    first_row, safe_query, safe_search,
)


def cmd_value(args):
    """低估值好股筛选"""
    api_key = get_api_key(args)
    print(f"\n  ── 低估值好股筛选 ──")
    print(f"  筛选条件: PE<30, PB<3, 营收增长>0, 负债率<60%, ROE>5%\n")
    q = ("非ST 非停牌 上市时间大于2年 市盈率PE小于30 "
         "市净率PB小于3 营业收入同比增长率大于0 "
         "资产负债率小于60% 净资产收益率ROE大于5% "
         "按市盈率从小到大排序")
    result = query2data(q, "1", args.limit, api_key)
    if getattr(args, "json_raw", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    datas, code_count = extract_datas(result)
    print(f"  共 {code_count} 只符合条件，显示前 {len(datas)} 只\n")
    cols = ["股票代码", "股票简称", "最新价", "涨跌幅", "市盈率", "市净率",
            "营业收入", "净资产收益率", "资产负债率"]
    available = [c for c in cols if any(c in k for row in datas for k in row.keys())] if datas else []
    print_table(datas, available or None)
    print("  数据来源：同花顺问财\n")


def cmd_growth(args):
    """小盘成长股筛选"""
    api_key = get_api_key(args)
    print(f"\n  ── 小盘成长股筛选 ──")
    print(f"  筛选条件: 市值20-200亿, 3年营收CAGR>20%, 负债率<50%\n")
    q = ("非ST 非停牌 非新股 总市值20亿到200亿 "
         "营业收入三年复合增长率大于20 "
         "资产负债率小于50% 净利润大于0 "
         "按营业收入同比增长率从大到小排序")
    result = query2data(q, "1", args.limit, api_key)
    if getattr(args, "json_raw", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    datas, code_count = extract_datas(result)
    print(f"  共 {code_count} 只符合条件，显示前 {len(datas)} 只\n")
    print_table(datas)
    print("  数据来源：同花顺问财\n")


def _dedupe_print(row, mapping):
    """去重打印: mapping = [(keyword_in_key, tag, format_fn)]"""
    seen = set()
    for k, v in row.items():
        if not isinstance(v, (int, float)):
            continue
        for kw, tag, fmt in mapping:
            if kw in k and tag not in seen:
                print(f"    {fmt(v)}")
                seen.add(tag)
                break


def cmd_factor(args):
    """量化因子分析"""
    api_key = get_api_key(args)
    kw = args.keyword
    print(f"\n{'='*55}\n  量化因子分析: {kw}\n{'='*55}")

    print("\n  ── 价值因子 ──")
    r = safe_query(api_key, f"{kw} 市盈率PE 市净率PB 每股收益 每股净资产", "价值")
    val = first_row(r.get("datas", [])) if r else {}
    if val:
        _dedupe_print(val, [
            ("市盈率", "pe", lambda v: f"PE: {v:.1f}"),
            ("市净率", "pb", lambda v: f"PB: {v:.2f}"),
        ])
        for k, v in val.items():
            if isinstance(v, (int, float)):
                if "每股收益" in k: print(f"    EPS: {v:.3f}")
                elif "每股净资产" in k: print(f"    每股净资产: {v:.2f}")
    else:
        print("    未获取到数据")

    print("\n  ── 质量因子 ──")
    r = safe_query(api_key, f"{kw} ROE ROA 毛利率 净利率 资产负债率", "质量")
    q = first_row(r.get("datas", [])) if r else {}
    if q:
        for k, v in q.items():
            if isinstance(v, (int, float)):
                if "净资产收益率" in k: print(f"    ROE: {v:.2f}%")
                elif "总资产报酬率" in k: print(f"    ROA: {v:.2f}%")
                elif "毛利率" in k: print(f"    毛利率: {v:.2f}%")
                elif "净利率" in k: print(f"    净利率: {v:.2f}%")
                elif "资产负债率" in k: print(f"    负债率: {v:.2f}%")
    else:
        print("    未获取到数据")

    print("\n  ── 成长因子 ──")
    r = safe_query(api_key, f"{kw} 营业收入同比增长率 净利润同比增长率 营业收入", "成长")
    g = first_row(r.get("datas", [])) if r else {}
    if g:
        for k, v in g.items():
            if isinstance(v, (int, float)):
                if "营业收入同比增长" in k: print(f"    营收增速: {'+' if v > 0 else ''}{v:.2f}%")
                elif "净利润同比" in k: print(f"    利润增速: {'+' if v > 0 else ''}{v:.2f}%")
                elif "营业收入" in k and "增长" not in k: print(f"    营业收入: {fmt_num(v)}")
    else:
        print("    未获取到数据")

    print("\n  ── 规模因子 ──")
    r = safe_query(api_key, f"{kw} 总市值 流通市值", "规模")
    s = first_row(r.get("datas", [])) if r else {}
    if s:
        _dedupe_print(s, [
            ("总市值", "m", lambda v: f"总市值: {fmt_num(v)}"),
            ("流通市值", "f", lambda v: f"流通市值: {fmt_num(v)}"),
        ])
    else:
        print("    未获取到数据")

    print("\n  ── 波动因子 ──")
    r = safe_query(api_key, f"{kw} 换手率 振幅 60日涨跌幅", "波动")
    vl = first_row(r.get("datas", [])) if r else {}
    if vl:
        for k, v in vl.items():
            if isinstance(v, (int, float)):
                if "换手率" in k: print(f"    换手率: {v:.2f}%")
                elif "振幅" in k: print(f"    振幅: {v:.2f}%")
    else:
        print("    未获取到数据")

    print(f"\n  数据来源：同花顺问财\n")


def cmd_sentiment(args):
    """市场情绪偏离分析"""
    api_key = get_api_key(args)
    kw = args.keyword
    print(f"\n{'='*55}\n  市场情绪偏离分析: {kw}\n{'='*55}")

    print("\n  ── 情绪指标 ──")
    r = safe_query(api_key, f"{kw} 5日涨跌幅 20日涨跌幅 60日涨跌幅 换手率", "情绪")
    s = first_row(r.get("datas", [])) if r else {}
    if s:
        for k, v in s.items():
            if isinstance(v, (int, float)):
                if "涨跌幅" in k: print(f"    {k}: {'+' if v > 0 else ''}{v:.2f}%")
                elif "换手率" in k: print(f"    换手率: {v:.2f}%")
    else:
        print("    未获取到数据")

    print("\n  ── 资金面情绪 ──")
    r = safe_query(api_key, f"{kw} 主力资金流向 大单净额 融资余额", "资金面")
    f = first_row(r.get("datas", [])) if r else {}
    if f:
        for k, v in f.items():
            if isinstance(v, (int, float)):
                if "主力" in k: print(f"    主力净流入: {fmt_num(v)}")
                elif "大单" in k: print(f"    大单净额: {fmt_num(v)}")
    else:
        print("    未获取到数据")

    print("\n  ── 基本面验证 ──")
    r = safe_query(api_key, f"{kw} 营业收入 净利润 毛利率 经营现金流净额 ROE 资产负债率", "基本面")
    fd = first_row(r.get("datas", [])) if r else {}
    if fd:
        for k, v in fd.items():
            if isinstance(v, (int, float)):
                if "营业收入" in k and "增长" not in k: print(f"    营收: {fmt_num(v)}")
                elif "净利润" in k and "增长" not in k and "同比" not in k: print(f"    净利润: {fmt_num(v)}")
                elif "毛利率" in k: print(f"    毛利率: {v:.2f}%")
                elif "净资产收益率" in k: print(f"    ROE: {v:.2f}%")
                elif "资产负债率" in k: print(f"    负债率: {v:.2f}%")
                elif "现金流" in k: print(f"    经营现金流: {fmt_num(v)}")
    else:
        print("    未获取到数据")

    print("\n  ── 估值位置 ──")
    r = safe_query(api_key, f"{kw} 市盈率PE 市净率PB 总市值", "估值")
    v = first_row(r.get("datas", [])) if r else {}
    if v:
        _dedupe_print(v, [
            ("市盈率", "p", lambda x: f"PE: {x:.1f}"),
            ("市净率", "b", lambda x: f"PB: {x:.2f}"),
            ("总市值", "m", lambda x: f"总市值: {fmt_num(x)}"),
        ])
    else:
        print("    未获取到数据")

    print("\n  ── 机构观点 ──")
    reports = safe_search(api_key, f"{kw} 研究报告", channel="report")
    if reports:
        seen = set()
        for item in reports[:5]:
            t = item.get("title", "")
            if t in seen: continue
            seen.add(t)
            extra = item.get("extra", {})
            org = extra.get("organization", "") if isinstance(extra, dict) else ""
            rating = extra.get("rating", "") if isinstance(extra, dict) else ""
            print(f"    {org} | {rating}")
    else:
        print("    未找到研报")

    print(f"\n  数据来源：同花顺问财\n")
