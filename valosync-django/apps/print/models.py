"""打印模板模型。

表结构以 sql/postgresql/03_schema_modules.sql 为准（项目用 SQL 建表，不生成 migrations）。
TODO(二期)：按 README.md 的业务表规划补充模型。
"""

from django.db import models

from core.models import TenantBaseModel


class PrintTemplate(TenantBaseModel):
    """表名：print_template（模板设置，示例表）"""

    code = models.CharField(max_length=64, verbose_name="模板编码")
    name = models.CharField(max_length=100, verbose_name="模板名称")
    module = models.CharField(max_length=32, verbose_name="所属模块")
    biz_key = models.CharField(max_length=64, verbose_name="业务单据类型")
    template_json = models.JSONField(default=dict, verbose_name="模板内容")
    paper_size = models.CharField(max_length=20, default="A4", verbose_name="纸张")
    is_default = models.SmallIntegerField(default=0, verbose_name="默认模板")
    status = models.SmallIntegerField(default=1, verbose_name="状态")

    class Meta:
        db_table = "print_template"
        verbose_name = "模板设置"
        verbose_name_plural = "模板设置"
