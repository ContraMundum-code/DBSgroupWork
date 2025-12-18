import os
from flask import Flask,jsonify
from flask_login import LoginManager
from flask_jwt_extended import JWTManager
from db.db_connection import db
from api.student import student_bp
from api.teacher import teacher_bp
from api.auth import auth_bp
# from api.job import job_bp
# from api.application import application_bp
# from api.login import login_bp
# from api.user import user_bp
from db.models import User
from urllib.parse import quote

app = Flask(__name__)

# =====================
# 路径相关
# =====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---- 基本配置 ----
app.config['SECRET_KEY'] = 'dev'  # 之后要换成环境变量
password = "526819wysycyA@"
encoded_password = quote(password)
app.config['SQLALCHEMY_DATABASE_URI'] = (
    f"mysql+pymysql://root:{encoded_password}@127.0.0.1:3306/phd_scholarship_system"
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# JWT配置 - 重要：在生产环境中要修改这个密钥！
app.config['JWT_SECRET_KEY'] = 'your-super-secret-key-change-this-in-production'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = 86400
# 添加这两行解决JWT_TOKEN_LOCATION错误
app.config['JWT_TOKEN_LOCATION'] = ['headers']
app.config['JWT_HEADER_NAME'] = 'Authorization'
# ---- 初始化数据库 ----
db.init_app(app)

# ---- 初始化 JWT ----
jwt = JWTManager(app)  # 添加这行初始化JWT

# ---- 初始化 Flask-Login ----
login_manager = LoginManager()
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---- 注册蓝图 ----
app.register_blueprint(student_bp, url_prefix='/api/student')
app.register_blueprint(auth_bp, url_prefix='/api')
app.register_blueprint(teacher_bp, url_prefix='/api/teacher')
# app.register_blueprint(job_bp, url_prefix='/api/job')
# app.register_blueprint(application_bp, url_prefix='/api/application')
# app.register_blueprint(user_bp, url_prefix='/api/user')
# app.register_blueprint(login_bp, url_prefix='/api/login')


if __name__ == '__main__':
    app.run(debug=True)