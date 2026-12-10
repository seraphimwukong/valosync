"""消息模块应用配置。"""

import logging

from django.apps import AppConfig

logger = logging.getLogger(__name__)


class MessageConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.message"
    verbose_name = "消息服务"

    def ready(self):
        import atexit

        from apps.message.registry import get_realtime_registry

        @atexit.register
        def cleanup_connections():
            try:
                get_realtime_registry().clear()
            except Exception:
                return
            # 进程退出时日志输出流可能已被关闭（如 pytest 结束后），此时不再写日志，避免 "Logging error"
            handlers = logging.getLogger().handlers + logger.handlers
            if any(getattr(getattr(h, "stream", None), "closed", False) for h in handlers):
                return
            logger.info("所有实时连接记录已清空")
