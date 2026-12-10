"""系统工具模块，提供通用的工具函数。"""

import ipaddress
import logging

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


def get_ip_location(ip):
    """IP 归属地。默认关闭外部查询（IP_LOCATION_LOOKUP=false）：避免每次写日志都同步请求第三方、把用户 IP 发到外部。"""
    if not ip:
        return "未知"
    try:
        addr = ipaddress.ip_address(ip)
        if addr.is_private or addr.is_loopback or addr.is_link_local:
            return "本地"
    except ValueError:
        return "未知"
    if not getattr(settings, "IP_LOCATION_LOOKUP", False):
        return "未知"
    key = f"iploc:{ip}"
    cached = cache.get(key)
    if cached:
        return cached
    try:
        import requests

        resp = requests.get(
            "https://opendata.baidu.com/api.php",
            params={"query": ip, "co": "", "resource_id": "6006", "oe": "utf8"},
            timeout=2,
        )
        data = resp.json()
        location = (
            data["data"][0].get("location", "未知")
            if data.get("status") == "0" and data.get("data")
            else "未知"
        )
    except Exception as exc:
        logger.debug("ip location lookup failed: %s", exc)
        location = "未知"
    cache.set(key, location, 86400)
    return location
