# GroupWork/api/application.py
from flask import Blueprint, request, jsonify
from db.models import db, Application, Student, Job
from datetime import datetime

application_bp = Blueprint('application_bp', __name__)



# -------------------------
# 提交申请，测试成功！
# -------------------------
@application_bp.route('/apply', methods=['POST'])
def apply():
    data = request.json
    if not data:
        return jsonify({'status': 'fail', 'message': '请求体不能为空'}), 400

    student_id = data.get('student_id')#必需字段
    position_id = data.get('position_id')#必需字段
    personal_statement = data.get('personal_statement', '')

    if not all([student_id, position_id]):
        return jsonify({'status': 'fail', 'message': '缺少 student_id 或 position_id'}), 400

    # 检查学生是否存在
    student = Student.query.filter_by(student_id=student_id).first()
    if not student:
        return jsonify({'status': 'fail', 'message': '学生不存在'}), 404

    # 检查岗位是否存在
    job = Job.query.filter_by(position_id=position_id).first()
    if not job:
        return jsonify({'status': 'fail', 'message': '岗位不存在'}), 404

    # 检查是否已申请
    existing = Application.query.filter_by(student_id=student_id, position_id=position_id).first()
    if existing:
        return jsonify({'status': 'fail', 'message': '已申请该岗位'}), 400
    application = Application()
    application.student_id = student_id
    application.position_id = position_id
    application.personal_statement = personal_statement
    application.application_time = datetime.utcnow()
    application.application_status = '待审核'
    db.session.add(application)
    db.session.commit()
    return jsonify({'status': 'success', 'message': '申请提交成功'})


# -------------------------
# 获取学生的申请列表,测试成功！
# -------------------------
@application_bp.route('/student/<student_id>', methods=['GET'])
def get_student_applications(student_id):
    applications = Application.query.filter_by(student_id=student_id).all()
    result = []
    for app in applications:
        result.append({
            'application_id': app.application_id,
            'position_id': app.position_id,
            'application_status': app.application_status,
            'application_time': app.application_time.isoformat() if app.application_time else None,
            'personal_statement': getattr(app, 'personal_statement', '')
        })
    return jsonify({'status': 'success', 'applications': result})


# -------------------------
# 获取岗位的申请列表（教师/管理员审核用），测试成功！
# -------------------------
@application_bp.route('/job/<position_id>', methods=['GET'])
def get_job_applications(position_id):
    applications = Application.query.filter_by(position_id=position_id).all()
    result = []
    for app in applications:
        result.append({
            'application_id': app.application_id,
            'student_id': app.student_id,
            'application_status': app.application_status,
            'application_time': app.application_time.isoformat() if app.application_time else None,
            'personal_statement': getattr(app, 'personal_statement', '')
        })
    return jsonify({'status': 'success', 'applications': result})


# -------------------------
# 审核申请（已通过/已拒绝）,测试成功！
# -------------------------
@application_bp.route('/review/<application_id>', methods=['PUT'])
def review_application(application_id):
    data = request.json
    if not data:
        return jsonify({'status': 'fail', 'message': '请求体不能为空'}), 400
    status = data.get('application_status')
    if status not in ['已通过', '已拒绝']:
        return jsonify({'status': 'fail', 'message': '审核状态必须为 "已通过" 或 "已拒绝"'}), 400

    application = Application.query.filter_by(application_id=application_id).first()
    if not application:
        return jsonify({'status': 'fail', 'message': '申请不存在'}), 404

    application.application_status = status
    db.session.commit()
    return jsonify({'status': 'success', 'message': f'申请{status}'})


# -------------------------
# 撤销申请,测试成功！
# -------------------------
@application_bp.route('/cancel/<application_id>', methods=['DELETE'])
def cancel_application(application_id):
    application = Application.query.filter_by(application_id=application_id).first()
    if not application:
        return jsonify({'status': 'fail', 'message': '申请不存在'}), 404

    db.session.delete(application)
    db.session.commit()
    return jsonify({'status': 'success', 'message': '申请已撤销'})



# -------------------------
# 学生查看我的申请记录，可以筛选已通过/未通过/待审核
# -------------------------

