-- =====================
-- 管理员账号初始化脚本
-- =====================
-- 说明：此脚本用于在数据库中创建或更新管理员账号
-- 管理员用户名：admin001
-- 管理员密码：Admin@123456 (使用 bcrypt 加密)
-- 
-- 使用方法：
-- 1. 确保已安装 python-bcrypt 模块
-- 2. 运行 python database/generate_admin_hash.py 生成密码哈希
-- 3. 或者直接运行此 SQL 脚本（已包含 bcrypt 哈希值）

-- 检查并添加 admin001 用户（如果不存在）
-- 注意：密码 'Admin@123456' 的 bcrypt 哈希值需要运行 Python 脚本生成
-- 这里提供一个示例哈希（实际使用时请替换为生成的哈希）

-- 如果 admin001 用户已存在，先删除（可选）
-- DELETE FROM user WHERE username = 'admin001';

-- 插入 admin001 用户
-- 注意：以下密码哈希是示例，请使用 Python 脚本生成正确的 bcrypt 哈希
-- 运行命令：python3 database/generate_admin_hash.py Admin@123456
-- 然后将生成的哈希值替换下面的值

-- 方法1：使用 ON DUPLICATE KEY UPDATE（如果 username 有唯一索引）
INSERT INTO `user` (`username`, `password_hash`, `user_type`, `email`, `phone`, `active`, `created_at`)
VALUES ('admin001', 
        '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5j6IhJKwJ3XBy',  -- 请替换为生成的 bcrypt 哈希
        'admin', 
        'admin001@university.edu.cn', 
        '13800000001', 
        1, 
        NOW())
ON DUPLICATE KEY UPDATE
    `password_hash` = VALUES(`password_hash`),
    `user_type` = 'admin',
    `active` = 1,
    `email` = VALUES(`email`),
    `phone` = VALUES(`phone`);

-- 方法2：如果上面的方法失败，使用这个（先检查是否存在）
INSERT INTO `user` (`username`, `password_hash`, `user_type`, `email`, `phone`, `active`, `created_at`)
SELECT 'admin001', 
       '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5j6IhJKwJ3XBy',  -- 请替换为生成的 bcrypt 哈希
       'admin', 
       'admin001@university.edu.cn', 
       '13800000001', 
       1, 
       NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM `user` WHERE `username` = 'admin001'
);

-- 同时确保 'admin' 用户也是管理员类型（更新现有用户）
UPDATE `user` 
SET `user_type` = 'admin', `active` = 1
WHERE `username` = 'admin' AND (`user_type` != 'admin' OR `active` != 1);

-- 验证结果
SELECT user_id, username, user_type, email, active, created_at 
FROM `user` 
WHERE `user_type` = 'admin'
ORDER BY created_at;
