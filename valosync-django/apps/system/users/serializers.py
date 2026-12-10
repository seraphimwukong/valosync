"""用户序列化器。"""

from rest_framework import serializers

from apps.system.dept.models import Department
from apps.system.roles.models import Role
from apps.system.users.models import User
from core.serializers import BigIntAsStringField, StandardModelSerializer
from core.validators import EMAIL_PATTERN, MOBILE_PATTERN, MOBILE_PATTERN_ALLOW_EMPTY


class UserInfoSerializer(StandardModelSerializer):
    """当前用户信息（含当前公司上下文、可切换公司、按当前公司生效角色计算的权限）"""

    userId = BigIntAsStringField(source="id")
    roles = serializers.SerializerMethodField()
    perms = serializers.SerializerMethodField()
    tenant = serializers.SerializerMethodField()
    pwdMustChange = serializers.SerializerMethodField()
    pwdStatus = serializers.SerializerMethodField(
        help_text="{mustChange, expired, expireInDays, remind}"
    )

    class Meta:
        model = User
        fields = [
            "userId",
            "username",
            "nickname",
            "avatar",
            "roles",
            "perms",
            "tenant",
            "pwdMustChange",
            "pwdStatus",
        ]

    @staticmethod
    def _ctx(obj):
        from core.tenant.context import get_current_tenant

        ctx = get_current_tenant()
        return ctx if ctx is not None and ctx.user_id == obj.id else None

    def get_roles(self, obj) -> list[str]:
        ctx = self._ctx(obj)
        if ctx is not None:
            return list(ctx.role_codes)
        return [role.code for role in obj.roles.all()]

    def get_perms(self, obj) -> list[str]:
        from core.permissions.role_perm_service import (
            get_role_perms_by_ids,
            refresh_role_perms_cache_by_ids,
        )

        ctx = self._ctx(obj)
        role_ids = (
            list(ctx.role_ids) if ctx is not None else list(obj.roles.values_list("id", flat=True))
        )
        if not role_ids:
            return []
        if obj.is_superuser or (ctx is not None and "ROOT" in ctx.role_codes):
            return ["*:*:*"]
        perms = get_role_perms_by_ids(role_ids)
        if not perms:
            refresh_role_perms_cache_by_ids(role_ids)
            perms = get_role_perms_by_ids(role_ids)
        return perms

    def get_tenant(self, obj) -> dict:
        from apps.system.company.models import Company
        from apps.system.tenant.models import TenantGroup

        ctx = self._ctx(obj)
        if ctx is None:
            return None
        company = Company.objects.filter(id=ctx.company_id).values("id", "name", "code").first()
        group = TenantGroup.objects.filter(id=ctx.group_id).values("id", "name", "code").first()
        return {
            "groupId": str(ctx.group_id) if ctx.group_id else None,
            "groupName": group["name"] if group else None,
            "companyId": str(ctx.company_id) if ctx.company_id else None,
            "companyName": company["name"] if company else None,
            "companyCode": company["code"] if company else None,
            "homeCompanyId": str(ctx.home_company_id) if ctx.home_company_id else None,
            "deptId": str(ctx.dept_id) if ctx.dept_id else None,
            "adminType": ctx.admin_type,
            "isPlatformAdmin": ctx.is_platform_admin,
            "dataScopes": sorted(ctx.scopes),
        }

    @staticmethod
    def get_pwdMustChange(obj) -> bool:
        return bool(getattr(obj, "pwd_must_change", 0))

    @staticmethod
    def get_pwdStatus(obj) -> dict:
        from core.security.password import password_status

        return password_status(obj)


class UserPageSerializer(StandardModelSerializer):
    """用户分页查询序列化器"""

    deptName = serializers.SerializerMethodField()
    roleNames = serializers.SerializerMethodField()
    createTime = serializers.DateTimeField(source="date_joined")

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "nickname",
            "mobile",
            "gender",
            "avatar",
            "email",
            "status",
            "deptName",
            "roleNames",
            "createTime",
        ]

    @staticmethod
    def get_deptName(obj) -> str | None:
        """部门名称：取用户在当前公司的部门（兼职人员显示兼职部门），否则取主部门"""
        from apps.system.users.models import UserCompany
        from core.tenant.context import get_current_tenant

        ctx = get_current_tenant()
        if ctx is not None and ctx.company_id is not None and obj.company_id != ctx.company_id:
            dept_id = (
                UserCompany.objects.filter(user_id=obj.id, company_id=ctx.company_id)
                .values_list("dept_id", flat=True)
                .first()
            )
            if dept_id:
                return (
                    Department.objects.filter(id=dept_id).values_list("name", flat=True).first()
                    or ""
                )
        if obj.dept:
            return obj.dept.name
        return ""

    @staticmethod
    def get_roleNames(obj) -> str:
        """获取角色名称（逗号分隔）"""
        roles = obj.roles.all()
        if roles:
            return ", ".join([role.name for role in roles])
        return ""


