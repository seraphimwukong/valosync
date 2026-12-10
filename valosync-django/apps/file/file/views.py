"""平台-文件视图。"""

from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ViewSet

from apps.file.models import SysFile
from core.audit.security import write_security_log
from core.exceptions.business import BusinessException
from core.openapi import resp
from core.permissions.data_scope import filter_by_scope
from core.permissions.decorators import permission_required
from core.permissions.perms import HasPerm, user_perms
from core.response import error, success
from core.security.upload import UploadRejected
from core.tenant.context import get_current_tenant

from .selectors import extract_file_path
from .services import S3FileService


@extend_schema(tags=["10.文件接口"])
class FileViewSet(ViewSet):
    """文件上传视图"""

    # 使用 settings 中的默认认证类（VersionedJWT / RedisToken），支持令牌吊销
    permission_classes = [IsAuthenticated, HasPerm]

    @extend_schema(
        summary="文件上传",
        request=inline_serializer(
            name="FileUploadRequest",
            fields={"file": serializers.FileField()},
        ),
        responses=resp(
            "FileUploadResult",
            inline_serializer(
                name="FileInfo",
                fields={
                    "name": serializers.CharField(),
                    "url": serializers.CharField(),
                },
            ),
        ),
    )
    def create(self, request, *args, **kwargs):
        """
        上传文件接口
        """
        upload_file = request.FILES.get("file")
        if not upload_file:
            return error("请求必填参数为空", code="A0410", status=status.HTTP_400_BAD_REQUEST)

        try:
            # 交给对象存储服务处理
            svc = S3FileService()
            try:
                file_info = svc.upload_file(upload_file)
            except UploadRejected as rej:
                write_security_log(
                    "UPLOAD_REJECTED",
                    request=request,
                    risk_level=3 if rej.reason.startswith("virus") else 2,
                    resource=(upload_file.name or "")[:200],
                    detail={"reason": rej.reason},
                )
                return error(rej.msg, code="A0701", status=status.HTTP_400_BAD_REQUEST)
            record = SysFile.objects.create(
                original_name=file_info.name[:255],
                object_key=file_info.object_key,
                url=file_info.url,
                ext=(
                    file_info.name.rsplit(".", 1)[-1].lower()[:20]
                    if "." in file_info.name
                    else None
                ),
                mime_type=file_info.mime_type,
                size=file_info.size,
                sha256=file_info.sha256,
                scan_status=file_info.scan_status,
                biz_module=(request.data.get("bizModule") or None),
                biz_id=(request.data.get("bizId") or None),
                create_by=request.user.id,
            )
            return success(
                {"id": str(record.id), "name": file_info.name, "url": file_info.url},
                status=status.HTTP_200_OK,
            )
        except BusinessException as e:
            return error(str(e), code=e.code, status=e.status)
        except Exception:
            import logging

            logging.getLogger(__name__).exception("upload failed")
            return error("上传文件失败", code="A0700", status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @extend_schema(
        summary="文件删除",
        parameters=[
            OpenApiParameter(
                name="filePath",
                location=OpenApiParameter.QUERY,
                required=True,
                type=str,
                description="文件路径或 URL（服务端会解析为对象存储路径）",
            ),
        ],
        responses=resp("FileDeleteResult", serializers.DictField(required=False)),
    )
    def destroy(self, request, *args, **kwargs):
        """
        删除文件接口（逻辑删除）
        """
        file_path_or_url = request.query_params.get("filePath")
        if not file_path_or_url:
            return error("请求必填参数为空", code="A0410", status=status.HTTP_400_BAD_REQUEST)

        # 支持 URL/路径两种输入，统一解析成对象存储路径
        file_path = extract_file_path(file_path_or_url)
        if not file_path:
            return error("用户请求参数错误", code="A0400", status=status.HTTP_400_BAD_REQUEST)

        # 只能删除当前公司的文件；非本人上传的需要 sys:file:delete
        ctx = get_current_tenant()
        record = SysFile.objects.filter(object_key=file_path, is_deleted=0).first()
        if record is not None:
            if ctx is None or (
                record.company_id is not None and record.company_id != ctx.company_id
            ):
                write_security_log(
                    "DATA_SCOPE_DENIED",
                    request=request,
                    risk_level=3,
                    target_company_id=record.company_id,
                    resource=f"sys_file:{record.id}",
                )
                return error("无权删除该文件", code="A0301", status=status.HTTP_403_FORBIDDEN)
            if (
                record.create_by != request.user.id
                and not request.user.is_superuser
                and "sys:file:delete" not in set(user_perms(request))
            ):
                return error("无权删除该文件", code="A0301", status=status.HTTP_403_FORBIDDEN)
        try:
            svc = S3FileService()
            svc.delete_file(file_path)
            if record is not None:
                SysFile.objects.filter(id=record.id).update(is_deleted=1, update_by=request.user.id)
            return success(None, status=status.HTTP_200_OK)
        except BusinessException as e:
            return error(str(e), code=e.code, status=e.status)
        except Exception:
            import logging

            logging.getLogger(__name__).exception("delete file failed")
            return error("删除文件失败", code="A0710", status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @permission_required(["sys:file:list"])
    @extend_schema(summary="文件列表（当前公司 + 数据范围）")
    def list(self, request, *args, **kwargs):
        from django.core.paginator import Paginator
        from django.db.models import Q

        qs = filter_by_scope(SysFile.objects.all(), user=request.user).order_by("-create_time")
        keywords = (request.query_params.get("keywords") or "").strip()
        if keywords:
            qs = qs.filter(Q(original_name__icontains=keywords) | Q(ext__icontains=keywords))
        if request.query_params.get("bizModule"):
            qs = qs.filter(biz_module=request.query_params["bizModule"])
        page_num = max(int(request.query_params.get("pageNum", 1) or 1), 1)
        page_size = min(max(int(request.query_params.get("pageSize", 10) or 10), 1), 200)
        page = Paginator(qs, page_size).get_page(page_num)
        items = [
            {
                "id": str(f.id),
                "name": f.original_name,
                "url": f.url,
                "ext": f.ext,
                "mimeType": f.mime_type,
                "size": f.size,
                "bizModule": f.biz_module,
                "bizId": f.biz_id,
                "scanStatus": f.scan_status,
                "createBy": str(f.create_by) if f.create_by else None,
                "createTime": f.create_time.strftime("%Y-%m-%d %H:%M:%S")
                if f.create_time
                else None,
            }
            for f in page.object_list
        ]
        return success({"list": items, "total": page.paginator.count})
