"""油料管理模型。

表结构以 sql/postgresql/03_schema_modules.sql 为准（项目用 SQL 建表，不生成 migrations）。
TODO(二期)：按 README.md 的业务表规划补充模型。
"""

from django.db import models

from core.models import TenantBaseModel


class FuelCard(TenantBaseModel):
    """表名：fuel_card（油卡管理，示例表）"""

    card_no = models.CharField(max_length=32, verbose_name="油卡号")
    supplier = models.CharField(max_length=50, null=True, blank=True, verbose_name="发卡方")
    car_id = models.BigIntegerField(null=True, blank=True, verbose_name="绑定车辆")
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name="余额")
    status = models.SmallIntegerField(default=1, verbose_name="状态")
    remark = models.CharField(max_length=255, null=True, blank=True, verbose_name="备注")

    class Meta:
        db_table = "fuel_card"
        verbose_name = "油卡管理"
        verbose_name_plural = "油卡管理"
