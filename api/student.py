# api/student.py
from flask import Blueprint, request, jsonify
from db.db_connection import get_db_connection
import bcrypt
import re
import traceback

from datetime import datetime
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps
from db.db_connection import get_db_connection, get_db_dict_cursor
# 学生模块蓝图
student_bp = Blueprint('student', __name__)

# 正则表达式
PASSWORD_PATTERN = r'^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d@$!%*#?&]{8,}$'  # 密码强度
EMAIL_PATTERN = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'  # 邮箱格式
PHONE_PATTERN = r'^1[3-9]\d{9}$'  # 手机号格式


@student_bp.route('/auth/student/register', methods=['POST'])
def student_register():
    """博士生注册接口"""
    try:
        # 1. 获取和验证请求参数
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': '请求体必须是JSON格式', 'code': 'INVALID_JSON'}), 400

        # 必填字段
        required_fields = ['student_id', 'username', 'password', 'name', 'email', 'phone', 'enrollment_year', 'major',
                           'gender']
        missing_fields = [f for f in required_fields if f not in data or not data[f]]
        if missing_fields:
            return jsonify({'success': False, 'error': f'缺少必填字段: {", ".join(missing_fields)}',
                            'code': 'MISSING_FIELDS'}), 400

        # 提取字段
        student_id = data['student_id'].strip()
        username = data['username'].strip()
        password = data['password'].strip()
        name = data['name'].strip()
        email = data['email'].strip().lower()
        phone = data['phone'].strip()

        try:
            enrollment_year = int(data['enrollment_year'])
        except ValueError:
            return jsonify({'success': False, 'error': '入学年份必须是数字', 'code': 'INVALID_ENROLLMENT_YEAR'}), 400

        major = data['major'].strip()
        gender = data['gender'].upper()

        # 2. 字段格式验证
        validation_errors = []
        if enrollment_year < 2017:
            validation_errors.append('入学年份必须大于等于2017')
        if gender not in ['M', 'F']:
            validation_errors.append('性别必须是 M 或 F')
        if not re.match(EMAIL_PATTERN, email):
            validation_errors.append('邮箱格式不正确')
        if not re.match(PHONE_PATTERN, phone):
            validation_errors.append('手机号格式不正确')
        if not re.match(PASSWORD_PATTERN, password):
            validation_errors.append('密码必须至少8位，包含字母和数字')
        if not re.match(r'^B\d{7}$', student_id):
            validation_errors.append('学号格式不正确，应为B开头后跟7位数字')

        if validation_errors:
            return jsonify({'success': False, 'error': '; '.join(validation_errors), 'code': 'VALIDATION_FAILED'}), 400

        # 3. 检查唯一性
        conn = get_db_connection()
        cursor = conn.cursor()

        # 检查学号唯一性
        cursor.execute("SELECT COUNT(*) as count FROM phd_student WHERE student_id = %s", (student_id,))
        if cursor.fetchone()['count'] > 0:
            return jsonify({'success': False, 'error': f'学号 {student_id} 已存在', 'code': 'STUDENT_ID_EXISTS'}), 409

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

            # 插入user表
            cursor.execute("""
                INSERT INTO user (username, password_hash, user_type, email, phone, active, created_at)
                VALUES (%s, %s, 'student', %s, %s, 1, %s)
            """, (username, password_hash, email, phone, current_time))

            # 获取自增的user_id
            user_id = cursor.lastrowid

            # 插入phd_student表
            cursor.execute("""
                INSERT INTO phd_student (student_id, user_id, name, enrollment_year, major, gender, 
                                        archive_transferred, is_full_time, has_salary, is_delayed, 
                                        student_status, current_gpa, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, 1, 1, 0, 0, '在读', 0.0, %s, %s)
            """, (student_id, user_id, name, enrollment_year, major, gender, current_time, current_time))

            conn.commit()  # 提交事务

            # 返回成功响应
            return jsonify({
                'success': True,
                'message': '学生注册成功',
                'data': {
                    'student_id': student_id,
                    'user_id': user_id,
                    'username': username,
                    'name': name,
                    'user_type': 'student',
                    'enrollment_year': enrollment_year,
                    'email': email
                }
            }), 201

        except Exception as e:
            conn.rollback()  # 回滚事务
            print(f"数据库操作错误: {e}")
            return jsonify({'success': False, 'error': '数据库操作失败', 'code': 'DATABASE_ERROR'}), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"注册接口异常: {e}")
        return jsonify({'success': False, 'error': '服务器异常', 'code': 'SERVER_ERROR'}), 500


