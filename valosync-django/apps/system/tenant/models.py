"""系统管理-集团模型。"""

from django.db import models
from django.utils import timezone


class TenantGroup(models.Model):
    """表名：sys_tenant_group，集团（租户根）。"""

    code = models.CharField(max_length=32, verbose_name="集团编码")
    name = models.CharField(max_length=100, verbose_name="集团名称")
    short_name = models.CharField(max_length=50, null=True, blank=True, verbose_name="简称")
    logo = models.CharField(max_length=255, null=True, blank=True, verbose_name="Logo")
    contact_name = models.CharField(max_length=50, null=True, blank=True, verbose_name="联系人")
    contact_mobile = models.CharField(max_length=20, null=True, blank=True, verbose_name="联系电话")
    contact_email = models.CharField(max_length=100, null=True, blank=True, verbose_name="联系邮箱")
    address = models.CharField(max_length=255, null=True, blank=True, verbose_name="地址")
    expire_time = models.DateTimeField(null=True, blank=True, verbose_name="到期时间")
    max_companies = models.IntegerField(null=True, blank=True, verbose_name="公司数量上限")
    status = models.SmallIntegerField(default=1, verbose_name="状态（1-正常 0-停用）")
    sort = models.IntegerField(default=0, verbose_name="排序")
    remark = models.CharField(max_length=500, null=True, blank=True, verbose_name="备注")
    create_by = models.BigIntegerField(null=True, blank=True)
    create_time = models.DateTimeField(default=timezone.now)
    update_by = models.BigIntegerField(null=True, blank=True)
    update_time = models.DateTimeField(null=True, blank=True)
    is_deleted = models.SmallIntegerField(default=0)

    class Meta:
        db_table = "sys_tenant_group"
        verbose_name = "集团"
        verbose_name_plural = "集团"
        app_label = "system"

    def __str__(self):
        return self.name
