"""news / report 命令 — 新闻与研报搜索"""

import json
from ..api import comprehensive_search, get_api_key
from ..output import print_articles


def cmd_news(args):
    """财经新闻搜索"""
    api_key = get_api_key(args)
    kw = args.keyword
    result = comprehensive_search(kw, channel="news", api_key=api_key)
    if getattr(args, "json_raw", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    items = result.get("data", [])
    limit = int(args.limit) if args.limit else 10
    items = items[:limit]
    print(f"\n  新闻搜索: {kw}\n")
    print_articles(items, kind="新闻")


def cmd_report(args):
    """研报搜索"""
    api_key = get_api_key(args)
    kw = args.keyword
    result = comprehensive_search(kw, channel="report", api_key=api_key)
    if getattr(args, "json_raw", False):
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    items = result.get("data", [])
    limit = int(args.limit) if args.limit else 10
    items = items[:limit]
    print(f"\n  研报搜索: {kw}\n")
    print_articles(items, kind="研报")
