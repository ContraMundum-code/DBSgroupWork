from flask import Blueprint, request, jsonify, g
from flask_jwt_extended import jwt_required, get_jwt_identity
from db.db_connection import get_db_connection, get_db_dict_cursor  # 统一使用字典游标
import bcrypt
import re
import traceback
from datetime import datetime, timedelta
from functools import wraps
import pandas as pd
from io import BytesIO
from flask import send_file

# 放在admin_bp定义之前，作为全局工具函数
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
        # 处理代理场景的IP
        ip = request.headers.get('X-Forwarded-For').split(',')[0].strip()
    else:
        ip = request.remote_addr or 'unknown'
    return ip

# 管理员模块蓝图
admin_bp = Blueprint('admin', __name__)

# 正则表达式
PASSWORD_PATTERN = r'^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d@$!%*#?&]{8,}$'  # 密码强度
EMAIL_PATTERN = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'  # 邮箱格式
PHONE_PATTERN = r'^1[3-9]\d{9}$'  # 手机号格式
TEACHER_ID_PATTERN = r'^T\d{3}$'  # 老师工号：T开头+3位数字
STUDENT_ID_PATTERN = r'^B\d{7}$'  # 学生学号：B开头+7位数字

# 保留原有导入，仅修改admin_required装饰器
def admin_required(f):
    """
    装饰器：验证当前用户是否是管理员，同时获取管理员信息并存储到g对象
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 修复点1：装饰器内的连接仅用于数据库验证，使用局部变量并在finally中安全关闭
        conn, cursor = None, None
        try:
            current_user_id = get_jwt_identity()
            print(f"【调试】从JWT获取的current_user_id: {current_user_id}，类型：{type(current_user_id)}")

            # 强制转换为整数
            try:
                current_user_id = int(current_user_id)
            except (ValueError, TypeError):
                print(f"【错误】user_id转换整数失败：{current_user_id}")
                return jsonify({
                    'success': False,
                    'error': '无效的用户ID格式',
                    'code': 'INVALID_USER_ID_FORMAT'
                }), 400
            print(f"【调试】转换后的current_user_id: {current_user_id}，类型：{type(current_user_id)}")

            # 存储管理员ID到g对象
            g.admin_user_id = current_user_id
            # 初始化管理员用户名
            g.admin_username = 'admin'

            # 硬编码管理员ID白名单（与auth.py中的admin_user_id一致，比如1）
            ADMIN_WHITE_LIST = [1]  # 可添加多个硬编码管理员ID
            if current_user_id in ADMIN_WHITE_LIST:
                # 硬编码管理员，查询用户名
                conn, cursor = get_db_dict_cursor()
                cursor.execute("SELECT username FROM user WHERE user_id = %s", (current_user_id,))
                user = cursor.fetchone()
                if user:
                    g.admin_username = user['username']
                print(f"【调试】硬编码管理员登录，跳过数据库验证")
                return f(*args, **kwargs)

            # 普通用户（包括数据库中的管理员）仍走数据库验证
            conn, cursor = get_db_dict_cursor()
            cursor.execute("""
                SELECT user_id, username, user_type, active 
                FROM user 
                WHERE user_id = %s
            """, (current_user_id,))
            user = cursor.fetchone()
            print(f"【调试】数据库查询结果（user_id={current_user_id}）：{user}")

            if not user:
                return jsonify({
                    'success': False,
                    'error': '用户不存在',
                    'code': 'USER_NOT_FOUND'
                }), 404

            if user['user_type'] != 'admin':
                return jsonify({
                    'success': False,
                    'error': '需要管理员权限',
                    'code': 'ADMIN_REQUIRED'
                }), 403

            if not user['active']:
                return jsonify({
                    'success': False,
                    'error': '管理员账号已被冻结',
                    'code': 'ADMIN_FROZEN'
                }), 403

            # 存储管理员用户名到g对象
            g.admin_username = user['username']

        except Exception as e:
            print(f"管理员权限验证错误: {e}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '权限验证失败',
                'code': 'AUTH_ERROR'
            }), 500
        finally:
            # 修复点2：安全关闭连接，添加非空判断和异常捕获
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
        return f(*args, **kwargs)  # 修复：原代码遗漏了返回函数执行结果

    return decorated_function

# ========== 原有接口：用户列表 ==========
@admin_bp.route('/users', methods=['GET'])
@jwt_required()
@admin_required
def get_users():
    """用户列表接口"""
    # 修复点3：初始化连接为None，统一在finally中关闭
    conn, cursor = None, None
    try:
        # 获取查询参数
        user_type = request.args.get('user_type')  # 用户类型筛选：student/teacher/admin
        active = request.args.get('active')  # 状态筛选：0/1
        username = request.args.get('username', '').strip()  # 用户名搜索
        email = request.args.get('email', '').strip()  # 邮箱搜索
        start_date = request.args.get('start_date', '').strip()  # 注册开始日期
        end_date = request.args.get('end_date', '').strip()  # 注册结束日期
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))

        # 验证分页参数
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:
            page_size = 20

        # 核心修复2：统一使用字典游标，替换原有的conn.cursor()
        conn, cursor = get_db_dict_cursor()

        # 1. 构建基础查询 - 查询user表并关联学生/老师表
        base_query = """
            SELECT 
                u.user_id,
                u.username,
                u.user_type,
                u.email,
                u.phone,
                u.active,
                u.last_login,
                DATE_FORMAT(u.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at,

                -- 学生信息（如果是学生）
                s.student_id,
                s.name as student_name,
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
                DATE_FORMAT(s.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as student_created_at,

                -- 老师信息（如果是老师）
                t.teacher_id,
                t.name as teacher_name,
                t.title,
                t.department,
                t.office_phone,
                DATE_FORMAT(t.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as teacher_created_at

            FROM user u
            LEFT JOIN phd_student s ON u.user_id = s.user_id AND u.user_type = 'student'
            LEFT JOIN teacher t ON u.user_id = t.user_id AND u.user_type = 'teacher'
            WHERE 1=1
        """

        query_params = []

        # 添加筛选条件
        if user_type and user_type in ['student', 'teacher', 'admin']:
            base_query += " AND u.user_type = %s"
            query_params.append(user_type)

        if active is not None:
            try:
                active_int = int(active)
                if active_int in [0, 1]:
                    base_query += " AND u.active = %s"
                    query_params.append(active_int)
            except ValueError:
                pass

        if username:
            base_query += " AND u.username LIKE %s"
            query_params.append(f"%{username}%")

        if email:
            base_query += " AND u.email LIKE %s"
            query_params.append(f"%{email}%")

        if start_date:
            try:
                datetime.strptime(start_date, '%Y-%m-%d')
                base_query += " AND DATE(u.created_at) >= %s"
                query_params.append(start_date)
            except ValueError:
                pass

        if end_date:
            try:
                datetime.strptime(end_date, '%Y-%m-%d')
                base_query += " AND DATE(u.created_at) <= %s"
                query_params.append(end_date)
            except ValueError:
                pass

        # 2. 计算总数（用于分页）
        count_query = "SELECT COUNT(*) as total FROM (" + base_query + ") as subquery"
        cursor.execute(count_query, query_params)
        count_result = cursor.fetchone()
        total_count = count_result['total'] if count_result else 0

        # 3. 添加分页和排序（按注册时间倒序）
        base_query += " ORDER BY u.created_at DESC LIMIT %s OFFSET %s"
        offset = (page - 1) * page_size
        query_params.extend([page_size, offset])

        # 4. 执行查询
        cursor.execute(base_query, query_params)
        users = cursor.fetchall()

        # 5. 格式化返回数据
        formatted_users = []
        for user in users:
            user_data = {
                'user_info': {
                    'user_id': user['user_id'],
                    'username': user['username'],
                    'user_type': user['user_type'],
                    'email': user['email'],
                    'phone': user['phone'],
                    'active': bool(user['active']),
                    'last_login': user['last_login'].isoformat() if user['last_login'] else None,
                    'created_at': user['created_at']
                }
            }

            # 添加学生信息（如果是学生）
            if user['user_type'] == 'student' and user['student_id']:
                user_data['student_info'] = {
                    'student_id': user['student_id'],
                    'name': user['student_name'],
                    'enrollment_year': user['enrollment_year'],
                    'major': user['major'],
                    'gender': user['gender'],
                    'gender_display': '男' if user['gender'] == 'M' else '女',
                    'archive_transferred': bool(user['archive_transferred']),
                    'is_full_time': bool(user['is_full_time']),
                    'has_salary': bool(user['has_salary']),
                    'is_delayed': bool(user['is_delayed']),
                    'student_status': user['student_status'],
                    'current_gpa': float(user['current_gpa']) if user['current_gpa'] else 0.0,
                    'comprehensive_score': float(user['comprehensive_score']) if user['comprehensive_score'] else 0.0,
                    'created_at': user['student_created_at']
                }

            # 添加老师信息（如果是老师）
            elif user['user_type'] == 'teacher' and user['teacher_id']:
                user_data['teacher_info'] = {
                    'teacher_id': user['teacher_id'],
                    'name': user['teacher_name'],
                    'title': user['title'],
                    'department': user['department'],
                    'office_phone': user['office_phone'],
                    'created_at': user['teacher_created_at']
                }

            formatted_users.append(user_data)

        # 6. 统计各类型用户数量
        cursor.execute("""
            SELECT 
                user_type,
                COUNT(*) as count,
                SUM(active) as active_count
            FROM user 
            GROUP BY user_type
        """)
        type_stats = cursor.fetchall()

        type_summary = {}
        for stat in type_stats:
            type_summary[stat['user_type']] = {
                'total': stat['count'],
                'active': stat['active_count'],
                'inactive': stat['count'] - stat['active_count']
            }

        # 7. 记录操作日志
        ip_address = get_client_ip()
        filter_desc = f"用户类型：{user_type or '全部'}, 状态：{active or '全部'}, 用户名：{username}, 邮箱：{email}, 日期范围：{start_date}至{end_date}"
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '用户管理',
            f'查询用户列表，分页：第{page}页，每页{page_size}条，筛选条件：{filter_desc}',
            ip_address
        )

        # 8. 构建响应
        return jsonify({
            'success': True,
            'message': '获取用户列表成功',
            'data': {
                'users': formatted_users,
                'summary': type_summary,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'total_pages': (total_count + page_size - 1) // page_size if page_size > 0 else 0
                },
                'filters': {
                    'user_type': user_type,
                    'active': active,
                    'username': username,
                    'email': email,
                    'start_date': start_date,
                    'end_date': end_date
                }
            }
        }), 200

    except ValueError as e:
        print(f"参数格式错误: {e}")
        return jsonify({
            'success': False,
            'error': '参数格式错误',
            'code': 'INVALID_PARAMETER'
        }), 400

    except Exception as e:
        print(f"数据库查询错误: {e}")
        traceback.print_exc()
        # 记录失败日志
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '用户管理',
            f'查询用户列表失败，错误原因：{str(e)[:100]}',
            ip_address
        )
        return jsonify({
            'success': False,
            'error': '查询用户列表失败',
            'code': 'DATABASE_ERROR'
        }), 500

    finally:
        # 修复点4：统一在finally中安全关闭连接，移除try块中的手动关闭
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

# ========== 原有接口：操作用户账号 ==========
@admin_bp.route('/users/<int:user_id>/status', methods=['PUT'])
@jwt_required()
@admin_required
def update_user_status(user_id):
    """操作用户账号接口（冻结/解冻）"""
    # 修复点5：初始化连接为None
    conn, cursor = None, None
    try:
        # 验证参数
        if not user_id or user_id <= 0:
            return jsonify({
                'success': False,
                'error': '用户ID无效',
                'code': 'INVALID_USER_ID'
            }), 400

        # 获取请求数据
        data = request.get_json(force=True)
        if not data:
            return jsonify({
                'success': False,
                'error': '请求体必须是JSON格式',
                'code': 'INVALID_JSON'
            }), 400

        # 获取当前登录管理员ID
        current_user_id = g.admin_user_id
        # 验证不能操作自己
        if current_user_id == user_id:
            return jsonify({
                'success': False,
                'error': '不能操作自己的账号',
                'code': 'CANNOT_OPERATE_SELF'
            }), 400

        # 提取要更新的状态
        active = data.get('active')
        if active is None:
            return jsonify({
                'success': False,
                'error': '缺少active字段',
                'code': 'MISSING_ACTIVE_FIELD'
            }), 400

        try:
            active_int = int(active)
            if active_int not in [0, 1]:
                return jsonify({
                    'success': False,
                    'error': 'active必须是0或1',
                    'code': 'INVALID_ACTIVE_VALUE'
                }), 400
        except (ValueError, TypeError):
            return jsonify({
                'success': False,
                'error': 'active必须是整数',
                'code': 'INVALID_ACTIVE_TYPE'
            }), 400

        # 核心修复：统一使用字典游标
        conn, cursor = get_db_dict_cursor()

        # 1. 查询用户信息
        cursor.execute("""
            SELECT user_id, username, user_type, active 
            FROM user 
            WHERE user_id = %s
        """, (user_id,))

        user = cursor.fetchone()

        if not user:
            return jsonify({
                'success': False,
                'error': '用户不存在',
                'code': 'USER_NOT_FOUND'
            }), 404

        # 2. 检查状态是否已相同
        if user['active'] == active_int:
            status_text = '已激活' if active_int == 1 else '已冻结'
            return jsonify({
                'success': False,
                'error': f'用户已经是{status_text}状态',
                'code': 'STATUS_ALREADY_SET'
            }), 400

        # 3. 开始事务
        conn.autocommit = False

        # 4. 更新用户状态
        cursor.execute("""
            UPDATE user 
            SET active = %s 
            WHERE user_id = %s
        """, (active_int, user_id))

        # 记录操作日志（可以记录到日志表或打印）
        action = '解冻' if active_int == 1 else '冻结'
        print(f"管理员操作: 用户 {user['username']} ({user_id}) 被{action}")

        conn.commit()  # 提交事务

        # 5. 查询更新后的信息
        cursor.execute("""
            SELECT 
                u.user_id,
                u.username,
                u.user_type,
                u.email,
                u.phone,
                u.active,
                DATE_FORMAT(u.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at,
                DATE_FORMAT(u.last_login, '%%Y-%%m-%%d %%H:%%i:%%s') as last_login
            FROM user u
            WHERE u.user_id = %s
        """, (user_id,))

        updated_user = cursor.fetchone()

        # 6. 记录操作日志
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '用户管理',
            f'{action}用户，用户ID：{user_id}，用户名：{user["username"]}，用户类型：{user["user_type"]}',
            ip_address
        )

        # 7. 返回成功响应
        return jsonify({
            'success': True,
            'message': f'用户账号已成功{action}',
            'data': updated_user
        }), 200

    except Exception as db_error:
        if conn:
            conn.rollback()  # 回滚事务
        print(f"数据库操作失败: {db_error}")
        traceback.print_exc()
        # 记录失败日志
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '用户管理',
            f'操作用户状态失败，用户ID：{user_id}，错误原因：{str(db_error)[:100]}',
            ip_address
        )
        return jsonify({
            'success': False,
            'error': '更新用户状态失败',
            'code': 'UPDATE_FAILED'
        }), 500

    finally:
        # 修复点6：统一在finally中安全关闭连接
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

# ========== 原有接口：创建老师账号 ==========
@admin_bp.route('/teachers', methods=['POST'])
@jwt_required()
@admin_required
def create_teacher():
    """创建老师账号接口（无需审核）"""
    conn, cursor = None, None
    try:
        # 1. 获取和验证请求参数
        data = request.get_json(force=True)
        if not data:
            return jsonify({
                'success': False,
                'error': '请求体必须是JSON格式',
                'code': 'INVALID_JSON'
            }), 400

        # 必填字段
        required_fields = [
            'teacher_id', 'username', 'password', 'name',
            'email', 'phone', 'title', 'department'
        ]
        missing_fields = [f for f in required_fields if f not in data or not data[f]]
        if missing_fields:
            return jsonify({
                'success': False,
                'error': f'缺少必填字段: {", ".join(missing_fields)}',
                'code': 'MISSING_FIELDS'
            }), 400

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

        # 验证老师工号格式
        if not re.match(TEACHER_ID_PATTERN, teacher_id):
            validation_errors.append('老师工号格式不正确，应为T开头后跟3位数字（如T001）')

        # 验证邮箱格式
        if not re.match(EMAIL_PATTERN, email):
            validation_errors.append('邮箱格式不正确')

        # 验证手机号格式
        if not re.match(PHONE_PATTERN, phone):
            validation_errors.append('手机号格式不正确')

        # 验证密码强度
        if not re.match(PASSWORD_PATTERN, password):
            validation_errors.append('密码必须至少8位，包含字母和数字')

        # 验证字段长度
        if len(username) > 20:
            validation_errors.append('用户名不能超过20字')
        if len(name) > 50:
            validation_errors.append('姓名不能超过50字')
        if len(title) > 50:
            validation_errors.append('职称不能超过50字')
        if len(department) > 100:
            validation_errors.append('部门不能超过100字')
        if office_phone and len(office_phone) > 20:
            validation_errors.append('办公室电话不能超过20字')

        if validation_errors:
            return jsonify({
                'success': False,
                'error': '; '.join(validation_errors),
                'code': 'VALIDATION_FAILED'
            }), 400

        # 核心修复：统一使用字典游标
        conn, cursor = get_db_dict_cursor()

        # 3. 检查唯一性
        # 检查老师工号唯一性
        cursor.execute("SELECT COUNT(*) as count FROM teacher WHERE teacher_id = %s", (teacher_id,))
        if cursor.fetchone()['count'] > 0:
            return jsonify({
                'success': False,
                'error': f'老师工号 {teacher_id} 已存在',
                'code': 'TEACHER_ID_EXISTS'
            }), 409

        # 检查用户名唯一性
        cursor.execute("SELECT COUNT(*) as count FROM user WHERE username = %s", (username,))
        if cursor.fetchone()['count'] > 0:
            return jsonify({
                'success': False,
                'error': f'用户名 {username} 已存在',
                'code': 'USERNAME_EXISTS'
            }), 409

        # 检查邮箱唯一性
        cursor.execute("SELECT COUNT(*) as count FROM user WHERE email = %s", (email,))
        if cursor.fetchone()['count'] > 0:
            return jsonify({
                'success': False,
                'error': f'邮箱 {email} 已注册',
                'code': 'EMAIL_EXISTS'
            }), 409

        # 4. 开始事务
        conn.autocommit = False

        # 生成密码哈希
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        current_time = datetime.now()

        # 5. 插入user表 - active设为1（已激活，无需审核）
        cursor.execute("""
            INSERT INTO user (username, password_hash, user_type, email, phone, active, created_at)
            VALUES (%s, %s, 'teacher', %s, %s, 1, %s)
        """, (username, password_hash, email, phone, current_time))

        # 获取自增的user_id
        user_id = cursor.lastrowid

        # 6. 插入teacher表
        cursor.execute("""
            INSERT INTO teacher (teacher_id, user_id, name, title, department, office_phone, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (teacher_id, user_id, name, title, department, office_phone, current_time))

        conn.commit()  # 提交事务

        # 7. 查询完整信息
        cursor.execute("""
            SELECT 
                u.user_id,
                u.username,
                u.email,
                u.phone,
                u.active,
                DATE_FORMAT(u.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as user_created_at,

                t.teacher_id,
                t.name,
                t.title,
                t.department,
                t.office_phone,
                DATE_FORMAT(t.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as teacher_created_at

            FROM user u
            INNER JOIN teacher t ON u.user_id = t.user_id
            WHERE u.user_id = %s
        """, (user_id,))

        teacher_info = cursor.fetchone()

        # 8. 记录操作日志
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '老师管理',
            f'创建老师账号，老师工号：{teacher_id}，用户名：{username}，姓名：{name}，院系：{department}',
            ip_address
        )

        # 9. 返回成功响应
        return jsonify({
            'success': True,
            'message': '老师账号创建成功（已激活）',
            'data': {
                'user_info': {
                    'user_id': teacher_info['user_id'],
                    'username': teacher_info['username'],
                    'user_type': 'teacher',
                    'email': teacher_info['email'],
                    'phone': teacher_info['phone'],
                    'active': bool(teacher_info['active']),
                    'created_at': teacher_info['user_created_at']
                },
                'teacher_info': {
                    'teacher_id': teacher_info['teacher_id'],
                    'name': teacher_info['name'],
                    'title': teacher_info['title'],
                    'department': teacher_info['department'],
                    'office_phone': teacher_info['office_phone'],
                    'created_at': teacher_info['teacher_created_at']
                },
                'login_credentials': {
                    'username': username,
                    'password': password  # 返回明文密码给管理员
                }
            }
        }), 201

    except Exception as e:
        if conn:
            conn.rollback()  # 回滚事务
        print(f"数据库操作错误: {e}")
        traceback.print_exc()
        # 记录失败日志
        ip_address = get_client_ip()
        teacher_id = data.get('teacher_id', '未知') if 'data' in locals() else '未知'
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '老师管理',
            f'创建老师账号失败，老师工号：{teacher_id}，错误原因：{str(e)[:100]}',
            ip_address
        )
        return jsonify({
            'success': False,
            'error': '创建老师账号失败',
            'code': 'DATABASE_ERROR'
        }), 500

    finally:
        # 修复点8：统一在finally中安全关闭连接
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

# ========== 新增接口：批量计算奖学金 ==========
@admin_bp.route('/scholarships/calculate', methods=['POST'])
@jwt_required()
@admin_required
def calculate_scholarship():
    """批量计算学生奖学金接口（按学年计算，每个学年一条记录）"""
    conn, cursor = None, None
    try:
        # 1. 接收并校验请求参数
        data = request.get_json(force=True)
        if not data:
            return jsonify({
                'success': False,
                'error': '请求体必须是JSON格式',
                'code': 'INVALID_JSON'
            }), 400

        academic_year = data.get('academic_year')
        force_update = data.get('force_update', False)

        # 校验学年格式：必须是XXXX-XXXX格式
        if not academic_year or len(academic_year) != 9 or '-' not in academic_year:
            return jsonify({
                'success': False,
                'error': '学年格式错误，需为XXXX-XXXX（如2024-2025）',
                'code': 'INVALID_ACADEMIC_YEAR'
            }), 400

        # 解析学年，验证跨度
        try:
            year_parts = academic_year.split('-')
            start_year = int(year_parts[0])
            end_year = int(year_parts[1])
        except (ValueError, IndexError):
            return jsonify({
                'success': False,
                'error': '学年格式错误，需为XXXX-XXXX（如2024-2025）',
                'code': 'INVALID_ACADEMIC_YEAR'
            }), 400

        # 验证学年跨度：必须是连续的两年（起始年份+1 = 终止年份）
        if end_year != start_year + 1:
            return jsonify({
                'success': False,
                'error': '学年跨度错误，仅支持单个学年（起始年份+1 = 终止年份，如：2024-2025），不允许跨多个学年',
                'code': 'INVALID_YEAR_RANGE'
            }), 400

        # 2. 初始化数据库连接
        conn, cursor = get_db_dict_cursor()
        result = {
            "new_count": 0,    # 新增记录数
            "update_count": 0, # 更新记录数
            "skip_count": 0    # 已存在且未强制更新的记录数
        }

        # 3. 查询所有在读的博士生
        cursor.execute("""
            SELECT student_id FROM phd_student WHERE student_status = '在读'
        """)
        students = cursor.fetchall()
        if not students:
            # 记录操作日志
            ip_address = get_client_ip()
            add_operation_log(
                g.admin_user_id,
                g.admin_username,
                '奖学金管理',
                f'计算{academic_year}学年奖学金，暂无在读学生，无需计算',
                ip_address
            )
            return jsonify({
                'success': True,
                'message': '暂无在读学生，无需计算奖学金',
                'data': result
            }), 200

        # 4. 为每个学生计算该学年的奖学金
        conn.autocommit = False  # 开启事务，批量处理
        current_time = datetime.now()

        # 计算统计周期（该学年：起始年7月1日-终止年6月30日）
        statistics_period_start = f"{start_year}-07-01"
        statistics_period_end = f"{end_year}-06-30"

        for student in students:
            student_id = student['student_id']

            # 4.1 计算该学生该学年总奖学金（匹配academic_year等于该学年的岗位）
            cursor.execute("""
                SELECT IFNULL(SUM(p.salary_amount), 0.00) AS total_amount
                FROM workload w
                JOIN position p ON w.position_id = p.position_id
                WHERE w.student_id = %s 
                  AND w.workload_status = '已确认'
                  AND p.academic_year = %s
                GROUP BY w.student_id
            """, (student_id, academic_year))
            total_result = cursor.fetchone()
            total_amount = total_result['total_amount'] if total_result else 0.00

            # 4.2 统计该学生该学年的完成工作量（总时长）
            cursor.execute("""
                SELECT IFNULL(SUM(w.work_hours), 0.00) AS completed_workload
                FROM workload w
                JOIN position p ON w.position_id = p.position_id
                WHERE w.student_id = %s 
                  AND w.workload_status = '已确认'
                  AND p.academic_year = %s
            """, (student_id, academic_year))
            workload_result = cursor.fetchone()
            completed_workload = workload_result['completed_workload'] if workload_result else 0.00

            # 4.3 统计该学生该学年的要求工作量（所有关联岗位的要求之和）
            cursor.execute("""
                SELECT IFNULL(SUM(p.workload_requirement), 0.00) AS required_workload
                FROM workload w
                JOIN position p ON w.position_id = p.position_id
                WHERE w.student_id = %s 
                  AND w.workload_status = '已确认'
                  AND p.academic_year = %s
            """, (student_id, academic_year))
            req_workload_result = cursor.fetchone()
            required_workload = req_workload_result['required_workload'] if req_workload_result else 0.00

            # 4.4 只有在该学生有已确认的工作量时才创建/更新奖学金记录
            # 如果没有岗位或没有已确认的工作量，跳过该学生
            if total_amount <= 0 and completed_workload <= 0:
                continue  # 跳过没有工作量记录的学生

            # 4.5 检查该学生该学年是否已有奖学金记录
            cursor.execute("""
                SELECT scholarship_id FROM scholarship 
                WHERE student_id = %s AND academic_year = %s
            """, (student_id, academic_year))
            existing_id = cursor.fetchone()

            # 4.6 插入/更新逻辑（一个学年一条记录）
            if existing_id:
                if not force_update:
                    result["skip_count"] += 1
                    continue
                # 更新已有记录
                cursor.execute("""
                    UPDATE scholarship 
                    SET required_workload = %s,
                        completed_workload = %s,
                        base_amount = %s,
                        actual_amount = %s,
                        statistics_period_start = %s,
                        statistics_period_end = %s,
                        statistics_time = %s,
                        updated_at = %s
                    WHERE scholarship_id = %s
                """, (
                    required_workload,
                    completed_workload,
                    total_amount,  # 基准金额=总奖学金
                    total_amount,  # 实际金额=总奖学金（无调整时）
                    statistics_period_start,
                    statistics_period_end,
                    current_time,
                    current_time,
                    existing_id['scholarship_id']
                ))
                result["update_count"] += 1
            else:
                # 插入新记录（position_id设为NULL，因为是多岗位汇总）
                cursor.execute("""
                    INSERT INTO scholarship (
                        student_id, position_id, academic_year,
                        required_workload, completed_workload,
                        base_amount, adjustment_amount, actual_amount,
                        payment_status, statistics_period_start,
                        statistics_period_end, statistics_time,
                        created_at, updated_at
                    ) VALUES (
                        %s, NULL, %s, %s, %s, %s, 0.00, %s,
                        '待发放', %s, %s, %s, %s, %s
                    )
                """, (
                    student_id,
                    academic_year,
                    required_workload,
                    completed_workload,
                    total_amount,
                    total_amount,
                    statistics_period_start,
                    statistics_period_end,
                    current_time,
                    current_time,
                    current_time
                ))
                result["new_count"] += 1

        conn.commit()  # 提交事务

        # 5. 记录操作日志
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '奖学金管理',
            f'批量计算{academic_year}学年奖学金，新增{result["new_count"]}条，更新{result["update_count"]}条，跳过{result["skip_count"]}条，强制更新：{force_update}',
            ip_address
        )

        # 6. 返回结果
        return jsonify({
            'success': True,
            'message': f'{academic_year}学年奖学金计算完成',
            'data': result
        }), 200

    except Exception as e:
        if conn:
            conn.rollback()  # 回滚事务
        print(f"奖学金计算错误: {e}")
        traceback.print_exc()
        # 记录失败日志
        ip_address = get_client_ip()
        academic_year_str = academic_year if 'academic_year' in locals() else '未知'
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '奖学金管理',
            f'批量计算{academic_year_str}学年奖学金失败，错误原因：{str(e)[:100]}',
            ip_address
        )
        return jsonify({
            'success': False,
            'error': '奖学金计算失败',
            'code': 'SCHOLARSHIP_CALC_FAILED'
        }), 500

    finally:
        # 安全关闭数据库连接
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