#博士生个人资料接口
def student_required(f):
    """
    装饰器：验证当前用户是否是学生
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        conn, cursor = get_db_dict_cursor()
        try:
            current_user_id = get_jwt_identity()

            # 验证用户类型是否为student
            cursor.execute("""
                SELECT user_type FROM user 
                WHERE user_id = %s
            """, (current_user_id,))
            user = cursor.fetchone()

            if not user:
                return jsonify({'success': False, 'error': '用户不存在', 'code': 'USER_NOT_FOUND'}), 404

            if user['user_type'] != 'student':
                return jsonify({'success': False, 'error': '无权限访问', 'code': 'PERMISSION_DENIED'}), 403

        except Exception as e:
            print(f"权限验证错误: {e}")
            return jsonify({'success': False, 'error': '权限验证失败', 'code': 'AUTH_ERROR'}), 500
        finally:
            cursor.close()
            conn.close()

        return f(*args, **kwargs)

    return decorated_function


@student_bp.route('/profile', methods=['GET'])
@jwt_required
@student_required
def get_student_profile():
    """获取博士生个人完整信息"""
    try:
        # 获取当前登录用户的ID
        current_user_id = get_jwt_identity()

        # 获取数据库连接（字典游标）
        conn, cursor = get_db_dict_cursor()

        try:
            # 联合查询user表和phd_student表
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

                    ps.student_id,
                    ps.name,
                    ps.enrollment_year,
                    ps.major,
                    ps.gender,
                    ps.archive_transferred,
                    ps.is_full_time,
                    ps.has_salary,
                    ps.is_delayed,
                    ps.supervisor_id,
                    ps.student_status,
                    ps.current_gpa,
                    ps.comprehensive_score,
                    ps.created_at as student_created_at,
                    ps.updated_at as student_updated_at,

                    t.name as supervisor_name

                FROM user u
                INNER JOIN phd_student ps ON u.user_id = ps.user_id
                LEFT JOIN teacher t ON ps.supervisor_id = t.teacher_id
                WHERE u.user_id = %s
            """, (current_user_id,))

            profile = cursor.fetchone()

            if not profile:
                return jsonify({
                    'success': False,
                    'error': '学生信息未找到',
                    'code': 'STUDENT_NOT_FOUND'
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
                'student_info': {
                    'student_id': profile['student_id'],
                    'name': profile['name'],
                    'enrollment_year': profile['enrollment_year'],
                    'major': profile['major'],
                    'gender': profile['gender'],
                    'gender_display': '男' if profile['gender'] == 'M' else '女',
                    'archive_transferred': bool(profile['archive_transferred']),
                    'is_full_time': bool(profile['is_full_time']),
                    'has_salary': bool(profile['has_salary']),
                    'is_delayed': bool(profile['is_delayed']),
                    'supervisor': {
                        'supervisor_id': profile['supervisor_id'],
                        'supervisor_name': profile['supervisor_name']
                    },
                    'student_status': profile['student_status'],
                    'current_gpa': float(profile['current_gpa']) if profile['current_gpa'] else 0.0,
                    'comprehensive_score': float(profile['comprehensive_score']) if profile[
                        'comprehensive_score'] else 0.0,
                    'created_at': profile['student_created_at'].isoformat() if profile['student_created_at'] else None,
                    'updated_at': profile['student_updated_at'].isoformat() if profile['student_updated_at'] else None
                },
                'academic_summary': {
                    'is_full_time_student': bool(profile['is_full_time']),
                    'has_scholarship': bool(profile['has_salary']),
                    'is_delayed_graduation': bool(profile['is_delayed']),
                    'archive_status': '已转移' if profile['archive_transferred'] else '未转移'
                }
            }

            return jsonify({
                'success': True,
                'message': '获取个人信息成功',
                'data': formatted_profile
            }), 200

        except Exception as e:
            print(f"数据库查询错误: {e}")
            return jsonify({
                'success': False,
                'error': '查询个人信息失败',
                'code': 'DATABASE_ERROR'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"获取个人资料接口异常: {e}")
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500


# 岗位列表接口
@student_bp.route('/positions', methods=['GET'])
@jwt_required  # 添加JWT验证
@student_required  # 使用你已有的装饰器
def get_position_list():
    """获取岗位列表（只显示已发布状态，只有学生可以访问）"""
    try:
        # 获取当前用户ID（用于验证权限）
        current_user_id = get_jwt_identity()

        # 获取查询参数
        position_type = request.args.get('position_type')  # 助教/助研
        department = request.args.get('department')  # 院系筛选
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 10))

        # 验证分页参数
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:
            page_size = 10

        conn = get_db_connection()
        cursor = conn.cursor()

        # 构建基础查询
        base_query = """
            SELECT 
                p.position_id,
                p.position_name,
                p.position_type,
                p.publisher_id,
                p.publish_time,
                p.academic_year,
                p.required_count,
                p.workload_requirement,
                p.salary_amount,
                p.description,
                p.requirements,
                p.contact_info,
                t.name as publisher_name,
                t.title as publisher_title,
                t.department as publisher_department
            FROM position p
            LEFT JOIN teacher t ON p.publisher_id = t.teacher_id
            WHERE p.publish_status = '已发布'
        """

        # 构建查询参数
        query_params = []

        # 添加筛选条件
        if position_type and position_type in ['助教', '助研']:
            base_query += " AND p.position_type = %s"
            query_params.append(position_type)

        if department:
            base_query += " AND t.department LIKE %s"
            query_params.append(f"%{department}%")

        # 计算总数（用于分页）
        count_query = "SELECT COUNT(*) as total FROM (" + base_query + ") as subquery"
        cursor.execute(count_query, query_params)
        count_result = cursor.fetchone()
        total_count = count_result['total'] if count_result else 0

        # 添加分页和排序
        base_query += " ORDER BY p.publish_time DESC LIMIT %s OFFSET %s"
        offset = (page - 1) * page_size
        query_params.extend([page_size, offset])

        # 执行查询
        cursor.execute(base_query, query_params)
        positions = cursor.fetchall()

        # 计算每个岗位的已申请人数（剩余名额）
        enriched_positions = []
        for position in positions:
            # 查询已申请人数
            cursor.execute("""
                SELECT COUNT(*) as applied_count 
                FROM application 
                WHERE position_id = %s 
                AND application_status IN ('待审核', '已通过')
            """, (position['position_id'],))

            applied_result = cursor.fetchone()
            applied_count = applied_result['applied_count'] if applied_result else 0

            # 计算剩余名额
            required_count = position['required_count'] or 0
            remaining_count = max(0, required_count - applied_count)

            # 合并数据
            position_data = dict(position)
            position_data.update({
                'applied_count': applied_count,
                'remaining_count': remaining_count,
                'is_full': remaining_count <= 0,  # 是否已满额
                'competition_ratio': round(applied_count / max(required_count, 1), 2) if required_count > 0 else 0.0
            })
            enriched_positions.append(position_data)

        cursor.close()
        conn.close()

        # 构建响应
        return jsonify({
            'success': True,
            'message': '获取岗位列表成功',
            'data': {
                'positions': enriched_positions,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total_count,
                    'total_pages': (total_count + page_size - 1) // page_size if page_size > 0 else 0
                }
            }
        }), 200

    except ValueError as e:
        # 参数转换错误
        return jsonify({
            'success': False,
            'error': '参数格式错误',
            'code': 'INVALID_PARAMETER'
        }), 400

    except Exception as e:
        print(f"获取岗位列表失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '获取岗位列表失败',
            'code': 'GET_POSITIONS_FAILED'
        }), 500

