"""系统管理-岗位模型。"""

from django.db import models
from django.utils import timezone

from core.models import TenantAutoFillMixin


class Post(TenantAutoFillMixin, models.Model):
    """表名：sys_post，company_id 为空表示集团通用岗位。"""

    tenant_fill_fields = ("group_id",)

    group_id = models.BigIntegerField(verbose_name="集团ID", db_index=True)
    company_id = models.BigIntegerField(null=True, blank=True, verbose_name="公司ID（空=集团通用）")
    code = models.CharField(max_length=64, verbose_name="岗位编码")
    name = models.CharField(max_length=64, verbose_name="岗位名称")
    sort = models.IntegerField(default=0, verbose_name="排序")
    status = models.SmallIntegerField(default=1, verbose_name="状态")
    remark = models.CharField(max_length=255, null=True, blank=True, verbose_name="备注")
    create_by = models.BigIntegerField(null=True, blank=True)
    create_time = models.DateTimeField(default=timezone.now)
    update_by = models.BigIntegerField(null=True, blank=True)
    update_time = models.DateTimeField(null=True, blank=True)
    is_deleted = models.SmallIntegerField(default=0)

    class Meta:
        db_table = "sys_post"
        verbose_name = "岗位"
        verbose_name_plural = "岗位"
        app_label = "system"

    def __str__(self):
        return self.name