@admin_bp.route('/scholarships/manual', methods=['PUT'])
@jwt_required()
@admin_required
def manual_adjust_scholarship():
    """手动插入/更新奖学金接口（兜底）"""
    conn, cursor = None, None
    try:
        # 1. 接收并校验参数
        data = request.get_json(force=True)
        if not data:
            return jsonify({
                'success': False,
                'error': '请求体必须是JSON格式',
                'code': 'INVALID_JSON'
            }), 400

        student_id = data.get('student_id')
        academic_year = data.get('academic_year')
        total_amount = data.get('total_amount')
        adjustment_amount = data.get('adjustment_amount', 0.00)
        adjustment_reason = data.get('adjustment_reason', '')

        # 基础校验
        if not all([student_id, academic_year, total_amount]):
            return jsonify({
                'success': False,
                'error': '学生学号、学年、总金额为必填项',
                'code': 'MISSING_FIELDS'
            }), 400
        try:
            total_amount = float(total_amount)
            adjustment_amount = float(adjustment_amount)
        except ValueError:
            return jsonify({
                'success': False,
                'error': '金额需为数字',
                'code': 'INVALID_AMOUNT'
            }), 400

        # 2. 数据库操作
        conn, cursor = get_db_dict_cursor()

        # 校验学生是否存在且在读
        cursor.execute("""
            SELECT student_id FROM phd_student 
            WHERE student_id = %s AND student_status = '在读'
        """, (student_id,))
        student = cursor.fetchone()
        if not student:
            return jsonify({
                'success': False,
                'error': '学生不存在或非在读状态',
                'code': 'STUDENT_NOT_FOUND'
            }), 404

        # 统计周期
        start_year = int(academic_year.split('-')[0])
        end_year = int(academic_year.split('-')[1])
        statistics_period_start = f"{start_year}-07-01"
        statistics_period_end = f"{end_year}-06-30"
        current_time = datetime.now()

        # 检查是否已有记录
        cursor.execute("""
            SELECT scholarship_id FROM scholarship 
            WHERE student_id = %s AND academic_year = %s
        """, (student_id, academic_year))
        existing_id = cursor.fetchone()

        # 实际金额=基准+调整
        actual_amount = total_amount + adjustment_amount

        conn.autocommit = False

        if existing_id:
            # 更新记录
            cursor.execute("""
                UPDATE scholarship 
                SET base_amount = %s,
                    adjustment_amount = %s,
                    actual_amount = %s,
                    adjustment_reason = %s,
                    statistics_period_start = %s,
                    statistics_period_end = %s,
                    statistics_time = %s,
                    updated_at = %s
                WHERE scholarship_id = %s
            """, (
                total_amount,
                adjustment_amount,
                actual_amount,
                adjustment_reason,
                statistics_period_start,
                statistics_period_end,
                current_time,
                current_time,
                existing_id['scholarship_id']
            ))
            message = f"学生{student_id} {academic_year}学年奖学金已更新"
            operation_desc = f'手动更新学生{student_id} {academic_year}学年奖学金，基准金额：{total_amount}，调整金额：{adjustment_amount}，实际金额：{actual_amount}，调整原因：{adjustment_reason[:100]}'
        else:
            # 插入新记录
            cursor.execute("""
                INSERT INTO scholarship (
                    student_id, position_id, academic_year,
                    required_workload, completed_workload,
                    base_amount, adjustment_amount, actual_amount,
                    payment_status, adjustment_reason,
                    statistics_period_start, statistics_period_end,
                    statistics_time, created_at, updated_at
                ) VALUES (
                    %s, NULL, %s, 0.00, 0.00, %s, %s, %s,
                    '待发放', %s, %s, %s, %s, %s, %s
                )
            """, (
                student_id,
                academic_year,
                total_amount,
                adjustment_amount,
                actual_amount,
                adjustment_reason,
                statistics_period_start,
                statistics_period_end,
                current_time,
                current_time,
                current_time
            ))
            message = f"学生{student_id} {academic_year}学年奖学金已插入"
            operation_desc = f'手动插入学生{student_id} {academic_year}学年奖学金，基准金额：{total_amount}，调整金额：{adjustment_amount}，实际金额：{actual_amount}，调整原因：{adjustment_reason[:100]}'

        conn.commit()

        # 记录操作日志
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '奖学金管理',
            operation_desc,
            ip_address
        )

        return jsonify({
            'success': True,
            'message': message,
            'data': {
                'student_id': student_id,
                'academic_year': academic_year,
                'base_amount': total_amount,
                'adjustment_amount': adjustment_amount,
                'actual_amount': actual_amount,
                'payment_status': '待发放'
            }
        }), 200

    except Exception as e:
        if conn:
            conn.rollback()
        print(f"手动调整奖学金错误: {e}")
        traceback.print_exc()
        # 记录失败日志
        ip_address = get_client_ip()
        student_id = data.get('student_id', '未知') if 'data' in locals() else '未知'
        academic_year = data.get('academic_year', '未知') if 'data' in locals() else '未知'
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '奖学金管理',
            f'手动调整学生{student_id} {academic_year}学年奖学金失败，错误原因：{str(e)[:100]}',
            ip_address
        )
        return jsonify({
            'success': False,
            'error': '手动调整奖学金失败',
            'code': 'MANUAL_ADJUST_FAILED'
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

# ========== 新增接口：单条确认奖学金已发放（适配现有表结构） ==========
@admin_bp.route('/scholarships/<int:scholarship_id>/publish', methods=['PUT'])
@jwt_required()
@admin_required
def publish_single_scholarship(scholarship_id):
    """单条确认奖学金已发放接口（适配现有scholarship表结构）"""
    conn, cursor = None, None
    try:
        # 1. 获取请求体数据
        data = request.get_json(force=True) or {}
        payment_note = data.get('payment_note', '')  # 发放备注，合并到adjustment_reason
        payment_date_str = data.get('payment_date')  # 可选，格式：YYYY-MM-DD（仅日期，因表字段是date类型）

        # 处理发放日期：优先使用请求体的日期，否则用当前日期
        if payment_date_str:
            try:
                payment_date = datetime.strptime(payment_date_str, '%Y-%m-%d').date()
            except ValueError:
                return jsonify({
                    'success': False,
                    'error': '发放日期格式错误，需为"YYYY-MM-DD"（仅日期）',
                    'code': 'INVALID_PAYMENT_DATE'
                }), 400
        else:
            payment_date = datetime.now().date()

        # 2. 数据库操作
        conn, cursor = get_db_dict_cursor()

        # 2.1 校验奖学金记录是否存在，且状态为“待发放”
        cursor.execute("""
            SELECT * FROM scholarship WHERE scholarship_id = %s
        """, (scholarship_id,))
        scholarship = cursor.fetchone()

        if not scholarship:
            return jsonify({
                'success': False,
                'error': f'奖学金记录ID {scholarship_id} 不存在',
                'code': 'SCHOLARSHIP_NOT_FOUND'
            }), 404

        if scholarship['payment_status'] != '待发放':
            return jsonify({
                'success': False,
                'error': f'奖学金当前状态为{scholarship["payment_status"]}，仅待发放状态可确认发放',
                'code': 'INVALID_SCHOLARSHIP_STATUS'
            }), 400

        # 2.2 拼接调整原因（保留原有原因，添加发放备注）
        original_reason = scholarship['adjustment_reason'] or ''
        new_reason = f"{original_reason}；发放备注：{payment_note}" if original_reason else f"发放备注：{payment_note}"

        # 2.3 开始事务，更新发放状态
        conn.autocommit = False

        cursor.execute("""
            UPDATE scholarship
            SET payment_status = %s,
                payment_date = %s,
                adjustment_reason = %s,  # 发放备注写入调整原因字段
                updated_at = %s
            WHERE scholarship_id = %s
        """, (
            '已发放',
            payment_date,
            new_reason,
            datetime.now(),
            scholarship_id
        ))

        conn.commit()

        # 2.4 查询更新后的奖学金记录
        cursor.execute("""
            SELECT 
                scholarship_id,
                student_id,
                position_id,
                academic_year,
                required_workload,
                completed_workload,
                base_amount,
                adjustment_amount,
                actual_amount,
                payment_status,
                payment_date,
                adjustment_reason,
                statistics_period_start,
                statistics_period_end,
                statistics_time,
                created_at,
                updated_at
            FROM scholarship
            WHERE scholarship_id = %s
        """, (scholarship_id,))
        updated_scholarship = cursor.fetchone()

        # 3. 记录操作日志
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '奖学金管理',
            f'确认单条奖学金发放，记录ID：{scholarship_id}，学生ID：{scholarship["student_id"]}，发放日期：{payment_date}，发放备注：{payment_note[:100]}',
            ip_address
        )

        # 4. 返回结果
        return jsonify({
            'success': True,
            'message': f'奖学金记录ID {scholarship_id} 已确认发放',
            'data': updated_scholarship
        }), 200

    except Exception as e:
        if conn:
            conn.rollback()
        print(f"单条发放奖学金错误: {e}")
        traceback.print_exc()
        # 记录失败日志
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '奖学金管理',
            f'确认单条奖学金发放失败，记录ID：{scholarship_id}，错误原因：{str(e)[:100]}',
            ip_address
        )
        return jsonify({
            'success': False,
            'error': '确认奖学金发放失败',
            'code': 'SCHOLARSHIP_PUBLISH_FAILED'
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

# ========== 新增接口：批量确认奖学金已发放（适配现有表结构） ==========
@admin_bp.route('/scholarships/batch-publish', methods=['PUT'])
@jwt_required()
@admin_required
def publish_batch_scholarship():
    """批量确认奖学金已发放接口（适配现有scholarship表结构）"""
    conn, cursor = None, None
    try:
        # 1. 获取请求体数据
        data = request.get_json(force=True) or {}
        scholarship_ids = data.get('scholarship_ids', [])
        payment_note = data.get('payment_note', '')  # 统一发放备注
        payment_date_str = data.get('payment_date')  # 可选，格式：YYYY-MM-DD

        # 基础校验
        if not isinstance(scholarship_ids, list) or len(scholarship_ids) == 0:
            return jsonify({
                'success': False,
                'error': '请提供有效的奖学金ID列表',
                'code': 'INVALID_SCHOLARSHIP_IDS'
            }), 400

        # 处理发放日期
        if payment_date_str:
            try:
                payment_date = datetime.strptime(payment_date_str, '%Y-%m-%d').date()
            except ValueError:
                return jsonify({
                    'success': False,
                    'error': '发放日期格式错误，需为"YYYY-MM-DD"（仅日期）',
                    'code': 'INVALID_PAYMENT_DATE'
                }), 400
        else:
            payment_date = datetime.now().date()

        # 2. 数据库操作
        conn, cursor = get_db_dict_cursor()
        conn.autocommit = False

        # 初始化结果统计
        result = {
            'success_count': 0,
            'failed_count': 0,
            'failed_ids': []
        }

        # 遍历每个奖学金ID进行处理
        for scholarship_id in scholarship_ids:
            try:
                # 校验ID格式
                scholarship_id = int(scholarship_id)
                if scholarship_id <= 0:
                    result['failed_count'] += 1
                    result['failed_ids'].append({
                        'scholarship_id': scholarship_id,
                        'reason': '无效的奖学金ID（需为正整数）'
                    })
                    continue

                # 校验记录是否存在且状态为待发放
                cursor.execute("""
                    SELECT scholarship_id, payment_status, adjustment_reason, student_id FROM scholarship WHERE scholarship_id = %s
                """, (scholarship_id,))
                scholarship = cursor.fetchone()

                if not scholarship:
                    result['failed_count'] += 1
                    result['failed_ids'].append({
                        'scholarship_id': scholarship_id,
                        'reason': '奖学金记录不存在'
                    })
                    continue

                if scholarship['payment_status'] != '待发放':
                    result['failed_count'] += 1
                    result['failed_ids'].append({
                        'scholarship_id': scholarship_id,
                        'reason': f'当前状态为{scholarship["payment_status"]}，仅待发放可发放'
                    })
                    continue

                # 拼接调整原因（保留原有原因，添加批量发放备注）
                original_reason = scholarship['adjustment_reason'] or ''
                new_reason = f"{original_reason}；批量发放备注：{payment_note}" if original_reason else f"批量发放备注：{payment_note}"

                # 更新发放状态
                cursor.execute("""
                    UPDATE scholarship
                    SET payment_status = %s,
                        payment_date = %s,
                        adjustment_reason = %s,
                        updated_at = %s
                    WHERE scholarship_id = %s
                """, (
                    '已发放',
                    payment_date,
                    new_reason,
                    datetime.now(),
                    scholarship_id
                ))

                result['success_count'] += 1

            except Exception as e:
                result['failed_count'] += 1
                result['failed_ids'].append({
                    'scholarship_id': scholarship_id,
                    'reason': f'处理失败：{str(e)[:50]}'  # 截取错误信息，避免过长
                })
                continue

        # 提交事务
        conn.commit()

        # 3. 记录操作日志
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '奖学金管理',
            f'批量确认奖学金发放，共处理{len(scholarship_ids)}条，成功{result["success_count"]}条，失败{result["failed_count"]}条，发放日期：{payment_date}，发放备注：{payment_note[:100]}',
            ip_address
        )

        # 4. 返回结果
        return jsonify({
            'success': True,
            'message': f'批量发放处理完成：成功{result["success_count"]}条，失败{result["failed_count"]}条',
            'data': result
        }), 200

    except Exception as e:
        if conn:
            conn.rollback()
        print(f"批量发放奖学金错误: {e}")
        traceback.print_exc()
        # 记录失败日志
        ip_address = get_client_ip()
        scholarship_ids_str = ','.join(map(str, data.get('scholarship_ids', []))) if 'data' in locals() else '无'
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '奖学金管理',
            f'批量确认奖学金发放失败，处理ID列表：{scholarship_ids_str}，错误原因：{str(e)[:100]}',
            ip_address
        )
        return jsonify({
            'success': False,
            'error': '批量确认奖学金发放失败',
            'code': 'BATCH_PUBLISH_FAILED'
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

@admin_bp.route('/scholarships/export', methods=['GET', 'POST'])
@jwt_required()
@admin_required
def export_scholarship_data():
    """导出奖学金数据为Excel（支持按ID列表或学年筛选）"""
    conn, cursor = None, None
    try:
        conn, cursor = get_db_dict_cursor()

        # 判断是GET（按学年）还是POST（按ID列表）
        if request.method == 'POST':
            data = request.get_json(force=True) or {}
            scholarship_ids = data.get('scholarship_ids', [])
            
            if not scholarship_ids or not isinstance(scholarship_ids, list) or len(scholarship_ids) == 0:
                return jsonify({
                    'success': False,
                    'error': '请提供有效的奖学金ID列表',
                    'code': 'INVALID_SCHOLARSHIP_IDS'
                }), 400

            # 查询选中的奖学金记录
            placeholders = ','.join(['%s'] * len(scholarship_ids))
            cursor.execute(f"""
                SELECT 
                    sc.scholarship_id,
                    sc.student_id,
                    s.name AS student_name,
                    s.major,
                    s.enrollment_year,
                    s.student_status,
                    sc.academic_year,
                    sc.base_amount,
                    sc.actual_amount,
                    sc.adjustment_amount,
                    sc.payment_status,
                    DATE_FORMAT(sc.payment_date, '%%Y-%%m-%%d') as payment_date,
                    sc.adjustment_reason
                FROM scholarship sc
                LEFT JOIN phd_student s ON sc.student_id = s.student_id
                WHERE sc.scholarship_id IN ({placeholders})
                ORDER BY sc.academic_year DESC, sc.student_id
            """, scholarship_ids)
        else:
            # GET方法：按学年筛选
            academic_year = request.args.get('academic_year')
            if not academic_year:
                return jsonify({
                    'success': False,
                    'error': '请提供学年参数或使用POST方法提供奖学金ID列表',
                    'code': 'MISSING_PARAMETER'
                }), 400

            # 查询奖学金数据（关联学生信息）
            cursor.execute("""
                SELECT 
                    sc.scholarship_id,
                    sc.student_id,
                    s.name AS student_name,
                    s.major,
                    s.enrollment_year,
                    s.student_status,
                    sc.academic_year,
                    sc.base_amount,
                    sc.actual_amount,
                    sc.adjustment_amount,
                    sc.payment_status,
                    DATE_FORMAT(sc.payment_date, '%%Y-%%m-%%d') as payment_date,
                    sc.adjustment_reason
                FROM scholarship sc
                LEFT JOIN phd_student s ON sc.student_id = s.student_id
                WHERE sc.academic_year = %s
                ORDER BY sc.student_id
            """, (academic_year,))

        data = cursor.fetchall()
        if not data:
            # 记录操作日志
            ip_address = get_client_ip()
            export_desc = '导出奖学金数据，未找到相关数据'
            if request.method == 'POST':
                export_desc = f'导出选中的奖学金记录，未找到相关数据'
            else:
                export_desc = f'导出{academic_year}学年奖学金数据，未找到相关数据'
            add_operation_log(
                g.admin_user_id,
                g.admin_username,
                '数据导出',
                export_desc,
                ip_address
            )
            return jsonify({
                'success': False,
                'error': '未找到相关奖学金数据',
                'code': 'DATA_NOT_FOUND'
            }), 404

        # 转换为DataFrame并处理数据
        df = pd.DataFrame(data)

        # 处理空值和格式
        df['base_amount'] = df['base_amount'].apply(lambda x: float(x) if x is not None else 0.0)
        df['actual_amount'] = df['actual_amount'].apply(lambda x: float(x) if x is not None else 0.0)
        df['adjustment_amount'] = df['adjustment_amount'].apply(lambda x: float(x) if x is not None else 0.0)
        df['payment_date'] = df['payment_date'].fillna('未发放')
        df['adjustment_reason'] = df['adjustment_reason'].fillna('无')

        # 格式化金额
        df['基础金额'] = df['base_amount'].apply(lambda x: f"¥{x:.2f}")
        df['实际金额'] = df['actual_amount'].apply(lambda x: f"¥{x:.2f}")
        df['调整金额'] = df['adjustment_amount'].apply(lambda x: f"¥{x:.2f}")

        # 重命名列名（便于Excel显示）
        df.rename(columns={
            'scholarship_id': '奖学金ID',
            'student_id': '学号',
            'student_name': '学生姓名',
            'major': '专业',
            'enrollment_year': '入学年份',
            'student_status': '学籍状态',
            'academic_year': '学年',
            'payment_status': '发放状态',
            'payment_date': '发放日期',
            'adjustment_reason': '调整原因'
        }, inplace=True)

        # 选择要导出的列
        export_columns = ['奖学金ID', '学号', '学生姓名', '专业', '入学年份', '学籍状态', '学年', 
                         '基础金额', '实际金额', '调整金额', '发放状态', '发放日期', '调整原因']
        df_export = df[export_columns]

        # 生成Excel文件
        output = BytesIO()
        sheet_name = '奖学金数据'
        if request.method == 'GET' and academic_year:
            sheet_name = f'{academic_year}奖学金数据'
        else:
            sheet_name = f'奖学金数据_{datetime.now().strftime("%Y%m%d")}'
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df_export.to_excel(writer, index=False, sheet_name=sheet_name)

        output.seek(0)
        if request.method == 'POST':
            filename = f'奖学金数据_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        else:
            filename = f'{academic_year}_奖学金数据_{datetime.now().strftime("%Y%m%d")}.xlsx'

        # 记录操作日志
        ip_address = get_client_ip()
        if request.method == 'POST':
            # 从请求中获取scholarship_ids用于日志
            request_data = request.get_json(force=True) or {}
            scholarship_ids_list = request_data.get('scholarship_ids', [])
            export_desc = f'导出选中的{len(scholarship_ids_list)}条奖学金记录，共{len(data)}条，文件名：{filename}'
        else:
            export_desc = f'导出{academic_year}学年奖学金数据，共{len(data)}条记录，文件名：{filename}'
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '数据导出',
            export_desc,
            ip_address
        )

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )

    except Exception as e:
        print(f"导出数据错误: {e}")
        traceback.print_exc()
        # 记录失败日志
        ip_address = get_client_ip()
        academic_year = request.args.get('academic_year', '未知')
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '数据导出',
            f'导出{academic_year}学年奖学金数据失败，错误原因：{str(e)[:100]}',
            ip_address
        )
        return jsonify({
            'success': False,
            'error': '导出奖学金数据失败',
            'code': 'EXPORT_FAILED'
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

# ========== 管理员端：所有岗位列表接口（支持筛选、分页、排序） ==========
@admin_bp.route('/positions', methods=['GET'])
@jwt_required()
@admin_required
def get_all_positions():
    """
    管理员查询所有岗位列表接口（用于监控）
    筛选参数：position_type（助教/助研）、publish_status（草稿/已发布/已关闭）、academic_year（学年）、publisher_id（发布人老师ID）
    分页参数：page（页码，默认1）、page_size（每页条数，默认20，最大100）
    排序参数：sort_by（排序字段，默认created_at）、order（排序方式，desc/asc，默认desc）
    """
    conn, cursor = None, None
    try:
        # 1. 获取请求参数
        # 筛选参数
        position_type = request.args.get('position_type', '').strip()  # 助教/助研
        publish_status = request.args.get('publish_status', '').strip()  # 草稿/已发布/已关闭
        academic_year = request.args.get('academic_year', '').strip()  # 学年XXXX-XXXX
        publisher_id = request.args.get('publisher_id', '').strip()  # 发布人老师ID（如T001）
        # 分页参数
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        # 排序参数
        sort_by = request.args.get('sort_by', 'created_at').strip()  # 默认按创建时间排序
        order = request.args.get('order', 'desc').strip().lower()  # 默认降序

        # 2. 参数校验
        # 分页参数校验
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:  # 限制最大每页100条，防止性能问题
            page_size = 20
        # 排序参数校验（限制允许的排序字段，防止SQL注入）
        allowed_sort_fields = [
            'position_id', 'position_name', 'position_type', 'publish_status',
            'academic_year', 'publish_time', 'created_at', 'updated_at'
        ]
        if sort_by not in allowed_sort_fields:
            sort_by = 'created_at'
        # 排序方式转换（仅支持asc/desc）
        order = 'ASC' if order == 'asc' else 'DESC'

        # 3. 构建SQL查询语句
        conn, cursor = get_db_dict_cursor()
        # 基础查询（关联teacher表，获取发布人姓名和信息）
        base_query = """
            SELECT 
                p.*,
                t.name AS publisher_name,  -- 发布人老师姓名
                t.department AS publisher_department,  -- 发布人院系
                t.title AS publisher_title  -- 发布人职称
            FROM position p
            LEFT JOIN teacher t ON p.publisher_id = t.teacher_id  -- 关联老师表（publisher_id关联teacher_id）
            WHERE 1=1
        """
        query_params = []

        # 添加筛选条件
        # 岗位类型筛选（助教/助研）
        if position_type in ['助教', '助研']:
            base_query += " AND p.position_type = %s"
            query_params.append(position_type)
        # 发布状态筛选（草稿/已发布/已关闭）
        if publish_status in ['草稿', '已发布', '已关闭']:
            base_query += " AND p.publish_status = %s"
            query_params.append(publish_status)
        # 学年筛选（格式XXXX-XXXX）
        if academic_year and len(academic_year) == 9 and '-' in academic_year:
            base_query += " AND p.academic_year = %s"
            query_params.append(academic_year)
        # 发布人老师ID筛选
        if publisher_id:
            base_query += " AND p.publisher_id = %s"
            query_params.append(publisher_id)
        
        # 关键词筛选（岗位名称或教师姓名）
        keyword = request.args.get('keyword', '').strip()
        if keyword:
            base_query += " AND (p.position_name LIKE %s OR t.name LIKE %s)"
            keyword_pattern = f"%{keyword}%"
            query_params.extend([keyword_pattern, keyword_pattern])

        # 4. 计算总条数（用于分页）
        count_query = f"SELECT COUNT(*) AS total FROM ({base_query}) AS subquery"
        cursor.execute(count_query, query_params)
        total_count = cursor.fetchone()['total'] or 0
        # 计算总页数
        total_pages = (total_count + page_size - 1) // page_size

        # 5. 添加排序和分页（MySQL的LIMIT语法）
        offset = (page - 1) * page_size
        base_query += f" ORDER BY p.{sort_by} {order} LIMIT %s OFFSET %s"
        query_params.extend([page_size, offset])

        # 6. 执行查询
        cursor.execute(base_query, query_params)
        positions = cursor.fetchall()
        
        # 6.1 为每个岗位查询申请统计
        enriched_positions = []
        for pos in positions:
            pos_dict = dict(pos)
            # 查询申请统计
            cursor.execute("""
                SELECT COUNT(*) as total_applications
                FROM application 
                WHERE position_id = %s
            """, (pos['position_id'],))
            stats_result = cursor.fetchone()
            pos_dict['total_applications'] = stats_result['total_applications'] if stats_result else 0
            # 添加教师名称字段（前端使用）
            pos_dict['teacher_name'] = pos.get('publisher_name', '')
            enriched_positions.append(pos_dict)

        # 7. 记录操作日志（修正笔误：ip → ip_address，补全参数）
        ip_address = get_client_ip()
        filter_desc = f"岗位类型：{position_type or '全部'}, 发布状态：{publish_status or '全部'}, 学年：{academic_year or '全部'}, 发布人ID：{publisher_id or '全部'}, 排序：{sort_by} {order}, 分页：第{page}页，每页{page_size}条"
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '岗位管理',
            f'查询岗位列表，{filter_desc}，共{total_count}条记录',
            ip_address  # 修正：将ip改为ip_address
        )

        # 8. 构造响应数据
        response_data = {
            'success': True,
            'data': {
                'positions': enriched_positions,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': total_count,
                    'total_pages': total_pages
                }
            },
            'message': '查询岗位列表成功'
        }

        return jsonify(response_data), 200

    except Exception as e:
        print(f"查询岗位列表错误: {e}")
        traceback.print_exc()
        # 记录失败日志
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '岗位管理',
            f'查询岗位列表失败，错误原因：{str(e)[:100]}',
            ip_address
        )
        return jsonify({
            'success': False,
            'error': '查询岗位列表失败',
            'code': 'QUERY_POSITIONS_FAILED'
        }), 500

    finally:
        # 关闭数据库连接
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

