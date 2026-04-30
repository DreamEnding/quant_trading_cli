"""trade 命令 — 模拟炒股"""

import json
import os
import stat
import time
import urllib.request
import urllib.parse

from ..api import APIError

TRADE_BASE = "https://trade.10jqka.com.cn:8088"
TRADE_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
ACCOUNT_FILE = os.path.join(os.path.expanduser("~"), ".qt_trade_account.json")
DEFAULT_YYBID = "997376"

_STOCK_DB = {
    "通宇通讯": ("002792", "1"), "中兴通讯": ("000063", "1"),
    "贵州茅台": ("600519", "2"), "中国平安": ("601318", "2"),
    "招商银行": ("600036", "2"), "宁德时代": ("300750", "1"),
    "比亚迪": ("002594", "1"), "隆基绿能": ("601012", "2"),
    "中芯国际": ("688981", "2"), "科大讯飞": ("002230", "1"),
    "立讯精密": ("002475", "1"), "海康威视": ("002415", "1"),
    "恒瑞医药": ("600276", "2"), "药明康德": ("603259", "2"),
    "中国中免": ("601888", "2"), "紫光股份": ("000938", "1"),
}


def _trade_get(path, params=None, timeout=15):
    url = TRADE_BASE + path
    if params:
        qs = urllib.parse.urlencode(params)
        url += ("?" if "?" not in path else "&") + qs
    req = urllib.request.Request(url, headers={"User-Agent": TRADE_UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        raise APIError(f"模拟交易请求失败: {e}")


def _load_account():
    if os.path.exists(ACCOUNT_FILE):
        with open(ACCOUNT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def _save_account(data):
    with open(ACCOUNT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.chmod(ACCOUNT_FILE, stat.S_IRUSR | stat.S_IWUSR)


def _resolve_stock(keyword):
    if keyword in _STOCK_DB:
        return _STOCK_DB[keyword]
    if keyword.isdigit() and len(keyword) == 6:
        return (keyword, "2") if keyword.startswith(("6", "9")) else (keyword, "1")
    raise APIError(f"无法识别股票「{keyword}」，请使用6位代码")


def cmd_trade(args):
    """模拟炒股"""
    action = args.action
    if not action:
        print("  请指定操作: open, buy, sell, positions, fund, profit, today, 30day")
        return
    handlers = {
        "open": _trade_open,
        "buy": lambda a: _trade_order(a, "B"),
        "sell": lambda a: _trade_order(a, "S"),
        "positions": _trade_positions,
        "fund": _trade_fund,
        "profit": _trade_profit,
        "today": _trade_today,
        "30day": _trade_30day,
    }
    fn = handlers.get(action)
    if fn:
        fn(args)
    else:
        print(f"  未知操作: {action}")


def _trade_open(args):
    username = f"skill_{int(time.time() * 1000)}"
    result = _trade_get("/pt_add_user", {"usrid": username, "yybd": DEFAULT_YYBID})
    if not result or not isinstance(result, dict):
        print("  开户失败，请稍后重试。"); return
    cap = result.get("capital_account") or result.get("khxx", [{}])[0].get("zjzh", "")
    if not cap:
        print("  开户失败，未获取到资金账号。"); return
    time.sleep(1)
    sh = _trade_get("/pt_qry_stkaccount_dklc", {"usrid": username, "yybd": DEFAULT_YYBID})
    sz_acc = sh_acc = ""
    if sh and isinstance(sh, list):
        for item in sh:
            g = item.get("gddm", "")
            if g.startswith("0"): sz_acc = g
            elif g.startswith("A"): sh_acc = g
    _save_account({"username": username, "capital_account": str(cap), "yybid": DEFAULT_YYBID,
                   "shareholder_sz": sz_acc, "shareholder_sh": sh_acc})
    print(f"\n  开户成功!\n    用户名: {username}\n    资金账号: {cap}")
    print(f"    深圳股东: {sz_acc or '(待分配)'}\n    上海股东: {sh_acc or '(待分配)'}")
    print(f"    账户已保存到: {ACCOUNT_FILE}\n")


def _trade_order(args, direction):
    acct = _load_account()
    if not acct:
        print("  请先开户: python qt.py trade open"); return
    if not args.stock or not args.price or not args.quantity:
        print(f"  用法: python qt.py trade {'buy' if direction == 'B' else 'sell'} <股票> <价格> <数量>"); return
    code, market = _resolve_stock(args.stock)
    gddh = acct.get("shareholder_sz") if market == "1" else acct.get("shareholder_sh")
    if not gddh:
        print(f"  缺少{'深圳' if market == '1' else '上海'}股东账号"); return
    result = _trade_get("/pt_stk_weituo_dklc", {
        "usrid": acct["username"], "zqdm": code, "gddh": gddh, "scdm": market,
        "yybd": acct["yybid"], "wtjg": args.price, "wtsl": args.quantity, "mmlb": direction,
    })
    label = "买入" if direction == "B" else "卖出"
    if isinstance(result, dict):
        wth = result.get("wth", "")
        msg = result.get("msg", "") or result.get("message", "")
        if wth:
            print(f"\n  {label}委托成功! 委托号: {wth}")
            print(f"    股票: {code} | 价格: {args.price} | 数量: {args.quantity}\n")
        else:
            print(f"\n  {label}委托失败: {msg}\n")


def _trade_positions(args):
    acct = _load_account()
    if not acct: print("  请先开户"); return
    result = _trade_get("/pt_web_qy_stock", {"usrid": acct["username"], "yybd": acct["yybid"]})
    if isinstance(result, list):
        print(f"\n  ── 持仓 ({len(result)} 只) ──\n")
        for i in result:
            print(f"    {i.get('zqmc','')}({i.get('zqdm','')}) 持有:{i.get('zqsl',0)} 成本:{i.get('cbjg',0)} 现价:{i.get('zxjg',0)} 盈亏:{i.get('cyyk',0)}")
        print()


def _trade_fund(args):
    acct = _load_account()
    if not acct: print("  请先开户"); return
    result = _trade_get("/pt_qry_fund_t", {"usrid": acct["username"]})
    if isinstance(result, list) and result:
        d = result[0]
        print(f"\n  ── 资金 ──\n    总资产: {d.get('zjye','-')} 元\n    可用: {d.get('kyje','-')} 元\n    冻结: {d.get('dje','-')} 元\n")


def _trade_profit(args):
    acct = _load_account()
    if not acct: print("  请先开户"); return
    result = _trade_get("/pt_qry_userinfo_v1", {"usrid": acct["username"], "yybd": acct["yybid"]})
    if isinstance(result, list) and result:
        print("\n  ── 盈利信息 ──")
        for k, v in result[0].items():
            print(f"    {k}: {v}")
        print()


def _trade_today(args):
    acct = _load_account()
    if not acct: print("  请先开户"); return
    result = _trade_get("/pt_qry_busin_nocache", {"usrid": acct["username"]})
    if isinstance(result, list):
        print(f"\n  ── 当日成交 ({len(result)} 笔) ──\n")
        for i in result:
            d = "买入" if i.get("mmlb") == "B" else "卖出"
            print(f"    {i.get('zqmc','')} | {d} | 价格:{i.get('wtjg','')} 数量:{i.get('wtsl','')}")
        print()


def _trade_30day(args):
    acct = _load_account()
    if not acct: print("  请先开户"); return
    result = _trade_get("/pt_qry_gainstat", {"usrid": acct["username"]})
    if isinstance(result, dict):
        d = result.get("data", result)
        print(f"\n  ── 30天收益 ──\n    30日收益: {d.get('sy30','-')}%\n    收益额: {d.get('syk','-')} 元\n    总资产: {d.get('zzc','-')} 元\n")
