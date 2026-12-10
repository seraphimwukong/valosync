"""ERP对接模型。

表结构以 sql/postgresql/03_schema_modules.sql 为准（项目用 SQL 建表，不生成 migrations）。
TODO(二期)：按 README.md 的业务表规划补充模型。
"""

from django.db import models

from core.models import TenantBaseModel


class ErpSyncLog(TenantBaseModel):
    """表名：erp_sync_log（同步任务，示例表）"""

    system_code = models.CharField(max_length=32, verbose_name="外部系统")
    direction = models.CharField(max_length=10, verbose_name="方向 push/pull")
    biz_type = models.CharField(max_length=64, verbose_name="业务类型")
    biz_id = models.CharField(max_length=64, null=True, blank=True, verbose_name="业务ID")
    request_body = models.JSONField(null=True, blank=True, verbose_name="请求报文")
    response_body = models.JSONField(null=True, blank=True, verbose_name="响应报文")
    status = models.SmallIntegerField(default=0, verbose_name="状态")
    retry_count = models.SmallIntegerField(default=0, verbose_name="重试次数")
    error_msg = models.CharField(max_length=500, null=True, blank=True, verbose_name="错误信息")

    class Meta:
        db_table = "erp_sync_log"
        verbose_name = "同步任务"
        verbose_name_plural = "同步任务"
