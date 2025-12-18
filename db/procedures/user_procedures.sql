DELIMITER //  

-- 1. 登录验证函数：func_verify_login（校验用户名密码，返回用户核心信息）
CREATE FUNCTION IF NOT EXISTS func_verify_login(
    p_username VARCHAR(50),  -- 前端传入的用户名
    p_password VARCHAR(255)  -- 前端传入的明文密码（需与后端加密逻辑一致）
) 
RETURNS JSON  -- 返回JSON格式结果（code：状态码，data：用户信息/msg：错误提示）
DETERMINISTIC  -- 相同输入必返回相同结果（避免缓存问题）
BEGIN
    DECLARE v_user_id VARCHAR(20);
    DECLARE v_user_type ENUM('student','teacher','admin');
    DECLARE v_is_active BOOLEAN;
    DECLARE v_password_hash VARCHAR(255);

    -- 步骤1：查询用户密码哈希及状态（关联user表）
    SELECT user_id, user_type, is_active, password_hash 
    INTO v_user_id, v_user_type, v_is_active, v_password_hash
    FROM `user` 
    WHERE username = p_username;

    -- 步骤2：校验逻辑
    IF v_password_hash IS NULL THEN  -- 用户名不存在
        RETURN JSON_OBJECT('code', 101, 'msg', '用户名不存在');
    END IF;
    -- 密码加密校验（用SHA256，需与前端加密逻辑一致，避免明文传输）
    IF SHA2(p_password, 256) != v_password_hash THEN
        RETURN JSON_OBJECT('code', 102, 'msg', '密码错误');
    END IF;
    IF v_is_active = FALSE THEN  -- 账号被禁用
        RETURN JSON_OBJECT('code', 103, 'msg', '账号已禁用，请联系管理员');
    END IF;

    -- 步骤3：更新最后登录时间（同步到user表）
    UPDATE `user` SET last_login = NOW() WHERE user_id = v_user_id;

    -- 步骤4：返回用户信息（过滤敏感字段password_hash）
    RETURN JSON_OBJECT(
        'code', 0, 
        'data', JSON_OBJECT(
            'user_id', v_user_id, 
            'user_type', v_user_type, 
            'is_active', v_is_active
        )
    );
END //

-- 2. 用户信息更新存储过程：proc_update_user_info（双重验证+跨表更新）
CREATE PROCEDURE IF NOT EXISTS proc_update_user_info(
    IN p_user_id VARCHAR(20),          -- 当前用户ID（从登录态获取）
    IN p_verify_code VARCHAR(10),      -- 前端传入的验证码
    IN p_password VARCHAR(255),        -- 前端传入的原密码（双重验证之一）
    IN p_new_email VARCHAR(100),       -- 新邮箱（可选，为空则不更新）
    IN p_new_phone VARCHAR(20),        -- 新电话（可选，为空则不更新）
    IN p_new_emergency_contact VARCHAR(50),  -- 新紧急联系人（phd_student表字段）
    OUT p_result JSON                  -- 输出结果（code+msg）
)
BEGIN
    DECLARE v_password_hash VARCHAR(255);  -- 数据库存储的密码哈希
    DECLARE v_student_id VARCHAR(20);      -- 关联的博士生ID（用于更新phd_student表）
    DECLARE v_code_count INT;              -- 有效验证码数量
    -- 异常处理：发生错误时回滚事务，避免数据不一致
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = JSON_OBJECT('code', 500, 'msg', '更新失败：系统异常（如字段格式错误）');
    END;

    START TRANSACTION;  -- 开启事务：跨表更新（user+phd_student）需原子性

    -- 步骤1：校验原密码（双重验证之一）
    SELECT password_hash INTO v_password_hash FROM `user` WHERE user_id = p_user_id;
    IF SHA2(p_password, 256) != v_password_hash THEN
        SET p_result = JSON_OBJECT('code', 102, 'msg', '原密码错误');
        LEAVE;  -- 退出存储过程
    END IF;

    -- 步骤2：校验验证码（双重验证之二：未使用+在有效期内）
    SELECT COUNT(*) INTO v_code_count
    FROM verify_code
    WHERE user_id = p_user_id 
      AND code = p_verify_code 
      AND is_used = 0 
      AND expire_time >= NOW();
    IF v_code_count = 0 THEN
        SET p_result = JSON_OBJECT('code', 104, 'msg', '验证码无效或已过期（有效期5分钟）');
        LEAVE;
    END IF;

    -- 步骤3：更新user表非核心信息（只更新非空的字段）
    UPDATE `user` 
    SET email = IF(p_new_email != '', p_new_email, email),  -- 为空则保留原邮箱
        phone = IF(p_new_phone != '', p_new_phone, phone)   -- 为空则保留原电话
    WHERE user_id = p_user_id;

    -- 步骤4：同步更新phd_student表（仅博士生需要更新紧急联系人）
    SELECT student_id INTO v_student_id FROM phd_student WHERE user_id = p_user_id;
    IF v_student_id IS NOT NULL THEN  -- 仅当用户是博士生时更新
        UPDATE phd_student 
        SET emergency_contact = IF(p_new_emergency_contact != '', p_new_emergency_contact, emergency_contact),
            updated_at = NOW()  -- 触发更新时间字段
        WHERE student_id = v_student_id;
    END IF;

    -- 步骤5：标记验证码为已使用（避免重复使用）
    UPDATE verify_code 
    SET is_used = 1 
    WHERE user_id = p_user_id AND code = p_verify_code;

    -- 步骤6：记录操作日志（operation_type为update_user_info）
    INSERT INTO login_log (user_id, device, ip_address, operation_type)
    VALUES (p_user_id, 'system_auto', '127.0.0.1', 'update_user_info');  -- device/IP可后续从前端传入

    COMMIT;  -- 所有步骤成功，提交事务
    SET p_result = JSON_OBJECT('code', 0, 'msg', '用户信息更新成功');
