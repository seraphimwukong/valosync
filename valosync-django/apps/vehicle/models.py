"""车辆管理模型。

表结构以 sql/postgresql/03_schema_modules.sql 为准（项目用 SQL 建表，不生成 migrations）。
TODO(二期)：按 README.md 的业务表规划补充模型。
"""

from django.db import models

from core.models import TenantBaseModel


class Car(TenantBaseModel):
    """表名：vehicle_car（车辆档案，示例表）"""

    plate_no = models.CharField(max_length=20, verbose_name="车牌号")
    vin = models.CharField(max_length=32, null=True, blank=True, verbose_name="车架号")
    brand_model = models.CharField(max_length=100, null=True, blank=True, verbose_name="品牌型号")
    vehicle_type = models.CharField(max_length=20, null=True, blank=True, verbose_name="车辆类型")
    driver_user_id = models.BigIntegerField(null=True, blank=True, verbose_name="驾驶员")
    status = models.SmallIntegerField(default=1, verbose_name="状态")
    approve_status = models.SmallIntegerField(default=0, verbose_name="审批状态")
    remark = models.CharField(max_length=255, null=True, blank=True, verbose_name="备注")

    class Meta:
        db_table = "vehicle_car"
        verbose_name = "车辆档案"
        verbose_name_plural = "车辆档案"
