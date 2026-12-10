--
-- ValoSync · 90 开发演示数据（只在 valosync_dev 执行；stag/prod 禁止执行）
--
-- 组织结构：
--   ValoSync 集团 (group 1)
--   └── 集团总部 HQ (company 1)
--       ├── 分公司A  A  (company 2)
--       │   └── A-下属子公司 A1 (company 4)     ← 用来演示“本公司及下级公司”
--       └── 分公司B  B  (company 3)
--
-- 演示账号（密码统一 Valo@123456，仅开发库）：
--   grp_admin   集团管理员     看全集团
--   a_admin     分公司A管理员  看 A + A1，看不到 B
--   a_manager   A 运输部主管   看 A 运输部及下级部门
--   a_user      A 普通员工     只看自己
--   b_admin     分公司B管理员  只看 B
--   b_user      B 普通员工
--   multi_user  主属 A，兼职 B（X-Company-ID 可在 A/B 之间切换）
--

\set ON_ERROR_STOP on

DO $$
BEGIN
    IF current_database() <> 'valosync_dev' THEN
        RAISE EXCEPTION '90_seed_dev_demo.sql 只能在 valosync_dev 执行，当前库：%', current_database();
    END IF;
END $$;

BEGIN;

-- 公司
INSERT INTO sys_company (id, group_id, parent_id, tree_path, level, code, name, short_name, company_type, status, sort, create_by) VALUES
    (2, 1, 1, '0,1',   2, 'A',  '分公司A',      'A',  2, 1, 2, 1),
    (3, 1, 1, '0,1',   2, 'B',  '分公司B',      'B',  2, 1, 3, 1),
    (4, 1, 2, '0,1,2', 3, 'A1', 'A-下属子公司', 'A1', 3, 1, 1, 1);

-- 部门（ID 段：A=10x，B=20x，A1=30x）
INSERT INTO sys_dept (id, group_id, company_id, name, code, parent_id, tree_path, level, sort, status, create_by) VALUES
    (101, 1, 2, '分公司A',     'A',         0,   '0',       1, 1, 1, 1),
    (102, 1, 2, '运输部',      'A-TRANS',   101, '0,101',   2, 1, 1, 1),
    (103, 1, 2, '运输一队',    'A-TRANS-1', 102, '0,101,102', 3, 1, 1, 1),
    (104, 1, 2, '财务部',      'A-FIN',     101, '0,101',   2, 2, 1, 1),
    (201, 1, 3, '分公司B',     'B',         0,   '0',       1, 1, 1, 1),
    (202, 1, 3, '运输部',      'B-TRANS',   201, '0,201',   2, 1, 1, 1),
    (301, 1, 4, 'A-下属子公司', 'A1',        0,   '0',       1, 1, 1, 1);

-- 岗位（集团通用）
INSERT INTO sys_post (id, group_id, company_id, code, name, sort, create_by) VALUES
    (1, 1, NULL, 'GM',      '总经理',   1, 1),
    (2, 1, NULL, 'MANAGER', '部门经理', 2, 1),
    (3, 1, NULL, 'DRIVER',  '驾驶员',   3, 1),
    (4, 1, NULL, 'STAFF',   '职员',     4, 1);

