from flask import Blueprint, request, jsonify
from db.db_connection import get_db_connection
from datetime import datetime
import bcrypt
from flask_jwt_extended import create_access_token
import traceback
import logging

auth_bp = Blueprint('auth', __name__)

# 注意：管理员账号已移至数据库 user 表中，user_type='admin' 的用户即为管理员
# 不再使用硬编码的 ADMIN_ACCOUNTS 字典

def verify_password(password, password_hash):
    """
    验证密码（支持 bcrypt 格式）
    
    Args:
        password: 明文密码
        password_hash: 数据库中存储的密码哈希值
    
    Returns:
        bool: 验证成功返回 True，否则返回 False
    
    注意：
    - 目前仅支持 bcrypt 格式（$2b$ 或 $2a$ 开头）
    - 如果检测到 scrypt 格式（旧格式），会记录警告日志，并返回 False
    - 建议将所有用户的密码哈希更新为 bcrypt 格式
    """
    try:
        # 如果密码哈希以 '$2b$' 或 '$2a$' 开头，说明是 bcrypt 格式
        if password_hash.startswith('$2b$') or password_hash.startswith('$2a$'):
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        
        # 如果密码哈希以 'scrypt:' 开头，说明是 scrypt 格式（旧格式，已废弃）
        elif password_hash.startswith('scrypt:'):
            # scrypt 格式已不再支持，建议在数据库中更新为 bcrypt 格式
            logging.warning(f"检测到 scrypt 格式密码哈希（已废弃），请更新为 bcrypt 格式")
            return False
        
        # 未知格式，尝试使用 bcrypt 验证（可能格式不标准）
        else:
            try:
                return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
            except Exception:
                logging.warning(f"未知密码哈希格式，无法验证")
                return False
    except Exception as e:
        logging.error(f"密码验证失败: {e}")
        return False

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

        # 统一从数据库查询用户（包括管理员），不再使用硬编码的管理员账号
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, username, password_hash, user_type, email, active FROM user WHERE username=%s", (username,))
        user = cursor.fetchone()
        
        # 验证用户是否存在
        if not user:
            cursor.close()
            conn.close()
            return jsonify({'success': False, 'error': '用户名或密码错误', 'code': 'INVALID_CREDENTIALS'}), 401
        
        # 验证账号是否激活
        if not user.get('active', 1):
            cursor.close()
            conn.close()
            return jsonify({'success': False, 'error': '账号已被禁用，请联系管理员', 'code': 'ACCOUNT_DISABLED'}), 403
        
        # 验证密码（支持 bcrypt 和 scrypt 两种格式）
        if not verify_password(password, user['password_hash']):
            cursor.close()
            conn.close()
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
        
        # 根据用户类型获取详细信息
        if user['user_type'] == 'admin':
            # 管理员用户：设置默认信息
            user_data.update({
                'name': '系统管理员',
                'email': user.get('email') or 'admin@university.edu.cn'
            })
        elif user['user_type'] == 'student':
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

        # 根据用户类型返回不同的成功消息
        login_message = '登录成功'
        if user['user_type'] == 'admin':
            login_message = '管理员登录成功'

        return jsonify({
            'success': True,
            'message': login_message,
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