# api/teacher.py
from flask import Blueprint, request, jsonify
from db.db_connection import get_db_connection
import bcrypt
import re
from datetime import datetime
from functools import wraps
from flask_jwt_extended import jwt_required, get_jwt_identity
from flask import jsonify
from db.db_connection import get_db_dict_cursor
import traceback
import time
import random

# 导入日志记录函数
def add_operation_log(user_id, username, operation_type, operation_desc, ip_address):
    """
    写入操作日志的工具函数
    :param user_id: 操作人ID（int）
    :param username: 操作人用户名（str）
    :param operation_type: 操作类型（str）
    :param operation_desc: 操作描述（str）
    :param ip_address: 操作人IP（str）
    """
    conn, cursor = None, None
    try:
        conn, cursor = get_db_dict_cursor()
        cursor.execute("""
            INSERT INTO operation_log (user_id, username, operation_type, operation_desc, ip_address)
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, username, operation_type, operation_desc, ip_address))
        conn.commit()
    except Exception as e:
        print(f"写入操作日志失败：{e}")
        traceback.print_exc()
        if conn:
            conn.rollback()
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception as e:
                print(f"关闭cursor时出错：{e}")
        if conn:
            try:
                conn.close()
            except Exception as e:
                print(f"关闭conn时出错：{e}")

# 辅助函数：获取客户端IP地址
def get_client_ip():
    """获取请求客户端的IP地址"""
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0].strip()
    elif request.headers.get('X-Real-IP'):
        return request.headers.get('X-Real-IP')
    else:
        return request.remote_addr or 'unknown'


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
        data = request.get_json(force=True)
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
        conn, cursor = get_db_dict_cursor()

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

#验证用户是否为老师
def teacher_required(f):
    """
    装饰器：验证当前用户是否是老师
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        conn, cursor = get_db_dict_cursor()
        try:
            current_user_id = get_jwt_identity()

            # 验证用户类型是否为teacher
            cursor.execute("""
                SELECT user_type, active FROM user 
                WHERE user_id = %s
            """, (current_user_id,))
            user = cursor.fetchone()

            if not user:
                return jsonify({
                    'success': False,
                    'error': '用户不存在',
                    'code': 'USER_NOT_FOUND'
                }), 404

            if user['user_type'] != 'teacher':
                return jsonify({
                    'success': False,
                    'error': '无权限访问',
                    'code': 'PERMISSION_DENIED'
                }), 403

            # 验证老师账号是否已激活（active=1）
            if not user['active']:
                return jsonify({
                    'success': False,
                    'error': '老师账号未激活，请联系管理员',
                    'code': 'ACCOUNT_INACTIVE'
                }), 403

        except Exception as e:
            print(f"老师权限验证错误: {e}")
            return jsonify({
                'success': False,
                'error': '权限验证失败',
                'code': 'AUTH_ERROR'
            }), 500
        finally:
            cursor.close()
            conn.close()

        return f(*args, **kwargs)

    return decorated_function

# 教师个人信息接口
@teacher_bp.route('/profile', methods=['GET'])
@jwt_required()
@teacher_required
def get_teacher_profile():
    """获取教师个人完整信息"""
    try:
        # 获取当前登录用户的ID
        current_user_id = get_jwt_identity()

        # 获取数据库连接（字典游标）
        conn, cursor = get_db_dict_cursor()

        try:
            # 联合查询user表和teacher表
            cursor.execute("""
                SELECT 
                    u.user_id,
                    u.username,
                    u.email,
                    u.phone,
                    u.user_type,
                    u.active,
                    u.last_login,
                    u.created_at as user_created_at,

                    t.teacher_id,
                    t.name,
                    t.title,
                    t.department,
                    t.office_phone,
                    t.created_at as teacher_created_at

                FROM user u
                INNER JOIN teacher t ON u.user_id = t.user_id
                WHERE u.user_id = %s
            """, (current_user_id,))

            profile = cursor.fetchone()

            if not profile:
                return jsonify({
                    'success': False,
                    'error': '教师信息未找到',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404

            # 格式化返回数据
            formatted_profile = {
                'user_info': {
                    'user_id': profile['user_id'],
                    'username': profile['username'],
                    'email': profile['email'],
                    'phone': profile['phone'],
                    'user_type': profile['user_type'],
                    'active': bool(profile['active']),
                    'last_login': profile['last_login'].isoformat() if profile['last_login'] else None,
                    'created_at': profile['user_created_at'].isoformat() if profile['user_created_at'] else None
                },
                'teacher_info': {
                    'teacher_id': profile['teacher_id'],
                    'name': profile['name'],
                    'title': profile['title'],
                    'department': profile['department'],
                    'office_phone': profile['office_phone'] or '',
                    'created_at': profile['teacher_created_at'].isoformat() if profile['teacher_created_at'] else None
                }
            }

            cursor.close()
            conn.close()

            return jsonify({
                'success': True,
                'message': '获取教师信息成功',
                'data': formatted_profile
            }), 200

        except Exception as e:
            cursor.close()
            conn.close()
            print(f"查询教师信息错误: {e}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '查询教师信息失败',
                'code': 'DATABASE_ERROR'
            }), 500

    except Exception as e:
        print(f"获取教师信息接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

# 修改教师个人信息接口
@teacher_bp.route('/profile', methods=['PUT'])
@jwt_required()
@teacher_required
def update_teacher_profile():
    """修改教师个人信息"""
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json(force=True)
        
        if not data:
            return jsonify({'success': False, 'error': '请求体必须为JSON', 'code': 'INVALID_JSON'}), 400
        
        # 获取数据库连接
        conn, cursor = get_db_dict_cursor()
        
        try:
            # 验证用户是否存在
            cursor.execute("SELECT user_id FROM user WHERE user_id = %s", (current_user_id,))
            user = cursor.fetchone()
            if not user:
                return jsonify({'success': False, 'error': '用户不存在', 'code': 'USER_NOT_FOUND'}), 404
            
            # 构建更新字段
            user_update_fields = []
            user_update_values = []
            teacher_update_fields = []
            teacher_update_values = []
            
            # 更新user表的字段
            if 'email' in data and data['email']:
                email = data['email'].strip().lower()
                if not re.match(EMAIL_PATTERN, email):
                    return jsonify({'success': False, 'error': '邮箱格式不正确', 'code': 'INVALID_EMAIL'}), 400
                user_update_fields.append("email = %s")
                user_update_values.append(email)
            
            if 'phone' in data and data['phone']:
                phone = data['phone'].strip()
                if not re.match(PHONE_PATTERN, phone):
                    return jsonify({'success': False, 'error': '手机号格式不正确', 'code': 'INVALID_PHONE'}), 400
                user_update_fields.append("phone = %s")
                user_update_values.append(phone)
            
            # 更新teacher表的字段
            if 'office_phone' in data:
                office_phone = data['office_phone'].strip() if data['office_phone'] else None
                teacher_update_fields.append("office_phone = %s")
                teacher_update_values.append(office_phone)
            
            # 如果没有要更新的字段
            if not user_update_fields and not teacher_update_fields:
                return jsonify({'success': False, 'error': '没有要更新的字段', 'code': 'NO_UPDATE_FIELDS'}), 400
            
            # 执行更新
            conn.autocommit = False
            
            try:
                # 更新user表
                if user_update_fields:
                    user_values = user_update_values.copy()
                    user_values.append(current_user_id)
                    cursor.execute(f"""
                        UPDATE user 
                        SET {', '.join(user_update_fields)}
                        WHERE user_id = %s
                    """, tuple(user_values))
                
                # 更新teacher表
                if teacher_update_fields:
                    teacher_values = teacher_update_values.copy()
                    teacher_values.append(current_user_id)
                    cursor.execute(f"""
                        UPDATE teacher 
                        SET {', '.join(teacher_update_fields)}
                        WHERE user_id = %s
                    """, tuple(teacher_values))
                
                conn.commit()
                
                return jsonify({
                    'success': True,
                    'message': '个人信息更新成功',
                    'data': {}
                }), 200
                
            except Exception as e:
                conn.rollback()
                print(f"更新个人信息错误: {e}")
                traceback.print_exc()
                return jsonify({
                    'success': False,
                    'error': '更新个人信息失败',
                    'code': 'UPDATE_ERROR'
                }), 500
                
        except Exception as e:
            print(f"数据库操作错误: {e}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '数据库操作失败',
                'code': 'DATABASE_ERROR'
            }), 500
            
        finally:
            cursor.close()
            conn.close()
            
    except Exception as e:
        print(f"更新个人信息接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

#发布岗位接口
@teacher_bp.route('/positions', methods=['POST'])
@jwt_required()
@teacher_required
def create_position():
    """发布岗位接口"""
    try:
        # 1. 获取和验证请求参数
        data = request.get_json(force=True)
        if not data:
            return jsonify({
                'success': False,
                'error': '请求体必须是JSON格式',
                'code': 'INVALID_JSON'
            }), 400

        # 必填字段（根据position表结构）
        required_fields = [
            'position_name', 'position_type', 'academic_year',
            'required_count', 'workload_requirement', 'salary_amount',
            'description', 'requirements', 'contact_info'
        ]

        missing_fields = [f for f in required_fields if f not in data or not str(data[f]).strip()]
        if missing_fields:
            return jsonify({
                'success': False,
                'error': f'缺少必填字段: {", ".join(missing_fields)}',
                'code': 'MISSING_FIELDS'
            }), 400

        # 提取字段
        position_name = data['position_name'].strip()
        position_type = data['position_type'].strip()
        academic_year = data['academic_year'].strip()
        required_count = data['required_count']
        workload_requirement = data['workload_requirement']
        salary_amount = data['salary_amount']
        description = data['description'].strip()
        requirements = data['requirements'].strip()
        contact_info = data['contact_info'].strip()

        # 2. 字段格式验证
        validation_errors = []

        # 验证岗位类型
        if position_type not in ['助教', '助研']:
            validation_errors.append('岗位类型必须是"助教"或"助研"')

        # 验证学年格式：YYYY-YYYY 或 YYYY-YY
        if not re.match(r'^\d{4}-\d{4}$', academic_year) and not re.match(r'^\d{4}-\d{2}$', academic_year):
            validation_errors.append('学年格式不正确，应为"2024-2025"或"2024-25"格式')

        # 验证需要人数
        try:
            required_count_int = int(required_count)
            if required_count_int < 1:
                validation_errors.append('需要人数必须大于0')
            if required_count_int > 100:
                validation_errors.append('需要人数不能超过100')
        except (ValueError, TypeError):
            validation_errors.append('需要人数必须是整数')

        # 验证工作量要求
        try:
            workload_float = float(workload_requirement)
            if workload_float <= 0:
                validation_errors.append('工作量要求必须大于0')
            if workload_float > 999.99:  # decimal(5,2)最大999.99
                validation_errors.append('工作量要求不能超过999.99')
        except (ValueError, TypeError):
            validation_errors.append('工作量要求必须是数字')

        # 验证薪资金额
        try:
            salary_float = float(salary_amount)
            if salary_float < 0:
                validation_errors.append('薪资金额不能为负数')
            if salary_float > 99999999.99:  # decimal(10,2)最大99999999.99
                validation_errors.append('薪资金额超出范围')
        except (ValueError, TypeError):
            validation_errors.append('薪资金额必须是数字')

        # 验证文本字段长度
        if len(position_name) > 100:
            validation_errors.append('岗位名称不能超过100字')
        if len(contact_info) > 500:
            validation_errors.append('联系方式不能超过500字')
        if len(description) < 10:
            validation_errors.append('岗位描述至少10个字')
        if len(requirements) < 10:
            validation_errors.append('岗位要求至少10个字')

        if validation_errors:
            return jsonify({
                'success': False,
                'error': '; '.join(validation_errors),
                'code': 'VALIDATION_FAILED'
            }), 400

        # 3. 获取当前登录老师信息
        current_user_id = get_jwt_identity()

        conn, cursor = get_db_dict_cursor()

        try:
            # 获取老师ID和姓名
            cursor.execute("""
                SELECT t.teacher_id, t.name, t.department 
                FROM teacher t 
                WHERE t.user_id = %s
            """, (current_user_id,))

            teacher = cursor.fetchone()
            if not teacher:
                return jsonify({
                    'success': False,
                    'error': '老师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404

            teacher_id = teacher['teacher_id']
            teacher_name = teacher['name']
            department = teacher['department']

            # 4. 生成position_id：POS + 时间戳(秒) + 3位随机数
            timestamp = int(time.time())
            random_suffix = random.randint(100, 999)
            position_id = f"POS{timestamp}{random_suffix}"

            # 检查position_id是否已存在（极小概率，但还是要检查）
            cursor.execute("SELECT COUNT(*) as count FROM position WHERE position_id = %s", (position_id,))
            if cursor.fetchone()['count'] > 0:
                # 如果已存在，重新生成
                random_suffix = random.randint(1000, 9999)
                position_id = f"POS{timestamp}{random_suffix}"

            # 5. 开始事务
            conn.autocommit = False

            current_time = datetime.now()

            # 6. 插入岗位记录
            cursor.execute("""
                INSERT INTO position (
                    position_id,
                    position_name,
                    position_type,
                    publisher_id,
                    publish_status,
                    publish_time,
                    academic_year,
                    required_count,
                    workload_requirement,
                    salary_amount,
                    description,
                    requirements,
                    contact_info,
                    created_at,
                    updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                position_id,
                position_name,
                position_type,
                teacher_id,
                '草稿',  # 初始状态为草稿
                None,  # publish_time初始为NULL，发布时才设置
                academic_year,
                required_count_int,
                workload_float,
                salary_float,
                description,
                requirements,
                contact_info,
                current_time,
                current_time
            ))

            conn.commit()  # 提交事务

            # 7. 记录操作日志
            cursor.execute("SELECT username FROM user WHERE user_id = %s", (current_user_id,))
            user_info = cursor.fetchone()
            username = user_info['username'] if user_info else 'unknown'
            ip_address = get_client_ip()
            add_operation_log(
                current_user_id,
                username,
                '岗位管理',
                f'创建岗位：{position_name}（{position_id}），类型：{position_type}，需求人数：{required_count_int}',
                ip_address
            )

            # 8. 返回成功响应
            return jsonify({
                'success': True,
                'message': '岗位创建成功',
                'data': {
                    'position_id': position_id,
                    'position_name': position_name,
                    'position_type': position_type,
                    'publisher_id': teacher_id,
                    'publisher_name': teacher_name,
                    'publisher_department': department,
                    'publish_status': '草稿',
                    'academic_year': academic_year,
                    'required_count': required_count_int,
                    'workload_requirement': workload_float,
                    'salary_amount': salary_float,
                    'description': description,
                    'requirements': requirements,
                    'contact_info': contact_info,
                    'created_at': current_time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }), 201

        except Exception as e:
            conn.rollback()  # 回滚事务
            print(f"数据库操作错误: {e}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '创建岗位失败',
                'code': 'DATABASE_ERROR'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"发布岗位接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

# "我的岗位列表"接口（唯一版本，支持筛选、分页、排序）
@teacher_bp.route('/positions', methods=['GET'])
@jwt_required()
@teacher_required
def get_my_positions():
    """我的岗位列表接口：按publisher_id过滤，支持筛选、分页、排序"""
    try:
        # 获取当前登录老师信息
        current_user_id = get_jwt_identity()

        # 获取查询参数
        status = request.args.get('status')  # 状态筛选：草稿/已发布/已关闭
        position_type = request.args.get('position_type')  # 岗位类型筛选
        academic_year = request.args.get('academic_year')  # 学年筛选
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 10))
        sort_by = request.args.get('sort_by', 'created_at')  # 排序字段：created_at/updated_at/publish_time
        sort_order = request.args.get('sort_order', 'desc')  # 排序方向：asc/desc

        # 验证分页参数
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:
            page_size = 10

        # 验证排序参数
        valid_sort_fields = ['created_at', 'updated_at', 'publish_time']
        sort_by = 'created_at' if sort_by not in valid_sort_fields else sort_by
        sort_order = 'desc' if sort_order not in ['asc', 'desc'] else sort_order

        conn, cursor = get_db_dict_cursor()# 注意：如果用的是get_db_dict_cursor，替换为该方法

        try:
            # 1. 获取老师ID
            cursor.execute("""
                SELECT teacher_id FROM teacher WHERE user_id = %s
            """, (current_user_id,))

            teacher_result = cursor.fetchone()
            if not teacher_result:
                return jsonify({
                    'success': False,
                    'error': '老师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404

            teacher_id = teacher_result['teacher_id']

            # 2. 构建基础查询
            base_query = """
                SELECT 
                    p.position_id,
                    p.position_name,
                    p.position_type,
                    p.publisher_id,
                    p.publish_status,
                    DATE_FORMAT(p.publish_time, '%%Y-%%m-%%d %%H:%%i:%%s') as publish_time,
                    p.academic_year,
                    p.required_count,
                    p.workload_requirement,
                    p.salary_amount,
                    p.description,
                    p.requirements,
                    p.contact_info,
                    DATE_FORMAT(p.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at,
                    DATE_FORMAT(p.updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') as updated_at,
                    -- 申请统计
                    (SELECT COUNT(*) FROM application a WHERE a.position_id = p.position_id) as total_applications,
                    (SELECT COUNT(*) FROM application a WHERE a.position_id = p.position_id AND a.application_status = '已通过') as passed_applications
                FROM position p
                WHERE p.publisher_id = %s
            """

            query_params = [teacher_id]

            # 添加筛选条件
            if status and status in ['草稿', '已发布', '已关闭']:
                base_query += " AND p.publish_status = %s"
                query_params.append(status)
            if position_type and position_type in ['助教', '助研']:
                base_query += " AND p.position_type = %s"
                query_params.append(position_type)
            if academic_year:
                base_query += " AND p.academic_year = %s"
                query_params.append(academic_year)

            # 3. 计算总数（用于分页）
            count_query = "SELECT COUNT(*) as total FROM (" + base_query + ") as subquery"
            cursor.execute(count_query, query_params)
            count_result = cursor.fetchone()
            total_count = count_result['total'] if count_result else 0

            # 4. 添加分页和排序（按指定字段倒序）
            base_query += f" ORDER BY p.{sort_by} {sort_order} LIMIT %s OFFSET %s"
            offset = (page - 1) * page_size
            query_params.extend([page_size, offset])

            # 5. 执行查询
            cursor.execute(base_query, query_params)
            positions = cursor.fetchall()

            # 6. 统计各状态数量
            cursor.execute("""
                SELECT 
                    publish_status,
                    COUNT(*) as count
                FROM position 
                WHERE publisher_id = %s
                GROUP BY publish_status
            """, (teacher_id,))

            status_stats = cursor.fetchall()

            # 7. 构建状态统计
            status_summary = {
                'all': total_count,
                'draft': 0,      # 草稿
                'published': 0,  # 已发布
                'closed': 0      # 已关闭
            }

            for stat in status_stats:
                if stat['publish_status'] == '草稿':
                    status_summary['draft'] = stat['count']
                elif stat['publish_status'] == '已发布':
                    status_summary['published'] = stat['count']
                elif stat['publish_status'] == '已关闭':
                    status_summary['closed'] = stat['count']

            # 8. 构建响应
            return jsonify({
                'success': True,
                'message': '获取岗位列表成功',
                'data': {
                    'positions': positions,
                    'summary': status_summary,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total': total_count,
                        'total_pages': (total_count + page_size - 1) // page_size if page_size > 0 else 0
                    },
                    'filters': {
                        'status': status,
                        'position_type': position_type,
                        'academic_year': academic_year,
                        'sort_by': sort_by,
                        'sort_order': sort_order
                    }
                }
            }), 200

        except ValueError as e:
            return jsonify({
                'success': False,
                'error': '参数格式错误',
                'code': 'INVALID_PARAMETER'
            }), 400

        except Exception as e:
            print(f"数据库查询错误: {e}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '查询岗位列表失败',
                'code': 'DATABASE_ERROR'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"获取岗位列表接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500
# 更新岗位信息接口（仅限已发布状态，仅更新指定字段）
@teacher_bp.route('/positions/<string:position_id>', methods=['PUT'])
@jwt_required()
@teacher_required
def update_position(position_id):
    """更新岗位信息接口：仅限已发布状态，仅修改名称、类型、需求人数等指定字段"""
    try:
        # 验证参数
        if not position_id or not position_id.strip():
            return jsonify({
                'success': False,
                'error': '岗位ID不能为空',
                'code': 'INVALID_POSITION_ID'
            }), 400

        # 获取请求数据
        data = request.get_json(force=True)
        if not data:
            return jsonify({
                'success': False,
                'error': '请求体必须是JSON格式',
                'code': 'INVALID_JSON'
            }), 400

        # 获取当前登录老师信息
        current_user_id = get_jwt_identity()

        conn, cursor = get_db_dict_cursor()
        try:
            # 1. 获取老师ID
            cursor.execute("""
                SELECT teacher_id FROM teacher WHERE user_id = %s
            """, (current_user_id,))

            teacher_result = cursor.fetchone()
            if not teacher_result:
                return jsonify({
                    'success': False,
                    'error': '老师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404

            teacher_id = teacher_result['teacher_id']

            # 2. 查询岗位信息，验证权限和状态
            cursor.execute("""
                SELECT 
                    position_id,
                    publisher_id,
                    publish_status
                FROM position 
                WHERE position_id = %s
            """, (position_id,))

            position = cursor.fetchone()

            if not position:
                return jsonify({
                    'success': False,
                    'error': '岗位不存在',
                    'code': 'POSITION_NOT_FOUND'
                }), 404

            # 3. 验证权限：只能操作自己发布的岗位
            if position['publisher_id'] != teacher_id:
                return jsonify({
                    'success': False,
                    'error': '无权操作该岗位',
                    'code': 'PERMISSION_DENIED'
                }), 403

            # 4. 验证状态：仅支持已发布状态（按最新要求）
            if position['publish_status'] != '已发布':
                return jsonify({
                    'success': False,
                    'error': f'仅已发布状态的岗位可更新，当前状态为: {position["publish_status"]}',
                    'code': 'INVALID_STATUS'
                }), 400

            # 5. 提取可更新字段（仅指定字段：名称、类型、需求人数、工作量、奖学金、描述、申请要求、联系信息）
            update_data = {
                'position_name': data.get('position_name'),
                'position_type': data.get('position_type'),
                'required_count': data.get('required_count'),
                'workload_requirement': data.get('workload_requirement'),
                'salary_amount': data.get('salary_amount'),
                'description': data.get('description'),
                'requirements': data.get('requirements'),
                'contact_info': data.get('contact_info')
            }

            # 过滤空值（不更新未传递的字段）
            update_fields = []
            update_values = []
            validation_errors = []

            # 逐个验证并添加更新字段
            # 岗位名称
            if update_data['position_name'] is not None:
                position_name = update_data['position_name'].strip()
                if not position_name:
                    validation_errors.append('岗位名称不能为空')
                elif len(position_name) > 100:
                    validation_errors.append('岗位名称不能超过100字')
                else:
                    update_fields.append("position_name = %s")
                    update_values.append(position_name)

            # 岗位类型
            if update_data['position_type'] is not None:
                position_type = update_data['position_type'].strip()
                if position_type not in ['助教', '助研']:
                    validation_errors.append('岗位类型必须是"助教"或"助研"')
                else:
                    update_fields.append("position_type = %s")
                    update_values.append(position_type)

            # 需求人数
            if update_data['required_count'] is not None:
                try:
                    required_count = int(update_data['required_count'])
                    if required_count < 1 or required_count > 100:
                        validation_errors.append('需求人数必须是1-100的整数')
                    else:
                        update_fields.append("required_count = %s")
                        update_values.append(required_count)
                except (ValueError, TypeError):
                    validation_errors.append('需求人数必须是整数')

            # 工作量要求
            if update_data['workload_requirement'] is not None:
                try:
                    workload = float(update_data['workload_requirement'])
                    if workload <= 0 or workload > 999.99:
                        validation_errors.append('工作量要求必须是0-999.99的数字')
                    else:
                        update_fields.append("workload_requirement = %s")
                        update_values.append(workload)
                except (ValueError, TypeError):
                    validation_errors.append('工作量要求必须是数字')

            # 奖学金金额
            if update_data['salary_amount'] is not None:
                try:
                    salary = float(update_data['salary_amount'])
                    if salary < 0 or salary > 99999999.99:
                        validation_errors.append('奖学金金额必须是0-99999999.99的数字')
                    else:
                        update_fields.append("salary_amount = %s")
                        update_values.append(salary)
                except (ValueError, TypeError):
                    validation_errors.append('奖学金金额必须是数字')

            # 岗位描述
            if update_data['description'] is not None:
                description = update_data['description'].strip()
                if not description:
                    validation_errors.append('岗位描述不能为空')
                elif len(description) < 10:
                    validation_errors.append('岗位描述至少10个字')
                else:
                    update_fields.append("description = %s")
                    update_values.append(description)

            # 申请要求
            if update_data['requirements'] is not None:
                requirements = update_data['requirements'].strip()
                if not requirements:
                    validation_errors.append('申请要求不能为空')
                elif len(requirements) < 10:
                    validation_errors.append('申请要求至少10个字')
                else:
                    update_fields.append("requirements = %s")
                    update_values.append(requirements)

            # 联系信息
            if update_data['contact_info'] is not None:
                contact_info = update_data['contact_info'].strip()
                if not contact_info:
                    validation_errors.append('联系信息不能为空')
                elif len(contact_info) > 500:
                    validation_errors.append('联系信息不能超过500字')
                else:
                    update_fields.append("contact_info = %s")
                    update_values.append(contact_info)

            # 验证错误处理
            if validation_errors:
                return jsonify({
                    'success': False,
                    'error': '; '.join(validation_errors),
                    'code': 'VALIDATION_FAILED'
                }), 400

            # 验证是否有字段需要更新
            if not update_fields:
                return jsonify({
                    'success': False,
                    'error': '至少需要更新一个字段',
                    'code': 'NO_FIELDS_TO_UPDATE'
                }), 400

            # 6. 开始事务，执行更新
            conn.autocommit = False
            current_time = datetime.now()

            # 添加更新时间
            update_fields.append("updated_at = %s")
            update_values.append(current_time)

            # 添加岗位ID条件
            update_values.append(position_id)

            # 构建更新SQL（增加状态条件检查，防止并发修改）
            update_sql = f"""
                UPDATE position 
                SET {', '.join(update_fields)}
                WHERE position_id = %s
                  AND publish_status = '已发布'
            """

            cursor.execute(update_sql, update_values)
            
            # 检查是否真的更新了记录（rowcount为0表示状态已变更或被其他操作修改）
            if cursor.rowcount == 0:
                conn.rollback()
                return jsonify({
                    'success': False,
                    'error': '岗位状态已变更，无法更新（可能已被关闭或修改）',
                    'code': 'STATUS_CHANGED'
                }), 409
            
            conn.commit()

            # 7. 查询更新后的数据
            cursor.execute("""
                SELECT 
                    p.position_id,
                    p.position_name,
                    p.position_type,
                    p.publisher_id,
                    p.publish_status,
                    DATE_FORMAT(p.publish_time, '%%Y-%%m-%%d %%H:%%i:%%s') as publish_time,
                    p.academic_year,
                    p.required_count,
                    p.workload_requirement,
                    p.salary_amount,
                    p.description,
                    p.requirements,
                    p.contact_info,
                    DATE_FORMAT(p.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at,
                    DATE_FORMAT(p.updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') as updated_at
                FROM position p
                WHERE p.position_id = %s
            """, (position_id,))

            updated_position = cursor.fetchone()

            return jsonify({
                'success': True,
                'message': '岗位更新成功',
                'data': updated_position
            }), 200

        except Exception as db_error:
            conn.rollback()
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '更新岗位失败',
                'code': 'UPDATE_FAILED'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"更新岗位接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

# 确认草稿发布接口
@teacher_bp.route('/positions/<string:position_id>/publish', methods=['POST'])
@jwt_required()
@teacher_required
def publish_position(position_id):
    """确认草稿发布接口：将草稿状态岗位发布为已发布"""
    try:
        if not position_id or not position_id.strip():
            return jsonify({
                'success': False,
                'error': '岗位ID不能为空',
                'code': 'INVALID_POSITION_ID'
            }), 400

        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()

        try:
            # 1. 获取老师ID
            cursor.execute("SELECT teacher_id FROM teacher WHERE user_id = %s", (current_user_id,))
            teacher_result = cursor.fetchone()
            if not teacher_result:
                return jsonify({
                    'success': False,
                    'error': '老师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404
            teacher_id = teacher_result['teacher_id']

            # 2. 查询岗位信息（含必填字段）
            cursor.execute("""
                SELECT 
                    position_id, publisher_id, publish_status,
                    position_name, position_type, required_count,
                    workload_requirement, salary_amount, description,
                    requirements, contact_info, academic_year
                FROM position 
                WHERE position_id = %s
            """, (position_id,))
            position = cursor.fetchone()

            if not position:
                return jsonify({
                    'success': False,
                    'error': '岗位不存在',
                    'code': 'POSITION_NOT_FOUND'
                }), 404

            # 3. 权限验证
            if position['publisher_id'] != teacher_id:
                return jsonify({
                    'success': False,
                    'error': '无权操作该岗位',
                    'code': 'PERMISSION_DENIED'
                }), 403

            # 4. 状态验证
            if position['publish_status'] != '草稿':
                return jsonify({
                    'success': False,
                    'error': f'只有草稿状态的岗位可以发布，当前状态为: {position["publish_status"]}',
                    'code': 'INVALID_STATUS'
                }), 400

            # 5. 发布前校验必填字段完整性（含格式）
            validation_errors = []
            # 非空校验
            required_fields = [
                ('position_name', position['position_name'], '岗位名称'),
                ('position_type', position['position_type'], '岗位类型'),
                ('required_count', position['required_count'], '需求人数'),
                ('workload_requirement', position['workload_requirement'], '工作量要求'),
                ('salary_amount', position['salary_amount'], '奖学金金额'),
                ('description', position['description'], '岗位描述'),
                ('requirements', position['requirements'], '申请需求'),
                ('contact_info', position['contact_info'], '联系信息'),
                ('academic_year', position['academic_year'], '学年')
            ]
            for field, value, label in required_fields:
                if not value or (isinstance(value, str) and not value.strip()):
                    validation_errors.append(f'{label}不能为空')

            # 学年格式校验（仅支持XXXX-XXXX）
            if not re.match(r'^\d{4}-\d{4}$', position['academic_year']):
                validation_errors.append('学年格式必须为XXXX-XXXX（如2024-2025）')

            if validation_errors:
                return jsonify({
                    'success': False,
                    'error': '发布失败：' + '; '.join(validation_errors),
                    'code': 'INCOMPLETE_FIELDS'
                }), 400

            # 6. 执行发布操作
            conn.autocommit = False
            current_time = datetime.now()
            cursor.execute("""
                UPDATE position 
                SET publish_status = '已发布',
                    publish_time = %s,
                    updated_at = %s
                WHERE position_id = %s
            """, (current_time, current_time, position_id))
            conn.commit()

            # 7. 记录操作日志
            cursor.execute("SELECT username FROM user WHERE user_id = %s", (current_user_id,))
            user_info = cursor.fetchone()
            username = user_info['username'] if user_info else 'unknown'
            ip_address = get_client_ip()
            add_operation_log(
                current_user_id,
                username,
                '岗位管理',
                f'发布岗位：{position["position_name"]}（{position_id}）',
                ip_address
            )

            # 8. 查询更新后的数据
            cursor.execute("""
                SELECT 
                    p.position_id,
                    p.position_name,
                    p.position_type,
                    p.publisher_id,
                    p.publish_status,
                    DATE_FORMAT(p.publish_time, '%%Y-%%m-%%d %%H:%%i:%%s') as publish_time,
                    p.academic_year,
                    p.required_count,
                    p.workload_requirement,
                    p.salary_amount,
                    p.description,
                    p.requirements,
                    p.contact_info,
                    DATE_FORMAT(p.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at,
                    DATE_FORMAT(p.updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') as updated_at
                FROM position p
                WHERE p.position_id = %s
            """, (position_id,))
            updated_position = cursor.fetchone()

            return jsonify({
                'success': True,
                'message': '岗位发布成功',
                'data': updated_position
            }), 200

        except Exception as db_error:
            conn.rollback()
            print(f"发布岗位数据库错误: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '发布岗位失败',
                'code': 'PUBLISH_FAILED'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"发布岗位接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

# 关闭已发布岗位接口
@teacher_bp.route('/positions/<string:position_id>/close', methods=['POST'])
@jwt_required()
@teacher_required
def close_position(position_id):
    """关闭已发布岗位接口：将已发布状态岗位改为已关闭"""
    try:
        if not position_id or not position_id.strip():
            return jsonify({
                'success': False,
                'error': '岗位ID不能为空',
                'code': 'INVALID_POSITION_ID'
            }), 400

        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()

        try:
            # 1. 获取老师ID
            cursor.execute("SELECT teacher_id FROM teacher WHERE user_id = %s", (current_user_id,))
            teacher_result = cursor.fetchone()
            if not teacher_result:
                return jsonify({
                    'success': False,
                    'error': '老师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404
            teacher_id = teacher_result['teacher_id']

            # 2. 查询岗位信息
            cursor.execute("""
                SELECT position_id, publisher_id, publish_status
                FROM position 
                WHERE position_id = %s
            """, (position_id,))
            position = cursor.fetchone()

            if not position:
                return jsonify({
                    'success': False,
                    'error': '岗位不存在',
                    'code': 'POSITION_NOT_FOUND'
                }), 404

            # 3. 权限验证
            if position['publisher_id'] != teacher_id:
                return jsonify({
                    'success': False,
                    'error': '无权操作该岗位',
                    'code': 'PERMISSION_DENIED'
                }), 403

            # 4. 状态验证
            if position['publish_status'] != '已发布':
                return jsonify({
                    'success': False,
                    'error': f'只有已发布状态的岗位可以关闭，当前状态为: {position["publish_status"]}',
                    'code': 'INVALID_STATUS'
                }), 400

            # 5. 执行关闭操作（增加状态条件检查，防止并发修改）
            conn.autocommit = False
            current_time = datetime.now()
            cursor.execute("""
                UPDATE position 
                SET publish_status = '已关闭',
                    publish_time = NULL,
                    updated_at = %s
                WHERE position_id = %s
                  AND publish_status = '已发布'
            """, (current_time, position_id))
            
            # 检查是否真的更新了记录（rowcount为0表示状态已变更或被其他操作修改）
            if cursor.rowcount == 0:
                conn.rollback()
                return jsonify({
                    'success': False,
                    'error': '岗位状态已变更，无法关闭（可能已被关闭或修改）',
                    'code': 'STATUS_CHANGED'
                }), 409
            
            conn.commit()

            # 6. 记录操作日志
            cursor.execute("SELECT username FROM user WHERE user_id = %s", (current_user_id,))
            user_info = cursor.fetchone()
            username = user_info['username'] if user_info else 'unknown'
            ip_address = get_client_ip()
            add_operation_log(
                current_user_id,
                username,
                '岗位管理',
                f'关闭岗位：{position["position_id"]}',
                ip_address
            )

            # 7. 查询更新后的数据
            cursor.execute("""
                SELECT 
                    p.position_id,
                    p.position_name,
                    p.publish_status,
                    DATE_FORMAT(p.updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') as updated_at
                FROM position p
                WHERE p.position_id = %s
            """, (position_id,))
            updated_position = cursor.fetchone()

            return jsonify({
                'success': True,
                'message': '岗位已成功关闭',
                'data': updated_position
            }), 200

        except Exception as db_error:
            conn.rollback()
            print(f"关闭岗位数据库错误: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '关闭岗位失败',
                'code': 'CLOSE_FAILED'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"关闭岗位接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

#该接口用于教师查看申请自己发布岗位（且处于待审核状态）的学生详情，
# 包含学生基本信息、课程成绩、科研成果和培养环节等信息，为教师审核申请提供参考依据
@teacher_bp.route('/students/<string:student_id>/details', methods=['GET'])
@jwt_required()
@teacher_required
def get_student_details(student_id):
    """查看学生详情接口，用于审核申请依据"""
    try:
        if not student_id or not student_id.strip():
            return jsonify({
                'success': False,
                'error': '学生ID不能为空',
                'code': 'INVALID_STUDENT_ID'
            }), 400

        # 获取当前教师信息，用于验证权限（确保只能查看自己发布岗位的申请者）
        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()

        try:
            # 1. 获取教师ID
            cursor.execute("SELECT teacher_id FROM teacher WHERE user_id = %s", (current_user_id,))
            teacher_result = cursor.fetchone()
            if not teacher_result:
                return jsonify({
                    'success': False,
                    'error': '教师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404
            teacher_id = teacher_result['teacher_id']

            # 2. 验证该学生是否申请了当前教师发布的岗位（且存在待审核申请）
            cursor.execute("""
                SELECT COUNT(*) as count FROM application a
                JOIN position p ON a.position_id = p.position_id
                WHERE a.student_id = %s 
                  AND p.publisher_id = %s
                  AND a.application_status = '待审核'
            """, (student_id, teacher_id))

            if cursor.fetchone()['count'] == 0:
                return jsonify({
                    'success': False,
                    'error': '无权限查看该学生详情或该学生无待审核申请',
                    'code': 'PERMISSION_DENIED'
                }), 403

            # 3. 获取学生基本信息
            cursor.execute("""
                SELECT 
                    s.student_id,
                    s.name,
                    s.enrollment_year,
                    s.major,
                    s.gender,
                    s.archive_transferred,
                    s.is_full_time,
                    s.has_salary,
                    s.is_delayed,
                    s.supervisor_id,
                    s.student_status,
                    s.current_gpa,
                    s.comprehensive_score,
                    DATE_FORMAT(s.created_at, '%%Y-%%m-%%d') as created_at,
                    u.email,
                    u.phone
                FROM phd_student s
                JOIN user u ON s.user_id = u.user_id
                WHERE s.student_id = %s
            """, (student_id,))

            student_info = cursor.fetchone()
            if not student_info:
                return jsonify({
                    'success': False,
                    'error': '学生信息不存在',
                    'code': 'STUDENT_NOT_FOUND'
                }), 404

            # 4. 获取课程成绩信息
            cursor.execute("""
                SELECT 
                    cs.score_id,
                    cs.course_code,
                    c.course_name,
                    c.course_type,
                    c.credit,
                    cs.semester,
                    cs.score,
                    cs.grade_point,
                    DATE_FORMAT(cs.created_at, '%%Y-%%m-%%d') as created_at
                FROM course_score cs
                JOIN course c ON cs.course_code = c.course_code
                WHERE cs.student_id = %s
                ORDER BY cs.semester DESC
            """, (student_id,))
            course_scores = cursor.fetchall()

            # 5. 获取科研成果信息
            cursor.execute("""
                SELECT 
                    ra.achievement_id,
                    ra.achievement_type,
                    ra.title,
                    ra.publication_source,
                    ra.author_rank,
                    ra.total_authors,
                    DATE_FORMAT(ra.publication_date, '%%Y-%%m-%%d') as publication_date,
                    DATE_FORMAT(ra.created_at, '%%Y-%%m-%%d') as created_at
                FROM research_achievement ra
                WHERE ra.student_id = %s
                ORDER BY ra.publication_date DESC
            """, (student_id,))
            research_achievements = cursor.fetchall()

            # 6. 获取培养环节信息
            cursor.execute("""
                SELECT 
                    tp.progress_id,
                    tp.milestone_name,
                    tp.milestone_type,
                    tp.required_by_year,
                    DATE_FORMAT(tp.planned_date, '%%Y-%%m-%%d') as planned_date,
                    DATE_FORMAT(tp.actual_date, '%%Y-%%m-%%d') as actual_date,
                    tp.completion_status,
                    tp.completion_score,
                    DATE_FORMAT(tp.created_at, '%%Y-%%m-%%d') as created_at
                FROM training_progress tp
                WHERE tp.student_id = %s
                ORDER BY tp.required_by_year ASC
            """, (student_id,))
            training_progresses = cursor.fetchall()

            # 7. 整理响应数据
            return jsonify({
                'success': True,
                'message': '获取学生详情成功',
                'data': {
                    'basic_info': student_info,
                    'course_scores': course_scores,
                    'research_achievements': research_achievements,
                    'training_progresses': training_progresses
                }
            }), 200

        except Exception as db_error:
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '查询学生详情失败',
                'code': 'DATABASE_ERROR'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"查看学生详情接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

# 教师端申请详情接口（必须在 /applications 之前定义，因为Flask按顺序匹配路由）
@teacher_bp.route('/applications/<int:application_id>', methods=['GET'])
@jwt_required()
@teacher_required
def get_application_detail(application_id):
    """获取申请详情（教师端）"""
    try:
        # 获取当前登录用户ID
        current_user_id = get_jwt_identity()

        # 验证参数
        if not application_id or application_id <= 0:
            return jsonify({
                'success': False,
                'error': '申请ID无效',
                'code': 'INVALID_APPLICATION_ID'
            }), 400

        conn, cursor = get_db_dict_cursor()

        try:
            # 1. 获取教师ID
            cursor.execute("SELECT teacher_id FROM teacher WHERE user_id = %s", (current_user_id,))
            teacher_result = cursor.fetchone()
            if not teacher_result:
                return jsonify({
                    'success': False,
                    'error': '教师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404
            teacher_id = teacher_result['teacher_id']

            # 2. 查询申请详情（只允许查看自己发布岗位的申请）
            cursor.execute("""
                SELECT 
                    a.application_id,
                    DATE_FORMAT(a.application_time, '%%Y-%%m-%%d %%H:%%i:%%s') as application_time,
                    a.application_status,
                    a.personal_statement,
                    a.attachment,
                    a.supervisor_feedback as application_no,
                    DATE_FORMAT(a.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at,
                    DATE_FORMAT(a.updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') as updated_at,

                    p.position_id,
                    p.position_name,
                    p.position_type,
                    p.publisher_id,
                    DATE_FORMAT(p.publish_time, '%%Y-%%m-%%d %%H:%%i:%%s') as publish_time,
                    p.academic_year,
                    p.required_count,
                    p.workload_requirement,
                    p.salary_amount,
                    p.description,
                    p.requirements,
                    p.contact_info,

                    s.student_id,
                    s.name as student_name,
                    s.major as student_major,
                    s.enrollment_year as student_enrollment_year,
                    s.current_gpa as student_gpa,
                    s.comprehensive_score as student_score,
                    s.gender,
                    s.archive_transferred,
                    s.is_full_time,
                    s.has_salary,
                    s.is_delayed,
                    
                    u.email as student_email,
                    u.phone as student_phone

                FROM application a
                INNER JOIN position p ON a.position_id = p.position_id
                INNER JOIN phd_student s ON a.student_id = s.student_id
                INNER JOIN user u ON s.user_id = u.user_id
                WHERE a.application_id = %s AND p.publisher_id = %s
            """, (application_id, teacher_id))

            application = cursor.fetchone()

            if not application:
                return jsonify({
                    'success': False,
                    'error': '申请不存在或无权限查看',
                    'code': 'APPLICATION_NOT_FOUND'
                }), 404

            # 3. 查询该岗位的申请统计
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_applicants,
                    SUM(CASE WHEN application_status = '已通过' THEN 1 ELSE 0 END) as passed_count,
                    SUM(CASE WHEN application_status = '待审核' THEN 1 ELSE 0 END) as pending_count,
                    SUM(CASE WHEN application_status = '已拒绝' THEN 1 ELSE 0 END) as rejected_count
                FROM application 
                WHERE position_id = %s
            """, (application['position_id'],))

            stats_result = cursor.fetchone()

            cursor.close()
            conn.close()

            # 4. 构建响应数据
            application_data = {
                'application_info': {
                    'application_id': application['application_id'],
                    'application_no': application['application_no'],
                    'application_time': application['application_time'],
                    'application_status': application['application_status'],
                    'personal_statement': application['personal_statement'],
                    'attachment': application['attachment'],  # 附件URL
                    'created_at': application['created_at'],
                    'updated_at': application['updated_at']
                },
                'student_info': {
                    'student_id': application['student_id'],
                    'name': application['student_name'],
                    'major': application['student_major'],
                    'enrollment_year': application['student_enrollment_year'],
                    'gpa': float(application['student_gpa']) if application['student_gpa'] else 0.0,
                    'comprehensive_score': float(application['student_score']) if application['student_score'] else 0.0,
                    'gender': '男' if application['gender'] == 'M' else '女',
                    'email': application['student_email'],
                    'phone': application['student_phone'],
                    'archive_transferred': bool(application['archive_transferred']),
                    'is_full_time': bool(application['is_full_time']),
                    'has_salary': bool(application['has_salary']),
                    'is_delayed': bool(application['is_delayed'])
                },
                'position_info': {
                    'position_id': application['position_id'],
                    'position_name': application['position_name'],
                    'position_type': application['position_type'],
                    'publish_time': application['publish_time'],
                    'academic_year': application['academic_year'],
                    'required_count': application['required_count'],
                    'workload_requirement': float(application['workload_requirement']) if application['workload_requirement'] else 0.0,
                    'salary_amount': float(application['salary_amount']) if application['salary_amount'] else 0.0,
                    'description': application['description'],
                    'requirements': application['requirements'],
                    'contact_info': application['contact_info']
                },
                'position_stats': {
                    'total_applicants': stats_result['total_applicants'] if stats_result else 0,
                    'passed_count': stats_result['passed_count'] if stats_result else 0,
                    'pending_count': stats_result['pending_count'] if stats_result else 0,
                    'rejected_count': stats_result['rejected_count'] if stats_result else 0,
                    'competition_ratio': round(stats_result['total_applicants'] / max(application['required_count'], 1), 2)
                    if stats_result and application['required_count'] > 0 else 0.0
                }
            }

            return jsonify({
                'success': True,
                'message': '获取申请详情成功',
                'data': application_data
            }), 200

        except Exception as e:
            cursor.close()
            conn.close()
            raise e

    except Exception as e:
        print(f"获取申请详情失败: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '获取申请详情失败',
            'code': 'GET_APPLICATION_DETAIL_FAILED'
        }), 500

#待审核申请列表接口
@teacher_bp.route('/applications', methods=['GET'])
@jwt_required()
@teacher_required
def get_pending_applications():
    """待审核申请列表接口：获取当前教师发布岗位的待审核申请"""
    try:
        # 1. 获取分页参数（前端可选传，默认page=1，page_size=10）
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        offset = (page - 1) * page_size  # 计算偏移量

        # 2. 获取当前教师信息
        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()

        try:
            # 2.1 根据user_id查询teacher_id
            cursor.execute("SELECT teacher_id FROM teacher WHERE user_id = %s", (current_user_id,))
            teacher_info = cursor.fetchone()
            if not teacher_info:
                return jsonify({
                    'success': False,
                    'error': '教师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404
            teacher_id = teacher_info['teacher_id']

            # 2.2 查询待审核申请总数（用于分页）
            cursor.execute("""
                SELECT COUNT(*) as total FROM application a
                JOIN position p ON a.position_id = p.position_id
                WHERE p.publisher_id = %s 
                  AND a.application_status = '待审核'
            """, (teacher_id,))
            total = cursor.fetchone()['total']

            # 2.3 查询待审核申请列表（关联岗位、学生信息）
            cursor.execute("""
                SELECT 
                    a.application_id,
                    a.student_id,
                    a.position_id,
                    a.application_time,
                    a.application_status,
                    a.personal_statement,
                    -- 岗位信息
                    p.position_name,
                    p.position_type,
                    p.academic_year,
                    -- 学生基本信息
                    s.name as student_name,
                    s.major,
                    s.current_gpa,
                    s.student_status
                FROM application a
                JOIN position p ON a.position_id = p.position_id
                JOIN phd_student s ON a.student_id = s.student_id
                WHERE p.publisher_id = %s 
                  AND a.application_status = '待审核'
                ORDER BY a.application_time DESC  -- 最新申请在前
                LIMIT %s OFFSET %s
            """, (teacher_id, page_size, offset))
            applications = cursor.fetchall()

            # 3. 整理响应数据
            return jsonify({
                'success': True,
                'message': '获取待审核申请列表成功',
                'data': {
                    'applications': applications,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total': total,
                        'total_pages': (total + page_size - 1) // page_size  # 总页数
                    }
                }
            }), 200

        except Exception as db_error:
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '查询待审核申请失败',
                'code': 'DATABASE_ERROR'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"待审核申请列表接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

#批量审核申请接口
@teacher_bp.route('/applications/batch-review', methods=['PUT'])
@jwt_required()
@teacher_required
def batch_review_applications():
    """批量审核申请接口：更新申请状态和反馈"""
    try:
        # 1. 获取请求体参数
        data = request.get_json(force=True)
        if not data:
            return jsonify({
                'success': False,
                'error': '请求参数不能为空',
                'code': 'INVALID_PARAMS'
            }), 400

        # 1.1 提取参数（支持两种批量方式，这里选择更灵活的数组方式）
        applications = data.get('applications', [])
        if not isinstance(applications, list) or len(applications) == 0:
            return jsonify({
                'success': False,
                'error': '请传入需要审核的申请列表',
                'code': 'INVALID_APPLICATION_LIST'
            }), 400

        # 2. 获取当前教师信息
        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()

        try:
            # 2.1 查询teacher_id
            cursor.execute("SELECT teacher_id FROM teacher WHERE user_id = %s", (current_user_id,))
            teacher_info = cursor.fetchone()
            if not teacher_info:
                return jsonify({
                    'success': False,
                    'error': '教师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404
            teacher_id = teacher_info['teacher_id']

            # 3. 初始化审核结果
            success_count = 0
            fail_details = []

            # 4. 遍历申请列表，逐个审核（支持不同申请设置不同状态和反馈）
            for item in applications:
                application_id = item.get('application_id')
                status = item.get('status')
                feedback = item.get('feedback', '')  # 反馈可选，默认为空

                # 4.1 校验单个申请参数
                if not application_id or not status:
                    fail_details.append({
                        'application_id': application_id,
                        'reason': '申请ID或审核状态不能为空'
                    })
                    continue

                # 4.2 校验状态是否合法（仅允许改为已通过/已拒绝）
                if status not in ['已通过', '已拒绝']:
                    fail_details.append({
                        'application_id': application_id,
                        'reason': '审核状态仅支持：已通过、已拒绝'
                    })
                    continue

                # 4.3 执行原子更新操作（使用状态条件检查，防止重复审核）
                # 在UPDATE中直接检查状态和权限，确保原子性
                cursor.execute("""
                    UPDATE application 
                    SET application_status = %s, 
                        supervisor_feedback = %s,
                        updated_at = NOW()
                    WHERE application_id = %s 
                      AND application_status = '待审核'
                      AND EXISTS (
                          SELECT 1 FROM position p 
                          WHERE p.position_id = application.position_id 
                            AND p.publisher_id = %s
                      )
                """, (status, feedback, application_id, teacher_id))

                # 检查是否真的更新了记录（rowcount为0表示没有符合条件的记录）
                if cursor.rowcount == 0:
                    fail_details.append({
                        'application_id': application_id,
                        'reason': '申请不存在、已被其他老师审核或非当前教师发布的岗位申请'
                    })
                    continue
                else:
                    success_count += 1

            # 5. 提交事务
            conn.commit()

            # 6. 记录操作日志
            cursor.execute("SELECT username FROM user WHERE user_id = %s", (current_user_id,))
            user_info = cursor.fetchone()
            username = user_info['username'] if user_info else 'unknown'
            ip_address = get_client_ip()
            status_summary = {}
            for item in applications:
                status = item.get('status', '')
                status_summary[status] = status_summary.get(status, 0) + 1
            status_desc = ', '.join([f'{k}:{v}个' for k, v in status_summary.items()])
            add_operation_log(
                current_user_id,
                username,
                '申请审核',
                f'批量审核申请，共{success_count}个成功，{status_desc}',
                ip_address
            )

            # 7. 整理响应数据
            return jsonify({
                'success': True,
                'message': '批量审核完成',
                'data': {
                    'success_count': success_count,
                    'fail_count': len(fail_details),
                    'fail_details': fail_details
                }
            }), 200

        except Exception as db_error:
            # 回滚事务
            conn.rollback()
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '批量审核申请失败',
                'code': 'DATABASE_ERROR'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"批量审核申请接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

#待审核工作量列表接口
@teacher_bp.route('/workload', methods=['GET'])
@jwt_required()
@teacher_required
def get_pending_workloads():
    """工作量列表接口：获取当前教师发布岗位的工作量（支持按状态筛选）"""
    try:
        # 1. 获取分页参数（前端可选传，默认page=1，page_size=10）
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        offset = (page - 1) * page_size  # 计算偏移量
        
        # 1.1 获取状态筛选参数（可选：待确认、已确认、已驳回，不传则默认只返回待确认）
        status_filter = request.args.get('status', '').strip()

        # 2. 获取当前教师信息（从JWT的user_id关联到teacher_id）
        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()

        try:
            # 2.1 根据user_id查询teacher_id（teacher表的user_id是int类型，关联user表的user_id）
            cursor.execute("""
                SELECT t.teacher_id FROM teacher t
                WHERE t.user_id = %s
            """, (current_user_id,))
            teacher_info = cursor.fetchone()
            if not teacher_info:
                return jsonify({
                    'success': False,
                    'error': '教师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404
            teacher_id = teacher_info['teacher_id']

            # 2.2 构建状态筛选条件
            status_condition = ""
            status_params = []
            if status_filter:
                # 验证状态值是否合法
                valid_statuses = ['待确认', '已确认', '已驳回']
                if status_filter in valid_statuses:
                    status_condition = " AND w.workload_status = %s"
                    status_params.append(status_filter)
                else:
                    # 如果传入了无效的状态值，默认返回待确认
                    status_condition = " AND w.workload_status = '待确认'"
            else:
                # 默认只返回待确认的工作量（保持向后兼容）
                status_condition = " AND w.workload_status = '待确认'"

            # 2.3 查询工作量总数（用于分页，排除岗位为草稿的情况）
            count_query = """
                SELECT COUNT(*) as total FROM workload w
                JOIN position p ON w.position_id = p.position_id
                WHERE p.publisher_id = %s 
                  AND p.publish_status != '草稿'
            """ + status_condition
            cursor.execute(count_query, [teacher_id] + status_params)
            total = cursor.fetchone()['total']

            # 2.4 查询工作量列表（关联岗位、学生信息，返回核心字段）
            query = """
                SELECT 
                    w.workload_id,
                    w.student_id,
                    w.position_id,
                    w.work_date,
                    w.work_hours,
                    w.work_content,
                    w.attachment,
                    w.workload_status,
                    w.created_at,
                    -- 岗位信息
                    p.position_name,
                    p.position_type,
                    -- 学生信息（仅返回学号、姓名）
                    s.name as student_name
                FROM workload w
                JOIN position p ON w.position_id = p.position_id
                JOIN phd_student s ON w.student_id = s.student_id
                WHERE p.publisher_id = %s 
                  AND p.publish_status != '草稿'
            """ + status_condition + """
                ORDER BY w.work_date DESC  # 按工作日期倒序
                LIMIT %s OFFSET %s
            """
            cursor.execute(query, [teacher_id] + status_params + [page_size, offset])
            workloads = cursor.fetchall()

            # 3. 整理响应数据
            return jsonify({
                'success': True,
                'message': '获取待审核工作量列表成功',
                'data': {
                    'workloads': workloads,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total': total,
                        'total_pages': (total + page_size - 1) // page_size  # 总页数
                    }
                }
            }), 200

        except Exception as db_error:
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '查询待审核工作量失败',
                'code': 'DATABASE_ERROR'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"待审核工作量列表接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

#审核工作量接口
@teacher_bp.route('/workload/<int:workload_id>/review', methods=['PUT'])
@jwt_required()
@teacher_required
def review_workload(workload_id):
    """审核工作量接口：更新工作量状态、评语、评分、确认人等信息"""
    try:
        # 1. 获取请求体参数
        data = request.get_json(force=True)
        if not data:
            return jsonify({
                'success': False,
                'error': '请求参数不能为空',
                'code': 'INVALID_PARAMS'
            }), 400

        # 1.1 提取并校验核心参数
        new_status = data.get('status')  # 必选：已确认/已驳回
        comment = data.get('comment', '')  # 可选：评语，默认为空
        score = data.get('score')  # 可选：1-5分，仅已确认时必填

        # 校验状态是否合法
        if new_status not in ['已确认', '已驳回']:
            return jsonify({
                'success': False,
                'error': '审核状态仅支持：已确认、已驳回',
                'code': 'INVALID_STATUS'
            }), 400

        # 校验评分：已确认时必须是1-5的整数，驳回时忽略
        if new_status == '已确认':
            if not isinstance(score, int) or score < 1 or score > 5:
                return jsonify({
                    'success': False,
                    'error': '已确认状态下，工作态度评分必须是1-5的整数',
                    'code': 'INVALID_SCORE'
                }), 400
        else:
            score = None  # 驳回时评分置空

        # 2. 获取当前教师信息
        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()

        try:
            # 2.1 查询教师的teacher_id和姓名（confirmed_by存储teacher_id，也可改为姓名，根据需求调整）
            cursor.execute("""
                SELECT t.teacher_id, t.name FROM teacher t
                WHERE t.user_id = %s
            """, (current_user_id,))
            teacher_info = cursor.fetchone()
            if not teacher_info:
                return jsonify({
                    'success': False,
                    'error': '教师信息不存在',
                    'code': 'TEACHER_NOT_FOUND'
                }), 404
            teacher_id = teacher_info['teacher_id']
            teacher_name = teacher_info['name']

            # 2.2 执行原子更新操作（使用状态条件检查，防止重复审核）
            current_time = datetime.now()
            cursor.execute("""
                UPDATE workload 
                SET workload_status = %s,
                    supervisor_comment = %s,
                    work_attitude_score = %s,
                    confirmed_by = %s,
                    confirmation_time = %s,
                    updated_at = %s
                WHERE workload_id = %s 
                  AND workload_status = '待确认'
                  AND EXISTS (
                      SELECT 1 FROM position p 
                      WHERE p.position_id = workload.position_id 
                        AND p.publisher_id = %s
                        AND p.publish_status != '草稿'
                  )
            """, (new_status, comment, score, teacher_id, current_time, current_time, workload_id, teacher_id))

            # 检查是否真的更新了记录（rowcount为0表示没有符合条件的记录）
            if cursor.rowcount == 0:
                conn.rollback()
                return jsonify({
                    'success': False,
                    'error': '工作量不存在、已被审核或非当前教师发布的岗位工作量',
                    'code': 'INVALID_WORKLOAD'
                }), 403

            conn.commit()

            # 3. 记录操作日志
            cursor.execute("SELECT username FROM user WHERE user_id = %s", (current_user_id,))
            user_info = cursor.fetchone()
            username = user_info['username'] if user_info else 'unknown'
            ip_address = get_client_ip()
            # 获取工作量信息用于日志
            cursor.execute("""
                SELECT w.work_date, w.work_hours, s.name as student_name
                FROM workload w
                JOIN phd_student s ON w.student_id = s.student_id
                WHERE w.workload_id = %s
            """, (workload_id,))
            workload_info = cursor.fetchone()
            workload_desc = f'工作量ID:{workload_id}'
            if workload_info:
                workload_desc = f'{workload_info["student_name"]}的工作量（{workload_info["work_date"]}，{workload_info["work_hours"]}小时）'
            add_operation_log(
                current_user_id,
                username,
                '工作量审核',
                f'{new_status}{workload_desc}，评分：{score if score else "无"}',
                ip_address
            )

            # 4. 整理响应数据
            return jsonify({
                'success': True,
                'message': '工作量审核成功',
                'data': {
                    'workload_id': workload_id,
                    'new_status': new_status,
                    'confirmed_by': teacher_id,
                    'confirmation_time': current_time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }), 200

        except Exception as db_error:
            conn.rollback()  # 异常时回滚事务
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '审核工作量失败',
                'code': 'DATABASE_ERROR'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"审核工作量接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500




# 获取系统配置接口（教师端只读，仅返回默认招募人数）
@teacher_bp.route('/config', methods=['GET'])
@jwt_required()
@teacher_required
def get_system_config_for_teacher():
    """获取系统配置接口（教师端只读，仅返回默认招募人数等教师需要的信息）"""
    conn, cursor = None, None
    try:
        conn, cursor = get_db_dict_cursor()
        
        # 从operation_log表中查询最新的系统配置记录
        # 配置信息存储在operation_desc字段中，格式：更新系统配置：工作量填报截止日期=XXX，默认岗位招募人数=XXX，奖学金核算方式=XXX
        cursor.execute("""
            SELECT operation_desc, operation_time
            FROM operation_log
            WHERE operation_type = '系统配置'
              AND operation_desc LIKE '更新系统配置：%'
            ORDER BY operation_time DESC
            LIMIT 1
        """)
        latest_config = cursor.fetchone()
        
        # 默认配置值
        result = {
            'default_recruit_count': 1
        }
        
        # 如果找到配置记录，解析operation_desc
        if latest_config and latest_config['operation_desc']:
            import re
            desc = latest_config['operation_desc']
            
            # 解析默认岗位招募人数
            match = re.search(r'默认岗位招募人数=(\d+)', desc)
            if match:
                try:
                    result['default_recruit_count'] = int(match.group(1))
                except ValueError:
                    pass
        
        return jsonify({
            'success': True,
            'data': result
        }), 200
        
    except Exception as e:
        print(f"获取系统配置失败: {e}")
        traceback.print_exc()
        # 返回默认值
        return jsonify({
            'success': True,
            'data': {
                'default_recruit_count': 1
            }
        }), 200
        
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception as e:
                print(f"关闭cursor时出错：{e}")
        if conn:
            try:
                conn.close()
            except Exception as e:
                print(f"关闭conn时出错：{e}")

# =====================
# 仪表盘图表数据接口
# =====================

@teacher_bp.route('/dashboard/position-heatmap', methods=['GET'])
@jwt_required()
@teacher_required
def get_teacher_position_heatmap():
    """
    教师端岗位申请热度图接口
    统计：按学年（X轴）、岗位类型（Y轴），统计本人发布岗位的「已通过+待审核」申请总数
    权限过滤：position.publisher_id = 当前登录教师的 teacher_id
    """
    conn, cursor = None, None
    try:
        # 获取当前登录教师信息
        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()
        
        # 获取教师ID
        cursor.execute("SELECT teacher_id FROM teacher WHERE user_id = %s", (current_user_id,))
        teacher_result = cursor.fetchone()
        if not teacher_result:
            return jsonify({
                'success': False,
                'error': '教师信息不存在',
                'code': 'TEACHER_NOT_FOUND',
                'data': {
                    'xData': [],
                    'yData': [],
                    'data': []
                }
            }), 404
        
        teacher_id = teacher_result['teacher_id']
        
        # 查询岗位申请热度数据：仅统计本人发布岗位的申请
        cursor.execute("""
            SELECT 
                p.academic_year as x_axis,
                p.position_type as y_axis,
                COUNT(a.application_id) as count
            FROM position p
            LEFT JOIN application a ON p.position_id = a.position_id
                AND a.application_status IN ('已通过', '待审核')
            WHERE p.publisher_id = %s
            GROUP BY p.academic_year, p.position_type
            ORDER BY p.academic_year, p.position_type
        """, (teacher_id,))
        
        results = cursor.fetchall()
        
        # 构建数据：提取唯一的学年和岗位类型
        x_data_set = set()
        y_data_set = set()
        data_map = {}  # {(academic_year, position_type): count}
        
        for row in results:
            x_val = row['x_axis']
            y_val = row['y_axis']
            count = row['count'] or 0
            
            if x_val and y_val:  # 确保值不为空
                x_data_set.add(x_val)
                y_data_set.add(y_val)
                data_map[(x_val, y_val)] = count
        
        # 排序并转换为列表
        x_data = sorted(list(x_data_set))
        y_data = sorted(list(y_data_set))
        
        # 构建热力图数据矩阵：ECharts 热力图需要 [x_index, y_index, value] 格式
        # 注意：ECharts 热力图中，x 轴对应第一维索引，y 轴对应第二维索引
        data_matrix = []
        if x_data and y_data:
            for x_idx, x_val in enumerate(x_data):
                for y_idx, y_val in enumerate(y_data):
                    count = data_map.get((x_val, y_val), 0)
                    data_matrix.append([x_idx, y_idx, int(count)])
        
        return jsonify({
            'success': True,
            'data': {
                'xData': x_data if x_data else [],
                'yData': y_data if y_data else [],
                'data': data_matrix
            }
        }), 200
        
    except Exception as e:
        print(f"获取岗位申请热度图数据失败: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '获取数据失败',
            'code': 'DATABASE_ERROR',
            'data': {
                'xData': [],
                'yData': [],
                'data': []
            }
        }), 500
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception as e:
                print(f"关闭cursor时出错：{e}")
        if conn:
            try:
                conn.close()
            except Exception as e:
                print(f"关闭conn时出错：{e}")


@teacher_bp.route('/dashboard/scholarship-pie', methods=['GET'])
@jwt_required()
@teacher_required
def get_teacher_scholarship_pie():
    """
    教师端奖学金发放统计饼图接口
    统计：按发放状态分组，统计本人岗位关联的奖学金数据
    权限过滤：position.publisher_id = 当前登录教师的 teacher_id
    """
    conn, cursor = None, None
    try:
        # 获取当前登录教师信息
        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()
        
        # 获取教师ID
        cursor.execute("SELECT teacher_id FROM teacher WHERE user_id = %s", (current_user_id,))
        teacher_result = cursor.fetchone()
        if not teacher_result:
            return jsonify({
                'success': False,
                'error': '教师信息不存在',
                'code': 'TEACHER_NOT_FOUND',
                'data': []
            }), 404
        
        teacher_id = teacher_result['teacher_id']
        
        # 查询奖学金发放统计：仅统计本人岗位关联的奖学金
        cursor.execute("""
            SELECT 
                s.payment_status,
                COUNT(*) as count,
                COALESCE(SUM(s.actual_amount), 0) as total_amount
            FROM scholarship s
            INNER JOIN position p ON s.position_id = p.position_id
            WHERE p.publisher_id = %s
            GROUP BY s.payment_status
        """, (teacher_id,))
        
        results = cursor.fetchall()
        
        # 构建饼图数据
        pie_data = []
        status_map = {
            '待发放': '#ff9800',
            '已发放': '#4caf50',
            '发放失败': '#f44336'
        }
        
        for row in results:
            status = row['payment_status']
            count = row['count'] or 0
            amount = float(row['total_amount'] or 0)
            color = status_map.get(status, '#999999')
            
            pie_data.append({
                'name': status,
                'value': count,
                'amount': amount,
                'itemStyle': {'color': color}
            })
        
        return jsonify({
            'success': True,
            'data': pie_data if pie_data else []
        }), 200
        
    except Exception as e:
        print(f"获取奖学金发放统计饼图数据失败: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '获取数据失败',
            'code': 'DATABASE_ERROR',
            'data': []
        }), 500
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception as e:
                print(f"关闭cursor时出错：{e}")
        if conn:
            try:
                conn.close()
            except Exception as e:
                print(f"关闭conn时出错：{e}")


@teacher_bp.route('/dashboard/workload-trend', methods=['GET'])
@jwt_required()
@teacher_required
def get_teacher_workload_trend():
    """
    教师端工作量完成趋势线接口
    统计：近12个月，每月「已确认」（workload_status='已确认'）的工作量总和
    权限过滤：position.publisher_id = 当前登录教师的 teacher_id
    """
    conn, cursor = None, None
    try:
        # 获取当前登录教师信息
        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()
        
        # 获取教师ID
        cursor.execute("SELECT teacher_id FROM teacher WHERE user_id = %s", (current_user_id,))
        teacher_result = cursor.fetchone()
        if not teacher_result:
            return jsonify({
                'success': False,
                'error': '教师信息不存在',
                'code': 'TEACHER_NOT_FOUND',
                'data': {
                    'months': [],
                    'hours': []
                }
            }), 404
        
        teacher_id = teacher_result['teacher_id']
        
        # 查询近12个月的工作量完成趋势：仅统计本人发布岗位的工作量
        cursor.execute("""
            SELECT 
                DATE_FORMAT(w.work_date, '%%Y-%%m') as month,
                COALESCE(SUM(w.work_hours), 0) as total_hours
            FROM workload w
            INNER JOIN position p ON w.position_id = p.position_id
            WHERE w.workload_status = '已确认'
                AND p.publisher_id = %s
                AND w.work_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
            GROUP BY DATE_FORMAT(w.work_date, '%%Y-%%m')
            ORDER BY month ASC
        """, (teacher_id,))
        
        results = cursor.fetchall()
        
        # 构建趋势线数据
        month_data = []
        hours_data = []
        
        for row in results:
            month = row['month']
            hours = float(row['total_hours'] or 0)
            if month:  # 确保月份不为空
                month_data.append(month)
                hours_data.append(hours)
        
        return jsonify({
            'success': True,
            'data': {
                'months': month_data if month_data else [],
                'hours': hours_data if hours_data else []
            }
        }), 200
        
    except Exception as e:
        print(f"获取工作量完成趋势线数据失败: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '获取数据失败',
            'code': 'DATABASE_ERROR',
            'data': {
                'months': [],
                'hours': []
            }
        }), 500
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception as e:
                print(f"关闭cursor时出错：{e}")
        if conn:
            try:
                conn.close()
            except Exception as e:
                print(f"关闭conn时出错：{e}")