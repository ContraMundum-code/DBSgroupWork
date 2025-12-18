# utils/auth_decorators.py
from flask import request, jsonify
from functools import wraps
from utils.jwt_manager import verify_token


def get_current_user():
    """从请求头获取当前用户信息"""
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return None

    try:
        token = auth_header.split(' ')[1]
        payload = verify_token(token)
        return payload
    except (IndexError, Exception):
        return None


def login_required(f):
    """验证用户是否登录"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({
                'success': False,
                'error': '请先登录',
                'code': 'UNAUTHORIZED'
            }), 401

        # 将用户信息添加到请求上下文
        request.user_id = user['user_id']
        request.username = user['username']
        request.user_type = user['user_type']

        return f(*args, **kwargs)

    return decorated_function


# 角色验证装饰器
def student_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if request.user_type != 'student':
            return jsonify({
                'success': False,
                'error': '需要学生身份',
                'code': 'STUDENT_REQUIRED'
            }), 403
        return f(*args, **kwargs)

    return decorated_function


def teacher_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if request.user_type != 'teacher':
            return jsonify({
                'success': False,
                'error': '需要老师身份',
                'code': 'TEACHER_REQUIRED'
            }), 403
        return f(*args, **kwargs)

    return decorated_function


def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if request.user_type != 'admin':
            return jsonify({
                'success': False,
                'error': '需要管理员身份',
                'code': 'ADMIN_REQUIRED'
            }), 403
        return f(*args, **kwargs)

    return decorated_function