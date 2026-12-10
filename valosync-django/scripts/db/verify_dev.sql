--
-- ValoSync · 开发库自检（只读）。Step2 的 Python 实现（core/permissions/data_scope.py）
-- 必须与这里的 SQL 口径一致，单测会拿同一组演示账号做对照。
--
-- 用法：PGPASSWORD=Geron6688 psql -h 127.0.0.1 -U valosync -d valosync_dev -f scripts/db/verify_dev.sql
--

\echo '== 1. 组织树'
SELECT c.id, c.code, c.name, c.tree_path, c.level,
       (SELECT count(*) FROM sys_dept d WHERE d.company_id = c.id AND d.is_deleted = 0) AS depts,
       (SELECT count(*) FROM sys_user_company uc WHERE uc.company_id = c.id)            AS members
  FROM sys_company c WHERE c.is_deleted = 0 ORDER BY c.tree_path, c.sort;

\echo '== 2. 角色 → 数据范围 / 菜单数'
SELECT r.id, r.code, r.name, r.data_scope,
       (SELECT label FROM sys_dict_item i WHERE i.dict_code = 'data_scope' AND i.value = r.data_scope::text) AS scope_label,
       (SELECT count(*) FROM sys_role_menu rm WHERE rm.role_id = r.id) AS menus
  FROM sys_role r ORDER BY r.id;

\echo '== 3. 每个账号可切换的公司（X-Company-ID 白名单）'
WITH u AS (
    SELECT u.id, u.username, u.group_id, u.company_id, u.admin_type, u.is_superuser,
           COALESCE(u.data_scope,
                    (SELECT min(CASE r.data_scope WHEN 1 THEN 0 WHEN 6 THEN 1 WHEN 7 THEN 2 ELSE 9 END)
                       FROM sys_user_role ur JOIN sys_role r ON r.id = ur.role_id WHERE ur.user_id = u.id)) AS widest
      FROM sys_user u WHERE u.is_deleted = 0
)
SELECT u.username,
       CASE WHEN u.is_superuser OR u.admin_type = 9 THEN '全平台（任意集团/公司，非本公司访问记安全日志）'
            ELSE (
              SELECT string_agg(DISTINCT c.code, ',' ORDER BY c.code)
                FROM sys_company c
               WHERE c.is_deleted = 0 AND c.group_id = u.group_id AND (
                        u.widest IN (0, 1)                                           -- 全部/本集团
                     OR (u.widest = 2 AND (c.id = u.company_id                        -- 本公司及下级
                                           OR (c.tree_path || ',') LIKE (SELECT tree_path || ',' || id || ',' FROM sys_company WHERE id = u.company_id) || '%'))
                     OR c.id IN (SELECT company_id FROM sys_user_company WHERE user_id = u.id AND status = 1) -- 主属+兼职
                    )
            ) END AS switchable_companies
  FROM u ORDER BY u.id;

\echo '== 4. 默认上下文（主公司）下可见的车辆（vehicle_car）'
WITH ctx AS (
    SELECT u.id AS uid, u.username, u.company_id AS cid, u.dept_id AS did, u.is_superuser, r.data_scope, r.id AS role_id
      FROM sys_user u
      JOIN sys_user_role ur ON ur.user_id = u.id AND (ur.company_id IS NULL OR ur.company_id = u.company_id)
      JOIN sys_role r ON r.id = ur.role_id
     WHERE u.is_deleted = 0
), visible AS (
    SELECT ctx.username, v.plate_no
      FROM ctx JOIN vehicle_car v ON v.is_deleted = 0 AND v.company_id = ctx.cid   -- 租户层：只看当前公司
     WHERE ctx.data_scope IN (1, 6, 7)                                                          -- 公司内全部
        OR (ctx.data_scope = 2 AND v.dept_id IN (SELECT d.id FROM sys_dept d WHERE d.id = ctx.did
                                                  OR (d.tree_path || ',') LIKE (SELECT tree_path || ',' || id || ',' FROM sys_dept WHERE id = ctx.did) || '%'))
        OR (ctx.data_scope = 3 AND v.dept_id = ctx.did)
        OR (ctx.data_scope = 4 AND v.create_by = ctx.uid)
        OR (ctx.data_scope = 5 AND v.dept_id IN (SELECT dept_id FROM sys_role_dept WHERE role_id = ctx.role_id))
)
SELECT u.username,
       COALESCE((SELECT string_agg(DISTINCT plate_no, ',') FROM visible WHERE visible.username = u.username), '（无）') AS cars
  FROM sys_user u WHERE u.is_deleted = 0 ORDER BY u.id;

\echo '== 5. 九个预留模块一级目录'
SELECT id, name, module, route_path, (SELECT count(*) FROM sys_menu b WHERE (b.tree_path || ',') LIKE m.tree_path || ',' || m.id || ',%') AS children
  FROM sys_menu m WHERE parent_id = 0 ORDER BY sort;
