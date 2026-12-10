"""维修管理模型。

表结构以 sql/postgresql/03_schema_modules.sql 为准（项目用 SQL 建表，不生成 migrations）。
TODO(二期)：按 README.md 的业务表规划补充模型。
"""

from django.db import models

from core.models import TenantBaseModel


class MaintenanceOrder(TenantBaseModel):
    """表名：maintenance_order（维修工单，示例表）"""

    order_no = models.CharField(max_length=32, verbose_name="工单号")
    car_id = models.BigIntegerField(null=True, blank=True, verbose_name="车辆")
    fault_desc = models.CharField(max_length=500, null=True, blank=True, verbose_name="故障描述")
    amount = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True, verbose_name="金额"
    )
    status = models.SmallIntegerField(default=0, verbose_name="状态")
    remark = models.CharField(max_length=255, null=True, blank=True, verbose_name="备注")

    class Meta:
        db_table = "maintenance_order"
        verbose_name = "维修工单"
        verbose_name_plural = "维修工单"
