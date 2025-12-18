-- position_procedures.sql

-- 1. 发布/编辑岗位岗位
CREATE PROCEDURE proc_publish_position(
    IN p_title VARCHAR(100),
    IN p_department VARCHAR(50),
    IN p_type ENUM('助教', '助研'), -- 岗位类型
    IN p_requirements TEXT, -- 岗位要求
    IN p_vacancy INT, -- 需求人数
    IN p_salary DECIMAL(10,2), -- 津贴
    IN p_deadline DATE, -- 截止时间
    IN p_publisher_id VARCHAR(20), -- 发布人（岗位负责人ID）
    OUT p_result JSON
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = JSON_OBJECT('code', 500, 'msg', '发布岗位岗位失败：系统异常');
    END;
    
    START TRANSACTION;
    -- 插入岗位记录
    INSERT INTO positions (
        title, department, type, requirements, vacancy, remaining, 
        salary, deadline, status, publisher_id, created_at
    ) VALUES (
        p_title, p_department, p_type, p_requirements, p_vacancy, p_vacancy,
        p_salary, p_deadline, 'open', p_publisher_id, NOW()
    );
    -- 记录操作日志
    INSERT INTO operation_log (user_id, op_type, op_content)
    VALUES (p_publisher_id, 'publish_position', CONCAT('发布岗位：', p_title));
    COMMIT;
    SET p_result = JSON_OBJECT('code', 0, 'msg', '岗位发布成功');
END //

-- 2. 审核岗位申请（批量操作）
CREATE PROCEDURE proc_review_applications(
    IN p_application_ids JSON, -- 申请ID列表（JSON数组）
    IN p_status ENUM('approved', 'rejected'), -- 审核结果
    IN p_reviewer_id VARCHAR(20), -- 审核人（岗位负责人ID）
    IN p_notes TEXT, -- 审核备注（可选）
    OUT p_result JSON
)
BEGIN
    DECLARE v_count INT;
    DECLARE v_position_id INT;
    DECLARE v_remaining INT;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = JSON_OBJECT('code', 500, 'msg', '审核失败：系统异常');
    END;
    
    START TRANSACTION;
    -- 解析JSON数组ID列表并更新状态
    UPDATE position_applications
    SET status = p_status, 
        reviewer_id = p_reviewer_id,
        review_time = NOW(),
        review_notes = p_notes
    WHERE JSON_CONTAINS(p_application_ids, CAST(id AS JSON), '$');
    
    -- 若通过，更新岗位剩余名额
    IF p_status = 'approved' THEN
        -- 获取所有通过申请对应的岗位ID
        SELECT position_id INTO v_position_id 
        FROM position_applications 
        WHERE JSON_CONTAINS(p_application_ids, CAST(id AS JSON), '$')
        LIMIT 1;
        
        -- 减少剩余名额（需保证原子性）
        SELECT remaining INTO v_remaining FROM positions WHERE id = v_position_id;
        IF v_remaining <= 0 THEN
            SET p_result = JSON_OBJECT('code', 100, 'msg', '岗位名额已用尽');
            ROLLBACK;
            LEAVE;
        END IF;
        UPDATE positions 
        SET remaining = remaining - JSON_LENGTH(p_application_ids)
        WHERE id = v_position_id;
    END IF;
    
    -- 记录操作日志
    INSERT INTO operation_log (user_id, op_type, op_content)
    VALUES (p_reviewer_id, 'review_application', 
            CONCAT('审核', JSON_LENGTH(p_application_ids), '条申请：', p_status));
    COMMIT;
    SET p_result = JSON_OBJECT('code', 0, 'msg', '审核完成');
END //

-- 3. 管理员下架岗位
CREATE PROCEDURE proc_take_down_position(
    IN p_position_id INT,
    IN p_admin_id VARCHAR(20), -- 管理员ID
    IN p_reason TEXT, -- 下架原因
    OUT p_result JSON
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = JSON_OBJECT('code', 500, 'msg', '下架失败：系统异常');
    END;
    
    START TRANSACTION;
    UPDATE positions 
    SET status = 'closed', is_deleted = 1, updated_at = NOW()
    WHERE id = p_position_id;
    
    INSERT INTO operation_log (user_id, op_type, op_content)
    VALUES (p_admin_id, 'take_down_position', 
            CONCAT('下架岗位ID：', p_position_id, '，原因：', p_reason));
    COMMIT;
    SET p_result = JSON_OBJECT('code', 0, 'msg', '岗位已下架');
END //