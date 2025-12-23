from flask import Blueprint, request, jsonify
from db.db_connection import get_db_connection
from datetime import datetime
import bcrypt
from flask_jwt_extended import create_access_token
import traceback

auth_bp = Blueprint('auth', __name__)

ADMIN_ACCOUNTS = {
    'admin001': 'Admin@123456',
}

@auth_bp.route('/auth/login', methods=['POST'])
def login():
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({'success': False, 'error': '请求体必须是JSON格式', 'code': 'INVALID_JSON'}), 400

        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        if not username or not password:
            return jsonify({'success': False, 'error': '用户名和密码不能为空', 'code': 'MISSING_FIELDS'}), 400

        # 管理员登录
        if username in ADMIN_ACCOUNTS:
            if password == ADMIN_ACCOUNTS[username]:
                admin_user_id = 1
                token = create_access_token(
                    identity=str(admin_user_id),
                    additional_claims={'username': username, 'user_type': 'admin'}
                )
                return jsonify({
                    'success': True,
                    'message': '管理员登录成功',
                    'data': {
                        'access_token': token,
                        'token_type': 'Bearer',
                        'expires_in': 86400,
                        'user': {
                            'user_id': admin_user_id,
                            'username': username,
                            'user_type': 'admin',
                            'name': '系统管理员',
                            'email': 'admin@example.com'
                        }
                    }
                }), 200
            else:
                return jsonify({'success': False, 'error': '用户名或密码错误', 'code': 'INVALID_CREDENTIALS'}), 401

        # 普通用户登录
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, username, password_hash, user_type, email FROM user WHERE username=%s", (username,))
        user = cursor.fetchone()
        if not user or not bcrypt.checkpw(password.encode(), user['password_hash'].encode()):
            return jsonify({'success': False, 'error': '用户名或密码错误', 'code': 'INVALID_CREDENTIALS'}), 401

        # 更新登录时间
        cursor.execute("UPDATE user SET last_login=%s WHERE user_id=%s", (datetime.now(), user['user_id']))
        conn.commit()

        # 生成 JWT
        token = create_access_token(
            identity=str(user['user_id']),
            additional_claims={'username': user['username'], 'user_type': user['user_type']}
        )

        # 获取详细信息
        user_data = {
            'user_id': user['user_id'],
            'username': user['username'],
            'user_type': user['user_type'],
            'email': user['email']
        }
        if user['user_type'] == 'student':
            cursor.execute("SELECT student_id, name, enrollment_year, major FROM phd_student WHERE user_id=%s", (user['user_id'],))
            student_info = cursor.fetchone()
            if student_info:
                user_data.update(student_info)
        elif user['user_type'] == 'teacher':
            cursor.execute("SELECT teacher_id, name, title, department FROM teacher WHERE user_id=%s", (user['user_id'],))
            teacher_info = cursor.fetchone()
            if teacher_info:
                user_data.update(teacher_info)

        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'message': '登录成功',
            'data': {
                'access_token': token,
                'token_type': 'Bearer',
                'expires_in': 86400,
                'user': user_data
            }
        }), 200

    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': '服务器内部错误', 'code': 'INTERNAL_SERVER_ERROR'}), 500