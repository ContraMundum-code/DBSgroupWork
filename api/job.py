# GroupWork/api/job.py
from flask import Blueprint, request, jsonify
from db.models import db, Job
from datetime import datetime

job_bp = Blueprint('job_bp', __name__)




# -------------------------
# 获取岗位列表，测试成功!
# -------------------------
@job_bp.route('/list', methods=['GET'])
def list_jobs():
    # 仅获取已发布岗位
    jobs = Job.query.filter_by(publish_status='已发布').all()
    job_list = []
    for job in jobs:
        job_list.append({
            'position_id': job.position_id,
            'position_name': job.position_name,
            'position_type': job.position_type,
            'publish_status': job.publish_status,
            'academic_year': job.academic_year,
            'required_count': job.required_count,
            'salary_amount': job.salary_amount
        })
    return jsonify({'status': 'success', 'jobs': job_list})


# -------------------------
# 获取单个岗位，测试成功！
# -------------------------
@job_bp.route('/<position_id>', methods=['GET'])
def get_job(position_id):
    job = Job.query.filter_by(position_id=position_id).first()
    if not job:
        return jsonify({'status': 'fail', 'message': '岗位不存在'}), 404

    job_data = {
        'position_id': job.position_id,
        'position_name': job.position_name,
        'position_type': job.position_type,
        'publish_status': job.publish_status,
        'academic_year': job.academic_year,
        'required_count': job.required_count,
        'salary_amount': job.salary_amount,
        'description': getattr(job, 'description', '')  # 如果有描述字段
    }
    return jsonify({'status': 'success', 'job': job_data})

# -------------------------
# 创建岗位（检查发布者teacher_id），测试成功！  
# -------------------------
from flask_login import current_user, login_required

@job_bp.route('/create', methods=['POST'])
@login_required
def create_job():
    data = request.json
    if not data:
        return jsonify({'status': 'fail', 'message': '请求体不能为空'}), 400

    teacher_id = current_user.teacher_id  # 从登录用户获取发布者ID
#这里可以加一个检查：如果不是教师工号格式/获取失败（没有这个字段），不允许发布岗位
    job = Job()
    job.position_id = data['position_id']
    job.position_name = data['position_name']
    job.position_type = data['position_type']
    job.publisher_id = teacher_id  # 安全赋值，不让前端传
    job.publish_status = data.get('publish_status', '草稿')
    job.academic_year = data['academic_year']
    job.required_count = data['required_count']
    job.salary_amount = data.get('salary_amount')
    job.description = data.get('description', "暂无描述")
    job.workload_requirement = data.get('workload_requirement')
    job.requirements = data.get('requirements', "暂无要求")
    job.contact_info = data.get('contact_info')
    job.publish_time = datetime.now()

    db.session.add(job)
    db.session.commit()
    return jsonify({'status': 'success', 'message': '岗位创建成功'})


# -------------------------
# 更新岗位，测试成功！
# -------------------------
@job_bp.route('/<position_id>', methods=['PUT'])
def update_job(position_id):
    job = Job.query.filter_by(position_id=position_id).first()
    if not job:
        return jsonify({'status': 'fail', 'message': '岗位不存在'}), 404

    data = request.json
    if not data:
        return jsonify({'status': 'fail', 'message': '请求体不能为空'}), 400

    allowed_fields = [
        'position_name', 'position_type', 'publish_status',
        'academic_year', 'required_count', 'salary_amount', 'description'
    ]

    for field in allowed_fields:
        if field in data:
            setattr(job, field, data[field])

    db.session.commit()
    return jsonify({'status': 'success', 'message': '岗位更新成功'})


# -------------------------
# 删除岗位，测试成功！
# -------------------------
@job_bp.route('/<position_id>', methods=['DELETE'])
def delete_job(position_id):
    job = Job.query.filter_by(position_id=position_id).first()
    if not job:
        return jsonify({'status': 'fail', 'message': '岗位不存在'}), 404

    db.session.delete(job)
    db.session.commit()
    return jsonify({'status': 'success', 'message': '岗位已删除'})
