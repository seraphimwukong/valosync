"""系统管理-用户模型。

在 youlai 原 User 基础上增加：租户归属（group_id/company_id）、管理员级别、用户级数据范围覆盖、
登录安全字段；新增兼职公司、岗位、密码历史三张关联表。
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """表名：sys_user"""

    nickname = models.CharField(max_length=64, blank=True, null=True, verbose_name="昵称")
    gender = models.SmallIntegerField(
        default=1, verbose_name="性别", help_text="性别（1-男, 2-女, 0-保密）"
    )
    dept = models.ForeignKey(
        "Department",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_constraint=False,
        verbose_name="主部门",
    )
    avatar = models.CharField(max_length=255, blank=True, null=True, verbose_name="头像")
    mobile = models.CharField(max_length=20, blank=True, null=True, verbose_name="手机号")
    status = models.SmallIntegerField(
        default=1, verbose_name="状态", help_text="状态（1-正常, 0-禁用）"
    )

    # 租户归属（主公司；兼职见 UserCompany）
    group_id = models.BigIntegerField(null=True, blank=True, verbose_name="集团ID")
    company_id = models.BigIntegerField(null=True, blank=True, verbose_name="主公司ID")
    admin_type = models.SmallIntegerField(
        default=0,
        verbose_name="管理员级别",
        help_text="0-普通 1-分公司管理员 2-集团管理员 9-平台超管",
    )
    data_scope = models.SmallIntegerField(null=True, blank=True, verbose_name="用户级数据范围覆盖")

    # 安全
    pwd_update_time = models.DateTimeField(null=True, blank=True, verbose_name="密码修改时间")
    pwd_must_change = models.SmallIntegerField(default=0, verbose_name="下次登录必须改密")
    login_fail_count = models.SmallIntegerField(default=0, verbose_name="连续登录失败次数")
    lock_until = models.DateTimeField(null=True, blank=True, verbose_name="锁定截止时间")
    last_login_ip = models.CharField(
        max_length=45, null=True, blank=True, verbose_name="最近登录IP"
    )
    token_version = models.IntegerField(default=0, verbose_name="令牌版本号")

    create_by = models.BigIntegerField(null=True, blank=True, verbose_name="创建人ID")
    create_time = models.DateTimeField(default=timezone.now, verbose_name="创建时间")
    update_by = models.BigIntegerField(null=True, blank=True, verbose_name="更新人ID")
    update_time = models.DateTimeField(null=True, blank=True, verbose_name="更新时间")
    is_deleted = models.SmallIntegerField(default=0, verbose_name="逻辑删除")
    roles = models.ManyToManyField("Role", through="UserRole", verbose_name="角色")

    # 设置 related_name 避免与默认 User 模型的 groups / user_permissions 冲突
    groups = models.ManyToManyField(
        "auth.Group",
        related_name="custom_user_groups",
        blank=True,
        verbose_name="groups",
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        related_name="custom_user_permissions",
        blank=True,
        verbose_name="user permissions",
    )

    class Meta:
        db_table = "sys_user"
        verbose_name = "用户表"
        verbose_name_plural = "用户表"
        app_label = "system"

    def __str__(self):
        return self.username

    @property
    def is_platform_admin(self) -> bool:
        return bool(self.is_superuser) or self.admin_type == 9


class UserRole(models.Model):
    """表名：sys_user_role。company_id 为空表示在用户所有可访问公司生效。"""

    pk = models.CompositePrimaryKey("user_id", "role_id")
    user = models.ForeignKey("User", on_delete=models.CASCADE, verbose_name="用户ID")
    role = models.ForeignKey("Role", on_delete=models.CASCADE, verbose_name="角色ID")
    company_id = models.BigIntegerField(null=True, blank=True, verbose_name="生效公司ID")

    class Meta:
        db_table = "sys_user_role"
        verbose_name = "用户角色关联表"
        verbose_name_plural = "用户角色关联表"
        unique_together = ("user", "role")

    def __str__(self):
        return f"{self.user_id} - {self.role_id}"


class UserCompany(models.Model):
    """表名：sys_user_company，主属 + 兼职公司。"""

    user = models.ForeignKey(
        "User", on_delete=models.CASCADE, related_name="company_links", verbose_name="用户"
    )
    group_id = models.BigIntegerField(verbose_name="集团ID")
    company_id = models.BigIntegerField(verbose_name="公司ID")
    dept_id = models.BigIntegerField(null=True, blank=True, verbose_name="在该公司的部门")
    is_primary = models.SmallIntegerField(default=0, verbose_name="是否主公司")
    status = models.SmallIntegerField(default=1, verbose_name="状态")
    create_by = models.BigIntegerField(null=True, blank=True)
    create_time = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "sys_user_company"
        verbose_name = "用户公司关联"
        verbose_name_plural = "用户公司关联"
        unique_together = ("user", "company_id")


class UserPost(models.Model):
    """表名：sys_user_post"""

    user = models.ForeignKey("User", on_delete=models.CASCADE, verbose_name="用户")
    post = models.ForeignKey("Post", on_delete=models.CASCADE, verbose_name="岗位")

    class Meta:
        db_table = "sys_user_post"
        verbose_name = "用户岗位关联"
        verbose_name_plural = "用户岗位关联"
        unique_together = ("user", "post")


class PasswordHistory(models.Model):
    """表名：sys_password_history"""

    user = models.ForeignKey("User", on_delete=models.CASCADE, verbose_name="用户")
    password = models.CharField(max_length=128, verbose_name="密码哈希")
    create_time = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "sys_password_history"
        verbose_name = "密码历史"
        verbose_name_plural = "密码历史"
