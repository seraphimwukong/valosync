"""系统管理-部门模型。"""

from django.db import models
from django.db.models import Q
from django.utils import timezone

from core.models import TenantAutoFillMixin


class Department(TenantAutoFillMixin, models.Model):
    """
    表名：sys_dept
    表说明：部门表，用于记录公司或组织的部门信息。
    """

    group_id = models.BigIntegerField(null=True, blank=True, verbose_name="集团ID")
    company_id = models.BigIntegerField(null=True, blank=True, verbose_name="公司ID")
    name = models.CharField(max_length=100, verbose_name="部门名称", help_text="部门名称")
    code = models.CharField(max_length=100, verbose_name="部门编号", help_text="部门编号")
    parent_id = models.BigIntegerField(default=0, verbose_name="父节点ID", help_text="父节点ID")
    tree_path = models.CharField(
        max_length=255, default="0", verbose_name="父节点ID路径", help_text="父节点ID路径"
    )
    level = models.SmallIntegerField(default=1, verbose_name="层级")
    leader_user_id = models.BigIntegerField(null=True, blank=True, verbose_name="负责人")
    phone = models.CharField(max_length=20, null=True, blank=True, verbose_name="联系电话")
    sort = models.SmallIntegerField(default=0, verbose_name="显示顺序", help_text="显示顺序")
    status = models.SmallIntegerField(
        default=1, verbose_name="状态", help_text="状态（1-正常 0-禁用）"
    )
    create_by = models.BigIntegerField(
        null=True, blank=True, verbose_name="创建人ID", help_text="创建人ID"
    )
    create_time = models.DateTimeField(
        default=timezone.now, verbose_name="创建时间", help_text="创建时间"
    )
    update_by = models.BigIntegerField(
        null=True, blank=True, verbose_name="修改人ID", help_text="修改人ID"
    )
    update_time = models.DateTimeField(
        null=True, blank=True, verbose_name="更新时间", help_text="更新时间"
    )
    is_deleted = models.SmallIntegerField(
        default=0, verbose_name="逻辑删除标识", help_text="逻辑删除标识（1-已删除 0-未删除）"
    )

    class Meta:
        db_table = "sys_dept"
        verbose_name = "部门表"
        verbose_name_plural = "部门表"

    def __str__(self):
        return self.name

    @property
    def descendant_prefix(self) -> str:
        return f"{self.tree_path},{self.id}"

    @classmethod
    def subtree_ids(cls, dept_id, include_self: bool = True) -> list[int]:
        """部门及子孙部门 ID（按 tree_path 前缀，带逗号边界，避免 1 匹配 10）。"""
        if not dept_id:
            return []
        dept = cls.objects.filter(id=dept_id, is_deleted=0).only("id", "tree_path").first()
        if dept is None:
            return []
        prefix = dept.descendant_prefix
        q = Q(tree_path=prefix) | Q(tree_path__startswith=prefix + ",")
        if include_self:
            q |= Q(id=dept.id)
        return list(cls.objects.filter(q, is_deleted=0).values_list("id", flat=True))