# ========== 管理员端：获取用户详情接口 ==========
@admin_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
@admin_required
def get_user_detail(user_id):
    """管理员获取用户详情接口（支持学生和教师）"""
    conn, cursor = None, None
    try:
        conn, cursor = get_db_dict_cursor()
        
        # 1. 查询用户基本信息
        cursor.execute("""
            SELECT 
                u.user_id,
                u.username,
                u.user_type,
                u.email,
                u.phone,
                u.active,
                u.last_login,
                DATE_FORMAT(u.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at
            FROM user u
            WHERE u.user_id = %s
        """, (user_id,))
        
        user = cursor.fetchone()
        if not user:
            return jsonify({
                'success': False,
                'error': '用户不存在',
                'code': 'USER_NOT_FOUND'
            }), 404
        
        user_type = user['user_type']
        result = {
            'user_info': {
                'user_id': user['user_id'],
                'username': user['username'],
                'email': user['email'],
                'phone': user['phone'],
                'user_type': user_type,
                'active': bool(user['active']),
                'last_login': user['last_login'].isoformat() if user['last_login'] else None,
                'created_at': user['created_at']
            }
        }
        
        # 2. 根据用户类型查询详细信息
        if user_type == 'student':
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
                    DATE_FORMAT(s.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at,
                    DATE_FORMAT(s.updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') as updated_at,
                    t.name as supervisor_name
                FROM phd_student s
                LEFT JOIN teacher t ON s.supervisor_id = t.teacher_id
                WHERE s.user_id = %s
            """, (user_id,))
            
            student = cursor.fetchone()
            if student:
                result['student_info'] = {
                    'student_id': student['student_id'],
                    'name': student['name'],
                    'enrollment_year': student['enrollment_year'],
                    'major': student['major'],
                    'gender': student['gender'],
                    'gender_display': '男' if student['gender'] == 'M' else '女',
                    'archive_transferred': bool(student['archive_transferred']),
                    'is_full_time': bool(student['is_full_time']),
                    'has_salary': bool(student['has_salary']),
                    'is_delayed': bool(student['is_delayed']),
                    'supervisor_id': student['supervisor_id'],
                    'supervisor_name': student['supervisor_name'],
                    'student_status': student['student_status'],
                    'current_gpa': float(student['current_gpa']) if student['current_gpa'] else 0.0,
                    'comprehensive_score': float(student['comprehensive_score']) if student['comprehensive_score'] else 0.0,
                    'created_at': student['created_at'],
                    'updated_at': student['updated_at']
                }
        
        elif user_type == 'teacher':
            cursor.execute("""
                SELECT 
                    t.teacher_id,
                    t.name,
                    t.title,
                    t.department,
                    t.office_phone,
                    DATE_FORMAT(t.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at
                FROM teacher t
                WHERE t.user_id = %s
            """, (user_id,))
            
            teacher = cursor.fetchone()
            if teacher:
                result['teacher_info'] = {
                    'teacher_id': teacher['teacher_id'],
                    'name': teacher['name'],
                    'title': teacher['title'],
                    'department': teacher['department'],
                    'office_phone': teacher['office_phone'],
                    'created_at': teacher['created_at']
                }
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': '获取用户详情成功',
            'data': result
        }), 200
        
    except Exception as e:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        print(f"获取用户详情错误: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '获取用户详情失败',
            'code': 'GET_USER_DETAIL_FAILED'
        }), 500

# ========== 管理员端：获取岗位详情接口 ==========
@admin_bp.route('/positions/<string:position_id>', methods=['GET'])
@jwt_required()
@admin_required
def get_position_detail(position_id):
    """管理员获取岗位详情接口"""
    conn, cursor = None, None
    try:
        conn, cursor = get_db_dict_cursor()
        
        # 查询岗位详情（关联教师信息）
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
                DATE_FORMAT(p.updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') as updated_at,
                t.name as publisher_name,
                t.title as publisher_title,
                t.department as publisher_department,
                t.office_phone as publisher_phone
            FROM position p
            LEFT JOIN teacher t ON p.publisher_id = t.teacher_id
            WHERE p.position_id = %s
        """, (position_id,))
        
        position = cursor.fetchone()
        if not position:
            return jsonify({
                'success': False,
                'error': '岗位不存在',
                'code': 'POSITION_NOT_FOUND'
            }), 404
        
        # 查询申请统计
        cursor.execute("""
            SELECT 
                COUNT(*) as total_applications,
                SUM(CASE WHEN application_status = '已通过' THEN 1 ELSE 0 END) as passed_count,
                SUM(CASE WHEN application_status = '待审核' THEN 1 ELSE 0 END) as pending_count,
                SUM(CASE WHEN application_status = '已拒绝' THEN 1 ELSE 0 END) as rejected_count
            FROM application 
            WHERE position_id = %s
        """, (position_id,))
        
        stats = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': '获取岗位详情成功',
            'data': {
                'position': {
                    'position_id': position['position_id'],
                    'position_name': position['position_name'],
                    'position_type': position['position_type'],
                    'publish_status': position['publish_status'],
                    'publish_time': position['publish_time'],
                    'academic_year': position['academic_year'],
                    'required_count': position['required_count'],
                    'workload_requirement': float(position['workload_requirement']) if position['workload_requirement'] else 0.0,
                    'salary_amount': float(position['salary_amount']) if position['salary_amount'] else 0.0,
                    'description': position['description'],
                    'requirements': position['requirements'],
                    'contact_info': position['contact_info'],
                    'created_at': position['created_at'],
                    'updated_at': position['updated_at']
                },
                'publisher': {
                    'publisher_id': position['publisher_id'],
                    'name': position['publisher_name'],
                    'title': position['publisher_title'],
                    'department': position['publisher_department'],
                    'office_phone': position['publisher_phone']
                },
                'statistics': {
                    'total_applications': stats['total_applications'] if stats else 0,
                    'passed_count': stats['passed_count'] if stats else 0,
                    'pending_count': stats['pending_count'] if stats else 0,
                    'rejected_count': stats['rejected_count'] if stats else 0
                }
            }
        }), 200
        
    except Exception as e:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        print(f"获取岗位详情错误: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '获取岗位详情失败',
            'code': 'GET_POSITION_DETAIL_FAILED'
        }), 500