class UserFormSerializer(StandardModelSerializer):
    """用户表单序列化器"""

    deptId = BigIntAsStringField(source="dept_id", allow_null=True)
    roleIds = serializers.SerializerMethodField()
    postIds = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "nickname",
            "mobile",
            "gender",
            "avatar",
            "email",
            "status",
            "deptId",
            "roleIds",
            "postIds",
        ]

    @staticmethod
    def get_roleIds(obj) -> list[str]:
        """获取用户角色ID列表"""
        return [str(role_id) for role_id in obj.roles.values_list("id", flat=True)]

    @staticmethod
    def get_postIds(obj) -> list[str]:
        from apps.system.users.models import UserPost

        return [
            str(p)
            for p in UserPost.objects.filter(user_id=obj.id).values_list("post_id", flat=True)
        ]


class UserCreateSerializer(StandardModelSerializer):
    """用户创建序列化器"""

    roleIds = serializers.ListField(
        child=serializers.IntegerField(), required=True, write_only=True, help_text="角色ID列表"
    )
    deptId = serializers.IntegerField(required=False, allow_null=True, write_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "nickname",
            "password",
            "mobile",
            "gender",
            "avatar",
            "email",
            "status",
            "deptId",
            "roleIds",
        ]
        extra_kwargs = {
            "password": {"write_only": True, "required": False, "allow_blank": True},
            "status": {"required": False, "default": 1},
            "gender": {"required": False, "default": 1},
        }

    @staticmethod
    def validate_mobile(value):
        if value and not MOBILE_PATTERN_ALLOW_EMPTY.match(value):
            raise serializers.ValidationError("手机号格式不正确")
        return value

    @staticmethod
    def validate_password(value):
        from core.security.password import complexity_errors

        if value:
            errors = complexity_errors(value)
            if errors:
                raise serializers.ValidationError("；".join(errors))
        return value

    def create(self, validated_data):
        from apps.system.roles.guards import assert_roles_assignable
        from apps.system.users.tenancy import init_password, onboard_user
        from core.tenant.context import require_current_tenant

        ctx = require_current_tenant()
        role_ids = assert_roles_assignable(validated_data.pop("roleIds", []), ctx)
        dept_id = validated_data.pop("deptId", None)

        # email 数据库列 NOT NULL，null 转空字符串
        if "email" in validated_data and validated_data["email"] is None:
            validated_data["email"] = ""

        # 移除非模型字段（dept_id 是 FK 隐藏字段，需保留）
        field_names = {f.name for f in User._meta.get_fields()}
        field_names.add("dept_id")
        for key in list(validated_data.keys()):
            if key not in field_names:
                validated_data.pop(key, None)

        # 租户/管理员字段不接受前端传入
        for locked in (
            "group_id",
            "company_id",
            "admin_type",
            "is_superuser",
            "is_staff",
            "data_scope",
        ):
            validated_data.pop(locked, None)

        from core.security.password import set_user_password

        password = validated_data.pop("password", None) or init_password(ctx.group_id)
        user = User(**validated_data)
        user.set_unusable_password()
        user.create_by = ctx.user_id
        user.save()
        onboard_user(user, dept_id=dept_id, ctx=ctx)
        # 管理员代建账号：走统一密码策略（复杂度 + 历史），首次登录必须改密
        set_user_password(user, password, must_change=True, check_history=False, invalidate=False)

        if role_ids:
            roles = Role.objects.filter(id__in=role_ids)
            user.roles.set(roles)

        from apps.system.users.tenancy import set_user_posts

        set_user_posts(user, self.initial_data.get("postIds"), ctx)
        return user


