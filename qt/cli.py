"""CLI 入口 — argparse 子命令定义与调度"""

import sys
import argparse

from .api import APIError
from .commands.query import cmd_query, cmd_stock, cmd_etf, cmd_sector
from .commands.data import cmd_basic, cmd_quote
from .commands.search import cmd_news, cmd_report
from .commands.analyze import cmd_analyze
from .commands.trade import cmd_trade
from .commands.screen import cmd_value, cmd_growth, cmd_factor, cmd_sentiment
from .commands.guide import cmd_livermore, cmd_ai


def build_parser():
    """构建 CLI 参数解析器"""
    # 公共参数（通过 parents 让子命令继承）
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--api-key", default=None, help="问财 API 密钥（默认读 IWENCAI_API_KEY）")
    common.add_argument("--json", dest="json_raw", action="store_true", help="输出原始 JSON")

    parser = argparse.ArgumentParser(
        prog="qt",
        description="quant-trading-cli — 基于 同花顺问财 API 的量化分析工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python -m qt query   "今日涨幅超过5%的A股"
  python -m qt quote   通宇通讯
  python -m qt basic   通宇通讯
  python -m qt news    通宇通讯
  python -m qt report  通宇通讯
  python -m qt analyze 通宇通讯
  python -m qt etf     "规模大于10亿的沪深300ETF"
  python -m qt sector  "今日涨幅前10的行业板块"
  python -m qt value                     # 低估值好股
  python -m qt growth                    # 小盘成长股
  python -m qt factor  通宇通讯          # 因子分析
  python -m qt sentiment 通宇通讯        # 情绪偏离
  python -m qt trade open                # 模拟开户
  python -m qt trade buy 通宇通讯 47.91 100

环境变量:
  IWENCAI_API_KEY   问财 API 密钥（必需）
        """,
    )

    sub = parser.add_subparsers(dest="command", help="子命令")

    # query — 任意查询
    p = sub.add_parser("query", help="任意问财查询", aliases=["q"], parents=[common])
    p.add_argument("query", nargs="?", help="自然语言查询语句")
    p.add_argument("--page", default="1", help="页码（默认 1）")
    p.add_argument("--limit", default="10", help="每页条数（默认 10）")

    # stock — A股筛选
    p = sub.add_parser("stock", help="A股筛选", aliases=["s"], parents=[common])
    p.add_argument("keyword", nargs="?", help="股票名/代码或查询条件")
    p.add_argument("--query", "-q", default=None, help="查询语句")
    p.add_argument("--page", default="1")
    p.add_argument("--limit", default="10")

    # etf — ETF筛选
    p = sub.add_parser("etf", help="ETF筛选", aliases=["e"], parents=[common])
    p.add_argument("keyword", nargs="?", help="ETF查询条件")
    p.add_argument("--query", "-q", default=None)
    p.add_argument("--page", default="1")
    p.add_argument("--limit", default="10")

    # sector — 板块筛选
    p = sub.add_parser("sector", help="板块筛选", parents=[common])
    p.add_argument("keyword", nargs="?", help="板块查询条件")
    p.add_argument("--query", "-q", default=None)
    p.add_argument("--page", default="1")
    p.add_argument("--limit", default="10")

    # basic — 基本资料
    p = sub.add_parser("basic", help="基本资料查询", aliases=["b"], parents=[common])
    p.add_argument("keyword", help="股票名/代码")

    # quote — 行情数据
    p = sub.add_parser("quote", help="行情数据查询", aliases=["qu"], parents=[common])
    p.add_argument("keyword", help="股票名/代码")

    # news — 新闻搜索
    p = sub.add_parser("news", help="财经新闻搜索", aliases=["n"], parents=[common])
    p.add_argument("keyword", help="搜索关键词")
    p.add_argument("--limit", default="10", help="结果数量")

    # report — 研报搜索
    p = sub.add_parser("report", help="研报搜索", aliases=["r"], parents=[common])
    p.add_argument("keyword", help="搜索关键词")
    p.add_argument("--limit", default="10", help="结果数量")

    # analyze — 综合分析
    p = sub.add_parser("analyze", help="综合分析（多数据源聚合）", aliases=["a"], parents=[common])
    p.add_argument("keyword", help="股票名/代码")

    # trade — 模拟炒股
    p = sub.add_parser("trade", help="模拟炒股", aliases=["t"])
    p.add_argument("action", nargs="?", help="open|buy|sell|positions|fund|profit|today|30day")
    p.add_argument("stock", nargs="?", help="股票名/代码")
    p.add_argument("price", nargs="?", help="委托价格")
    p.add_argument("quantity", nargs="?", help="委托数量")

    # value — 低估值好股
    p = sub.add_parser("value", help="低估值好股筛选", aliases=["v"], parents=[common])
    p.add_argument("--limit", default="15", help="结果数量")

    # growth — 小盘成长股
    p = sub.add_parser("growth", help="小盘成长股筛选", aliases=["g"], parents=[common])
    p.add_argument("--limit", default="15", help="结果数量")

    # factor — 量化因子分析
    p = sub.add_parser("factor", help="量化因子分析", aliases=["f"], parents=[common])
    p.add_argument("keyword", help="股票名/代码")

    # sentiment — 情绪偏离分析
    p = sub.add_parser("sentiment", help="市场情绪偏离分析", parents=[common])
    p.add_argument("keyword", help="股票名/代码")

    # livermore / ai — 参考指南
    sub.add_parser("livermore", help="《股票大作手》交易哲学")
    sub.add_parser("ai", help="人工智能就绪度评估框架")

    return parser


# 命令 → 处理函数 映射
CMD_MAP = {
    "query": cmd_query, "q": cmd_query,
    "stock": cmd_stock, "s": cmd_stock,
    "etf": cmd_etf, "e": cmd_etf,
    "sector": cmd_sector,
    "basic": cmd_basic, "b": cmd_basic,
    "quote": cmd_quote, "qu": cmd_quote,
    "news": cmd_news, "n": cmd_news,
    "report": cmd_report, "r": cmd_report,
    "analyze": cmd_analyze, "a": cmd_analyze,
    "trade": cmd_trade, "t": cmd_trade,
    "value": cmd_value, "v": cmd_value,
    "growth": cmd_growth, "g": cmd_growth,
    "factor": cmd_factor, "f": cmd_factor,
    "sentiment": cmd_sentiment,
    "livermore": cmd_livermore,
    "ai": cmd_ai,
}


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    handler = CMD_MAP.get(args.command)
    if not handler:
        print(f"未知命令: {args.command}")
        parser.print_help()
        sys.exit(1)

    try:
        handler(args)
    except APIError as e:
        print(f"\n  错误: {e}\n")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n  已中断。")
        sys.exit(130)
    except Exception as e:
        print(f"\n  未知错误: {e}\n")
        sys.exit(1)
