-- 创建登录日志表（字段：log_id、user_id、login_time、device、ip_address、operation_type）

-- 登录日志表：记录用户登录行为、设备、IP，用于安全审计和异地登录判断
CREATE TABLE IF NOT EXISTS login_log (
    log_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '日志ID',
    user_id VARCHAR(20) NOT NULL COMMENT '用户ID（关联user表）',
    login_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '登录时间',
    device VARCHAR(100) NOT NULL COMMENT '登录设备（如iPhone 15/Windows Chrome）',
    ip_address VARCHAR(50) NOT NULL COMMENT '登录IP地址',
    operation_type VARCHAR(20) NOT NULL COMMENT '操作类型（login：登录/update_user_info：更新信息）',
    location VARCHAR(50) DEFAULT '' COMMENT 'IP归属地（如北京海淀）',
    FOREIGN KEY (user_id) REFERENCES `user`(user_id) ON DELETE CASCADE COMMENT '用户删除时同步删除日志'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户登录日志表';

-- 索引：按用户ID+登录时间查询（高频场景：查看某用户近30天日志）
CREATE INDEX idx_login_log_user_time ON login_log(user_id, login_time);