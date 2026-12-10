--
-- ValoSync · 02 系统基础数据（菜单 / 角色 / 字典 / 配置 / 默认集团 / 超管账号）
--
-- 执行身份：valosync。依赖 01_schema_system.sql。所有环境（dev/stag/prod）都要执行。
-- 由 docs 中的菜单规划生成；新增菜单请追加 INSERT，不要改已有 ID（前端路由与角色授权依赖它）。
--
-- 账号：
--   valosync / Geron6688   平台超级管理员（is_superuser，开发超管）
--   admin    / 123456      系统管理员（保留 youlai 默认账号，首次登录强制改密）
--

SET client_encoding = 'UTF8';
BEGIN;

-- ---------------------------------------------------------------
-- 1. 默认集团 / 总部公司 / 总部部门
-- ---------------------------------------------------------------
INSERT INTO sys_tenant_group (id, code, name, short_name, status, sort, remark, create_by) VALUES (1, 'VALOSYNC', 'ValoSync 集团', 'ValoSync', 1, 1, '平台默认集团，可在【集团管理】中改名', 1);
INSERT INTO sys_company (id, group_id, parent_id, tree_path, level, code, name, short_name, company_type, status, sort, create_by) VALUES (1, 1, 0, '0', 1, 'HQ', '集团总部', '总部', 1, 1, 1, 1);
INSERT INTO sys_dept (id, group_id, company_id, name, code, parent_id, tree_path, level, sort, status, create_by) VALUES
    (1, 1, 1, '集团总部', 'HQ', 0, '0', 1, 1, 1, 1),
    (2, 1, 1, '信息中心', 'HQ-IT', 1, '0,1', 2, 1, 1, 1);

