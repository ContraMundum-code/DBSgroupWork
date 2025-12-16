# GroupWork/api/student.py
from flask import Blueprint, request, jsonify
from flask_restx import Api, Resource, fields
from db.models import db, Student
from datetime import datetime

# 创建学生相关接口蓝图
student_bp = Blueprint('student_bp', __name__)

# 初始化API文档配置
api = Api(
    student_bp,
    version='1.0',
    title='学生信息管理API',
    description='提供学生信息的创建、查询、更新、删除等操作接口',
    doc='/docs/'  # 文档访问路径：/api/student/docs
)

# 定义命名空间，用于接口分组
ns = api.namespace('students', description='学生信息相关操作')

# 定义学生数据模型（用于参数说明和文档生成）
student_model = api.model('Student', {
    'student_id': fields.String(required=True, description='学生唯一标识（如学号）'),
    'name': fields.String(required=True, description='学生姓名'),
    'gender': fields.String(enum=['M', 'F'], required=True, description='性别（M：男，F：女）'),
    'enrollment_year': fields.Integer(description='入学年份，默认当前年份'),
    'major': fields.String(description='专业'),
    'archive_transferred': fields.Boolean(description='档案是否已转移'),
    'is_full_time': fields.Boolean(description='是否为全日制学生'),
    'has_salary': fields.Boolean(description='是否有薪资'),
    'is_delayed': fields.Boolean(description='是否延期'),
    'supervisor_id': fields.String(description='导师ID'),
    'student_status': fields.String(enum=['在读', '休学', '退学', '毕业'], description='学生状态'),
    'current_gpa': fields.Float(description='当前GPA')
})


@student_bp.route('/ping')
def ping():
    """API连通性测试"""
    return "student API ok"


@ns.route('/create')
class StudentCreate(Resource):
    """创建学生信息"""
    @api.doc(description='新增学生信息，需提供学生ID、姓名、性别等必填字段')
    @api.expect(student_model)
    def post(self):
        data = request.json
        if not data:
            return jsonify({'status': 'fail', 'message': '请求体不能为空'}), 400

        student_id = data.get('student_id')
        name = data.get('name')
        gender = data.get('gender')
        enrollment_year = data.get('enrollment_year') or datetime.utcnow().year

        if not all([student_id, name, gender]):
            return jsonify({'status': 'fail', 'message': '缺少必要字段：student_id/name/gender'}), 400

        if Student.query.filter_by(student_id=student_id).first():
            return jsonify({'status': 'fail', 'message': '学生已存在'}), 400

        student = Student()
        student.student_id = student_id
        student.user_id = student_id
        student.name = name

        try:
            student.enrollment_year = int(enrollment_year)
        except (TypeError, ValueError):
            return jsonify({'status': 'fail', 'message': 'enrollment_year 必须为整数'}), 400

        if gender not in ('M', 'F'):
            return jsonify({'status': 'fail', 'message': 'gender 必须为 "M" 或 "F"'}), 400
        student.gender = gender

        db.session.add(student)
        db.session.commit()
        return jsonify({'status': 'success', 'message': '学生信息创建成功'})


@ns.route('/<student_id>')
@api.doc(params={'student_id': '学生唯一标识（学号）'})
class StudentDetail(Resource):
    """查询/更新/删除单个学生信息"""
    @api.doc(description='根据学生ID查询详细信息')
    def get(self, student_id):
        student = Student.query.filter_by(student_id=student_id).first()
        if not student:
            return jsonify({'status': 'fail', 'message': '学生不存在'}), 404

        student_data = {
            'student_id': student.student_id,
            'name': student.name,
            'gender': student.gender,
            'enrollment_year': student.enrollment_year,
            'major': student.major,
            'archive_transferred': student.archive_transferred,
            'is_full_time': student.is_full_time,
            'has_salary': student.has_salary,
            'is_delayed': student.is_delayed,
            'supervisor_id': student.supervisor_id,
            'student_status': student.student_status,
            'current_gpa': student.current_gpa
        }
        return jsonify({'status': 'success', 'student': student_data})

    @api.doc(description='根据学生ID更新信息，支持部分字段修改')
    @api.expect(student_model)
    def put(self, student_id):
        student = Student.query.filter_by(student_id=student_id).first()
        if not student:
            return jsonify({'status': 'fail', 'message': '学生不存在'}), 404

        data = request.json
        if not data:
            return jsonify({'status': 'fail', 'message': '请求体不能为空'}), 400

        allowed_fields = [
            'name', 'gender', 'enrollment_year', 'major', 'archive_transferred',
            'is_full_time', 'has_salary', 'is_delayed', 'supervisor_id',
            'student_status', 'current_gpa'
        ]

        for field in allowed_fields:
            if field in data:
                value = data[field]
                if field == 'gender' and value not in ('M', 'F'):
                    return jsonify({'status': 'fail', 'message': 'gender 必须为 "M" 或 "F"'}), 400
                if field == 'enrollment_year':
                    try:
                        value = int(value)
                    except (TypeError, ValueError):
                        return jsonify({'status': 'fail', 'message': 'enrollment_year 必须为整数'}), 400
                setattr(student, field, value)

        db.session.commit()
        return jsonify({'status': 'success', 'message': '学生信息更新成功'})

    @api.doc(description='根据学生ID删除信息')
    def delete(self, student_id):
        student = Student.query.filter_by(student_id=student_id).first()
        if not student:
            return jsonify({'status': 'fail', 'message': '学生不存在'}), 404

        db.session.delete(student)
        db.session.commit()
        return jsonify({'status': 'success', 'message': '学生已删除'})


@ns.route('/list')
class StudentList(Resource):
    """获取所有学生列表"""
    @api.doc(description='查询系统中所有学生的基本信息列表')
    def get(self):
        students = Student.query.all()
        student_list = []
        for student in students:
            student_list.append({
                'student_id': student.student_id,
                'name': student.name,
                'gender': student.gender,
                'enrollment_year': student.enrollment_year,
                'major': student.major,
                'student_status': student.student_status
            })
        return jsonify({'status': 'success', 'students': student_list})