-- 用户（密码 Valo@123456）
INSERT INTO sys_user (id, username, password, nickname, gender, mobile, status, is_superuser, is_staff, is_active,
                      group_id, company_id, dept_id, admin_type, pwd_update_time, create_by) VALUES
    (11, 'grp_admin',  'pbkdf2_sha256$1200000$6SFBTV1w3Sf8vHwUGwaaNA$E+JtJ/Y4IdTMBSAd8zBk69EN9TbIvXp/9OrLbX9NBhM=', '集团管理员',     1, '13800000011', 1, false, false, true, 1, 1, 1,   2, now(), 1),
    (21, 'a_admin',    'pbkdf2_sha256$1200000$6SFBTV1w3Sf8vHwUGwaaNA$E+JtJ/Y4IdTMBSAd8zBk69EN9TbIvXp/9OrLbX9NBhM=', 'A管理员',        1, '13800000021', 1, false, false, true, 1, 2, 101, 1, now(), 1),
    (22, 'a_manager',  'pbkdf2_sha256$1200000$6SFBTV1w3Sf8vHwUGwaaNA$E+JtJ/Y4IdTMBSAd8zBk69EN9TbIvXp/9OrLbX9NBhM=', 'A运输部主管',    1, '13800000022', 1, false, false, true, 1, 2, 102, 0, now(), 1),
    (23, 'a_user',     'pbkdf2_sha256$1200000$6SFBTV1w3Sf8vHwUGwaaNA$E+JtJ/Y4IdTMBSAd8zBk69EN9TbIvXp/9OrLbX9NBhM=', 'A驾驶员',        1, '13800000023', 1, false, false, true, 1, 2, 103, 0, now(), 1),
    (31, 'b_admin',    'pbkdf2_sha256$1200000$6SFBTV1w3Sf8vHwUGwaaNA$E+JtJ/Y4IdTMBSAd8zBk69EN9TbIvXp/9OrLbX9NBhM=', 'B管理员',        2, '13800000031', 1, false, false, true, 1, 3, 201, 1, now(), 1),
    (32, 'b_user',     'pbkdf2_sha256$1200000$6SFBTV1w3Sf8vHwUGwaaNA$E+JtJ/Y4IdTMBSAd8zBk69EN9TbIvXp/9OrLbX9NBhM=', 'B驾驶员',        1, '13800000032', 1, false, false, true, 1, 3, 202, 0, now(), 1),
    (41, 'multi_user', 'pbkdf2_sha256$1200000$6SFBTV1w3Sf8vHwUGwaaNA$E+JtJ/Y4IdTMBSAd8zBk69EN9TbIvXp/9OrLbX9NBhM=', '兼职员工(A/B)', 2, '13800000041', 1, false, false, true, 1, 2, 104, 0, now(), 1);

INSERT INTO sys_user_company (user_id, group_id, company_id, dept_id, is_primary, create_by) VALUES
    (11, 1, 1, 1,   1, 1),
    (21, 1, 2, 101, 1, 1),
    (22, 1, 2, 102, 1, 1),
    (23, 1, 2, 103, 1, 1),
    (31, 1, 3, 201, 1, 1),
    (32, 1, 3, 202, 1, 1),
    (41, 1, 2, 104, 1, 1),
    (41, 1, 3, 202, 0, 1);   -- 兼职 B 运输部

-- 角色：兼职用户在 B 只授普通员工
INSERT INTO sys_user_role (user_id, role_id, company_id) VALUES
    (11, 3, NULL),
    (21, 4, NULL),
    (22, 5, NULL),
    (23, 6, NULL),
    (31, 4, NULL),
    (32, 6, NULL),
    (41, 6, NULL);

INSERT INTO sys_user_post (user_id, post_id) VALUES
    (11, 1), (21, 1), (22, 2), (23, 3), (31, 1), (32, 3), (41, 4);

-- 预留模块演示行：A、B 各一辆车，用于验证 /api/v1/vehicle/ 的公司隔离
INSERT INTO vehicle_car (group_id, company_id, dept_id, plate_no, brand_model, vehicle_type, driver_user_id, create_by) VALUES
    (1, 2, 103, '苏A12345', '演示车型', 'truck', 23, 21),
    (1, 3, 202, '苏B67890', '演示车型', 'truck', 32, 31);

-- 集团公告 + A 公司公告
INSERT INTO sys_notice (group_id, company_id, title, content, type, level, target_type, publisher_id, publish_status, publish_time, create_by) VALUES
    (1, NULL, '平台上线通知', '<p>ValoSync 集团化平台开发环境已就绪。</p>', 1, 'M', 1, 1, 1, now(), 1),
    (1, 2,    'A公司内部通知', '<p>仅分公司A可见。</p>', 99, 'L', 1, 21, 1, now(), 21);

-- 序列重置
DO $$
DECLARE r record;
BEGIN
    FOR r IN
        SELECT c.table_name FROM information_schema.columns c
         WHERE c.table_schema = 'public' AND c.column_name = 'id' AND c.is_identity = 'YES'
    LOOP
        EXECUTE format('SELECT setval(pg_get_serial_sequence(%L, ''id''), GREATEST(COALESCE((SELECT MAX(id) FROM %I), 0), 1), (SELECT COUNT(*) > 0 FROM %I))',
                       r.table_name, r.table_name, r.table_name);
    END LOOP;
END $$;

COMMIT;