-- ---------------------------------------------------------------
-- 2. 菜单
-- ---------------------------------------------------------------
INSERT INTO sys_menu (id, parent_id, tree_path, name, type, module, route_name, route_path, component, external_url, perm, keep_alive, visible, platform_only, sort, icon, redirect) VALUES
    (1, 0, '0', '系统管理', 'C', 'system', NULL, '/system', 'Layout', NULL, NULL, 0, 1, 0, 1, 'system', '/system/user'),
    (110, 1, '0,1', '集团管理', 'M', 'system', 'TenantGroup', 'tenant-group', 'system/tenant-group/index', NULL, NULL, 1, 1, 1, 1, 'el-icon-OfficeBuilding', NULL),
    (11001, 110, '0,1,110', '集团查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:group:list', 0, 1, 1, 1, NULL, NULL),
    (11002, 110, '0,1,110', '集团新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:group:create', 0, 1, 1, 2, NULL, NULL),
    (11003, 110, '0,1,110', '集团编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:group:update', 0, 1, 1, 3, NULL, NULL),
    (11004, 110, '0,1,110', '集团删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:group:delete', 0, 1, 1, 4, NULL, NULL),
    (111, 1, '0,1', '公司管理', 'M', 'system', 'Company', 'company', 'system/company/index', NULL, NULL, 1, 1, 0, 2, 'el-icon-School', NULL),
    (11101, 111, '0,1,111', '公司查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:company:list', 0, 1, 0, 1, NULL, NULL),
    (11102, 111, '0,1,111', '公司新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:company:create', 0, 1, 0, 2, NULL, NULL),
    (11103, 111, '0,1,111', '公司编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:company:update', 0, 1, 0, 3, NULL, NULL),
    (11104, 111, '0,1,111', '公司删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:company:delete', 0, 1, 0, 4, NULL, NULL),
    (11105, 111, '0,1,111', '切换公司', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:company:switch', 0, 1, 0, 5, NULL, NULL),
    (104, 1, '0,1', '部门管理', 'M', 'system', 'Dept', 'dept', 'system/dept/index', NULL, NULL, 1, 1, 0, 3, 'tree', NULL),
    (10401, 104, '0,1,104', '部门查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dept:list', 0, 1, 0, 1, NULL, NULL),
    (10402, 104, '0,1,104', '部门新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dept:create', 0, 1, 0, 2, NULL, NULL),
    (10403, 104, '0,1,104', '部门编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dept:update', 0, 1, 0, 3, NULL, NULL),
    (10404, 104, '0,1,104', '部门删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dept:delete', 0, 1, 0, 4, NULL, NULL),
    (106, 1, '0,1', '岗位管理', 'M', 'system', 'Post', 'post', 'system/post/index', NULL, NULL, 1, 1, 0, 4, 'el-icon-Postcard', NULL),
    (10601, 106, '0,1,106', '岗位查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:post:list', 0, 1, 0, 1, NULL, NULL),
    (10602, 106, '0,1,106', '岗位新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:post:create', 0, 1, 0, 2, NULL, NULL),
    (10603, 106, '0,1,106', '岗位编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:post:update', 0, 1, 0, 3, NULL, NULL),
    (10604, 106, '0,1,106', '岗位删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:post:delete', 0, 1, 0, 4, NULL, NULL),
    (101, 1, '0,1', '用户管理', 'M', 'system', 'User', 'user', 'system/user/index', NULL, NULL, 1, 1, 0, 5, 'el-icon-User', NULL),
    (10101, 101, '0,1,101', '用户查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:user:list', 0, 1, 0, 1, NULL, NULL),
    (10102, 101, '0,1,101', '用户新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:user:create', 0, 1, 0, 2, NULL, NULL),
    (10103, 101, '0,1,101', '用户编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:user:update', 0, 1, 0, 3, NULL, NULL),
    (10104, 101, '0,1,101', '用户删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:user:delete', 0, 1, 0, 4, NULL, NULL),
    (10105, 101, '0,1,101', '重置密码', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:user:reset-password', 0, 1, 0, 5, NULL, NULL),
    (10106, 101, '0,1,101', '用户导入', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:user:import', 0, 1, 0, 6, NULL, NULL),
    (10107, 101, '0,1,101', '用户导出', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:user:export', 0, 1, 0, 7, NULL, NULL),
    (10108, 101, '0,1,101', '分配公司', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:user:assign-company', 0, 1, 0, 8, NULL, NULL),
    (10109, 101, '0,1,101', '解锁账号', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:user:unlock', 0, 1, 0, 9, NULL, NULL),
    (102, 1, '0,1', '角色管理', 'M', 'system', 'Role', 'role', 'system/role/index', NULL, NULL, 1, 1, 0, 6, 'role', NULL),
    (10201, 102, '0,1,102', '角色查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:role:list', 0, 1, 0, 1, NULL, NULL),
    (10202, 102, '0,1,102', '角色新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:role:create', 0, 1, 0, 2, NULL, NULL),
    (10203, 102, '0,1,102', '角色编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:role:update', 0, 1, 0, 3, NULL, NULL),
    (10204, 102, '0,1,102', '角色删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:role:delete', 0, 1, 0, 4, NULL, NULL),
    (10205, 102, '0,1,102', '角色分配权限', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:role:assign', 0, 1, 0, 5, NULL, NULL),
    (115, 1, '0,1', '数据权限', 'M', 'system', 'DataScope', 'data-scope', 'system/data-scope/index', NULL, NULL, 1, 1, 0, 7, 'el-icon-Lock', NULL),
    (11501, 115, '0,1,115', '数据权限查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:data-scope:list', 0, 1, 0, 1, NULL, NULL),
    (11502, 115, '0,1,115', '数据权限配置', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:data-scope:update', 0, 1, 0, 2, NULL, NULL),
    (103, 1, '0,1', '菜单管理', 'M', 'system', 'SysMenu', 'menu', 'system/menu/index', NULL, NULL, 1, 1, 1, 8, 'menu', NULL),
    (10301, 103, '0,1,103', '菜单查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:menu:list', 0, 1, 1, 1, NULL, NULL),
    (10302, 103, '0,1,103', '菜单新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:menu:create', 0, 1, 1, 2, NULL, NULL),
    (10303, 103, '0,1,103', '菜单编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:menu:update', 0, 1, 1, 3, NULL, NULL),
    (10304, 103, '0,1,103', '菜单删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:menu:delete', 0, 1, 1, 4, NULL, NULL),
    (105, 1, '0,1', '字典管理', 'M', 'system', 'Dict', 'dict', 'system/dict/index', NULL, NULL, 1, 1, 0, 9, 'dict', NULL),
    (10501, 105, '0,1,105', '字典查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dict:list', 0, 1, 0, 1, NULL, NULL),
    (10502, 105, '0,1,105', '字典新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dict:create', 0, 1, 0, 2, NULL, NULL),
    (10503, 105, '0,1,105', '字典编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dict:update', 0, 1, 0, 3, NULL, NULL),
    (10504, 105, '0,1,105', '字典删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dict:delete', 0, 1, 0, 4, NULL, NULL),
    (10505, 105, '0,1,105', '字典项查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dict-item:list', 0, 1, 0, 5, NULL, NULL),
    (10506, 105, '0,1,105', '字典项新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dict-item:create', 0, 1, 0, 6, NULL, NULL),
    (10507, 105, '0,1,105', '字典项编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dict-item:update', 0, 1, 0, 7, NULL, NULL),
    (10508, 105, '0,1,105', '字典项删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:dict-item:delete', 0, 1, 0, 8, NULL, NULL),
    (109, 1, '0,1', '通知公告', 'M', 'system', 'Notice', 'notice', 'system/notice/index', NULL, NULL, 0, 1, 0, 10, 'el-icon-Bell', NULL),
    (10901, 109, '0,1,109', '通知查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:notice:list', 0, 1, 0, 1, NULL, NULL),
    (10902, 109, '0,1,109', '通知新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:notice:create', 0, 1, 0, 2, NULL, NULL),
    (10903, 109, '0,1,109', '通知编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:notice:update', 0, 1, 0, 3, NULL, NULL),
    (10904, 109, '0,1,109', '通知删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:notice:delete', 0, 1, 0, 4, NULL, NULL),
    (10905, 109, '0,1,109', '通知发布', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:notice:publish', 0, 1, 0, 5, NULL, NULL),
    (10906, 109, '0,1,109', '通知撤回', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:notice:revoke', 0, 1, 0, 6, NULL, NULL),
    (114, 1, '0,1', '文件管理', 'M', 'system', 'SysFile', 'file', 'system/file/index', NULL, NULL, 1, 1, 0, 11, 'el-icon-Folder', NULL),
    (11401, 114, '0,1,114', '文件查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:file:list', 0, 1, 0, 1, NULL, NULL),
    (11402, 114, '0,1,114', '文件上传', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:file:upload', 0, 1, 0, 2, NULL, NULL),
    (11403, 114, '0,1,114', '文件下载', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:file:download', 0, 1, 0, 3, NULL, NULL),
    (11404, 114, '0,1,114', '文件删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:file:delete', 0, 1, 0, 4, NULL, NULL),
    (108, 1, '0,1', '系统配置', 'M', 'system', 'Config', 'config', 'system/config/index', NULL, NULL, 1, 1, 0, 12, 'setting', NULL),
    (10801, 108, '0,1,108', '系统配置查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:config:list', 0, 1, 0, 1, NULL, NULL),
    (10802, 108, '0,1,108', '系统配置新增', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:config:create', 0, 1, 0, 2, NULL, NULL),
    (10803, 108, '0,1,108', '系统配置编辑', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:config:update', 0, 1, 0, 3, NULL, NULL),
    (10804, 108, '0,1,108', '系统配置删除', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:config:delete', 0, 1, 0, 4, NULL, NULL),
    (10805, 108, '0,1,108', '系统配置刷新', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:config:refresh', 0, 1, 0, 5, NULL, NULL),
    (107, 1, '0,1', '操作日志', 'M', 'system', 'Log', 'log', 'system/log/index', NULL, NULL, 1, 1, 0, 13, 'document', NULL),
    (10701, 107, '0,1,107', '操作日志查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:log:list', 0, 1, 0, 1, NULL, NULL),
    (10702, 107, '0,1,107', '操作日志导出', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:log:export', 0, 1, 0, 2, NULL, NULL),
    (112, 1, '0,1', '登录日志', 'M', 'system', 'LoginLog', 'login-log', 'system/login-log/index', NULL, NULL, 1, 1, 0, 14, 'el-icon-Key', NULL),
    (11201, 112, '0,1,112', '登录日志查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:login-log:list', 0, 1, 0, 1, NULL, NULL),
    (113, 1, '0,1', '安全日志', 'M', 'system', 'SecurityLog', 'security-log', 'system/security-log/index', NULL, NULL, 1, 1, 0, 15, 'el-icon-Warning', NULL),
    (11301, 113, '0,1,113', '安全日志查询', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:security-log:list', 0, 1, 0, 1, NULL, NULL),
    (20, 0, '0', '人力资源', 'C', 'hrms', NULL, '/hrms', 'Layout', NULL, NULL, 0, 1, 0, 10, 'el-icon-UserFilled', '/hrms/employee'),
    (2001, 20, '0,20', '员工档案', 'M', 'hrms', 'HrmsEmployee', 'employee', 'placeholder/index', NULL, NULL, 1, 1, 0, 1, 'el-icon-Document', NULL),
    (200101, 2001, '0,20,2001', '员工档案查询', 'B', 'hrms', NULL, NULL, NULL, NULL, 'hrms:employee:list', 0, 1, 0, 1, NULL, NULL),
    (200102, 2001, '0,20,2001', '员工档案新增', 'B', 'hrms', NULL, NULL, NULL, NULL, 'hrms:employee:create', 0, 1, 0, 2, NULL, NULL),
    (200103, 2001, '0,20,2001', '员工档案编辑', 'B', 'hrms', NULL, NULL, NULL, NULL, 'hrms:employee:update', 0, 1, 0, 3, NULL, NULL),
    (200104, 2001, '0,20,2001', '员工档案删除', 'B', 'hrms', NULL, NULL, NULL, NULL, 'hrms:employee:delete', 0, 1, 0, 4, NULL, NULL),
    (21, 0, '0', '仓储管理', 'C', 'wms', NULL, '/wms', 'Layout', NULL, NULL, 0, 1, 0, 11, 'el-icon-Box', '/wms/warehouse'),
    (2101, 21, '0,21', '仓库管理', 'M', 'wms', 'WmsWarehouse', 'warehouse', 'placeholder/index', NULL, NULL, 1, 1, 0, 1, 'el-icon-Document', NULL),
    (210101, 2101, '0,21,2101', '仓库管理查询', 'B', 'wms', NULL, NULL, NULL, NULL, 'wms:warehouse:list', 0, 1, 0, 1, NULL, NULL),
    (210102, 2101, '0,21,2101', '仓库管理新增', 'B', 'wms', NULL, NULL, NULL, NULL, 'wms:warehouse:create', 0, 1, 0, 2, NULL, NULL),
    (210103, 2101, '0,21,2101', '仓库管理编辑', 'B', 'wms', NULL, NULL, NULL, NULL, 'wms:warehouse:update', 0, 1, 0, 3, NULL, NULL),
    (210104, 2101, '0,21,2101', '仓库管理删除', 'B', 'wms', NULL, NULL, NULL, NULL, 'wms:warehouse:delete', 0, 1, 0, 4, NULL, NULL),
    (210105, 2101, '0,21,2101', '库存查看', 'B', 'wms', NULL, NULL, NULL, NULL, 'wms:stock:view', 0, 1, 0, 5, NULL, NULL),
    (22, 0, '0', '车辆管理', 'C', 'vehicle', NULL, '/vehicle', 'Layout', NULL, NULL, 0, 1, 0, 12, 'el-icon-Van', '/vehicle/car'),
    (2201, 22, '0,22', '车辆档案', 'M', 'vehicle', 'VehicleCar', 'car', 'placeholder/index', NULL, NULL, 1, 1, 0, 1, 'el-icon-Document', NULL),
    (220101, 2201, '0,22,2201', '车辆档案查询', 'B', 'vehicle', NULL, NULL, NULL, NULL, 'vehicle:car:list', 0, 1, 0, 1, NULL, NULL),
    (220102, 2201, '0,22,2201', '车辆档案新增', 'B', 'vehicle', NULL, NULL, NULL, NULL, 'vehicle:car:create', 0, 1, 0, 2, NULL, NULL),
    (220103, 2201, '0,22,2201', '车辆档案编辑', 'B', 'vehicle', NULL, NULL, NULL, NULL, 'vehicle:car:update', 0, 1, 0, 3, NULL, NULL),
    (220104, 2201, '0,22,2201', '车辆档案删除', 'B', 'vehicle', NULL, NULL, NULL, NULL, 'vehicle:car:delete', 0, 1, 0, 4, NULL, NULL),
    (220105, 2201, '0,22,2201', '车辆审批', 'B', 'vehicle', NULL, NULL, NULL, NULL, 'vehicle:car:approve', 0, 1, 0, 5, NULL, NULL),
    (23, 0, '0', '油料管理', 'C', 'fuel', NULL, '/fuel', 'Layout', NULL, NULL, 0, 1, 0, 13, 'el-icon-Odometer', '/fuel/card'),
    (2301, 23, '0,23', '油卡管理', 'M', 'fuel', 'FuelCard', 'card', 'placeholder/index', NULL, NULL, 1, 1, 0, 1, 'el-icon-Document', NULL),
    (230101, 2301, '0,23,2301', '油卡管理查询', 'B', 'fuel', NULL, NULL, NULL, NULL, 'fuel:card:list', 0, 1, 0, 1, NULL, NULL),
    (230102, 2301, '0,23,2301', '油卡管理新增', 'B', 'fuel', NULL, NULL, NULL, NULL, 'fuel:card:create', 0, 1, 0, 2, NULL, NULL),
    (230103, 2301, '0,23,2301', '油卡管理编辑', 'B', 'fuel', NULL, NULL, NULL, NULL, 'fuel:card:update', 0, 1, 0, 3, NULL, NULL),
    (230104, 2301, '0,23,2301', '油卡管理删除', 'B', 'fuel', NULL, NULL, NULL, NULL, 'fuel:card:delete', 0, 1, 0, 4, NULL, NULL),
    (24, 0, '0', '维修管理', 'C', 'maintenance', NULL, '/maintenance', 'Layout', NULL, NULL, 0, 1, 0, 14, 'el-icon-Tools', '/maintenance/order'),
    (2401, 24, '0,24', '维修工单', 'M', 'maintenance', 'MaintenanceOrder', 'order', 'placeholder/index', NULL, NULL, 1, 1, 0, 1, 'el-icon-Document', NULL),
    (240101, 2401, '0,24,2401', '维修工单查询', 'B', 'maintenance', NULL, NULL, NULL, NULL, 'maintenance:order:list', 0, 1, 0, 1, NULL, NULL),
    (240102, 2401, '0,24,2401', '维修工单新增', 'B', 'maintenance', NULL, NULL, NULL, NULL, 'maintenance:order:create', 0, 1, 0, 2, NULL, NULL),
    (240103, 2401, '0,24,2401', '维修工单编辑', 'B', 'maintenance', NULL, NULL, NULL, NULL, 'maintenance:order:update', 0, 1, 0, 3, NULL, NULL),
    (240104, 2401, '0,24,2401', '维修工单删除', 'B', 'maintenance', NULL, NULL, NULL, NULL, 'maintenance:order:delete', 0, 1, 0, 4, NULL, NULL),
    (25, 0, '0', '报表系统', 'C', 'report', NULL, '/report', 'Layout', NULL, NULL, 0, 1, 0, 15, 'el-icon-DataAnalysis', '/report/center'),
    (2501, 25, '0,25', '报表中心', 'M', 'report', 'ReportCenter', 'center', 'placeholder/index', NULL, NULL, 1, 1, 0, 1, 'el-icon-Document', NULL),
    (250101, 2501, '0,25,2501', '报表中心查询', 'B', 'report', NULL, NULL, NULL, NULL, 'report:center:list', 0, 1, 0, 1, NULL, NULL),
    (250102, 2501, '0,25,2501', '报表中心新增', 'B', 'report', NULL, NULL, NULL, NULL, 'report:center:create', 0, 1, 0, 2, NULL, NULL),
    (250103, 2501, '0,25,2501', '报表中心编辑', 'B', 'report', NULL, NULL, NULL, NULL, 'report:center:update', 0, 1, 0, 3, NULL, NULL),
    (250104, 2501, '0,25,2501', '报表中心删除', 'B', 'report', NULL, NULL, NULL, NULL, 'report:center:delete', 0, 1, 0, 4, NULL, NULL),
    (250105, 2501, '0,25,2501', '报表导出', 'B', 'report', NULL, NULL, NULL, NULL, 'report:center:export', 0, 1, 0, 5, NULL, NULL),
    (250106, 2501, '0,25,2501', '跨公司汇总', 'B', 'report', NULL, NULL, NULL, NULL, 'report:cross', 0, 1, 0, 6, NULL, NULL),
    (26, 0, '0', '打印模板', 'C', 'print', NULL, '/print', 'Layout', NULL, NULL, 0, 1, 0, 16, 'el-icon-Printer', '/print/template'),
    (2601, 26, '0,26', '模板设置', 'M', 'print', 'PrintTemplate', 'template', 'placeholder/index', NULL, NULL, 1, 1, 0, 1, 'el-icon-Document', NULL),
    (260101, 2601, '0,26,2601', '模板设置查询', 'B', 'print', NULL, NULL, NULL, NULL, 'print:template:list', 0, 1, 0, 1, NULL, NULL),
    (260102, 2601, '0,26,2601', '模板设置新增', 'B', 'print', NULL, NULL, NULL, NULL, 'print:template:create', 0, 1, 0, 2, NULL, NULL),
    (260103, 2601, '0,26,2601', '模板设置编辑', 'B', 'print', NULL, NULL, NULL, NULL, 'print:template:update', 0, 1, 0, 3, NULL, NULL),
    (260104, 2601, '0,26,2601', '模板设置删除', 'B', 'print', NULL, NULL, NULL, NULL, 'print:template:delete', 0, 1, 0, 4, NULL, NULL),
    (260105, 2601, '0,26,2601', '模板渲染测试', 'B', 'print', NULL, NULL, NULL, NULL, 'print:template:render', 0, 1, 0, 5, NULL, NULL),
    (27, 0, '0', '工作流', 'C', 'workflow', NULL, '/workflow', 'Layout', NULL, NULL, 0, 1, 0, 17, 'el-icon-Share', '/workflow/definition'),
    (2701, 27, '0,27', '流程定义', 'M', 'workflow', 'WorkflowDefinition', 'definition', 'placeholder/index', NULL, NULL, 1, 1, 0, 1, 'el-icon-Document', NULL),
    (270101, 2701, '0,27,2701', '流程定义查询', 'B', 'workflow', NULL, NULL, NULL, NULL, 'workflow:definition:list', 0, 1, 0, 1, NULL, NULL),
    (270102, 2701, '0,27,2701', '流程定义新增', 'B', 'workflow', NULL, NULL, NULL, NULL, 'workflow:definition:create', 0, 1, 0, 2, NULL, NULL),
    (270103, 2701, '0,27,2701', '流程定义编辑', 'B', 'workflow', NULL, NULL, NULL, NULL, 'workflow:definition:update', 0, 1, 0, 3, NULL, NULL),
    (270104, 2701, '0,27,2701', '流程定义删除', 'B', 'workflow', NULL, NULL, NULL, NULL, 'workflow:definition:delete', 0, 1, 0, 4, NULL, NULL),
    (270105, 2701, '0,27,2701', '任务审批', 'B', 'workflow', NULL, NULL, NULL, NULL, 'workflow:task:approve', 0, 1, 0, 5, NULL, NULL),
    (28, 0, '0', 'ERP对接', 'C', 'erp', NULL, '/erp', 'Layout', NULL, NULL, 0, 1, 0, 18, 'el-icon-Connection', '/erp/sync'),
    (2801, 28, '0,28', '同步任务', 'M', 'erp', 'ErpSync', 'sync', 'placeholder/index', NULL, NULL, 1, 1, 0, 1, 'el-icon-Document', NULL),
    (280101, 2801, '0,28,2801', '同步任务查询', 'B', 'erp', NULL, NULL, NULL, NULL, 'erp:sync:list', 0, 1, 0, 1, NULL, NULL),
    (280102, 2801, '0,28,2801', '同步任务新增', 'B', 'erp', NULL, NULL, NULL, NULL, 'erp:sync:create', 0, 1, 0, 2, NULL, NULL),
    (280103, 2801, '0,28,2801', '同步任务编辑', 'B', 'erp', NULL, NULL, NULL, NULL, 'erp:sync:update', 0, 1, 0, 3, NULL, NULL),
    (280104, 2801, '0,28,2801', '同步任务删除', 'B', 'erp', NULL, NULL, NULL, NULL, 'erp:sync:delete', 0, 1, 0, 4, NULL, NULL),
    (280105, 2801, '0,28,2801', '执行同步', 'B', 'erp', NULL, NULL, NULL, NULL, 'erp:sync:run', 0, 1, 0, 5, NULL, NULL),
    (280106, 2801, '0,28,2801', '对接配置', 'B', 'erp', NULL, NULL, NULL, NULL, 'erp:config:update', 0, 1, 0, 6, NULL, NULL),
    (3, 0, '0', '代码生成', 'M', 'system', 'Codegen', '/codegen', 'codegen/index', NULL, NULL, 1, 1, 1, 90, 'code', NULL),
    (301, 3, '0,3', '代码生成', 'B', 'system', NULL, NULL, NULL, NULL, 'sys:codegen:generate', 0, 1, 1, 1, NULL, NULL);

-- ---------------------------------------------------------------
-- 3. 内置角色（group_id 为空 = 平台内置，所有集团可分配）
--    data_scope: 1-全部 2-本部门及下级 3-本部门 4-仅本人 5-自定义部门 6-本集团全部 7-本公司及下级公司
-- ---------------------------------------------------------------
INSERT INTO sys_role (id, group_id, name, code, sort, status, data_scope, is_builtin, remark, create_by) VALUES
    (1, NULL, '超级管理员',   'ROOT',          1, 1, 1, 1, '平台超管，拥有全部权限，跳过菜单与数据权限校验', 1),
    (2, NULL, '系统管理员',   'ADMIN',         2, 1, 1, 1, '平台级系统管理员', 1),
    (3, NULL, '集团管理员',   'GROUP_ADMIN',   3, 1, 6, 1, '管理本集团全部公司', 1),
    (4, NULL, '分公司管理员', 'COMPANY_ADMIN', 4, 1, 7, 1, '管理本公司及下级公司', 1),
    (5, NULL, '部门主管',     'DEPT_MANAGER',  5, 1, 2, 1, '本部门及下级部门数据', 1),
    (6, NULL, '普通员工',     'EMPLOYEE',      6, 1, 4, 1, '仅本人数据', 1);

-- 角色-菜单
-- ROOT：is_superuser 跳过校验，仍授全部菜单便于前端渲染
INSERT INTO sys_role_menu (role_id, menu_id) SELECT 1, id FROM sys_menu;
-- ADMIN：全部菜单
INSERT INTO sys_role_menu (role_id, menu_id) SELECT 2, id FROM sys_menu;
-- GROUP_ADMIN：除平台专属外全部
INSERT INTO sys_role_menu (role_id, menu_id) SELECT 3, id FROM sys_menu WHERE platform_only = 0;
-- COMPANY_ADMIN：除平台专属、系统配置、跨公司报表外全部
INSERT INTO sys_role_menu (role_id, menu_id) SELECT 4, id FROM sys_menu
 WHERE platform_only = 0
   AND id NOT IN (SELECT id FROM sys_menu WHERE tree_path LIKE '0,1,108%' OR id = 108)
   AND COALESCE(perm, '') <> 'report:cross';
-- DEPT_MANAGER：业务模块全部（不含跨公司）+ 系统管理下部门/用户/通知 只读
INSERT INTO sys_role_menu (role_id, menu_id) SELECT 5, id FROM sys_menu
 WHERE (module <> 'system' AND COALESCE(perm, '') <> 'report:cross')
    OR id IN (1, 104, 101, 109)
    OR perm IN ('sys:dept:list', 'sys:user:list', 'sys:notice:list');
-- EMPLOYEE：业务模块目录/菜单 + 查询按钮
INSERT INTO sys_role_menu (role_id, menu_id) SELECT 6, id FROM sys_menu
 WHERE module <> 'system' AND (type IN ('C', 'M') OR perm LIKE '%:list');

-- ---------------------------------------------------------------
-- 4. 账号
-- ---------------------------------------------------------------
INSERT INTO sys_user (id, username, password, nickname, gender, email, mobile, status, is_superuser, is_staff, is_active,
                      group_id, company_id, dept_id, admin_type, pwd_update_time, pwd_must_change, create_by) VALUES
    -- valosync / Geron6688（pbkdf2_sha256；启用 argon2 后首次登录自动升级哈希）
    (1, 'valosync', 'pbkdf2_sha256$1200000$7Tvas8Rm7glOlb8bnQBBdg$4GHjbUuxQW0YbmY8wO9sjeEdbuGJCXi3O330aMXgD7Q=',
        '平台超管', 0, '', NULL, 1, true, true, true, 1, 1, 2, 9, now(), 0, 1),
    -- admin / 123456（沿用 youlai 原哈希；pwd_must_change=1 首次登录强制改密）
    (2, 'admin', 'pbkdf2_sha256$870000$UBfWR0BiQVMQxHZunSnd6E$1fIe/xBpse4ID7xR+EYI1B9ogqCgP6Bq6k7YdmD0mfU=',
        '系统管理员', 1, '', NULL, 1, false, true, true, 1, 1, 2, 9, NULL, 1, 1);

INSERT INTO sys_user_company (user_id, group_id, company_id, dept_id, is_primary, create_by) VALUES
    (1, 1, 1, 2, 1, 1),
    (2, 1, 1, 2, 1, 1);

INSERT INTO sys_user_role (user_id, role_id) VALUES (1, 1), (2, 2);

-- ---------------------------------------------------------------
-- 5. 字典（平台公共，group_id 为空）
-- ---------------------------------------------------------------
INSERT INTO sys_dict (dict_code, name, status, create_by) VALUES
    ('gender', '性别', 1, 1),
    ('notice_type', '通知类型', 1, 1),
    ('notice_level', '通知级别', 1, 1),
    ('common_status', '通用状态', 1, 1),
    ('company_type', '公司类型', 1, 1),
    ('admin_type', '管理员级别', 1, 1),
    ('data_scope', '数据范围', 1, 1),
    ('login_event', '登录事件', 1, 1),
    ('security_event_type', '安全事件类型', 1, 1),
    ('risk_level', '风险级别', 1, 1),
    ('file_scan_status', '文件扫描状态', 1, 1),
    ('biz_module', '业务模块', 1, 1);
INSERT INTO sys_dict_item (dict_code, value, label, tag_type, status, sort, create_by) VALUES
    ('gender', '1', '男', 'primary', 1, 1, 1),
    ('gender', '2', '女', 'danger', 1, 2, 1),
    ('gender', '0', '保密', 'info', 1, 3, 1),
    ('notice_type', '1', '系统升级', 'success', 1, 1, 1),
    ('notice_type', '2', '系统维护', 'primary', 1, 2, 1),
    ('notice_type', '3', '安全警告', 'danger', 1, 3, 1),
    ('notice_type', '4', '假期通知', 'success', 1, 4, 1),
    ('notice_type', '5', '公司新闻', 'primary', 1, 5, 1),
    ('notice_type', '99', '其他', 'info', 1, 6, 1),
    ('notice_level', 'L', '低', 'info', 1, 1, 1),
    ('notice_level', 'M', '中', 'warning', 1, 2, 1),
    ('notice_level', 'H', '高', 'danger', 1, 3, 1),
    ('common_status', '1', '正常', 'success', 1, 1, 1),
    ('common_status', '0', '停用', 'danger', 1, 2, 1),
    ('company_type', '1', '集团总部', 'danger', 1, 1, 1),
    ('company_type', '2', '分公司', 'primary', 1, 2, 1),
    ('company_type', '3', '子公司', 'success', 1, 3, 1),
    ('admin_type', '0', '普通用户', 'info', 1, 1, 1),
    ('admin_type', '1', '分公司管理员', 'success', 1, 2, 1),
    ('admin_type', '2', '集团管理员', 'warning', 1, 3, 1),
    ('admin_type', '9', '平台超管', 'danger', 1, 4, 1),
    ('data_scope', '1', '全部数据', 'danger', 1, 1, 1),
    ('data_scope', '6', '本集团全部', 'warning', 1, 2, 1),
    ('data_scope', '7', '本公司及下级公司', 'warning', 1, 3, 1),
    ('data_scope', '2', '本部门及下级部门', 'primary', 1, 4, 1),
    ('data_scope', '3', '本部门', 'primary', 1, 5, 1),
    ('data_scope', '5', '自定义部门', 'info', 1, 6, 1),
    ('data_scope', '4', '仅本人', 'info', 1, 7, 1),
    ('login_event', '1', '登录', 'primary', 1, 1, 1),
    ('login_event', '2', '登出', 'info', 1, 2, 1),
    ('login_event', '3', '刷新令牌', 'info', 1, 3, 1),
    ('login_event', '4', '切换公司', 'warning', 1, 4, 1),
    ('security_event_type', 'PERMISSION_DENIED', '无功能权限', 'warning', 1, 1, 1),
    ('security_event_type', 'DATA_SCOPE_DENIED', '越权访问数据', 'danger', 1, 2, 1),
    ('security_event_type', 'CROSS_COMPANY_ACCESS', '跨公司访问', 'warning', 1, 3, 1),
    ('security_event_type', 'TENANT_SWITCH_DENIED', '非法切换公司', 'danger', 1, 4, 1),
    ('security_event_type', 'ACCOUNT_LOCKED', '账号锁定', 'danger', 1, 5, 1),
    ('security_event_type', 'PASSWORD_CHANGED', '修改密码', 'info', 1, 6, 1),
    ('security_event_type', 'TOKEN_REVOKED', '令牌吊销', 'info', 1, 7, 1),
    ('security_event_type', 'TOKEN_REUSE', '刷新令牌重放', 'danger', 1, 8, 1),
    ('security_event_type', 'RATE_LIMITED', '触发限流', 'warning', 1, 9, 1),
    ('security_event_type', 'UPLOAD_REJECTED', '上传拦截', 'warning', 1, 10, 1),
    ('security_event_type', 'SENSITIVE_EXPORT', '敏感导出', 'warning', 1, 11, 1),
    ('risk_level', '1', '低', 'info', 1, 1, 1),
    ('risk_level', '2', '中', 'warning', 1, 2, 1),
    ('risk_level', '3', '高', 'danger', 1, 3, 1),
    ('file_scan_status', '0', '未扫描', 'info', 1, 1, 1),
    ('file_scan_status', '1', '安全', 'success', 1, 2, 1),
    ('file_scan_status', '2', '已隔离', 'danger', 1, 3, 1),
    ('file_scan_status', '9', '扫描失败', 'warning', 1, 4, 1),
    ('biz_module', 'system', '系统设置', 'primary', 1, 1, 1),
    ('biz_module', 'hrms', '人力资源', 'info', 1, 2, 1),
    ('biz_module', 'wms', '仓储管理', 'info', 1, 3, 1),
    ('biz_module', 'vehicle', '车辆管理', 'info', 1, 4, 1),
    ('biz_module', 'fuel', '油料管理', 'info', 1, 5, 1),
    ('biz_module', 'maintenance', '维修管理', 'info', 1, 6, 1),
    ('biz_module', 'report', '报表系统', 'info', 1, 7, 1),
    ('biz_module', 'print', '打印模板', 'info', 1, 8, 1),
    ('biz_module', 'workflow', '工作流', 'info', 1, 9, 1),
    ('biz_module', 'erp', 'ERP对接', 'info', 1, 10, 1);

-- ---------------------------------------------------------------
-- 6. 系统参数（平台级，集团可覆盖）
-- ---------------------------------------------------------------
INSERT INTO sys_config (config_name, config_key, config_value, remark, create_by) VALUES
    ('用户管理-账号初始密码',   'sys.user.initPassword',        'Valo@2026Init', '新增/导入用户默认密码，须满足复杂度；首次登录强制修改', 1),
    ('安全-密码最小长度',       'sys.security.pwdMinLength',    '8',   '至少包含字母+数字+特殊字符', 1),
    ('安全-密码有效期(天)',     'sys.security.pwdExpireDays',   '90',  '到期前 7 天开始提醒', 1),
    ('安全-密码历史不重复次数', 'sys.security.pwdHistory',      '3',   '', 1),
    ('安全-登录失败锁定次数',   'sys.security.loginMaxFail',    '5',   '', 1),
    ('安全-锁定时长(分钟)',     'sys.security.lockMinutes',     '30',  '', 1),
    ('上传-最大文件(MB)',       'sys.upload.maxSizeMb',         '20',  '', 1),
    ('上传-允许扩展名',         'sys.upload.allowedExt',        'jpg,jpeg,png,gif,webp,pdf,doc,docx,xls,xlsx,csv,txt,zip', '小写逗号分隔', 1);

-- ---------------------------------------------------------------
-- 7. 重置自增序列（显式 ID 插入后必须执行）
-- ---------------------------------------------------------------
DO $$
DECLARE r record;
BEGIN
    FOR r IN
        SELECT c.table_name
          FROM information_schema.columns c
         WHERE c.table_schema = 'public' AND c.column_name = 'id' AND c.is_identity = 'YES'
    LOOP
        EXECUTE format('SELECT setval(pg_get_serial_sequence(%L, ''id''), GREATEST(COALESCE((SELECT MAX(id) FROM %I), 0), 1), (SELECT COUNT(*) > 0 FROM %I))',
                       r.table_name, r.table_name, r.table_name);
    END LOOP;
END $$;

COMMIT;
