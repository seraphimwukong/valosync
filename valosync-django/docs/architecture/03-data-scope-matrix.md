# ValoSync · 数据权限矩阵

## 1. 数据范围枚举（`sys_role.data_scope` / `sys_user.data_scope`）

| 值 | 编码 | 名称 | 可切换公司 | 当前公司内可见行 | 说明 |
|---|---|---|---|---|---|
| 1 | ALL | 全部数据 | 平台用户：全平台；非平台用户：按 6 处理 | 全部 | youlai 原值，保留 |
| 6 | GROUP_ALL | 本集团全部 | 本集团所有公司 | 全部 | ★ 新增 |
| 7 | COMPANY_AND_CHILD | 本公司及下级公司 | 主公司 + `tree_path` 下级 | 全部 | ★ 新增 |
| 2 | DEPT_AND_CHILD | 本部门及下级部门 | 主属+兼职公司 | `dept_id ∈ 本部门子树` | youlai 原值 |
| 3 | DEPT | 本部门 | 主属+兼职公司 | `dept_id = 本部门` | youlai 原值 |
| 5 | CUSTOM_DEPT_IDS | 自定义部门 | 主属+兼职公司 | `dept_id ∈ sys_role_dept` | youlai 原值 |
| 4 | SELF | 仅本人 | 主属+兼职公司 | `create_by = 本人` | youlai 原值 |

> 需求文档写“5 种”但列了 6 个名字，再加上 youlai 原有的“本部门”，最终是 7 个值。原 1~5 的含义和取值不变，老数据不用迁移。

## 2. 管理员级别 × 操作矩阵

✅ 允许　🔍 允许并写安全日志　⚠️ 需二次校验（重新输入密码）+ 操作日志 diff　❌ 拒绝（403 + 安全日志）

| 操作 | 平台超管 (9) | 集团管理员 (2) | 分公司管理员 (1) | 部门主管 | 普通员工 |
|---|---|---|---|---|---|
| 查看当前公司数据 | ✅ | ✅ | ✅ | 本部门及下级 | 仅本人 |
| 切换到本集团其他公司 | 🔍 | ✅ | 仅下级公司 | 仅兼职公司 | 仅兼职公司 |
| 切换到其他集团（X-Group-ID） | 🔍 | ❌ | ❌ | ❌ | ❌ |
| 报表 `?cross_company=1` | 🔍 | 🔍（需 report:cross） | ❌（默认不授 report:cross） | ❌ | ❌ |
| 集团 新增/删除 | ⚠️ | ❌ | ❌ | ❌ | ❌ |
| 公司 新增/删除 | ⚠️ | ⚠️ 本集团 | ⚠️ 仅下级公司 | ❌ | ❌ |
| 部门 新增/删除 | ✅ | ✅ | ✅ 本公司及下级 | ❌ | ❌ |
| 用户 新增/编辑 | ✅ | ✅ | ✅ 本公司及下级 | ❌ | ❌ |
| 用户 分配兼职公司 | ✅ | ✅ 本集团内 | ✅ 本公司及下级之间 | ❌ | ❌ |
| 角色 新增/授权 | ✅ 含平台内置 | ✅ 集团角色 | ✅ 公司私有角色 | ❌ | ❌ |
| 授予高于自己的数据范围 | ✅ | ❌（最高 6） | ❌（最高 7） | ❌ | ❌ |
| 菜单管理 | ✅ | ❌ | ❌ | ❌ | ❌ |
| 数据导出 | ⚠️ | ⚠️ | ⚠️ | ⚠️（有导出权限时） | ❌ |
| 查看操作/登录日志 | ✅ 全平台 | ✅ 本集团 | ✅ 本公司及下级 | ❌ | ❌ |
| 查看安全日志 | ✅ | ✅ 本集团 | ❌ | ❌ | ❌ |
| 代码生成 | ✅ | ❌ | ❌ | ❌ | ❌ |

功能权限（按钮 `perm`）与数据权限**同时**校验：有按钮权限但数据不在范围内 → 404（列表看不到）或 403（直接按 ID 访问时）+ `DATA_SCOPE_DENIED`。

## 3. 演示账号预期结果（dev 库，`scripts/db/verify_dev.sql` 实测）

组织：`HQ 集团总部` ⟶ `A 分公司A`（⟶ `A1 下属子公司`）、`B 分公司B`。车辆：A 一辆 `苏A12345`（a_admin 录入），B 一辆 `苏B67890`（b_admin 录入）。

| 账号 | 角色 / 范围 | 可切换公司 | 默认上下文可见车辆 | 验证点 |
|---|---|---|---|---|
| valosync | ROOT / 1 | 全平台 🔍 | 无（HQ 没有车） | 切到 A/B 能看到，且写安全日志 |
| admin | ADMIN / 1 | 全平台 🔍 | 无 | 首次登录强制改密 |
| grp_admin | GROUP_ADMIN / 6 | A, A1, B, HQ | 无 | 切到 B 能看到 B 车 |
| a_admin | COMPANY_ADMIN / 7 | A, A1 | 苏A12345 | **看不到 B**；切 B → 403 |
| a_manager | DEPT_MANAGER / 2 | A | 苏A12345（属运输一队，在其子树内） | |
| a_user | EMPLOYEE / 4 | A | 无（车不是他录入的） | 仅本人 |
| b_admin | COMPANY_ADMIN / 7 | B | 苏B67890 | **看不到 A** |
| b_user | EMPLOYEE / 4 | B | 无 | |
| multi_user | EMPLOYEE / 4 | A, B | 无 | 可在 A/B 之间切换；切 A1 → 403 |

这张表就是 Step2 单测 `tests/test_tenant_isolation.py` 的断言来源。

## 4. 过滤伪代码（Step2 落地到 `core/permissions/data_scope.py`）

```python
def filter_by_scope(qs, user, tenant, *, dept_field="dept_id", owner_field="create_by"):
    qs = qs.filter(is_deleted=0, company_id=tenant.company_id)  # 租户层：强制
    scopes = tenant.effective_scopes  # 用户在当前公司的角色范围（或 user.data_scope 覆盖）
    if user.is_superuser or scopes & {ALL, GROUP_ALL, COMPANY_AND_CHILD}:
        return qs
    q = Q(pk__in=[])
    for s in scopes:
        if s == DEPT_AND_CHILD:
            q |= Q(**{f"{dept_field}__in": dept_subtree(tenant.dept_id)})
        elif s == DEPT:
            q |= Q(**{dept_field: tenant.dept_id})
        elif s == CUSTOM:
            q |= Q(**{f"{dept_field}__in": tenant.custom_dept_ids})
        elif s == SELF:
            q |= Q(**{owner_field: user.id})
    return qs.filter(q)
```
