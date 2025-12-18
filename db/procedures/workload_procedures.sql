-- workload_procedures.sql

-- 1. 审核工作量记录
CREATE PROCEDURE proc_review_workload(
    IN p_workload_ids JSON, -- 工作量记录ID列表（JSON数组）
    IN p_status ENUM('approved', 'rejected', 'abnormal'), -- 审核状态
    IN p_reviewer_id VARCHAR(20), -- 审核人（岗位负责人ID）
    IN p_evaluation TEXT, -- 评价/异常说明
    OUT p_result JSON
)
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = JSON_OBJECT('code', 500, 'msg', '审核失败：系统异常');
    END;
    
    START TRANSACTION;
    -- 更新工作量状态
    UPDATE workloads
    SET review_status = p_status,
        reviewer_id = p_reviewer_id,
        review_time = NOW(),
        evaluation = p_evaluation
    WHERE JSON_CONTAINS(p_workload_ids, CAST(id AS JSON), '$');
    
    -- 记录操作日志
    INSERT INTO operation_log (user_id, op_type, op_content)
    VALUES (p_reviewer_id, 'review_workload', 
            CONCAT('审核', JSON_LENGTH(p_workload_ids), '条工作量记录：', p_status));
    COMMIT;
    SET p_result = JSON_OBJECT('code', 0, 'msg', '工作量审核完成');
END //