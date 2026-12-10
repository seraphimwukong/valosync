"""日志脱敏工具：手机号 / 身份证 / 车牌 / 油卡 / 银行卡 / 邮箱，以及请求参数中的敏感键。"""

from __future__ import annotations

import re
from typing import Any

SENSITIVE_KEYS = {
    "password",
    "oldpassword",
    "newpassword",
    "confirmpassword",
    "pwd",
    "secret",
    "token",
    "accesstoken",
    "refreshtoken",
    "captchacode",
    "code",
    "smscode",
    "authorization",
}
MOBILE_KEYS = {"mobile", "phone", "contactmobile", "tel"}
IDCARD_KEYS = {"idcard", "idcardno", "id_card_no", "idno"}
PLATE_KEYS = {"plateno", "plate_no", "platenumber"}
CARD_KEYS = {"cardno", "card_no", "bankcard", "fuelcardno"}
EMAIL_KEYS = {"email", "contactemail"}


def mask_mobile(v: Any) -> Any:
    if not v:
        return v
    s = str(v)
    return f"{s[:3]}****{s[-4:]}" if len(s) >= 7 else "***"


def mask_id_card(v: Any) -> Any:
    if not v:
        return v
    s = str(v)
    return f"{s[:4]}**********{s[-4:]}" if len(s) >= 10 else "***"


def mask_plate(v: Any) -> Any:
    if not v:
        return v
    s = str(v)
    return f"{s[:2]}***{s[-2:]}" if len(s) >= 5 else "***"


def mask_card(v: Any) -> Any:
    if not v:
        return v
    s = re.sub(r"\s", "", str(v))
    return f"****{s[-4:]}" if len(s) >= 6 else "***"


def mask_email(v: Any) -> Any:
    if not v or "@" not in str(v):
        return v
    name, domain = str(v).split("@", 1)
    return f"{name[:2]}***@{domain}"


def _norm(key: str) -> str:
    return str(key).replace("-", "").replace("_", "").lower()


def mask_data(data: Any, _depth: int = 0) -> Any:
    """递归脱敏 dict/list；密码类键直接替换为 ******。"""
    if _depth > 6:
        return "..."
    if isinstance(data, dict):
        out = {}
        for k, v in data.items():
            nk = _norm(k)
            if nk in SENSITIVE_KEYS or "password" in nk:
                out[k] = "******"
            elif nk in MOBILE_KEYS:
                out[k] = mask_mobile(v)
            elif nk in {_norm(x) for x in IDCARD_KEYS}:
                out[k] = mask_id_card(v)
            elif nk in {_norm(x) for x in PLATE_KEYS}:
                out[k] = mask_plate(v)
            elif nk in {_norm(x) for x in CARD_KEYS}:
                out[k] = mask_card(v)
            elif nk in EMAIL_KEYS:
                out[k] = mask_email(v)
            else:
                out[k] = mask_data(v, _depth + 1)
        return out
    if isinstance(data, (list, tuple)):
        return [mask_data(x, _depth + 1) for x in list(data)[:200]]
    if isinstance(data, str) and len(data) > 2000:
        return data[:2000] + "..."
    return data