class UserUpdateSerializer(StandardModelSerializer):
    """用户更新序列化器"""

    roleIds = serializers.SerializerMethodField()
    deptId = BigIntAsStringField(source="dept_id", required=False, allow_null=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "nickname",
            "mobile",
            "gender",
            "avatar",
            "email",
            "status",
            "deptId",
            "roleIds",
        ]
        extra_kwargs = {
            "username": {"required": True},
            "nickname": {"required": True},
            "email": {"allow_null": True},
            "avatar": {"allow_null": True},
            "mobile": {"allow_null": True},
        }

    @staticmethod
    def get_roleIds(obj) -> list[str]:
        """获取用户角色ID"""
        return [str(role_id) for role_id in obj.roles.values_list("id", flat=True)]

    @staticmethod
    def validate_mobile(value):
        if value and not MOBILE_PATTERN_ALLOW_EMPTY.match(value):
            raise serializers.ValidationError("手机号格式不正确")
        return value

    def update(self, instance, validated_data):
        """更新用户"""
        from apps.system.roles.guards import assert_roles_assignable, visible_roles_q
        from apps.system.users.models import UserRole
        from apps.system.users.tenancy import sync_current_company_dept
        from core.tenant.context import require_current_tenant

        ctx = require_current_tenant()
        role_ids = self.initial_data.get("roleIds", None)
        if role_ids is not None:
            role_ids = assert_roles_assignable(role_ids, ctx)
        dept_id = validated_data.pop("dept_id", None)
        for locked in (
            "group_id",
            "company_id",
            "admin_type",
            "is_superuser",
            "is_staff",
            "data_scope",
        ):
            validated_data.pop(locked, None)

        # email 数据库列 NOT NULL，null 转空字符串
        if "email" in validated_data and validated_data["email"] is None:
            validated_data["email"] = ""

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if dept_id is not None:
            sync_current_company_dept(instance, dept_id, ctx)

        from apps.system.users.tenancy import set_user_posts

        set_user_posts(instance, self.initial_data.get("postIds"), ctx)

        if role_ids is not None:
            # 只替换“操作者可见范围内”的角色，其他公司/集团授予的角色保持不动
            visible_ids = set(
                Role.objects.filter(visible_roles_q(ctx)).values_list("id", flat=True)
            )
            current = set(instance.roles.values_list("id", flat=True))
            UserRole.objects.filter(
                user_id=instance.id, role_id__in=(current & visible_ids) - set(role_ids)
            ).delete()
            for rid in set(role_ids) - current:
                UserRole.objects.create(user_id=instance.id, role_id=rid)

        return instance


class UserPasswordResetSerializer(serializers.Serializer):
    """用户密码重置序列化器"""

    password = serializers.CharField(required=True, write_only=True)

    def update(self, instance, validated_data):
        """管理员重置密码：走统一密码策略，重置后用户下次登录必须改密"""
        from django.core.exceptions import ValidationError as DjangoValidationError

        from core.security.password import set_user_password

        password = validated_data.get("password")
        if password:
            try:
                set_user_password(
                    instance, password, must_change=True, request=self.context.get("request")
                )
            except DjangoValidationError as exc:
                raise serializers.ValidationError({"password": "；".join(exc.messages)})
        return instance


class UserStatusSerializer(serializers.Serializer):
    """用户状态序列化器"""

    status = serializers.IntegerField(required=True)

    @staticmethod
    def validate_status(value):
        """验证用户状态"""
        if value not in [0, 1]:
            raise serializers.ValidationError("用户状态不正确，应为 0(禁用) 或 1(启用)")
        return value

    def update(self, instance, validated_data):
        """更新用户状态"""
        status = validated_data.get("status")
        instance.status = status
        instance.save(update_fields=["status"])
        return instance


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """用户个人资料更新序列化器"""

    class Meta:
        model = User
        fields = ["nickname", "avatar", "gender", "mobile", "email"]

    @staticmethod
    def validate_mobile(value):
        if value and not MOBILE_PATTERN.match(value):
            raise serializers.ValidationError("手机号格式不正确")
        return value

    @staticmethod
    def validate_email(value):
        if value and not EMAIL_PATTERN.match(value):
            raise serializers.ValidationError("邮箱格式不正确")
        return value

    @staticmethod
    def validate_gender(value):
        """验证性别值"""
        if value not in [0, 1, 2]:
            raise serializers.ValidationError("性别值不正确，应为 0(保密)、1(男) 或 2(女)")
        return value


