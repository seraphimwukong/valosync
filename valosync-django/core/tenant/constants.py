"""租户与数据范围常量。

数据范围取值兼容 youlai 原有 1~5，新增 6、7（见 docs/architecture/03-data-scope-matrix.md）。
"""

from __future__ import annotations

from enum import IntEnum


class DataScope(IntEnum):
    ALL = 1  # 全部数据（非平台用户按 GROUP_ALL 处理）
    DEPT_AND_CHILD = 2  # 本部门及下级部门
    DEPT = 3  # 本部门
    SELF = 4  # 仅本人
    CUSTOM = 5  # 自定义部门（sys_role_dept）
    GROUP_ALL = 6  # 本集团全部
    COMPANY_AND_CHILD = 7  # 本公司及下级公司

    @property
    def label(self) -> str:
        return _SCOPE_LABELS[self]


_SCOPE_LABELS = {
    DataScope.ALL: "全部数据",
    DataScope.DEPT_AND_CHILD: "本部门及下级部门",
    DataScope.DEPT: "本部门",
    DataScope.SELF: "仅本人",
    DataScope.CUSTOM: "自定义部门",
    DataScope.GROUP_ALL: "本集团全部",
    DataScope.COMPANY_AND_CHILD: "本公司及下级公司",
}

# 当前公司内“看全部行”的范围
COMPANY_WIDE_SCOPES = frozenset({DataScope.ALL, DataScope.GROUP_ALL, DataScope.COMPANY_AND_CHILD})

# 数据范围“宽度”排序（数值越小越宽），用于授权时判断“不能授予高于自己的范围”
SCOPE_RANK = {
    DataScope.ALL: 0,
    DataScope.GROUP_ALL: 1,
    DataScope.COMPANY_AND_CHILD: 2,
    DataScope.DEPT_AND_CHILD: 3,
    DataScope.CUSTOM: 3,
    DataScope.DEPT: 4,
    DataScope.SELF: 5,
}

DEFAULT_SCOPE = DataScope.SELF


class AdminType(IntEnum):
    NORMAL = 0  # 普通用户
    COMPANY = 1  # 分公司管理员
    GROUP = 2  # 集团管理员
    PLATFORM = 9  # 平台超管


# 请求头
HEADER_COMPANY = "HTTP_X_COMPANY_ID"
HEADER_GROUP = "HTTP_X_GROUP_ID"

# JWT 自定义声明
CLAIM_GROUP = "gid"
CLAIM_COMPANY = "cid"


def normalize_scope(value) -> DataScope:
    try:
        return DataScope(int(value))
    except (TypeError, ValueError):
        return DEFAULT_SCOPE
