"""系统管理-日志模型。"""

from django.db import models
from django.utils import timezone


class LogModule(models.IntegerChoices):
    """日志模块枚举"""

    LOGIN = 1, "登录"
    USER = 2, "用户管理"
    ROLE = 3, "角色管理"
    DEPT = 4, "部门管理"
    MENU = 5, "菜单管理"
    DICT = 6, "字典管理"
    CONFIG = 7, "系统配置"
    FILE = 8, "文件管理"
    NOTICE = 9, "通知公告"
    LOG = 10, "日志管理"
    CODEGEN = 11, "代码生成"
    FORM = 12, "动态表单"
    TENANT = 13, "集团管理"
    COMPANY = 14, "公司管理"
    POST = 15, "岗位管理"
    SECURITY = 16, "安全审计"
    VEHICLE = 20, "车辆管理"
    REPORT = 21, "报表系统"
    OTHER = 99, "其他"


class ActionType(models.IntegerChoices):
    """操作类型枚举"""

    LOGIN = 1, "登录"
    LOGOUT = 2, "登出"
    INSERT = 3, "新增"
    UPDATE = 4, "修改"
    DELETE = 5, "删除"
    GRANT = 6, "授权"
    EXPORT = 7, "导出"
    IMPORT = 8, "导入"
    UPLOAD = 9, "上传"
    DOWNLOAD = 10, "下载"
    CHANGE_PASSWORD = 11, "修改密码"
    RESET_PASSWORD = 12, "重置密码"
    ENABLE = 13, "启用"
    DISABLE = 14, "禁用"
    LIST = 15, "查询列表"
    OTHER = 99, "其他"

    # 新增资源专属操作类型（避免与通用 INSERT/UPDATE/DELETE 混淆）
    USER_LIST = 16, "用户列表"
    USER_CREATE = 17, "新增用户"
    USER_UPDATE = 18, "更新用户"
    USER_DELETE = 19, "删除用户"
    UPDATE_PROFILE = 20, "更新个人信息"
    CHANGE_PWD = 21, "修改密码"
    ROLE_LIST = 22, "角色列表"
    ROLE_CREATE = 23, "新增角色"
    ROLE_UPDATE = 24, "更新角色"
    ROLE_DELETE = 25, "删除角色"
    MENU_CREATE = 26, "新增菜单"
    MENU_UPDATE = 27, "更新菜单"
    MENU_DELETE = 28, "删除菜单"
    API = 29, "查询"
    DICT_CREATE = 30, "创建字典"
    DICT_UPDATE = 31, "更新字典"
    DICT_DELETE = 32, "删除字典"
    DEPT_CREATE = 33, "新增部门"
    DEPT_UPDATE = 34, "更新部门"
    DEPT_DELETE = 35, "删除部门"
    CONFIG_CREATE = 36, "新增配置"
    CONFIG_UPDATE = 37, "更新配置"
    CONFIG_DELETE = 38, "删除配置"


class Log(models.Model):
    """
    表名：sys_log
    表说明：操作日志表（OperationLog）。group_id/company_id/操作人/trace_id 在 save() 时从上下文补齐。
    """

    group_id = models.BigIntegerField(null=True, blank=True, verbose_name="集团ID")
    company_id = models.BigIntegerField(null=True, blank=True, verbose_name="公司ID")
    biz_id = models.CharField(max_length=64, blank=True, null=True, verbose_name="业务ID")
    data_before = models.JSONField(blank=True, null=True, verbose_name="变更前（脱敏）")
    data_after = models.JSONField(blank=True, null=True, verbose_name="变更后（脱敏）")
    request_params = models.JSONField(blank=True, null=True, verbose_name="请求参数（脱敏）")
    trace_id = models.CharField(max_length=64, blank=True, null=True, verbose_name="链路ID")

    module = models.SmallIntegerField(verbose_name="模块", choices=LogModule.choices)
    action_type = models.SmallIntegerField(verbose_name="操作类型", choices=ActionType.choices)
    title = models.CharField(max_length=100, verbose_name="操作标题")
    content = models.TextField(blank=True, null=True, verbose_name="自定义日志内容")
    operator_id = models.BigIntegerField(null=True, blank=True, verbose_name="操作人ID")
    operator_name = models.CharField(
        max_length=50, blank=True, null=True, verbose_name="操作人名称"
    )
    request_uri = models.CharField(max_length=255, blank=True, null=True, verbose_name="请求路径")
    request_method = models.CharField(max_length=10, blank=True, null=True, verbose_name="请求方式")
    ip = models.CharField(max_length=45, blank=True, null=True, verbose_name="IP地址")
    province = models.CharField(max_length=100, blank=True, null=True, verbose_name="省份")
    city = models.CharField(max_length=100, blank=True, null=True, verbose_name="城市")
    device = models.CharField(max_length=100, blank=True, null=True, verbose_name="设备")
    os = models.CharField(max_length=100, blank=True, null=True, verbose_name="操作系统")
    browser = models.CharField(max_length=100, blank=True, null=True, verbose_name="浏览器")
    status = models.SmallIntegerField(default=1, verbose_name="状态：0失败 1成功")
    error_msg = models.CharField(max_length=500, blank=True, null=True, verbose_name="错误信息")
    execution_time = models.IntegerField(blank=True, null=True, verbose_name="执行时间(ms)")
    create_time = models.DateTimeField(default=timezone.now, verbose_name="创建时间")

    class Meta:
        db_table = "sys_log"
        verbose_name = "日志表"
        verbose_name_plural = "日志表"

    def __str__(self):
        return f"{self.title} - {self.request_method}"

    def save(self, *args, **kwargs):
        _fill_log_context(self)
        return super().save(*args, **kwargs)