# ========== 管理员端：发布岗位接口 ==========
@admin_bp.route('/positions/<string:position_id>/publish', methods=['POST'])
@jwt_required()
@admin_required
def admin_publish_position(position_id):
    """管理员发布岗位接口：将草稿状态岗位发布为已发布"""
    conn, cursor = None, None
    try:
        if not position_id or not position_id.strip():
            return jsonify({
                'success': False,
                'error': '岗位ID不能为空',
                'code': 'INVALID_POSITION_ID'
            }), 400

        conn, cursor = get_db_dict_cursor()

        try:
            # 1. 查询岗位信息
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

            # 2. 状态验证
            if position['publish_status'] != '草稿':
                return jsonify({
                    'success': False,
                    'error': f'只有草稿状态的岗位可以发布，当前状态为: {position["publish_status"]}',
                    'code': 'INVALID_STATUS'
                }), 400

            # 3. 发布前校验必填字段完整性
            validation_errors = []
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

            if validation_errors:
                return jsonify({
                    'success': False,
                    'error': '发布失败，请完善以下必填信息：' + '、'.join(validation_errors),
                    'code': 'VALIDATION_FAILED',
                    'details': validation_errors
                }), 400

            # 4. 执行发布操作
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

            # 5. 记录操作日志
            ip_address = get_client_ip()
            add_operation_log(
                g.admin_user_id,
                g.admin_username,
                '岗位管理',
                f'发布岗位：{position["position_name"]}（ID: {position_id}）',
                ip_address
            )

            return jsonify({
                'success': True,
                'message': '岗位发布成功',
                'data': {
                    'position_id': position_id,
                    'publish_status': '已发布',
                    'publish_time': current_time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }), 200

        except Exception as db_error:
            conn.rollback()
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '发布岗位失败',
                'code': 'PUBLISH_FAILED'
            }), 500

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    except Exception as e:
        print(f"发布岗位接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

# ========== 管理员端：更新岗位信息接口 ==========
@admin_bp.route('/positions/<string:position_id>', methods=['PUT'])
@jwt_required()
@admin_required
def admin_update_position(position_id):
    """管理员更新岗位信息接口（可修改草稿状态岗位的所有字段）"""
    conn, cursor = None, None
    try:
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

        conn, cursor = get_db_dict_cursor()

        try:
            # 1. 查询岗位信息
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

            # 2. 验证状态：仅支持草稿状态
            if position['publish_status'] != '草稿':
                return jsonify({
                    'success': False,
                    'error': f'仅草稿状态的岗位可编辑，当前状态为: {position["publish_status"]}',
                    'code': 'INVALID_STATUS'
                }), 400

            # 3. 提取可更新字段
            update_data = {
                'position_name': data.get('position_name'),
                'position_type': data.get('position_type'),
                'academic_year': data.get('academic_year'),
                'required_count': data.get('required_count'),
                'workload_requirement': data.get('workload_requirement'),
                'salary_amount': data.get('salary_amount'),
                'description': data.get('description'),
                'requirements': data.get('requirements'),
                'contact_info': data.get('contact_info')
            }

            # 4. 构建更新SQL
            update_fields = []
            update_values = []
            validation_errors = []

            # 岗位名称
            if update_data['position_name'] is not None:
                position_name = update_data['position_name'].strip() if isinstance(update_data['position_name'], str) else str(update_data['position_name'])
                if not position_name:
                    validation_errors.append('岗位名称不能为空')
                elif len(position_name) > 100:
                    validation_errors.append('岗位名称不能超过100字')
                else:
                    update_fields.append("position_name = %s")
                    update_values.append(position_name)

            # 岗位类型
            if update_data['position_type'] is not None:
                position_type = update_data['position_type'].strip() if isinstance(update_data['position_type'], str) else str(update_data['position_type'])
                if position_type not in ['助教', '助研']:
                    validation_errors.append('岗位类型必须是"助教"或"助研"')
                else:
                    update_fields.append("position_type = %s")
                    update_values.append(position_type)

            # 学年
            if update_data['academic_year'] is not None:
                academic_year = update_data['academic_year'].strip() if isinstance(update_data['academic_year'], str) else str(update_data['academic_year'])
                if not academic_year:
                    validation_errors.append('学年不能为空')
                elif len(academic_year) != 9 or '-' not in academic_year:
                    validation_errors.append('学年格式错误，需为XXXX-XXXX（如2023-2024）')
                else:
                    update_fields.append("academic_year = %s")
                    update_values.append(academic_year)

            # 招募人数
            if update_data['required_count'] is not None:
                try:
                    required_count = int(update_data['required_count'])
                    if required_count < 1 or required_count > 100:
                        validation_errors.append('招募人数必须在1-100之间')
                    else:
                        update_fields.append("required_count = %s")
                        update_values.append(required_count)
                except (ValueError, TypeError):
                    validation_errors.append('招募人数必须是整数')

            # 工作量要求
            if update_data['workload_requirement'] is not None:
                try:
                    workload = float(update_data['workload_requirement'])
                    if workload < 0 or workload > 999.99:
                        validation_errors.append('工作量要求必须在0-999.99之间')
                    else:
                        update_fields.append("workload_requirement = %s")
                        update_values.append(workload)
                except (ValueError, TypeError):
                    validation_errors.append('工作量要求必须是数字')

            # 奖学金金额
            if update_data['salary_amount'] is not None:
                try:
                    salary = float(update_data['salary_amount'])
                    if salary < 0:
                        validation_errors.append('奖学金金额不能为负数')
                    else:
                        update_fields.append("salary_amount = %s")
                        update_values.append(salary)
                except (ValueError, TypeError):
                    validation_errors.append('奖学金金额必须是数字')

            # 岗位描述
            if update_data['description'] is not None:
                description = update_data['description'].strip() if isinstance(update_data['description'], str) else str(update_data['description'])
                if not description:
                    validation_errors.append('岗位描述不能为空')
                elif len(description) < 10:
                    validation_errors.append('岗位描述至少需要10字')
                else:
                    update_fields.append("description = %s")
                    update_values.append(description)

            # 申请要求
            if update_data['requirements'] is not None:
                requirements = update_data['requirements'].strip() if isinstance(update_data['requirements'], str) else str(update_data['requirements'])
                if not requirements:
                    validation_errors.append('申请要求不能为空')
                elif len(requirements) < 10:
                    validation_errors.append('申请要求至少需要10字')
                else:
                    update_fields.append("requirements = %s")
                    update_values.append(requirements)

            # 联系方式
            if update_data['contact_info'] is not None:
                contact_info = update_data['contact_info'].strip() if isinstance(update_data['contact_info'], str) else str(update_data['contact_info'])
                if not contact_info:
                    validation_errors.append('联系方式不能为空')
                else:
                    update_fields.append("contact_info = %s")
                    update_values.append(contact_info)

            if validation_errors:
                return jsonify({
                    'success': False,
                    'error': '数据验证失败',
                    'code': 'VALIDATION_FAILED',
                    'details': validation_errors
                }), 400

            if not update_fields:
                return jsonify({
                    'success': False,
                    'error': '没有需要更新的字段',
                    'code': 'NO_UPDATE_FIELDS'
                }), 400

            # 5. 执行更新（增加状态条件检查，防止并发修改）
            conn.autocommit = False
            current_time = datetime.now()
            update_fields.append("updated_at = %s")
            update_values.append(current_time)
            update_values.append(position_id)

            update_sql = f"UPDATE position SET {', '.join(update_fields)} WHERE position_id = %s AND publish_status = '草稿'"
            cursor.execute(update_sql, update_values)
            
            # 检查是否真的更新了记录（rowcount为0表示状态已变更或被其他操作修改）
            if cursor.rowcount == 0:
                conn.rollback()
                return jsonify({
                    'success': False,
                    'error': '岗位状态已变更，无法更新（可能已被发布或修改）',
                    'code': 'STATUS_CHANGED'
                }), 409
            
            conn.commit()

            # 6. 记录操作日志
            ip_address = get_client_ip()
            add_operation_log(
                g.admin_user_id,
                g.admin_username,
                '岗位管理',
                f'更新岗位信息：{position_id}',
                ip_address
            )

            # 7. 查询更新后的岗位信息
            cursor.execute("""
                SELECT 
                    position_id, position_name, position_type, publish_status,
                    academic_year, required_count, workload_requirement,
                    salary_amount, description, requirements, contact_info,
                    DATE_FORMAT(updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') as updated_at
                FROM position 
                WHERE position_id = %s
            """, (position_id,))
            updated_position = cursor.fetchone()

            return jsonify({
                'success': True,
                'message': '岗位信息更新成功',
                'data': {
                    'position': updated_position
                }
            }), 200

        except Exception as db_error:
            if conn:
                conn.rollback()
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '更新岗位信息失败',
                'code': 'UPDATE_FAILED'
            }), 500

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    except Exception as e:
        print(f"更新岗位接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

# ========== 管理员端：关闭岗位接口 ==========
@admin_bp.route('/positions/<string:position_id>/close', methods=['POST'])
@jwt_required()
@admin_required
def admin_close_position(position_id):
    """管理员关闭岗位接口：将已发布状态岗位改为已关闭"""
    conn, cursor = None, None
    try:
        if not position_id or not position_id.strip():
            return jsonify({
                'success': False,
                'error': '岗位ID不能为空',
                'code': 'INVALID_POSITION_ID'
            }), 400

        conn, cursor = get_db_dict_cursor()

        try:
            # 1. 查询岗位信息
            cursor.execute("""
                SELECT position_id, publisher_id, publish_status, position_name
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

            # 2. 状态验证
            if position['publish_status'] != '已发布':
                return jsonify({
                    'success': False,
                    'error': f'只有已发布状态的岗位可以关闭，当前状态为: {position["publish_status"]}',
                    'code': 'INVALID_STATUS'
                }), 400

            # 3. 执行关闭操作（增加状态条件检查，防止并发修改）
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

            # 4. 记录操作日志
            ip_address = get_client_ip()
            add_operation_log(
                g.admin_user_id,
                g.admin_username,
                '岗位管理',
                f'关闭岗位：{position["position_name"]}（ID: {position_id}）',
                ip_address
            )

            return jsonify({
                'success': True,
                'message': '岗位已关闭',
                'data': {
                    'position_id': position_id,
                    'publish_status': '已关闭',
                    'updated_at': current_time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }), 200

        except Exception as db_error:
            conn.rollback()
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '关闭岗位失败',
                'code': 'CLOSE_FAILED'
            }), 500

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    except Exception as e:
        print(f"关闭岗位接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

# ========== 管理员端：查询奖学金列表接口 ==========
@admin_bp.route('/scholarships', methods=['GET'])
@jwt_required()
@admin_required
def get_scholarship_list():
    """管理员查询奖学金列表接口（支持筛选、分页）"""
    conn, cursor = None, None
    try:
        # 获取查询参数
        academic_year = request.args.get('academic_year', '').strip()
        student_id = request.args.get('student_id', '').strip()
        payment_status = request.args.get('payment_status', '').strip()
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))

        # 验证分页参数
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:
            page_size = 20

        conn, cursor = get_db_dict_cursor()

        # 构建查询语句
        # 注意：当position_id为NULL时（多岗位汇总），需要通过子查询聚合岗位名称
        # 使用CONCAT时需要注意，sc.academic_year是外层查询的列，在子查询中可以直接引用
        base_query = """
            SELECT 
                sc.scholarship_id,
                sc.student_id,
                s.name AS student_name,
                s.major,
                s.enrollment_year,
                sc.academic_year,
                sc.position_id,
                COALESCE(
                    p.position_name,
                    (SELECT GROUP_CONCAT(DISTINCT p2.position_name SEPARATOR '、')
                     FROM workload w2
                     JOIN position p2 ON w2.position_id = p2.position_id
                     WHERE w2.student_id = sc.student_id 
                       AND w2.workload_status = '已确认'
                       AND p2.academic_year = sc.academic_year
                     LIMIT 1)
                ) AS position_name,
                sc.base_amount,
                sc.actual_amount,
                sc.adjustment_amount,
                sc.adjustment_reason,
                sc.payment_status,
                DATE_FORMAT(sc.payment_date, '%%Y-%%m-%%d') as payment_date,
                DATE_FORMAT(sc.created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at,
                DATE_FORMAT(sc.updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') as updated_at
            FROM scholarship sc
            LEFT JOIN phd_student s ON sc.student_id = s.student_id
            LEFT JOIN position p ON sc.position_id = p.position_id
            WHERE 1=1
        """
        query_params = []

        # 添加筛选条件
        if academic_year and len(academic_year) == 9 and '-' in academic_year:
            base_query += " AND sc.academic_year = %s"
            query_params.append(academic_year)
        
        if student_id:
            base_query += " AND sc.student_id = %s"
            query_params.append(student_id)
        
        if payment_status and payment_status in ['待发放', '已发放']:
            base_query += " AND sc.payment_status = %s"
            query_params.append(payment_status)

        # 计算总数
        count_query = f"SELECT COUNT(*) AS total FROM ({base_query}) AS subquery"
        cursor.execute(count_query, query_params)
        total_count = cursor.fetchone()['total'] or 0
        total_pages = (total_count + page_size - 1) // page_size

        # 添加分页
        offset = (page - 1) * page_size
        base_query += " ORDER BY sc.created_at DESC LIMIT %s OFFSET %s"
        query_params.extend([page_size, offset])

        # 执行查询
        cursor.execute(base_query, query_params)
        scholarships = cursor.fetchall()

        # 记录操作日志
        ip_address = get_client_ip()
        filter_desc = f"学年：{academic_year or '全部'}, 学号：{student_id or '全部'}, 状态：{payment_status or '全部'}"
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '奖学金管理',
            f'查询奖学金列表，{filter_desc}，共{total_count}条记录',
            ip_address
        )

        return jsonify({
            'success': True,
            'data': {
                'scholarships': scholarships,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': total_count,
                    'total_pages': total_pages
                }
            },
            'message': '查询奖学金列表成功'
        }), 200

    except Exception as e:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        print(f"查询奖学金列表错误: {e}")
        traceback.print_exc()
        ip_address = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '奖学金管理',
            f'查询奖学金列表失败，错误原因：{str(e)[:100]}',
            ip_address
        )
        return jsonify({
            'success': False,
            'error': '查询奖学金列表失败',
            'code': 'QUERY_SCHOLARSHIPS_FAILED'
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

# ========== 日志查询接口修改后代码 ==========
@admin_bp.route('/logs', methods=['GET'])
@jwt_required()
@admin_required
def get_operation_logs():
    """
    管理员查询操作日志接口
    筛选参数：
        - operation_type: 操作类型（如用户管理、老师管理、奖学金管理等）
        - username: 操作人用户名（模糊查询）
        - user_id: 操作人ID（精确查询）
        - start_time: 开始时间（格式：YYYY-MM-DD）
        - end_time: 结束时间（格式：YYYY-MM-DD）
        - ip_address: 操作IP（模糊查询）
    分页参数：
        - page: 页码（默认1）
        - page_size: 每页条数（默认20，最大100）
    排序参数：
        - sort_by: 排序字段（默认operation_time，仅支持log_id/operation_time/user_id/username）
        - order: 排序方式（desc/asc，默认desc）
    """
    conn, cursor = None, None
    try:
        # 1. 获取请求参数
        # 筛选参数
        operation_type = request.args.get('operation_type', '').strip()
        username = request.args.get('username', '').strip()
        user_id = request.args.get('user_id', '').strip()
        user_type = request.args.get('user_type', '').strip()  # 新增：用户类型筛选（admin/teacher/student）
        start_time = request.args.get('start_time', '').strip()
        end_time = request.args.get('end_time', '').strip()
        ip_address = request.args.get('ip_address', '').strip()
        # 分页参数
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        # 排序参数
        sort_by = request.args.get('sort_by', 'operation_time').strip()
        order = request.args.get('order', 'desc').strip().lower()

        # 2. 参数校验
        # 分页参数校验
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:  # 限制最大每页100条，防止性能问题
            page_size = 20
        # 排序参数校验（仅允许指定字段，防止SQL注入）
        allowed_sort_fields = ['log_id', 'operation_time', 'user_id', 'username']  # 替换id为log_id
        if sort_by not in allowed_sort_fields:
            sort_by = 'operation_time'
        # 排序方式转换（仅支持asc/desc）
        order = 'ASC' if order == 'asc' else 'DESC'
        # 排序字段映射（使用表别名）
        sort_map = {
            'log_id': 'ol.log_id',
            'operation_time': 'ol.operation_time',
            'user_id': 'ol.user_id',
            'username': 'ol.username'
        }
        sort_field = sort_map.get(sort_by, 'ol.operation_time')

        # 3. 构建SQL查询语句
        conn, cursor = get_db_dict_cursor()
        # 基础查询（operation_log表全字段，将id替换为log_id，关联user表获取user_type）
        base_query = """
            SELECT 
                ol.log_id,  -- 替换id为log_id
                ol.user_id,
                ol.username,
                ol.operation_type,
                ol.operation_desc,
                ol.ip_address,
                DATE_FORMAT(ol.operation_time, '%%Y-%%m-%%d %%H:%%i:%%s') as operation_time,  -- 格式化时间
                COALESCE(u.user_type, 'unknown') as user_type  -- 关联user表获取用户类型
            FROM operation_log ol
            LEFT JOIN user u ON ol.user_id = u.user_id
            WHERE 1=1
        """
        query_params = []

        # 添加筛选条件
        # 操作类型筛选（精确匹配）
        if operation_type:
            base_query += " AND ol.operation_type = %s"
            query_params.append(operation_type)
        # 操作人用户名筛选（模糊匹配）
        if username:
            base_query += " AND ol.username LIKE %s"
            query_params.append(f"%{username}%")
        # 操作人ID筛选（精确匹配，转换为整数）
        if user_id:
            try:
                user_id_int = int(user_id)
                base_query += " AND ol.user_id = %s"
                query_params.append(user_id_int)
            except ValueError:
                # 非整数ID，直接返回空结果
                base_query += " AND 1=0"
        # 开始时间筛选（大于等于）
        if start_time:
            try:
                # 验证时间格式并拼接时分秒
                datetime.strptime(start_time, '%Y-%m-%d')
                base_query += " AND DATE(ol.operation_time) >= %s"
                query_params.append(start_time)
            except ValueError:
                pass  # 格式错误，忽略该条件
        # 结束时间筛选（小于等于）
        if end_time:
            try:
                datetime.strptime(end_time, '%Y-%m-%d')
                base_query += " AND DATE(ol.operation_time) <= %s"
                query_params.append(end_time)
            except ValueError:
                pass  # 格式错误，忽略该条件
        # 操作IP筛选（模糊匹配）
        if ip_address:
            base_query += " AND ol.ip_address LIKE %s"
            query_params.append(f"%{ip_address}%")
        # 用户类型筛选（精确匹配）
        if user_type and user_type in ['admin', 'teacher', 'student']:
            base_query += " AND u.user_type = %s"
            query_params.append(user_type)

        # 4. 计算总条数（用于分页）
        count_query = f"SELECT COUNT(*) AS total FROM ({base_query}) AS subquery"
        cursor.execute(count_query, query_params)
        total_count = cursor.fetchone()['total'] or 0
        # 计算总页数
        total_pages = (total_count + page_size - 1) // page_size

        # 5. 添加排序和分页（MySQL的LIMIT语法，将id替换为log_id）
        offset = (page - 1) * page_size
        base_query += f" ORDER BY {sort_field} {order} LIMIT %s OFFSET %s"
        query_params.extend([page_size, offset])

        # 6. 执行查询
        cursor.execute(base_query, query_params)
        logs = cursor.fetchall()

        # 7. 记录操作日志（查询日志本身也记录日志）
        ip_address_client = get_client_ip()
        filter_desc = (
            f"操作类型：{operation_type or '全部'}, "
            f"用户类型：{user_type or '全部'}, "
            f"操作人用户名：{username or '全部'}, "
            f"操作人ID：{user_id or '全部'}, "
            f"时间范围：{start_time or '无'}至{end_time or '无'}, "
            f"IP地址：{ip_address or '全部'}, "
            f"排序：{sort_by} {order}, "
            f"分页：第{page}页，每页{page_size}条"
        )
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '日志管理',
            f'查询操作日志，{filter_desc}，共{total_count}条记录',
            ip_address_client
        )

        # 8. 构造响应数据
        response_data = {
            'success': True,
            'data': {
                'logs': logs,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': total_count,
                    'total_pages': total_pages
                },
                'filters': {
                    'operation_type': operation_type,
                    'username': username,
                    'user_id': user_id,
                    'start_time': start_time,
                    'end_time': end_time,
                    'ip_address': ip_address,
                    'sort_by': sort_by,
                    'order': order
                }
            },
            'message': '查询操作日志成功'
        }

        return jsonify(response_data), 200

    except Exception as e:
        # 新增：打印完整的异常信息（包括行号）
        print(f"\n===== 异常详细信息 =====")
        print(f"异常类型：{type(e).__name__}")
        print(f"异常内容：{str(e)}")
        print(f"========================\n")
        traceback.print_exc()  # 保留原有堆栈打印
        # 记录失败日志
        ip_address_client = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '日志管理',
            f'查询操作日志失败，错误原因：{str(e)[:100]}',
            ip_address_client
        )
        return jsonify({
            'success': False,
            'error': '查询操作日志失败',
            'code': 'QUERY_LOGS_FAILED'
        }), 500

    finally:
        # 关闭数据库连接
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

# ========== 日志导出接口也需要同步修改（将id替换为log_id） ==========
@admin_bp.route('/logs/export', methods=['GET'])
@jwt_required()
@admin_required
def export_operation_logs():
    """导出操作日志为Excel文件（支持筛选参数）"""
    conn, cursor = None, None
    try:
        # 1. 获取筛选参数（与日志查询接口一致）
        operation_type = request.args.get('operation_type', '').strip()
        username = request.args.get('username', '').strip()
        user_id = request.args.get('user_id', '').strip()
        user_type = request.args.get('user_type', '').strip()  # 新增：用户类型筛选
        start_time = request.args.get('start_time', '').strip()
        end_time = request.args.get('end_time', '').strip()
        ip_address = request.args.get('ip_address', '').strip()

        # 2. 构建SQL查询语句（无分页，查询所有符合条件的记录，将id替换为log_id，关联user表获取user_type）
        conn, cursor = get_db_dict_cursor()
        base_query = """
            SELECT 
                ol.log_id,  -- 替换id为log_id
                ol.user_id,
                ol.username,
                ol.operation_type,
                ol.operation_desc,
                ol.ip_address,
                DATE_FORMAT(ol.operation_time, '%%Y-%%m-%%d %%H:%%i:%%s') as operation_time,
                COALESCE(u.user_type, 'unknown') as user_type
            FROM operation_log ol
            LEFT JOIN user u ON ol.user_id = u.user_id
            WHERE 1=1
        """
        query_params = []

        # 添加筛选条件（与查询接口一致）
        if operation_type:
            base_query += " AND ol.operation_type = %s"
            query_params.append(operation_type)
        if username:
            base_query += " AND ol.username LIKE %s"
            query_params.append(f"%{username}%")
        if user_id:
            try:
                user_id_int = int(user_id)
                base_query += " AND ol.user_id = %s"
                query_params.append(user_id_int)
            except ValueError:
                base_query += " AND 1=0"
        if user_type and user_type in ['admin', 'teacher', 'student']:
            base_query += " AND u.user_type = %s"
            query_params.append(user_type)
        if start_time:
            try:
                datetime.strptime(start_time, '%Y-%m-%d')
                base_query += " AND DATE(ol.operation_time) >= %s"
                query_params.append(start_time)
            except ValueError:
                pass
        if end_time:
            try:
                datetime.strptime(end_time, '%Y-%m-%d')
                base_query += " AND DATE(ol.operation_time) <= %s"
                query_params.append(end_time)
            except ValueError:
                pass
        if ip_address:
            base_query += " AND ol.ip_address LIKE %s"
            query_params.append(f"%{ip_address}%")

        # 按操作时间倒序排序（将id替换为log_id）
        base_query += " ORDER BY ol.operation_time DESC"

        # 3. 执行查询
        cursor.execute(base_query, query_params)
        logs = cursor.fetchall()

        if not logs:
            # 记录操作日志
            ip_address_client = get_client_ip()
            add_operation_log(
                g.admin_user_id,
                g.admin_username,
                '数据导出',
                f'导出操作日志失败，未找到符合条件的日志数据',
                ip_address_client
            )
            return jsonify({
                'success': False,
                'error': '未找到符合条件的日志数据',
                'code': 'LOGS_DATA_NOT_FOUND'
            }), 404

        # 4. 转换为DataFrame并生成Excel
        df = pd.DataFrame(logs)
        # 重命名列名（便于Excel显示，将log_id改为日志ID）
        df.rename(columns={
            'log_id': '日志ID',  # 替换id为log_id
            'user_id': '操作人ID',
            'username': '操作人用户名',
            'operation_type': '操作类型',
            'operation_desc': '操作描述',
            'ip_address': '操作IP',
            'operation_time': '操作时间'
        }, inplace=True)

        # 生成Excel文件
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='操作日志')

        output.seek(0)
        filename = f'操作日志_{datetime.now().strftime("%Y%m%d%H%M%S")}.xlsx'

        # 5. 记录操作日志
        ip_address_client = get_client_ip()
        filter_desc = (
            f"操作类型：{operation_type or '全部'}, "
            f"操作人用户名：{username or '全部'}, "
            f"操作人ID：{user_id or '全部'}, "
            f"时间范围：{start_time or '无'}至{end_time or '无'}, "
            f"IP地址：{ip_address or '全部'}"
        )
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '数据导出',
            f'导出操作日志，{filter_desc}，共{len(logs)}条记录，文件名：{filename}',
            ip_address_client
        )

        # 6. 返回Excel文件
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )

    except Exception as e:
        # 打印异常信息
        print(f"\n===== 导出日志异常详细信息 =====")
        print(f"异常类型：{type(e).__name__}")
        print(f"异常内容：{str(e)}")
        print(f"===============================\n")
        traceback.print_exc()
        # 记录失败日志
        ip_address_client = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '数据导出',
            f'导出操作日志失败，错误原因：{str(e)[:100]}',
            ip_address_client
        )
        return jsonify({
            'success': False,
            'error': '导出操作日志失败',
            'code': 'EXPORT_LOGS_FAILED'
        }), 500

    finally:
        # 关闭数据库连接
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

# ========== 日志清理接口：按保留天数或指定日期删除旧日志 ==========
@admin_bp.route('/logs/cleanup', methods=['POST'])
@jwt_required()
@admin_required
def cleanup_operation_logs():
    """
    清理操作日志，支持两种方式：
    1) retention_days: 保留最近N天，删除更早的日志（优先级更高）
    2) cutoff_date: 指定截止日期（YYYY-MM-DD），删除该日期之前的日志
    默认保留最近90天（retention_days=90）。
    """
    conn, cursor = None, None
    try:
        payload = request.get_json(silent=True) or {}
        retention_days = payload.get('retention_days')
        cutoff_date = payload.get('cutoff_date')

        # 参数校验与默认值
        if retention_days is not None:
            try:
                retention_days = int(retention_days)
                if retention_days <= 0 or retention_days > 3650:  # 最长保留10年
                    return jsonify({
                        'success': False,
                        'error': 'retention_days需为1-3650的整数',
                        'code': 'INVALID_RETENTION_DAYS'
                    }), 400
                cutoff_dt = datetime.now().date() - timedelta(days=retention_days)
            except (ValueError, TypeError):
                return jsonify({
                    'success': False,
                    'error': 'retention_days需为整数',
                    'code': 'INVALID_RETENTION_DAYS'
                }), 400
        elif cutoff_date:
            try:
                cutoff_dt = datetime.strptime(cutoff_date, '%Y-%m-%d').date()
            except ValueError:
                return jsonify({
                    'success': False,
                    'error': 'cutoff_date格式应为YYYY-MM-DD',
                    'code': 'INVALID_CUTOFF_DATE'
                }), 400
        else:
            # 默认保留90天
            cutoff_dt = datetime.now().date() - timedelta(days=90)
            retention_days = 90

        # 执行删除
        conn, cursor = get_db_dict_cursor()
        conn.autocommit = False

        # 先统计再删除，便于返回影响条数
        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM operation_log WHERE DATE(operation_time) < %s",
            (cutoff_dt,)
        )
        to_delete = cursor.fetchone()['cnt'] or 0

        cursor.execute(
            "DELETE FROM operation_log WHERE DATE(operation_time) < %s",
            (cutoff_dt,)
        )
        conn.commit()

        # 记录操作日志
        ip_address_client = get_client_ip()
        desc = f"清理操作日志，截止日期：{cutoff_dt}，删除 {to_delete} 条"
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '日志管理',
            desc,
            ip_address_client
        )

        return jsonify({
            'success': True,
            'message': '日志清理完成',
            'data': {
                'deleted_count': to_delete,
                'cutoff_date': cutoff_dt.isoformat(),
                'retention_days': retention_days
            }
        }), 200

    except Exception as e:
        if conn:
            conn.rollback()
        print(f"清理操作日志异常: {e}")
        traceback.print_exc()
        ip_address_client = get_client_ip()
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '日志管理',
            f'清理操作日志失败，错误原因：{str(e)[:100]}',
            ip_address_client
        )
        return jsonify({
            'success': False,
            'error': '清理操作日志失败',
            'code': 'CLEAN_LOGS_FAILED'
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
# ========== 管理员端：系统配置接口 ==========
@admin_bp.route('/config', methods=['GET'])
@jwt_required()
@admin_required
def get_system_config(**kwargs):
    """获取系统配置接口（从operation_log表中查询最新的配置记录）"""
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
            'workload_deadline': '2025-06-30',
            'default_recruit_count': 1,
            'scholarship_method': '按工作量自动核算'
        }
        
        # 如果找到配置记录，解析operation_desc
        if latest_config and latest_config['operation_desc']:
            import re
            desc = latest_config['operation_desc']
            
            # 解析工作量填报截止日期
            match = re.search(r'工作量填报截止日期=([^，]+)', desc)
            if match:
                result['workload_deadline'] = match.group(1).strip()
            
            # 解析默认岗位招募人数
            match = re.search(r'默认岗位招募人数=(\d+)', desc)
            if match:
                try:
                    result['default_recruit_count'] = int(match.group(1))
                except ValueError:
                    pass
            
            # 解析奖学金核算方式
            match = re.search(r'奖学金核算方式=([^，]+?)(?=，|$)', desc)
            if match:
                result['scholarship_method'] = match.group(1).strip()
        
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
                'workload_deadline': '2025-06-30',
                'default_recruit_count': 1,
                'scholarship_method': '按工作量自动核算'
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

@admin_bp.route('/config', methods=['PUT'])
@jwt_required()
@admin_required
def save_system_config(**kwargs):
    """保存系统配置接口"""
    conn, cursor = None, None
    try:
        # 1. 接收并校验请求参数
        data = request.get_json(force=True)
        if not data:
            return jsonify({
                'success': False,
                'error': '请求体必须是JSON格式',
                'code': 'INVALID_JSON'
            }), 400
        
        workload_deadline = data.get('workload_deadline', '').strip()
        default_recruit_count = data.get('default_recruit_count')
        scholarship_method = data.get('scholarship_method', '').strip()
        
        # 参数校验
        if not workload_deadline:
            return jsonify({
                'success': False,
                'error': '工作量填报截止日期不能为空',
                'code': 'MISSING_WORKLOAD_DEADLINE'
            }), 400
        
        try:
            default_recruit_count = int(default_recruit_count)
            if default_recruit_count < 1 or default_recruit_count > 100:
                return jsonify({
                    'success': False,
                    'error': '默认岗位招募人数必须在1-100之间',
                    'code': 'INVALID_RECRUIT_COUNT'
                }), 400
        except (ValueError, TypeError):
            return jsonify({
                'success': False,
                'error': '默认岗位招募人数必须是1-100之间的整数',
                'code': 'INVALID_RECRUIT_COUNT_TYPE'
            }), 400
        
        if not scholarship_method:
            return jsonify({
                'success': False,
                'error': '奖学金核算方式不能为空',
                'code': 'MISSING_SCHOLARSHIP_METHOD'
            }), 400
        
        # 2. 记录操作日志（配置信息存储在operation_log表中，通过operation_desc字段存储）
        ip_address = get_client_ip()
        operation_desc = f'更新系统配置：工作量填报截止日期={workload_deadline}，默认岗位招募人数={default_recruit_count}，奖学金核算方式={scholarship_method}'
        
        add_operation_log(
            g.admin_user_id,
            g.admin_username,
            '系统配置',
            operation_desc,
            ip_address
        )
        
        # 4. 返回成功响应
        return jsonify({
            'success': True,
            'message': '系统配置保存成功',
            'data': {
                'workload_deadline': workload_deadline,
                'default_recruit_count': default_recruit_count,
                'scholarship_method': scholarship_method
            }
        }), 200
        
    except Exception as e:
        print(f"保存系统配置失败: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '保存系统配置失败',
            'code': 'SAVE_CONFIG_FAILED'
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

# =====================
# 仪表盘图表数据接口
# =====================

@admin_bp.route('/dashboard/position-heatmap', methods=['GET'])
@jwt_required()
@admin_required
def get_position_heatmap():
    """
    管理员端岗位申请热度图接口
    统计：按学年（X轴）、岗位类型（Y轴），统计「已通过+待审核」的申请总数
    """
    conn, cursor = None, None
    try:
        conn, cursor = get_db_dict_cursor()
        
        # 查询岗位申请热度数据：按学年和岗位类型统计已通过+待审核的申请数
        cursor.execute("""
            SELECT 
                p.academic_year as x_axis,
                p.position_type as y_axis,
                COUNT(a.application_id) as count
            FROM position p
            LEFT JOIN application a ON p.position_id = a.position_id
                AND a.application_status IN ('已通过', '待审核')
            GROUP BY p.academic_year, p.position_type
            ORDER BY p.academic_year, p.position_type
        """)
        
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


@admin_bp.route('/dashboard/scholarship-pie', methods=['GET'])
@jwt_required()
@admin_required
def get_scholarship_pie():
    """
    管理员端奖学金发放统计饼图接口
    统计：按发放状态（payment_status）分组，统计各状态占比及对应金额总和
    """
    conn, cursor = None, None
    try:
        conn, cursor = get_db_dict_cursor()
        
        # 查询奖学金发放统计：按发放状态分组，统计数量和金额总和
        cursor.execute("""
            SELECT 
                payment_status,
                COUNT(*) as count,
                COALESCE(SUM(actual_amount), 0) as total_amount
            FROM scholarship
            GROUP BY payment_status
        """)
        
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


@admin_bp.route('/dashboard/workload-trend', methods=['GET'])
@jwt_required()
@admin_required
def get_workload_trend():
    """
    管理员端工作量完成趋势线接口
    统计：近12个月，每月「已确认」（workload_status='已确认'）的工作量总和
    """
    conn, cursor = None, None
    try:
        conn, cursor = get_db_dict_cursor()
        
        # 查询近12个月的工作量完成趋势
        cursor.execute("""
            SELECT 
                DATE_FORMAT(work_date, '%%Y-%%m') as month,
                COALESCE(SUM(work_hours), 0) as total_hours
            FROM workload
            WHERE workload_status = '已确认'
                AND work_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
            GROUP BY DATE_FORMAT(work_date, '%%Y-%%m')
            ORDER BY month ASC
        """)
        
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