# 岗位详情接口
@student_bp.route('/positions/<string:position_id>', methods=['GET'])
@jwt_required
@student_required
def get_position_detail(position_id):
    """获取岗位详情"""
    try:
        # 获取当前登录用户的ID
        current_user_id = get_jwt_identity()
        print(f"📝 当前用户ID: {current_user_id}")

        # 验证参数
        if not position_id or not position_id.strip():
            return jsonify({
                'success': False,
                'error': '岗位ID不能为空',
                'code': 'INVALID_POSITION_ID'
            }), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        # 查询岗位基本信息 - 根据你的teacher表结构调整
        cursor.execute("""
            SELECT 
                p.*,
                t.name as publisher_name,
                t.title as publisher_title,
                t.department as publisher_department,
                t.office_phone as publisher_phone
                -- 你的teacher表没有email字段
            FROM position p
            LEFT JOIN teacher t ON p.publisher_id = t.teacher_id
            WHERE p.position_id = %s AND p.publish_status = '已发布'
        """, (position_id,))

        position = cursor.fetchone()

        if not position:
            cursor.close()
            conn.close()
            return jsonify({
                'success': False,
                'error': '岗位不存在或未发布',
                'code': 'POSITION_NOT_FOUND'
            }), 404

        # 查询已申请人数
        cursor.execute("""
            SELECT COUNT(*) as applied_count 
            FROM application 
            WHERE position_id = %s 
            AND application_status IN ('待审核', '已通过')
        """, (position_id,))

        applied_result = cursor.fetchone()
        applied_count = applied_result['applied_count'] if applied_result else 0

        # 计算剩余名额
        required_count = position['required_count'] or 0
        remaining_count = max(0, required_count - applied_count)

        # 查询当前学生的学号
        student_id = None
        cursor.execute("""
            SELECT student_id FROM phd_student WHERE user_id = %s
        """, (current_user_id,))
        student_result = cursor.fetchone()
        if student_result:
            student_id = student_result['student_id']

        # 查询学生自己的申请状态（如果已申请）
        my_application = None
        if student_id:
            cursor.execute("""
                SELECT 
                    application_status, 
                    application_time,
                    personal_statement,
                    supervisor_feedback
                FROM application 
                WHERE student_id = %s AND position_id = %s
            """, (student_id, position_id))
            my_application = cursor.fetchone()

        cursor.close()
        conn.close()

        # 构建响应数据
        position_data = dict(position)

        # 添加计算字段
        position_data.update({
            'applied_count': applied_count,
            'remaining_count': remaining_count,
            'is_full': remaining_count <= 0
        })

        # 添加老师信息 - 根据你的teacher表结构调整
        teacher_info = {
            'name': position_data.pop('publisher_name', ''),
            'title': position_data.pop('publisher_title', ''),
            'department': position_data.pop('publisher_department', ''),
            'office_phone': position_data.pop('publisher_phone', '')
            # 没有email字段
        }

        # 响应结构
        response_data = {
            'position': position_data,
            'teacher': teacher_info
        }

        if my_application:
            response_data['my_application'] = my_application

        return jsonify({
            'success': True,
            'message': '获取岗位详情成功',
            'data': response_data
        }), 200

    except Exception as e:
        print(f"获取岗位详情失败: {e}")
        traceback.print_exc()  # 打印详细错误信息
        return jsonify({
            'success': False,
            'error': '获取岗位详情失败',
            'code': 'GET_POSITION_DETAIL_FAILED'
        }), 500