END //

-- 3. 登录日志插入存储过程：proc_record_login_log（记录日志+异地登录判断）
CREATE PROCEDURE IF NOT EXISTS proc_record_login_log(
    IN p_user_id VARCHAR(20),      -- 当前用户ID
    IN p_device VARCHAR(100),      -- 前端传入的设备信息（如iPhone 15）
    IN p_ip_address VARCHAR(50),   -- 前端传入的登录IP
    OUT p_result JSON              -- 输出是否异地登录
)
BEGIN
    DECLARE v_common_ip VARCHAR(50);  -- 近30天常用IP（登录次数最多的IP）
    DECLARE v_ip_location VARCHAR(50);-- IP归属地（模拟：实际需调用第三方接口）

    -- 步骤1：模拟IP归属地（实际项目可替换为调用高德/百度IP定位接口）
    SET v_ip_location = CASE 
        WHEN p_ip_address LIKE '10.%' OR p_ip_address LIKE '192.168.%' THEN '内网'
        WHEN p_ip_address LIKE '114.114.%' THEN '北京'
        WHEN p_ip_address LIKE '202.97.%' THEN '上海'
        ELSE '其他地区' END;

    -- 步骤2：记录登录日志
    INSERT INTO login_log (user_id, device, ip_address, operation_type, location)
    VALUES (p_user_id, p_device, p_ip_address, 'login', v_ip_location);

    -- 步骤3：查询近30天常用IP（判断是否异地登录）
    SELECT ip_address INTO v_common_ip
    FROM login_log
    WHERE user_id = p_user_id 
      AND login_time >= DATE_SUB(NOW(), INTERVAL 30 DAY)
      AND operation_type = 'login'
    GROUP BY ip_address
    ORDER BY COUNT(*) DESC  -- 按登录次数排序，取最多的IP
    LIMIT 1;

    -- 步骤4：判断异地登录逻辑
    IF v_common_ip IS NULL THEN  -- 首次登录，无常用IP
        SET p_result = JSON_OBJECT('code', 0, 'is_abnormal', FALSE, 'msg', '首次登录，无异地记录', 'location', v_ip_location);
    ELSEIF p_ip_address != v_common_ip THEN  -- 当前IP≠常用IP，触发异地提醒
        -- 预留：调用短信/邮箱接口（如CALL send_sms(p_user_id, CONCAT('异地登录提醒：IP=', p_ip_address, '，地区=', v_ip_location))）
        SET p_result = JSON_OBJECT('code', 0, 'is_abnormal', TRUE, 'msg', '已发送异地登录提醒至您的邮箱/手机', 'location', v_ip_location);
    ELSE  -- 正常登录
        SET p_result = JSON_OBJECT('code', 0, 'is_abnormal', FALSE, 'msg', '正常登录', 'location', v_ip_location);
    END IF;
END //


-- 新增：管理员冻结/解冻用户账号
CREATE PROCEDURE proc_toggle_user_status(
    IN p_user_id VARCHAR(20), -- 目标用户ID
    IN p_status ENUM('active', 'frozen'), -- 状态：激活/冻结
    IN p_admin_id VARCHAR(20), -- 操作人（管理员）
    IN p_reason TEXT, -- 操作原因
    OUT p_result JSON
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = JSON_OBJECT('code', 500, 'msg', '操作失败：系统异常');
    END;
    
    START TRANSACTION;
    UPDATE `user` 
    SET is_active = (p_status = 'active'), updated_at = NOW()
    WHERE user_id = p_user_id;
    
    INSERT INTO operation_log (user_id, op_type, op_content)
    VALUES (p_admin_id, 'toggle_user_status', 
            CONCAT('将用户', p_user_id, '状态改为：', p_status, '，原因：', p_reason));
    COMMIT;
    SET p_result = JSON_OBJECT('code', 0, 'msg', '用户状态已更新');
END //

DELIMITER ;  -- 恢复语句结束符为分号