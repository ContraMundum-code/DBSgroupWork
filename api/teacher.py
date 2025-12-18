# api/teacher.py
from flask import Blueprint, request, jsonify
from db.db_connection import get_db_connection
import bcrypt
import re
from datetime import datetime

teacher_bp = Blueprint('teacher', __name__)

# 验证规则
PASSWORD_PATTERN = r'^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d@$!%*#?&]{8,}$'
EMAIL_PATTERN = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
PHONE_PATTERN = r'^1[3-9]\d{9}$'
TEACHER_ID_PATTERN = r'^T\d{3}$'  # T开头，后跟3位数字，如T001


@teacher_bp.route('/auth/teacher/register', methods=['POST'])
def teacher_register():
    """老师注册接口（待审核状态）"""
    try:
        # 1. 获取和验证请求参数
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': '请求体必须是JSON格式', 'code': 'INVALID_JSON'}), 400

        # 必填字段
        required_fields = [
            'teacher_id', 'username', 'password', 'name',
            'email', 'phone', 'title', 'department'
        ]
        missing_fields = [f for f in required_fields if f not in data or not data[f]]
        if missing_fields:
            return jsonify({'success': False, 'error': f'缺少必填字段: {", ".join(missing_fields)}',
                            'code': 'MISSING_FIELDS'}), 400

        # 提取字段
        teacher_id = data['teacher_id'].strip()
        username = data['username'].strip()
        password = data['password'].strip()
        name = data['name'].strip()
        email = data['email'].strip().lower()
        phone = data['phone'].strip()
        title = data['title'].strip()
        department = data['department'].strip()
        office_phone = data.get('office_phone', '').strip()

        # 2. 字段格式验证
        validation_errors = []

        # 验证老师工号格式：T开头+3位数字
        if not re.match(TEACHER_ID_PATTERN, teacher_id):
            validation_errors.append('老师工号格式不正确，应为T开头后跟3位数字（如T001）')

        if not re.match(EMAIL_PATTERN, email):
            validation_errors.append('邮箱格式不正确')

        if not re.match(PHONE_PATTERN, phone):
            validation_errors.append('手机号格式不正确')

        if not re.match(PASSWORD_PATTERN, password):
            validation_errors.append('密码必须至少8位，包含字母和数字')

        if validation_errors:
            return jsonify({'success': False, 'error': '; '.join(validation_errors), 'code': 'VALIDATION_FAILED'}), 400

        # 3. 检查唯一性
        conn = get_db_connection()
        cursor = conn.cursor()

        # 检查老师工号唯一性
        cursor.execute("SELECT COUNT(*) as count FROM teacher WHERE teacher_id = %s", (teacher_id,))
        if cursor.fetchone()['count'] > 0:
            return jsonify(
                {'success': False, 'error': f'老师工号 {teacher_id} 已存在', 'code': 'TEACHER_ID_EXISTS'}), 409

        # 检查用户名唯一性
        cursor.execute("SELECT COUNT(*) as count FROM user WHERE username = %s", (username,))
        if cursor.fetchone()['count'] > 0:
            return jsonify({'success': False, 'error': f'用户名 {username} 已存在', 'code': 'USERNAME_EXISTS'}), 409

        # 检查邮箱唯一性
        cursor.execute("SELECT COUNT(*) as count FROM user WHERE email = %s", (email,))
        if cursor.fetchone()['count'] > 0:
            return jsonify({'success': False, 'error': f'邮箱 {email} 已注册', 'code': 'EMAIL_EXISTS'}), 409

        # 4. 数据库插入操作
        conn.autocommit = False  # 开始事务

        try:
            # 生成密码哈希
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            current_time = datetime.now()

            # 插入user表 - 注意：active设为0（待审核状态）
            cursor.execute("""
                INSERT INTO user (username, password_hash, user_type, email, phone, active, created_at)
                VALUES (%s, %s, 'teacher', %s, %s, 0, %s)
            """, (username, password_hash, email, phone, current_time))

            # 获取自增的user_id
            user_id = cursor.lastrowid

            # 插入teacher表
            cursor.execute("""
                INSERT INTO teacher (teacher_id, user_id, name, title, department, office_phone, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (teacher_id, user_id, name, title, department, office_phone, current_time))

            conn.commit()  # 提交事务

            # 返回成功响应
            return jsonify({
                'success': True,
                'message': '老师注册成功，等待管理员审核激活',
                'data': {
                    'teacher_id': teacher_id,
                    'user_id': user_id,
                    'username': username,
                    'name': name,
                    'user_type': 'teacher',
                    'title': title,
                    'department': department,
                    'status': 'pending'  # 待审核状态
                }
            }), 201

        except Exception as e:
            conn.rollback()  # 回滚事务
            print(f"老师注册数据库操作错误: {e}")
            return jsonify({'success': False, 'error': '数据库操作失败', 'code': 'DATABASE_ERROR'}), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"老师注册接口异常: {e}")
        return jsonify({'success': False, 'error': '服务器异常', 'code': 'SERVER_ERROR'}), 500