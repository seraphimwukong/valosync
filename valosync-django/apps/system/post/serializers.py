"""岗位序列化器。"""

from rest_framework import serializers

from apps.system.post.models import Post
from core.serializers import BigIntAsStringField


class PostSerializer(serializers.ModelSerializer):
    id = BigIntAsStringField(read_only=True)
    companyId = BigIntAsStringField(source="company_id", read_only=True)
    scope = serializers.SerializerMethodField(help_text="group=集团通用 company=本公司")
    groupWide = serializers.BooleanField(
        write_only=True,
        required=False,
        default=False,
        help_text="是否创建为集团通用岗位（需集团管理员）",
    )
    createTime = serializers.DateTimeField(
        source="create_time", read_only=True, format="%Y-%m-%d %H:%M:%S"
    )

    class Meta:
        model = Post
        fields = [
            "id",
            "companyId",
            "scope",
            "groupWide",
            "code",
            "name",
            "sort",
            "status",
            "remark",
            "createTime",
        ]

    @staticmethod
    def get_scope(obj) -> str:
        return "group" if obj.company_id is None else "company"
