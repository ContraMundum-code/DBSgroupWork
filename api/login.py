# api/login.py

#登录接口
from flask import Blueprint
#创建蓝图
login_bp = Blueprint('login_bp', __name__)

from flask_login import login_user
from flask import request, jsonify
from db.models import User
from datetime import datetime
from db.db_connection import db 


#-------------------------
# 用户登录，测试成功！
# -------------------------
@login_bp.route('/login', methods=['POST'])
def login():
    data = request.json
    user_id = data.get('user_id')
    password = data.get('password')
    if not user_id or not password:
        return jsonify({'status': 'fail', 'message': '缺少登录信息'}), 400

    user = User.query.filter_by(user_id=user_id).first()
    if not user:
        return jsonify({'status': 'fail', 'message': '用户不存在'}), 404

    if not user.check_password(password):
        return jsonify({'status': 'fail', 'message': '密码错误'}), 400

    if not user.is_active:
        return jsonify({'status': 'fail', 'message': '账户已被禁用'}), 403

    login_user(user)
    user.last_login = datetime.utcnow()
    db.session.commit()

    return jsonify({'status': 'success', 'message': '登录成功', 'user_type': user.user_type})