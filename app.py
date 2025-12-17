#GroupWork/app.py
import os
from flask import Flask
from flask_login import LoginManager
from db.db_connection import db
from api.student import student_bp
from api.job import job_bp
from api.application import application_bp
from api.login import login_bp
from api.user import user_bp
from db.models import User

app = Flask(__name__)

# =====================
# 路径相关
# =====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CA_CERT_PATH = os.path.join(BASE_DIR, 'isrgrootx1.pem')

# ---- 基本配置 ----
app.config['SECRET_KEY'] = 'dev'  # 之后要换成环境变量
app.config['SQLALCHEMY_DATABASE_URI'] = (
    "mysql+pymysql://398y3w4cZsCUvVU.root:qDV1P6NFJKfDLVAl"
    "@gateway01.us-east-1.prod.aws.tidbcloud.com:4000/phd_scholarship_system"
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    "connect_args": {
        "ssl": {
            "ca": CA_CERT_PATH
        }
    },
    "pool_pre_ping": True,
    "pool_recycle": 3600
}

# ---- 初始化数据库 ----
db.init_app(app)

# ---- 初始化 Flask-Login ----
login_manager = LoginManager()
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---- 注册蓝图 ----
app.register_blueprint(student_bp, url_prefix='/api/student')
app.register_blueprint(job_bp, url_prefix='/api/job')
app.register_blueprint(application_bp, url_prefix='/api/application')
app.register_blueprint(user_bp, url_prefix='/api/user')
app.register_blueprint(login_bp, url_prefix='/api/login')

if __name__ == '__main__':
    app.run(debug=True)