"""系统管理-公司模型。"""

from django.db import models
from django.db.models import Q
from django.utils import timezone


class CompanyType(models.IntegerChoices):
    HEADQUARTERS = 1, "集团总部"
    BRANCH = 2, "分公司"
    SUBSIDIARY = 3, "子公司"


class Company(models.Model):
    """表名：sys_company，集团下的公司（树形）。"""

    group_id = models.BigIntegerField(verbose_name="集团ID", db_index=True)
    parent_id = models.BigIntegerField(default=0, verbose_name="上级公司ID")
    tree_path = models.CharField(max_length=255, default="0", verbose_name="祖先路径")
    level = models.SmallIntegerField(default=1, verbose_name="层级")
    code = models.CharField(max_length=32, verbose_name="公司编码")
    name = models.CharField(max_length=100, verbose_name="公司名称")
    short_name = models.CharField(max_length=50, null=True, blank=True, verbose_name="简称")
    company_type = models.SmallIntegerField(
        default=CompanyType.BRANCH, choices=CompanyType.choices, verbose_name="公司类型"
    )
    credit_code = models.CharField(
        max_length=32, null=True, blank=True, verbose_name="统一社会信用代码"
    )
    legal_person = models.CharField(max_length=50, null=True, blank=True, verbose_name="法人")
    contact_name = models.CharField(max_length=50, null=True, blank=True, verbose_name="联系人")
    contact_mobile = models.CharField(max_length=20, null=True, blank=True, verbose_name="联系电话")
    address = models.CharField(max_length=255, null=True, blank=True, verbose_name="地址")
    status = models.SmallIntegerField(default=1, verbose_name="状态（1-正常 0-停用）")
    sort = models.IntegerField(default=0, verbose_name="排序")
    remark = models.CharField(max_length=500, null=True, blank=True, verbose_name="备注")
    create_by = models.BigIntegerField(null=True, blank=True)
    create_time = models.DateTimeField(default=timezone.now)
    update_by = models.BigIntegerField(null=True, blank=True)
    update_time = models.DateTimeField(null=True, blank=True)
    is_deleted = models.SmallIntegerField(default=0)

    class Meta:
        db_table = "sys_company"
        verbose_name = "公司"
        verbose_name_plural = "公司"
        app_label = "system"

    def __str__(self):
        return self.name

    @property
    def descendant_prefix(self) -> str:
        """子孙公司 tree_path 的前缀（带结尾逗号，避免 1 匹配到 10、11）。"""
        return f"{self.tree_path},{self.id}"

    @staticmethod
    def subtree_q(company: "Company", include_self: bool = True) -> Q:
        prefix = company.descendant_prefix
        q = Q(tree_path=prefix) | Q(tree_path__startswith=prefix + ",")
        if include_self:
            q |= Q(id=company.id)
        return q

    @classmethod
    def subtree_ids(cls, company_id: int, include_self: bool = True) -> list[int]:
        company = cls.objects.filter(id=company_id, is_deleted=0).first()
        if company is None:
            return []
        return list(
            cls.objects.filter(cls.subtree_q(company, include_self), is_deleted=0).values_list(
                "id", flat=True
            )
        )
