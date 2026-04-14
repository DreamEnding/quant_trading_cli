"""API 层 — 封装问财全部接口"""

import os
import json
import urllib.request
import urllib.error

QUERY2DATA_URL = "https://openapi.iwencai.com/v1/query2data"
SEARCH_URL = "https://openapi.iwencai.com/v1/comprehensive/search"


class APIError(Exception):
    """API 调用异常"""
    pass


def get_api_key(args=None):
    """从参数或环境变量获取 API Key"""
    key = None
    if args:
        key = getattr(args, "api_key", None)
    if not key:
        key = os.environ.get("IWENCAI_API_KEY", "")
    if not key:
        raise APIError(
            "API 密钥未设置。\n"
            "请通过 --api-key 参数指定，或设置环境变量:\n"
            "  export IWENCAI_API_KEY=your-key  (Linux/Mac)\n"
            "  setx IWENCAI_API_KEY your-key    (Windows)"
        )
    return key


def _urllib_post(url, payload, headers, timeout=30):
    """通用 urllib POST 请求"""
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8") if e.fp else ""
        raise APIError(f"HTTP {e.code}: {e.reason}\n{body}")
    except urllib.error.URLError as e:
        raise APIError(f"网络错误: {e.reason}")
    except json.JSONDecodeError as e:
        raise APIError(f"响应解析失败: {e}")


def query2data(query, page="1", limit="10", api_key=None):
    """调用问财 query2data 接口"""
    if not api_key:
        raise APIError("缺少 API Key")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "query": query,
        "page": str(page),
        "limit": str(limit),
        "is_cache": "1",
        "expand_index": "true",
    }
    result = _urllib_post(QUERY2DATA_URL, payload, headers)
    if isinstance(result, dict) and result.get("status_code", 0) != 0:
        raise APIError(f"API 错误: {result.get('status_msg', '未知错误')}")
    return result


def comprehensive_search(query, channel="news", api_key=None):
    """调用问财综合搜索接口（新闻/研报）"""
    if not api_key:
        raise APIError("缺少 API Key")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "channels": [channel],
        "app_id": "AIME_SKILL",
        "query": query,
    }
    result = _urllib_post(SEARCH_URL, payload, headers)
    if isinstance(result, dict) and result.get("status_code", 0) != 0:
        raise APIError(f"搜索错误: {result.get('status_msg', '未知错误')}")
    return result
