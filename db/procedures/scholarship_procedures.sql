-- scholarship_procedures.sql

-- 1. 配置奖学金规则
CREATE PROCEDURE proc_config_scholarship(
    IN p_name VARCHAR(100), -- 奖学金名称
    IN p_amount DECIMAL(10,2), -- 金额
    IN p_requirements TEXT, -- 申请条件
    IN p_quota INT, -- 名额
    IN p_deadline DATE, -- 申请截止时间
    IN p_admin_id VARCHAR(20), -- 配置人（管理员）
    OUT p_result JSON
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = JSON_OBJECT('code', 500, 'msg', '配置失败：系统异常');
    END;
    
    START TRANSACTION;
    INSERT INTO scholarships (
        name, amount, requirements, quota, deadline, status, created_by
    ) VALUES (
        p_name, p_amount, p_requirements, p_quota, p_deadline, 'open', p_admin_id
    );
    
    INSERT INTO operation_log (user_id, op_type, op_content)
    VALUES (p_admin_id, 'config_scholarship', CONCAT('配置奖学金：', p_name));
    COMMIT;
    SET p_result = JSON_OBJECT('code', 0, 'msg', '奖学金配置成功');
END //

-- 2. 发放奖学金（记录发放状态）
CREATE PROCEDURE proc_issue_scholarship(
    IN p_application_id INT, -- 奖学金申请ID
    IN p_amount DECIMAL(10,2), -- 实际发放金额
    IN p_issue_date DATE, -- 发放日期
    IN p_admin_id VARCHAR(20), -- 操作人（管理员）
    OUT p_result JSON
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = JSON_OBJECT('code', 500, 'msg', '发放失败：系统异常');
    END;
    
    START TRANSACTION;
    -- 更新申请状态为“已发放”
    UPDATE scholarship_applications
    SET status = 'issued',
        actual_amount = p_amount,
        issue_date = p_issue_date
    WHERE id = p_application_id;
    
    -- 记录发放记录
    INSERT INTO scholarship_issues (
        application_id, amount, issue_date, operator_id
    ) VALUES (p_application_id, p_amount, p_issue_date, p_admin_id);
    
    INSERT INTO operation_log (user_id, op_type, op_content)
    VALUES (p_admin_id, 'issue_scholarship', 
            CONCAT('发放奖学金（申请ID：', p_application_id, '），金额：', p_amount));
    COMMIT;
    SET p_result = JSON_OBJECT('code', 0, 'msg', '奖学金发放记录已更新');
END //