class UserPasswordChangeSerializer(serializers.Serializer):
    """用户密码修改序列化器"""

    oldPassword = serializers.CharField(required=True, write_only=True, help_text="原密码")
    newPassword = serializers.CharField(required=True, write_only=True, help_text="新密码")
    confirmPassword = serializers.CharField(required=True, write_only=True, help_text="确认密码")

    def validate(self, attrs):
        """验证密码"""
        user = self.context["request"].user

        # 验证原密码
        if not user.check_password(attrs.get("oldPassword")):
            raise serializers.ValidationError({"oldPassword": "原密码不正确"})

        # 验证新密码
        if attrs.get("oldPassword") == attrs.get("newPassword"):
            raise serializers.ValidationError({"newPassword": "新密码不能与原密码相同"})

        if attrs.get("newPassword") != attrs.get("confirmPassword"):
            raise serializers.ValidationError({"confirmPassword": "新密码和确认密码不一致"})

        from django.core.exceptions import ValidationError as DjangoValidationError

        from core.security.password import assert_not_reused, complexity_errors

        errors = complexity_errors(attrs.get("newPassword"), group_id=user.group_id)
        if errors:
            raise serializers.ValidationError({"newPassword": "；".join(errors)})
        try:
            assert_not_reused(user, attrs.get("newPassword"))
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"newPassword": "；".join(exc.messages)})
        return attrs

    def update(self, instance, validated_data):
        """本人修改密码：统一密码策略，清除“必须改密”标记，吊销旧令牌"""
        from core.security.password import set_user_password

        set_user_password(
            instance,
            validated_data.get("newPassword"),
            must_change=False,
            request=self.context.get("request"),
            check_history=False,
        )
        return instance


class UserEmailUpdateSerializer(serializers.Serializer):
    """用户邮箱更新序列化器"""

    email = serializers.EmailField(required=True, help_text="新邮箱")
    code = serializers.CharField(required=True, help_text="邮箱验证码")
    password = serializers.CharField(required=True, write_only=True, help_text="当前密码")

    @staticmethod
    def validate_email(value):
        if not EMAIL_PATTERN.match(value):
            raise serializers.ValidationError("邮箱格式不正确")
        return value

    def validate(self, attrs):
        """验证邮箱验证码"""
        email = attrs.get("email")
        code = attrs.get("code")
        password = attrs.get("password")

        user_id = self.context["request"].user.id
        user = self.context["request"].user

        if not user.check_password(password):
            raise serializers.ValidationError({"password": "当前密码错误"})

        exists = User.objects.filter(email=email, is_deleted=0).exclude(id=user_id).exists()
        if exists:
            raise serializers.ValidationError({"email": "邮箱已被其他账号绑定"})

        # 验证邮箱验证码
        from apps.utils.email_utils import verify_email_code

        if not verify_email_code(email, code, user_id):
            raise serializers.ValidationError({"code": "邮箱验证码错误或已过期"})

        return attrs

    def update(self, instance, validated_data):
        """更新用户邮箱"""
        instance.email = validated_data.get("email")
        instance.save(update_fields=["email"])
        return instance


class UserMobileUpdateSerializer(serializers.Serializer):
    """用户手机号更新序列化器"""

    mobile = serializers.CharField(required=True, help_text="新手机号")
    code = serializers.CharField(required=True, help_text="手机验证码")
    password = serializers.CharField(required=True, write_only=True, help_text="当前密码")

    @staticmethod
    def validate_mobile(value):
        if not MOBILE_PATTERN.match(value):
            raise serializers.ValidationError("手机号格式不正确")
        return value

    def validate(self, attrs):
        """验证手机验证码"""
        mobile = attrs.get("mobile")
        code = attrs.get("code")
        password = attrs.get("password")

        user_id = self.context["request"].user.id
        user = self.context["request"].user

        if not user.check_password(password):
            raise serializers.ValidationError({"password": "当前密码错误"})

        exists = User.objects.filter(mobile=mobile, is_deleted=0).exclude(id=user_id).exists()
        if exists:
            raise serializers.ValidationError({"mobile": "手机号已被其他账号绑定"})

        # 验证手机验证码
        from apps.utils.mobile_utils import verify_mobile_code

        if not verify_mobile_code(mobile, code, user_id):
            raise serializers.ValidationError({"code": "手机验证码错误或已过期"})

        return attrs

    def update(self, instance, validated_data):
        """更新用户手机号"""
        instance.mobile = validated_data.get("mobile")
        instance.save(update_fields=["mobile"])
        return instance


class PasswordVerifySerializer(serializers.Serializer):
    password = serializers.CharField(required=True, write_only=True, help_text="当前密码")


class DepartmentOptionSerializer(serializers.ModelSerializer):
    """部门选项序列化器"""

    value = serializers.SerializerMethodField()
    label = serializers.SerializerMethodField()
    children = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = ["value", "label", "children"]

    def get_value(self, obj) -> str:
        """获取部门ID作为 value"""
        return str(obj.id)

    @staticmethod
    def get_label(obj):
        """获取部门名称作为 label"""
        return obj.name

    @staticmethod
    def get_children(obj):
        """递归获取子部门"""
        children = Department.objects.filter(parent_id=obj.id, status=1, is_deleted=0).order_by(
            "sort"
        )

        if children.exists():
            # 递归序列化子部门
            return DepartmentOptionSerializer(children, many=True).data
        return []
