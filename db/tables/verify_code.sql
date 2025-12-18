-- 创建验证码表（字段：code_id、user_id、code、create_time、expire_time）

-- 验证码表：存储用户修改信息时的验证码，设置5分钟有效期
CREATE TABLE IF NOT EXISTS verify_code (
    code_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '验证码ID',
    user_id VARCHAR(20) NOT NULL COMMENT '用户ID（关联user表）',
    code VARCHAR(10) NOT NULL COMMENT '6位数字验证码',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '生成时间',
    expire_time DATETIME NOT NULL COMMENT '过期时间（生成时间+5分钟）',
    is_used TINYINT NOT NULL DEFAULT 0 COMMENT '是否已使用（0：未使用/1：已使用）',
    FOREIGN KEY (user_id) REFERENCES `user`(user_id) ON DELETE CASCADE COMMENT '用户删除时同步删除验证码',
    UNIQUE KEY uk_user_code (user_id, code) COMMENT '同一用户的验证码唯一'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户验证码表';

-- 索引：按用户ID+未使用+有效期查询（高频场景：验证验证码是否有效）
CREATE INDEX idx_verify_code_user_status ON verify_code(user_id, is_used, expire_time);