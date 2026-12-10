"""系统管理-角色序列化器。"""

from django.utils import timezone
from rest_framework import serializers

from apps.system.menus.models import Menu
from apps.system.roles.models import Role, RoleDept
from core.serializers import BigIntAsStringField, StandardModelSerializer


class RolePageSerializer(StandardModelSerializer):
    """角色分页列表序列化器"""

    createTime = serializers.DateTimeField(source="create_time", format="%Y-%m-%d %H:%M:%S")
    updateTime = serializers.DateTimeField(source="update_time", format="%Y-%m-%d %H:%M:%S")
    dataScope = serializers.IntegerField(source="data_scope", required=False)
    dataScopeLabel = serializers.SerializerMethodField()
    isBuiltin = serializers.IntegerField(source="is_builtin", read_only=True)
    scopeLevel = serializers.SerializerMethodField(help_text="platform/group/company：角色归属层级")

    class Meta:
        model = Role
        fields = [
            "id",
            "name",
            "code",
            "sort",
            "status",
            "dataScope",
            "dataScopeLabel",
            "isBuiltin",
            "scopeLevel",
            "createTime",
            "updateTime",
        ]

    @staticmethod
    def get_scopeLevel(obj) -> str:
        if obj.group_id is None:
            return "platform"
        return "company" if obj.company_id else "group"

    def get_dataScopeLabel(self, obj) -> str:
        """获取数据权限显示名称"""
        from core.tenant.constants import normalize_scope

        return normalize_scope(obj.data_scope).label


class RoleFormSerializer(StandardModelSerializer):
    """角色表单信息序列化器"""

    dataScope = serializers.IntegerField(source="data_scope", required=False)
    deptIds = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ["id", "name", "code", "sort", "status", "dataScope", "deptIds"]

    def get_deptIds(self, obj) -> list[str]:
        dept_ids = RoleDept.objects.filter(role_id=obj.id).values_list("dept_id", flat=True)
        return [str(dept_id) for dept_id in dept_ids]

    def update(self, instance, validated_data):
        """更新角色信息"""
        validated_data["update_time"] = timezone.now()

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance


class RoleCreateSerializer(StandardModelSerializer):
    """角色创建序列化器"""

    dataScope = serializers.IntegerField(source="data_scope", required=False)

    class Meta:
        model = Role
        fields = ["id", "name", "code", "sort", "status", "dataScope"]
        extra_kwargs = {
            "name": {"required": True},
            "code": {"required": True},
            "sort": {"required": False},
            "status": {"required": False, "default": 1},
        }

    # 名称/编码唯一性按集团校验，见 roles.views.create_role

    def create(self, validated_data):
        # 从请求中获取创建者ID
        request = self.context.get("request")
        if request and hasattr(request, "user"):
            validated_data["create_by"] = request.user.id

        now = timezone.now()
        validated_data["create_time"] = now
        validated_data["update_time"] = now

        return super().create(validated_data)


class MenuOptionSerializer(StandardModelSerializer):
    """菜单选项序列化器"""

    value = BigIntAsStringField(source="id", read_only=True)
    label = serializers.CharField(source="name")
    children = serializers.SerializerMethodField()

    class Meta:
        model = Menu
        fields = ["value", "label", "children"]

    @staticmethod
    def get_children(obj):
        """递归获取子菜单"""
        children = Menu.objects.filter(parent_id=obj.id, visible=1).order_by("sort", "id")
        if children.exists():
            return MenuOptionSerializer(children, many=True).data
        return []
