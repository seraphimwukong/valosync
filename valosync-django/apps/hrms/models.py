"""人力资源模型。

表结构以 sql/postgresql/03_schema_modules.sql 为准（项目用 SQL 建表，不生成 migrations）。
TODO(二期)：按 README.md 的业务表规划补充模型。
"""

from django.db import models

from core.models import TenantBaseModel


class Employee(TenantBaseModel):
    """表名：hrms_employee（员工档案，示例表）"""

    user_id = models.BigIntegerField(null=True, blank=True, verbose_name="关联账号")
    emp_no = models.CharField(max_length=32, verbose_name="工号")
    name = models.CharField(max_length=50, verbose_name="姓名")
    mobile = models.CharField(max_length=20, null=True, blank=True, verbose_name="手机号")
    id_card_no = models.CharField(max_length=32, null=True, blank=True, verbose_name="身份证号")
    status = models.SmallIntegerField(default=1, verbose_name="状态")
    remark = models.CharField(max_length=255, null=True, blank=True, verbose_name="备注")

    class Meta:
        db_table = "hrms_employee"
        verbose_name = "员工档案"
        verbose_name_plural = "员工档案"
