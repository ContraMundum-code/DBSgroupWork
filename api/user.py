# 新用户注册接口

from flask import Blueprint, request, jsonify
from flask_login import current_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from db.db_connection import db
from db.models import User

user_bp = Blueprint('user_bp', __name__)

# -------------------------
# 新用户注册接口
# -------------------------
# 数据库方面：user_id自增，自动生成。

@user_bp.route('/register', methods=['POST'])
def register():
    data = request.json

    username = data.get('username') #必需
    password = data.get('password') #必需
    user_type = data.get('user_type')#必需，student/teacher/admin
    email = data.get('email')
    phone = data.get('phone')

    if not all([username, password, user_type]):
        return jsonify({'status': 'fail', 'message': '缺少必填字段'}), 400

    if user_type not in ['student', 'teacher', 'admin']:
        return jsonify({'status': 'fail', 'message': '用户类型非法'}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({'status': 'fail', 'message': '用户名已存在'}), 400

    hashed_password = generate_password_hash(password)

    # 字典化用户数据（不含 user_id，自增）
    user_data = {
        'username': username,
        'password_hash': hashed_password,
        'user_type': user_type,
        'email': email,
        'phone': phone,
        'active': True
    }

    # 创建用户
    new_user = User()
    for k, v in user_data.items():
        setattr(new_user, k, v)

    db.session.add(new_user)
    db.session.commit()

    # 返回给前端的用户数据字典
    response_user_data = {
        'user_id': new_user.user_id,
        'username': new_user.username,
        'user_type': new_user.user_type,
        'email': new_user.email,
        'phone': new_user.phone,
        'active': new_user.active,
        'last_login': new_user.last_login
    }

    return jsonify({
        'status': 'success',
        'message': '注册成功',
        'user': response_user_data
    })


# -------------------------
# 修改密码接口，测试成功
# -------------------------
@user_bp.route('/change_password', methods=['POST'])
@login_required
def change_password():
    data = request.json
    old_password = data.get('old_password')
    new_password = data.get('new_password')

    if not old_password or not new_password:
        return jsonify({'status': 'fail', 'message': '缺少必填字段'}), 400

    # 校验旧密码
    if not current_user.check_password(old_password):
        return jsonify({'status': 'fail', 'message': '旧密码错误'}), 400

    # 更新新密码
    current_user.password_hash = generate_password_hash(new_password)
    db.session.commit()

    return jsonify({'status': 'success', 'message': '密码修改成功'})


# -------------------------
# 获取当前用户信息接口，测试成功
# -------------------------
@user_bp.route('/me', methods=['GET'])
@login_required
def get_current_user():
    user_data = {
        'user_id': current_user.user_id,
        'username': current_user.username,
        'user_type': current_user.user_type,
        'email': current_user.email,
        'phone': current_user.phone,
        'active': current_user.active,
        'last_login': current_user.last_login
    }
    return jsonify({'status': 'success', 'user': user_data})