def _fill_log_context(obj) -> None:
    """从租户上下文 / 请求上下文补齐日志的租户、操作人、链路字段（只补空值）。"""
    from core.tenant.context import get_current_tenant

    ctx = get_current_tenant()
    if ctx is not None:
        for attr, value in (("group_id", ctx.group_id), ("company_id", ctx.company_id)):
            if hasattr(obj, attr) and getattr(obj, attr, None) is None:
                setattr(obj, attr, value)
        if hasattr(obj, "operator_id") and getattr(obj, "operator_id", None) is None:
            obj.operator_id = ctx.user_id
            if hasattr(obj, "operator_name") and not getattr(obj, "operator_name", None):
                obj.operator_name = ctx.username
    if hasattr(obj, "trace_id") and not getattr(obj, "trace_id", None):
        try:
            from core.middleware.request_context import request_id_var

            rid = request_id_var.get()
            obj.trace_id = rid if rid and rid != "-" else None
        except Exception:  # pragma: no cover
            pass


class LoginEvent(models.IntegerChoices):
    LOGIN = 1, "登录"
    LOGOUT = 2, "登出"
    REFRESH = 3, "刷新令牌"
    SWITCH_COMPANY = 4, "切换公司"


class LoginLog(models.Model):
    """表名：sys_login_log"""

    group_id = models.BigIntegerField(null=True, blank=True)
    company_id = models.BigIntegerField(null=True, blank=True)
    user_id = models.BigIntegerField(null=True, blank=True)
    username = models.CharField(max_length=150, null=True, blank=True)
    login_type = models.CharField(max_length=20, default="password")
    event = models.SmallIntegerField(default=LoginEvent.LOGIN, choices=LoginEvent.choices)
    status = models.SmallIntegerField(verbose_name="结果（1-成功 0-失败）")
    msg = models.CharField(max_length=255, null=True, blank=True)
    ip = models.CharField(max_length=45, null=True, blank=True)
    location = models.CharField(max_length=100, null=True, blank=True)
    device = models.CharField(max_length=100, null=True, blank=True)
    os = models.CharField(max_length=100, null=True, blank=True)
    browser = models.CharField(max_length=100, null=True, blank=True)
    user_agent = models.CharField(max_length=500, null=True, blank=True)
    create_time = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "sys_login_log"
        verbose_name = "登录日志"
        verbose_name_plural = "登录日志"


class SecurityEvent(models.TextChoices):
    PERMISSION_DENIED = "PERMISSION_DENIED", "无功能权限"
    DATA_SCOPE_DENIED = "DATA_SCOPE_DENIED", "越权访问数据"
    CROSS_COMPANY_ACCESS = "CROSS_COMPANY_ACCESS", "跨公司访问"
    TENANT_SWITCH_DENIED = "TENANT_SWITCH_DENIED", "非法切换公司"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED", "账号锁定"
    PASSWORD_CHANGED = "PASSWORD_CHANGED", "修改密码"
    TOKEN_REVOKED = "TOKEN_REVOKED", "令牌吊销"
    TOKEN_REUSE = "TOKEN_REUSE", "刷新令牌重放"
    RATE_LIMITED = "RATE_LIMITED", "触发限流"
    UPLOAD_REJECTED = "UPLOAD_REJECTED", "上传拦截"
    SENSITIVE_EXPORT = "SENSITIVE_EXPORT", "敏感导出"


class SecurityLog(models.Model):
    """表名：sys_security_log"""

    group_id = models.BigIntegerField(null=True, blank=True)
    company_id = models.BigIntegerField(null=True, blank=True)
    event_type = models.CharField(max_length=40, choices=SecurityEvent.choices)
    risk_level = models.SmallIntegerField(default=2, verbose_name="风险（1-低 2-中 3-高）")
    user_id = models.BigIntegerField(null=True, blank=True)
    username = models.CharField(max_length=150, null=True, blank=True)
    target_group_id = models.BigIntegerField(null=True, blank=True)
    target_company_id = models.BigIntegerField(null=True, blank=True)
    resource = models.CharField(max_length=255, null=True, blank=True)
    request_uri = models.CharField(max_length=255, null=True, blank=True)
    request_method = models.CharField(max_length=10, null=True, blank=True)
    ip = models.CharField(max_length=45, null=True, blank=True)
    user_agent = models.CharField(max_length=500, null=True, blank=True)
    detail = models.JSONField(null=True, blank=True)
    trace_id = models.CharField(max_length=64, null=True, blank=True)
    create_time = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "sys_security_log"
        verbose_name = "安全日志"
        verbose_name_plural = "安全日志"
