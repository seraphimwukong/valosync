"""岗位管理：集团通用岗位 + 公司私有岗位。"""

from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.system.logs.models import ActionType, LogModule
from apps.system.post.models import Post
from apps.system.utils.decorators import operation_log
from core.exceptions.business import BusinessException
from core.openapi import page_resp, resp
from core.permissions.decorators import permission_required
from core.permissions.perms import HasPerm
from core.permissions.tenant_perms import TenantRequired
from core.response import success
from core.tenant.constants import AdminType
from core.tenant.context import require_current_tenant
from core.viewsets import BaseModelViewSet

from .serializers import PostSerializer


def _visible_q(ctx) -> Q:
    return Q(group_id=ctx.group_id) & (Q(company_id__isnull=True) | Q(company_id=ctx.company_id))


def _assert_manageable(post: Post, ctx) -> None:
    if post.company_id is None and not (ctx.is_platform_admin or ctx.admin_type >= AdminType.GROUP):
        raise BusinessException("集团通用岗位只能由集团管理员维护", code="A0301", status=403)


@extend_schema(tags=["04.岗位管理"])
class PostViewSet(BaseModelViewSet):
    permission_classes = [IsAuthenticated, TenantRequired, HasPerm]
    serializer_class = PostSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # 生成接口文档时没有租户上下文
            return Post.objects.none()
        ctx = require_current_tenant()
        qs = Post.objects.filter(_visible_q(ctx), is_deleted=0).order_by("sort", "id")
        keywords = (self.request.query_params.get("keywords") or "").strip()
        if keywords:
            qs = qs.filter(Q(name__icontains=keywords) | Q(code__icontains=keywords))
        status = self.request.query_params.get("status")
        if status not in (None, ""):
            qs = qs.filter(status=int(status))
        return qs

    @permission_required(["sys:post:list"])
    @extend_schema(
        summary="岗位分页列表", responses=page_resp("PostPage", PostSerializer(many=True))
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @permission_required(["sys:post:create"])
    @operation_log("新增岗位", module=LogModule.POST, action_type=ActionType.INSERT)
    @extend_schema(
        summary="新增岗位", request=PostSerializer, responses=resp("PostCreate", PostSerializer())
    )
    def create(self, request, *args, **kwargs):
        ctx = require_current_tenant()
        serializer = PostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        group_wide = serializer.validated_data.pop("groupWide", False)
        company_id = None if group_wide else ctx.company_id
        if group_wide and not (ctx.is_platform_admin or ctx.admin_type >= AdminType.GROUP):
            raise BusinessException("只有集团管理员可以创建集团通用岗位", code="A0301", status=403)
        code = serializer.validated_data["code"]
        dup = Post.objects.filter(group_id=ctx.group_id, code=code, is_deleted=0)
        dup = (
            dup.filter(company_id__isnull=True)
            if company_id is None
            else dup.filter(company_id=company_id)
        )
        if dup.exists():
            raise BusinessException("岗位编码已存在", code="A0400", status=400)
        post = serializer.save(group_id=ctx.group_id, company_id=company_id, create_by=ctx.user_id)
        return success(PostSerializer(post).data, msg="岗位创建成功")

    @permission_required(["sys:post:update"])
    @operation_log("修改岗位", module=LogModule.POST, action_type=ActionType.UPDATE)
    @extend_schema(
        summary="修改岗位", request=PostSerializer, responses=resp("PostUpdate", PostSerializer())
    )
    def update(self, request, *args, **kwargs):
        post = self.get_object()
        _assert_manageable(post, require_current_tenant())
        serializer = PostSerializer(post, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.validated_data.pop("groupWide", None)
        serializer.save(update_by=request.user.id)
        return success(serializer.data, msg="岗位更新成功")

    @permission_required(["sys:post:delete"])
    @operation_log("删除岗位", module=LogModule.POST, action_type=ActionType.DELETE)
    @extend_schema(summary="删除岗位（已绑定人员的不可删）")
    def destroy(self, request, *args, **kwargs):
        from apps.system.users.models import UserPost

        ctx = require_current_tenant()
        ids = [int(i) for i in str(kwargs.get("pk", "")).split(",") if i.strip().isdigit()]
        posts = list(self.get_queryset().filter(id__in=ids))
        for p in posts:
            _assert_manageable(p, ctx)
            if UserPost.objects.filter(post_id=p.id).exists():
                raise BusinessException(f"岗位【{p.name}】已绑定人员", code="A0400", status=400)
        Post.objects.filter(id__in=[p.id for p in posts]).update(
            is_deleted=1, update_by=ctx.user_id
        )
        return success(None, msg=f"成功删除{len(posts)}个岗位")

    @permission_required(["sys:post:update"])
    @extend_schema(summary="岗位表单数据", responses=resp("PostForm", PostSerializer()))
    @action(methods=["get"], detail=True, url_path="form")
    def form(self, request, pk=None, *args, **kwargs):
        return success(PostSerializer(self.get_object()).data)

    @extend_schema(summary="岗位下拉选项")
    @action(methods=["get"], detail=False, url_path="options")
    def options(self, request, *args, **kwargs):
        rows = self.get_queryset().filter(status=1).values("id", "name", "company_id")
        return success(
            [
                {
                    "value": str(r["id"]),
                    "label": r["name"],
                    "tag": "集团" if r["company_id"] is None else "本公司",
                }
                for r in rows
            ]
        )
