"""工作流模型。

表结构以 sql/postgresql/03_schema_modules.sql 为准（项目用 SQL 建表，不生成 migrations）。
TODO(二期)：按 README.md 的业务表规划补充模型。
"""

from django.db import models

from core.models import TenantBaseModel


class WorkflowDef(TenantBaseModel):
    """表名：wf_definition（流程定义，示例表）"""

    code = models.CharField(max_length=64, verbose_name="流程编码")
    name = models.CharField(max_length=100, verbose_name="流程名称")
    module = models.CharField(max_length=32, verbose_name="所属模块")
    biz_key = models.CharField(max_length=64, verbose_name="业务单据类型")
    version = models.IntegerField(default=1, verbose_name="版本")
    definition_json = models.JSONField(default=dict, verbose_name="流程定义")
    status = models.SmallIntegerField(default=0, verbose_name="状态（0草稿 1发布 2停用）")

    class Meta:
        db_table = "wf_definition"
        verbose_name = "流程定义"
        verbose_name_plural = "流程定义"


class WorkflowInstance(TenantBaseModel):
    """表名：wf_instance（预留）"""

    definition_id = models.BigIntegerField(verbose_name="流程定义")
    biz_key = models.CharField(max_length=64, verbose_name="业务单据类型")
    biz_id = models.CharField(max_length=64, verbose_name="业务ID")
    title = models.CharField(max_length=200, null=True, blank=True)
    starter_id = models.BigIntegerField(null=True, blank=True)
    current_node = models.CharField(max_length=64, null=True, blank=True)
    status = models.SmallIntegerField(
        default=0, verbose_name="状态（0运行中 1通过 2驳回 3撤回 4终止）"
    )
    variables = models.JSONField(null=True, blank=True)
    finish_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "wf_instance"
        verbose_name = "流程实例"
        verbose_name_plural = "流程实例"


class WorkflowTask(TenantBaseModel):
    """表名：wf_task（预留）"""

    instance_id = models.BigIntegerField(verbose_name="流程实例")
    node_key = models.CharField(max_length=64)
    node_name = models.CharField(max_length=100, null=True, blank=True)
    assignee_id = models.BigIntegerField(null=True, blank=True)
    candidate_ids = models.JSONField(null=True, blank=True)
    action = models.CharField(
        max_length=20, null=True, blank=True, verbose_name="approve/reject/transfer/withdraw"
    )
    comment = models.CharField(max_length=500, null=True, blank=True)
    status = models.SmallIntegerField(default=0)
    finish_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "wf_task"
        verbose_name = "审批任务"
        verbose_name_plural = "审批任务"
