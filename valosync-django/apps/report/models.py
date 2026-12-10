"""报表系统模型。

表结构以 sql/postgresql/03_schema_modules.sql 为准（项目用 SQL 建表，不生成 migrations）。
已有库升级见 sql/postgresql/upgrade/20261208_report_schema.sql。
"""

from django.db import models

from core.models import TenantBaseModel


class ReportDefinition(TenantBaseModel):
    """表名：report_definition（报表中心，示例表）"""

    biz = models.CharField(max_length=64, verbose_name="报表编码")
    name = models.CharField(max_length=100, verbose_name="报表名称")
    module = models.CharField(max_length=32, verbose_name="所属模块")
    dimensions = models.JSONField(null=True, blank=True, verbose_name="维度")
    metrics = models.JSONField(null=True, blank=True, verbose_name="指标")
    schema = models.JSONField(
        null=True, blank=True, verbose_name="报表设计 schema（ReportSchema v1）"
    )
    allow_cross = models.SmallIntegerField(default=0, verbose_name="允许跨公司")
    status = models.SmallIntegerField(default=1, verbose_name="状态")

    class Meta:
        db_table = "report_definition"
        verbose_name = "报表中心"
        verbose_name_plural = "报表中心"
