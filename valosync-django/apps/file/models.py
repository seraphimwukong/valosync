"""平台-文件元数据模型。"""

from django.db import models
from django.utils import timezone

from core.models import TenantAutoFillMixin


class ScanStatus(models.IntegerChoices):
    PENDING = 0, "未扫描"
    CLEAN = 1, "安全"
    QUARANTINED = 2, "已隔离"
    FAILED = 9, "扫描失败"


class SysFile(TenantAutoFillMixin, models.Model):
    """表名：sys_file。上传成功后写一行，删除为逻辑删除。"""

    tenant_fill_fields = ("group_id", "company_id", "dept_id")

    group_id = models.BigIntegerField(null=True, blank=True)
    company_id = models.BigIntegerField(null=True, blank=True)
    dept_id = models.BigIntegerField(null=True, blank=True)
    original_name = models.CharField(max_length=255, verbose_name="原始文件名")
    object_key = models.CharField(max_length=500, verbose_name="对象存储路径")
    url = models.CharField(max_length=1000, null=True, blank=True, verbose_name="访问地址")
    ext = models.CharField(max_length=20, null=True, blank=True)
    mime_type = models.CharField(max_length=100, null=True, blank=True)
    size = models.BigIntegerField(default=0)
    sha256 = models.CharField(max_length=64, null=True, blank=True)
    storage = models.CharField(max_length=20, default="s3")
    biz_module = models.CharField(max_length=32, null=True, blank=True)
    biz_id = models.CharField(max_length=64, null=True, blank=True)
    scan_status = models.SmallIntegerField(default=ScanStatus.PENDING, choices=ScanStatus.choices)
    create_by = models.BigIntegerField(null=True, blank=True)
    create_time = models.DateTimeField(default=timezone.now)
    update_by = models.BigIntegerField(null=True, blank=True)
    update_time = models.DateTimeField(null=True, blank=True)
    is_deleted = models.SmallIntegerField(default=0)

    class Meta:
        db_table = "sys_file"
        verbose_name = "文件"
        verbose_name_plural = "文件"

    def __str__(self):
        return self.original_name
