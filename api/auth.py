# api/auth.py
from flask import Blueprint, request, jsonify, current_app
from db.db_connection import get_db_connection
import bcrypt
from datetime import datetime
from utils.jwt_manager import generate_token

auth_bp = Blueprint('auth', __name__)

# 硬编码管理员账户（你可以修改）
ADMIN_ACCOUNTS = {
    'admin001': 'Admin@123456',
}


@auth_bp.route('/auth/login', methods=['POST'])
def login():
    """统一登录接口（学生/老师/管理员）"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': '请求体必须是JSON格式', 'code': 'INVALID_JSON'}), 400

        username = data.get('username', '').strip()
        password = data.get('password', '').strip()

        if not username or not password:
            return jsonify({'success': False, 'error': '用户名和密码不能为空', 'code': 'MISSING_FIELDS'}), 400

        # 1. 首先检查是否是管理员账户
        if username in ADMIN_ACCOUNTS:
            if password == ADMIN_ACCOUNTS[username]:
                # 管理员登录成功
                token = generate_token(0, username, 'admin')  # user_id设为0

                return jsonify({
                    'success': True,
                    'message': '管理员登录成功',
                    'data': {
                        'access_token': token,
                        'token_type': 'Bearer',
                        'expires_in': 86400,
                        'user': {
                            'user_id': 0,
                            'username': username,
                            'user_type': 'admin',
                            'name': '系统管理员',
                            'email': 'admin@example.com'
                        }
                    }
                }), 200
            else:
                return jsonify({'success': False, 'error': '用户名或密码错误', 'code': 'INVALID_CREDENTIALS'}), 401

        # 2. 普通用户登录（学生/老师）
        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # 查询用户信息
            cursor.execute("""
                SELECT user_id, username, password_hash, user_type, email, active 
                FROM user WHERE username = %s
            """, (username,))

            user = cursor.fetchone()
            if not user:
                return jsonify({'success': False, 'error': '用户名或密码错误', 'code': 'INVALID_CREDENTIALS'}), 401

            # 验证密码
            if not bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8')):
                return jsonify({'success': False, 'error': '用户名或密码错误', 'code': 'INVALID_CREDENTIALS'}), 401

            # 检查账户是否激活（根据你的需求，注册成功就能登录）
            # 如果你希望禁用某些账户，可以在这里检查 user['active']
            # if not user['active']:
            #     return jsonify({'success': False, 'error': '账户已被禁用', 'code': 'ACCOUNT_DISABLED'}), 403

            # 更新最后登录时间
            current_time = datetime.now()
            cursor.execute("UPDATE user SET last_login = %s WHERE user_id = %s", (current_time, user['user_id']))
            conn.commit()

            # 生成JWT令牌
            token = generate_token(user['user_id'], username, user['user_type'])

            # 获取用户详细信息
            user_data = {
                'user_id': user['user_id'],
                'username': username,
                'user_type': user['user_type'],
                'email': user['email']
            }

            # 根据角色添加额外信息
            if user['user_type'] == 'student':
                cursor.execute("""
                    SELECT student_id, name, enrollment_year, major 
                    FROM phd_student WHERE user_id = %s
                """, (user['user_id'],))
                student_info = cursor.fetchone()
                if student_info:
                    user_data.update(student_info)

            elif user['user_type'] == 'teacher':
                cursor.execute("""
                    SELECT teacher_id, name, title, department 
                    FROM teacher WHERE user_id = %s
                """, (user['user_id'],))
                teacher_info = cursor.fetchone()
                if teacher_info:
                    user_data.update(teacher_info)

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
            conn.rollback()
            print(f"登录过程中发生错误: {e}")
            return jsonify({'success': False, 'error': '服务器内部错误', 'code': 'INTERNAL_SERVER_ERROR'}), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"登录接口异常: {e}")
        return jsonify({'success': False, 'error': '服务器异常', 'code': 'SERVER_ERROR'}), 500


@auth_bp.route('/auth/logout', methods=['POST'])
def logout():
    """退出登录"""
    return jsonify({
        'success': True,
        'message': '退出成功'
    }), 200