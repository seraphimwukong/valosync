"""访问统计接口。"""

from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.system.logs.models import Log
from apps.system.users.models import User
from core.openapi import resp
from core.response import error, success

MAX_RANGE_DAYS = 366


def _day_start(value: date) -> datetime:
    """把自然日零点转成与模型字段一致的 datetime。"""
    naive = datetime.combine(value, time.min)
    return timezone.make_aware(naive) if settings.USE_TZ else naive


def _growth_rate(today: int, yesterday: int) -> float | None:
    """昨日为 0 时返回 null，否则返回小数形式的增长率。"""
    if yesterday == 0:
        return None
    return round((today - yesterday) / yesterday, 4)


def _scoped_logs():
    """统计口径与日志可见范围一致（平台/集团/公司子树）。"""
    from apps.system.logs.scope import log_scope_q
    from core.tenant.context import require_current_tenant

    return Log.objects.filter(log_scope_q(require_current_tenant()))


class VisitSummaryView(APIView):
    """访问汇总。"""

    # 使用 settings 中的默认认证类（VersionedJWT / RedisToken），支持令牌吊销
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["14.统计接口"],
        summary="访问汇总",
        responses=resp(
            "VisitSummaryResult",
            inline_serializer(
                name="VisitSummaryData",
                fields={
                    "todayUv": serializers.IntegerField(),
                    "yesterdayUv": serializers.IntegerField(),
                    "totalUv": serializers.IntegerField(),
                    "todayPv": serializers.IntegerField(),
                    "yesterdayPv": serializers.IntegerField(),
                    "totalPv": serializers.IntegerField(),
                    "uvGrowthRate": serializers.FloatField(allow_null=True),
                    "pvGrowthRate": serializers.FloatField(allow_null=True),
                },
            ),
        ),
    )
    def get(self, request):
        local_now = timezone.localtime(timezone.now()) if settings.USE_TZ else timezone.now()
        today = local_now.date()
        today_start = _day_start(today)
        tomorrow_start = today_start + timedelta(days=1)
        yesterday_start = today_start - timedelta(days=1)

        today_range = {"create_time__gte": today_start, "create_time__lt": tomorrow_start}
        yesterday_range = {"create_time__gte": yesterday_start, "create_time__lt": today_start}

        logs = _scoped_logs()
        today_pv = logs.filter(**today_range).count()
        yesterday_pv = logs.filter(**yesterday_range).count()
        today_uv = logs.filter(**today_range).values("ip").distinct().count()
        yesterday_uv = logs.filter(**yesterday_range).values("ip").distinct().count()
        total_pv = logs.count()
        total_uv = logs.values("ip").distinct().count()

        return success(
            {
                "todayUv": today_uv,
                "yesterdayUv": yesterday_uv,
                "totalUv": total_uv,
                "todayPv": today_pv,
                "yesterdayPv": yesterday_pv,
                "totalPv": total_pv,
                "uvGrowthRate": _growth_rate(today_uv, yesterday_uv),
                "pvGrowthRate": _growth_rate(today_pv, yesterday_pv),
            }
        )


class VisitTrendView(APIView):
    """访问趋势。"""

    # 使用 settings 中的默认认证类（VersionedJWT / RedisToken），支持令牌吊销
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["14.统计接口"],
        summary="访问趋势",
        parameters=[
            OpenApiParameter(
                name="startDate",
                location=OpenApiParameter.QUERY,
                required=True,
                type=str,
                description="开始日期 YYYY-MM-DD",
            ),
            OpenApiParameter(
                name="endDate",
                location=OpenApiParameter.QUERY,
                required=True,
                type=str,
                description="结束日期 YYYY-MM-DD",
            ),
        ],
        responses=resp(
            "VisitTrendResult",
            inline_serializer(
                name="VisitTrendData",
                fields={
                    "startDate": serializers.CharField(),
                    "endDate": serializers.CharField(),
                    "points": serializers.ListField(
                        child=inline_serializer(
                            name="VisitTrendPointData",
                            fields={
                                "date": serializers.CharField(),
                                "pv": serializers.IntegerField(),
                                "uv": serializers.IntegerField(),
                            },
                        )
                    ),
                },
            ),
        ),
    )
    def get(self, request):
        start_str = request.query_params.get("startDate", "")
        end_str = request.query_params.get("endDate", "")
        if not start_str or not end_str:
            return error("开始日期和结束日期不能为空")
        try:
            start = date.fromisoformat(start_str)
            end = date.fromisoformat(end_str)
        except ValueError:
            return error("日期格式不正确，请使用 YYYY-MM-DD")

        span = (end - start).days
        if span < 0:
            return error("开始日期不能晚于结束日期")
        if span >= MAX_RANGE_DAYS:
            return error("查询跨度不能超过 366 天")

        dates = [(start + timedelta(days=i)).isoformat() for i in range(span + 1)]
        range_start = _day_start(start)
        range_end = _day_start(end + timedelta(days=1))

        rows = (
            _scoped_logs()
            .filter(create_time__gte=range_start, create_time__lt=range_end)
            .annotate(day=TruncDate("create_time"))
            .values("day")
            .annotate(pv=Count("id"), uv=Count("ip", distinct=True))
            .order_by("day")
        )
        by_day = {str(item["day"]): item for item in rows if item.get("day") is not None}
        points = [
            {
                "date": d,
                "pv": by_day.get(d, {}).get("pv", 0),
                "uv": by_day.get(d, {}).get("uv", 0),
            }
            for d in dates
        ]
        return success(
            {"startDate": start.isoformat(), "endDate": end.isoformat(), "points": points}
        )


class UserSummaryView(APIView):
    """用户汇总。"""

    # 使用 settings 中的默认认证类（VersionedJWT / RedisToken），支持令牌吊销
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["14.统计接口"],
        summary="用户汇总",
        responses=resp(
            "UserSummaryResult",
            inline_serializer(name="UserSummaryData", fields={"total": serializers.IntegerField()}),
        ),
    )
    def get(self, request):
        from core.permissions.data_scope import company_member_user_ids
        from core.tenant.context import require_current_tenant

        ctx = require_current_tenant()
        members = company_member_user_ids(ctx.company_id)
        return success({"total": User.objects.filter(is_deleted=0, id__in=members).count()})
