# GroupWork/__init__.py
from flask import Flask
from flask_login import LoginManager
from db.models import Teacher  

app = Flask(__name__)
app.secret_key = '你的密钥'  # Flask-Login 需要 session key

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'  # 未登录重定向视图（可选）

# 根据用户ID加载教师对象
@login_manager.user_loader
def load_user(user_id):
    return Teacher.query.get(user_id)  # teacher_id