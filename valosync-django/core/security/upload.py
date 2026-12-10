"""上传安全校验：扩展名白名单 + 文件头（魔数）与扩展名一致 + 大小限制 + 病毒扫描钩子。

病毒扫描：配置了 CLAMAV_HOST 时走 clamd INSTREAM 协议（TCP，默认 3310）；未配置则跳过并标记“未扫描”。
生产建议启用 ClamAV（docker 镜像 clamav/clamav）。
"""

from __future__ import annotations

import logging
import re
import socket
import struct
from dataclasses import dataclass

from django.conf import settings

from core.security.policy import get_policy

logger = logging.getLogger("valosync.upload")

# 扩展名 → 允许的文件头。None 表示纯文本类，额外检查不含 NUL 字节、不像 HTML/脚本。
SIGNATURES: dict[str, tuple] = {
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
    "png": (b"\x89PNG\r\n\x1a\n",),
    "gif": (b"GIF87a", b"GIF89a"),
    "webp": (b"RIFF",),
    "pdf": (b"%PDF-",),
    "zip": (b"PK\x03\x04", b"PK\x05\x06"),
    "docx": (b"PK\x03\x04",),
    "xlsx": (b"PK\x03\x04",),
    "pptx": (b"PK\x03\x04",),
    "doc": (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",),
    "xls": (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",),
    "txt": None,
    "csv": None,
}
# 永远拒绝的类型（即使配置里误加了）
BLOCKED_EXT = {
    "exe",
    "dll",
    "bat",
    "cmd",
    "sh",
    "ps1",
    "js",
    "mjs",
    "vbs",
    "jar",
    "msi",
    "html",
    "htm",
    "svg",
    "php",
    "jsp",
    "asp",
    "aspx",
    "py",
    "so",
    "com",
    "scr",
    "hta",
}
_SCRIPT_HINT = re.compile(rb"<\s*(script|html|iframe|svg|\?php)", re.I)
_UNSAFE_NAME = re.compile(r"[^\w.\-一-鿿()（）\s]")


class UploadRejected(Exception):
    def __init__(self, msg: str, reason: str):
        super().__init__(msg)
        self.msg = msg
        self.reason = reason


@dataclass
class ScanResult:
    status: int  # 0 未扫描 1 安全 2 可疑 9 失败
    detail: str = ""


def safe_filename(name: str) -> str:
    name = (name or "file").replace("\\", "/").split("/")[-1]
    name = _UNSAFE_NAME.sub("_", name).strip(" .") or "file"
    return name[:120]


def validate_upload(name: str, content: bytes, *, group_id=None) -> str:
    """返回规范化后的扩展名；不通过抛 UploadRejected。"""
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    allowed = {
        e.strip().lower()
        for e in str(get_policy("sys.upload.allowedExt", group_id)).split(",")
        if e.strip()
    }
    if not ext or ext in BLOCKED_EXT or ext not in allowed:
        raise UploadRejected(f"不支持的文件类型: .{ext or '?'}", "ext_not_allowed")
    max_mb = int(get_policy("sys.upload.maxSizeMb", group_id))
    if len(content) > max_mb * 1024 * 1024:
        raise UploadRejected(f"文件大小超过限制 {max_mb}MB", "too_large")
    if not content:
        raise UploadRejected("空文件", "empty")
    sig = SIGNATURES.get(ext, ())
    if sig is None:
        head = content[:4096]
        if b"\x00" in head or _SCRIPT_HINT.search(head):
            raise UploadRejected("文件内容与扩展名不符", "mime_mismatch")
    elif sig and not any(content.startswith(s) for s in sig):
        raise UploadRejected("文件内容与扩展名不符", "mime_mismatch")
    if ext == "webp" and content[8:12] != b"WEBP":
        raise UploadRejected("文件内容与扩展名不符", "mime_mismatch")
    return ext


def scan_bytes(content: bytes) -> ScanResult:
    host = getattr(settings, "CLAMAV_HOST", "") or ""
    if not host:
        return ScanResult(0, "scanner_disabled")
    port = int(getattr(settings, "CLAMAV_PORT", 3310))
    try:
        with socket.create_connection((host, port), timeout=10) as sock:
            sock.sendall(b"zINSTREAM\0")
            for i in range(0, len(content), 64 * 1024):
                chunk = content[i : i + 64 * 1024]
                sock.sendall(struct.pack("!L", len(chunk)) + chunk)
            sock.sendall(struct.pack("!L", 0))
            reply = sock.recv(4096).decode("utf-8", "ignore").strip("\0 \n")
        if reply.endswith("OK"):
            return ScanResult(1, reply)
        if "FOUND" in reply:
            return ScanResult(2, reply)
        return ScanResult(9, reply)
    except Exception as exc:  # 扫描器不可用：按配置决定是否放行
        logger.warning("clamav scan failed: %s", exc)
        return ScanResult(9, str(exc)[:200])
