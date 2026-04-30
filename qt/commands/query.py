"""query / stock / etf / sector 命令"""

import json
from ..api import query2data, get_api_key
from ..output import (
    extract_datas, auto_columns, print_table, fmt_num, first_row,
)


def cmd_query(args):
    """任意问财查询"""
    if not args.query:
        print('  请提供查询语句，如: python -m qt query "今日涨停的A股"')
        return
    api_key = get_api_key(args)
    result = query2data(args.query, args.page, args.limit, api_key)
    if getattr(args, "json_raw", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    datas, code_count = extract_datas(result)
    cols = auto_columns(datas)
    print(f"\n  查询: {args.query}")
    print(f"  共 {code_count} 条结果，当前显示 {len(datas)} 条")
    if code_count > len(datas):
        print(f"  提示: 使用 --page {int(args.page)+1} 查看下一页\n")
    print_table(datas, cols)
    print("  数据来源：同花顺问财")


def cmd_stock(args):
    """A股筛选"""
    args.query = getattr(args, "query", None) or args.keyword
    if not args.query:
        print('  请提供查询条件，如: python qt.py stock "今日涨停的A股"')
        return
    cmd_query(args)


def cmd_etf(args):
    """ETF筛选"""
    args.query = getattr(args, "query", None) or args.keyword
    if not args.query:
        args.query = "ETF基金"
    cmd_query(args)


def cmd_sector(args):
    """板块筛选"""
    args.query = getattr(args, "query", None) or args.keyword
    if not args.query:
        args.query = "行业板块"
    cmd_query(args)
