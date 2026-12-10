"""仓储管理模型。

表结构以 sql/postgresql/03_schema_modules.sql 为准（项目用 SQL 建表，不生成 migrations）。
TODO(二期)：按 README.md 的业务表规划补充模型。
"""

from django.db import models

from core.models import TenantBaseModel


class Warehouse(TenantBaseModel):
    """表名：wms_warehouse（仓库管理，示例表）"""

    code = models.CharField(max_length=32, verbose_name="仓库编码")
    name = models.CharField(max_length=100, verbose_name="仓库名称")
    address = models.CharField(max_length=255, null=True, blank=True, verbose_name="地址")
    manager_user_id = models.BigIntegerField(null=True, blank=True, verbose_name="仓管员")
    status = models.SmallIntegerField(default=1, verbose_name="状态")
    remark = models.CharField(max_length=255, null=True, blank=True, verbose_name="备注")

    class Meta:
        db_table = "wms_warehouse"
        verbose_name = "仓库管理"
        verbose_name_plural = "仓库管理"
