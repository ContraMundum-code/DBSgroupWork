#GroupWork/app.py
import os
from flask import Flask, jsonify, render_template, send_from_directory
from flask_jwt_extended import JWTManager
from db.db_connection import db
from api.student import student_bp
from api.teacher import teacher_bp
from api.admin import admin_bp
from api.auth import auth_bp
from urllib.parse import quote
from flask_cors import CORS

app = Flask(__name__)


CORS(app)  # 允许所有路径的跨域请求

# =====================
# 基本配置
# =====================
password = "526819wysycyA@"
encoded_password = quote(password)
app.config['SECRET_KEY'] = 'dev'
app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://root:{encoded_password}@127.0.0.1:3306/phd_scholarship_system"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

#网站名称
app.config['SITE_NAME'] = '北京大学信息管理系博士生岗位奖学金管理系统'

# JWT配置
app.config['JWT_SECRET_KEY'] = 'your-super-secret-key-change-this-in-production'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = 86400
app.config['JWT_TOKEN_LOCATION'] = ['headers']
app.config['JWT_HEADER_NAME'] = 'Authorization'
app.config['JWT_HEADER_TYPE'] = 'Bearer'

# 初始化数据库
db.init_app(app)

# 初始化 JWT
jwt = JWTManager(app)

# JWT 错误回调
@jwt.unauthorized_loader
def missing_token_callback(error_string):
    return jsonify({'success': False, 'error': '缺少访问令牌', 'code': 'MISSING_TOKEN'}), 401

@jwt.invalid_token_loader
def invalid_token_callback(error_string):
    return jsonify({'success': False, 'error': '无效的令牌', 'code': 'INVALID_TOKEN'}), 422

@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({'success': False, 'error': '令牌已过期', 'code': 'TOKEN_EXPIRED'}), 401

# 注册蓝图
app.register_blueprint(student_bp, url_prefix='/api/student')
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(teacher_bp, url_prefix='/api/teacher')
app.register_blueprint(admin_bp, url_prefix='/api/admin')

# =====================
# 页面路由
# =====================

# 根页面和注册页面
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register/student')
def register_student():
    return render_template('register_student.html')

@app.route('/register/teacher')
def register_teacher():
    return render_template('register_teacher.html')

# 学生端页面
@app.route('/student/dashboard')
def student_dashboard():
    return render_template('student/dashboard.html')

@app.route('/student/positions')
def student_positions():
    return render_template('student/positions.html')

@app.route('/student/position-detail')
def student_position_detail():
    return render_template('student/position-detail.html')

@app.route('/student/applications')
def student_applications():
    return render_template('student/applications.html')

@app.route('/student/profile')
def student_profile():
    return render_template('student/profile.html')

@app.route('/student/scholarships')
def student_scholarships():
    return render_template('student/scholarships.html')

@app.route('/student/workload')
def student_workload():
    return render_template('student/workload.html')

@app.route('/student/application-detail')
def student_application_detail():
    return render_template('student/application-detail.html')

# 教师端页面
@app.route('/teacher/dashboard')
def teacher_dashboard():
    return render_template('teacher/dashboard.html')

@app.route('/teacher/positions')
def teacher_positions():
    return render_template('teacher/positions.html')

@app.route('/teacher/position-detail')
def teacher_position_detail():
    return render_template('teacher/position-detail.html')

@app.route('/teacher/applications')
def teacher_applications():
    return render_template('teacher/applications.html')

@app.route('/teacher/application-detail')
def teacher_application_detail():
    return render_template('teacher/application-detail.html')

@app.route('/teacher/publish')
def teacher_publish():
    return render_template('teacher/publish.html')

@app.route('/teacher/workload-review')
def teacher_workload_review():
    return render_template('teacher/workload-review.html')

@app.route('/teacher/workload-detail')
def teacher_workload_detail():
    return render_template('teacher/workload-detail.html')

@app.route('/teacher/history')
def teacher_history():
    return render_template('teacher/history.html')

@app.route('/teacher/profile')
def teacher_profile():
    return render_template('teacher/profile.html')

# 管理员端页面
@app.route('/admin/dashboard')
def admin_dashboard():
    return render_template('admin/dashboard.html')

@app.route('/admin/user-management')
def admin_user_management():
    return render_template('admin/user-management.html')

@app.route('/admin/position-management')
def admin_position_management():
    return render_template('admin/position-management.html')

@app.route('/admin/scholarship-management')
def admin_scholarship_management():
    return render_template('admin/scholarship-management.html')

@app.route('/admin/system-config')
def admin_system_config():
    return render_template('admin/system-config.html')

# =====================
# 静态文件服务（上传的文件）
# =====================
# 配置上传文件夹路径
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    """提供上传文件的访问服务"""
    # 从uploads目录提供文件
    return send_from_directory(UPLOAD_FOLDER, filename)


if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)