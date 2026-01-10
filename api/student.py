# api/student.py
import openpyxl
from io import BytesIO
from flask import Blueprint, request, jsonify,send_file
from db.db_connection import get_db_connection
import bcrypt
import re
import traceback
from datetime import datetime
from datetime import datetime
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps
from db.db_connection import get_db_connection, get_db_dict_cursor
# 学生模块蓝图
student_bp = Blueprint('student', __name__)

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

# 正则表达式
PASSWORD_PATTERN = r'^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d@$!%*#?&]{8,}$'  # 密码强度
EMAIL_PATTERN = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'  # 邮箱格式
PHONE_PATTERN = r'^1[3-9]\d{9}$'  # 手机号格式


@student_bp.route('/auth/student/register', methods=['POST'])
def student_register():
    """博士生注册接口"""
    try:
        # 1. 获取和验证请求参数
        data = request.get_json(force=True)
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

            # 验证用户类型是否为student（原有逻辑）
            cursor.execute("""
                SELECT user_type FROM user 
                WHERE user_id = %s
            """, (current_user_id,))
            user = cursor.fetchone()

            if not user:
                return jsonify({'success': False, 'error': '用户不存在', 'code': 'USER_NOT_FOUND'}), 404

            if user['user_type'] != 'student':
                return jsonify({'success': False, 'error': '无权限访问', 'code': 'PERMISSION_DENIED'}), 403

            # ========== 新增逻辑（不影响原有功能） ==========
            # 查询当前用户对应的student_id并注入到kwargs中
            cursor.execute("""
                SELECT student_id FROM phd_student 
                WHERE user_id = %s
            """, (current_user_id,))
            student = cursor.fetchone()
            if student:  # 仅当存在student_id时注入（避免None值）
                kwargs['current_student_id'] = student['student_id']
            # ==============================================

        except Exception as e:
            print(f"权限验证错误: {e}")
            return jsonify({'success': False, 'error': '权限验证失败', 'code': 'AUTH_ERROR'}), 500
        finally:
            cursor.close()
            conn.close()

        # 执行原函数并传递参数（包含新增的current_student_id）
        return f(*args, **kwargs)

    return decorated_function

@student_bp.route('/profile', methods=['GET'])
@jwt_required()
@student_required
def get_student_profile(**kwargs):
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

# 修改学生个人信息接口
@student_bp.route('/profile', methods=['PUT'])
@jwt_required()
@student_required
def update_student_profile(**kwargs):
    """修改学生个人信息"""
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
            
            # 更新user表的字段
            if 'email' in data:
                email = data['email'].strip().lower()
                if not re.match(EMAIL_PATTERN, email):
                    return jsonify({'success': False, 'error': '邮箱格式不正确', 'code': 'INVALID_EMAIL'}), 400
                user_update_fields.append("email = %s")
                user_update_values.append(email)
            
            if 'phone' in data:
                phone = data['phone'].strip()
                if not re.match(PHONE_PATTERN, phone):
                    return jsonify({'success': False, 'error': '手机号格式不正确', 'code': 'INVALID_PHONE'}), 400
                user_update_fields.append("phone = %s")
                user_update_values.append(phone)
            
            # 更新phd_student表的字段
            student_update_fields = []
            student_update_values = []
            
            if 'current_gpa' in data:
                gpa = float(data['current_gpa'])
                if gpa < 0 or gpa > 4:
                    return jsonify({'success': False, 'error': 'GPA必须在0-4之间', 'code': 'INVALID_GPA'}), 400
                student_update_fields.append("current_gpa = %s")
                student_update_values.append(gpa)
            
            if 'comprehensive_score' in data:
                score = float(data['comprehensive_score'])
                if score < 0:
                    return jsonify({'success': False, 'error': '综合成绩不能为负数', 'code': 'INVALID_SCORE'}), 400
                student_update_fields.append("comprehensive_score = %s")
                student_update_values.append(score)
            
            # 如果没有要更新的字段
            if not user_update_fields and not student_update_fields:
                return jsonify({'success': False, 'error': '没有要更新的字段', 'code': 'NO_UPDATE_FIELDS'}), 400
            
            # 执行更新
            conn.autocommit = False
            
            try:
                # 更新user表（注意：user表没有updated_at字段）
                if user_update_fields:
                    user_values = user_update_values.copy()
                    user_values.append(current_user_id)
                    cursor.execute(f"""
                        UPDATE user 
                        SET {', '.join(user_update_fields)}
                        WHERE user_id = %s
                    """, tuple(user_values))
                
                # 更新phd_student表
                if student_update_fields:
                    student_values = student_update_values.copy()
                    student_values.append(current_user_id)
                    cursor.execute(f"""
                        UPDATE phd_student 
                        SET {', '.join(student_update_fields)}, updated_at = NOW()
                        WHERE user_id = %s
                    """, tuple(student_values))
                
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

# 岗位列表接口
@student_bp.route('/positions', methods=['GET'])
@jwt_required()
@student_required
def get_position_list(**kwargs):
    """获取岗位列表（只显示已发布状态，可按岗位类型筛选，按发布时间排序）"""
    try:
        # 获取查询参数
        position_type = request.args.get('position_type')  # 助教/助研
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 10))

        # 验证分页参数
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:
            page_size = 10

        # 获取当前登录用户ID和学生ID
        current_user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 获取学生ID
        cursor.execute("SELECT student_id FROM phd_student WHERE user_id = %s", (current_user_id,))
        student_result = cursor.fetchone()
        student_id = student_result['student_id'] if student_result else None

        # 构建基础查询 - 简化查询，不关联teacher表获取院系信息
        base_query = """
            SELECT 
                position_id,
                position_name,
                position_type,
                publisher_id,
                publish_time,
                academic_year,
                required_count,
                workload_requirement,
                salary_amount,
                description,
                requirements,
                contact_info
            FROM position 
            WHERE publish_status = '已发布'
        """

        # 构建查询参数
        query_params = []

        # 添加岗位类型筛选条件
        if position_type and position_type in ['助教', '助研']:
            base_query += " AND position_type = %s"
            query_params.append(position_type)

        # 计算总数（用于分页）
        count_query = "SELECT COUNT(*) as total FROM (" + base_query + ") as subquery"
        cursor.execute(count_query, query_params)
        count_result = cursor.fetchone()
        total_count = count_result['total'] if count_result else 0

        # 添加分页和排序 - 按发布时间降序排序（最新发布的在前面）
        base_query += " ORDER BY publish_time DESC LIMIT %s OFFSET %s"
        offset = (page - 1) * page_size
        query_params.extend([page_size, offset])

        # 执行查询
        cursor.execute(base_query, query_params)
        positions = cursor.fetchall()

        # 计算每个岗位的已申请人数（剩余名额）
        enriched_positions = []
        for position in positions:
            # 查询已通过申请人数（只统计已通过的，允许超额申请）
            cursor.execute("""
                SELECT COUNT(*) as passed_count 
                FROM application 
                WHERE position_id = %s 
                AND application_status = '已通过'
            """, (position['position_id'],))

            passed_result = cursor.fetchone()
            passed_count = passed_result['passed_count'] if passed_result else 0

            # 计算剩余名额（基于已通过的申请数）
            required_count = position['required_count'] or 0
            remaining_count = max(0, required_count - passed_count)
            
            # 查询总申请人数（用于显示竞争比例）
            cursor.execute("""
                SELECT COUNT(*) as total_count 
                FROM application 
                WHERE position_id = %s 
                AND application_status != '已撤回'
            """, (position['position_id'],))
            total_result = cursor.fetchone()
            total_applied_count = total_result['total_count'] if total_result else 0

            # 查询发布老师的基本信息（可选，如果需要显示老师信息）
            publisher_info = {}
            if position.get('publisher_id'):
                cursor.execute("""
                    SELECT name, title, department 
                    FROM teacher 
                    WHERE teacher_id = %s
                """, (position['publisher_id'],))
                teacher_result = cursor.fetchone()
                if teacher_result:
                    publisher_info = {
                        'name': teacher_result['name'],
                        'title': teacher_result['title'],
                        'department': teacher_result['department']
                    }

            # 检查当前学生是否已申请过该岗位
            my_application_status = None
            if student_id:
                cursor.execute("""
                    SELECT application_status 
                    FROM application 
                    WHERE student_id = %s AND position_id = %s
                    AND application_status != '已撤回'
                    ORDER BY application_time DESC
                    LIMIT 1
                """, (student_id, position['position_id']))
                application_result = cursor.fetchone()
                if application_result:
                    my_application_status = application_result['application_status']

            # 合并数据
            position_data = dict(position)
            position_data.update({
                'applied_count': total_applied_count,  # 总申请人数（用于显示）
                'passed_count': passed_count,  # 已通过人数
                'remaining_count': remaining_count,  # 剩余名额（基于已通过人数）
                'is_full': remaining_count <= 0,  # 是否已满额（只有已通过人数达到配额才满）
                'competition_ratio': round(total_applied_count / max(required_count, 1), 2) if required_count > 0 else 0.0,
                'my_application_status': my_application_status,  # 当前学生的申请状态：None（未申请）、待审核、已通过、已拒绝
                'has_applied': my_application_status is not None  # 是否已申请（不包括已撤回）
            })

            # 添加发布者信息（如果有）
            if publisher_info:
                position_data['publisher_info'] = publisher_info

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
                },
                'filters': {
                    'position_type': position_type  # 返回当前筛选的类型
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
@jwt_required()
@student_required
def get_position_detail(position_id, **kwargs):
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

        # 查询已通过申请人数（只统计已通过的，允许超额申请）
        cursor.execute("""
            SELECT COUNT(*) as passed_count 
            FROM application 
            WHERE position_id = %s 
            AND application_status = '已通过'
        """, (position_id,))

        passed_result = cursor.fetchone()
        passed_count = passed_result['passed_count'] if passed_result else 0

        # 计算剩余名额（基于已通过的申请数）
        required_count = position['required_count'] or 0
        remaining_count = max(0, required_count - passed_count)
        
        # 查询总申请人数（用于显示）
        cursor.execute("""
            SELECT COUNT(*) as total_count 
            FROM application 
            WHERE position_id = %s 
            AND application_status != '已撤回'
        """, (position_id,))
        total_result = cursor.fetchone()
        total_applied_count = total_result['total_count'] if total_result else 0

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
            'applied_count': total_applied_count,  # 总申请人数（用于显示）
            'passed_count': passed_count,  # 已通过人数
            'remaining_count': remaining_count,  # 剩余名额（基于已通过人数）
            'is_full': remaining_count <= 0  # 是否已满额（只有已通过人数达到配额才满）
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


# 提交申请接口
@student_bp.route('/applications', methods=['POST'])
@jwt_required()
@student_required
def submit_application(**kwargs):
    """提交岗位申请"""
    try:
        # 获取当前登录用户ID
        current_user_id = get_jwt_identity()

        # 获取请求数据
        data = request.get_json(force=True)
        if not data:
            return jsonify({
                'success': False,
                'error': '请求体必须是JSON格式',
                'code': 'INVALID_JSON'
            }), 400

        # 验证必填字段
        position_id = data.get('position_id', '').strip()
        personal_statement = data.get('personal_statement', '').strip()
        # 附件URL（可选），处理None值的情况
        attachment_url = (data.get('attachment_url') or '').strip()

        if not position_id:
            return jsonify({
                'success': False,
                'error': '岗位ID不能为空',
                'code': 'MISSING_POSITION_ID'
            }), 400

        if not personal_statement:
            return jsonify({
                'success': False,
                'error': '个人陈述不能为空',
                'code': 'MISSING_PERSONAL_STATEMENT'
            }), 400

        # 验证个人陈述长度
        if len(personal_statement) > 2000:
            return jsonify({
                'success': False,
                'error': '个人陈述长度不能超过2000字',
                'code': 'PERSONAL_STATEMENT_TOO_LONG'
            }), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # 开启事务，准备使用行锁
            conn.autocommit = False

            # 1. 获取学生信息（包括四个布尔字段）
            cursor.execute("""
                SELECT 
                    s.student_id,
                    s.name,
                    s.archive_transferred,
                    s.is_full_time,
                    s.has_salary,
                    s.is_delayed
                FROM phd_student s
                WHERE s.user_id = %s
            """, (current_user_id,))

            student = cursor.fetchone()

            if not student:
                conn.rollback()
                return jsonify({
                    'success': False,
                    'error': '学生信息不存在',
                    'code': 'STUDENT_NOT_FOUND'
                }), 404

            student_id = student['student_id']
            student_name = student['name']

            # 2. 校验资格（四个布尔字段）
            # 根据业务需求，这里可能需要调整条件
            eligibility_errors = []
            eligibility_details = []  # 详细的不满足条件列表

            if not student['archive_transferred']:
                eligibility_errors.append('档案未转移')
                eligibility_details.append({
                    'field': 'archive_transferred',
                    'message': '您的档案尚未转移，无法申请岗位',
                    'current_value': False,
                    'required_value': True
                })

            if not student['is_full_time']:
                eligibility_errors.append('非全日制学生')
                eligibility_details.append({
                    'field': 'is_full_time',
                    'message': '您不是全日制学生，无法申请岗位',
                    'current_value': False,
                    'required_value': True
                })

            if student['has_salary']:
                eligibility_errors.append('已有奖学金')
                eligibility_details.append({
                    'field': 'has_salary',
                    'message': '您已有奖学金，无法申请岗位',
                    'current_value': True,
                    'required_value': False
                })

            if student['is_delayed']:
                eligibility_errors.append('延迟毕业')
                eligibility_details.append({
                    'field': 'is_delayed',
                    'message': '您已延迟毕业，无法申请岗位',
                    'current_value': True,
                    'required_value': False
                })

            if eligibility_errors:
                # 构建更详细的错误信息
                error_message = '不符合申请条件，具体原因如下：\n'
                for detail in eligibility_details:
                    error_message += f"• {detail['message']}\n"
                error_message = error_message.strip()  # 移除最后的换行
                
                conn.rollback()
                return jsonify({
                    'success': False,
                    'error': error_message,
                    'code': 'NOT_ELIGIBLE',
                    'data': {
                        'eligibility_errors': eligibility_errors,  # 简短错误列表
                        'eligibility_details': eligibility_details  # 详细错误信息
                    }
                }), 400

            # 3. 校验岗位是否存在且已发布（使用 FOR UPDATE 锁定岗位记录，防止并发超招）
            cursor.execute("""
                SELECT 
                    position_id,
                    position_name,
                    position_type,
                    required_count,
                    publish_status,
                    DATE_FORMAT(publish_time, '%%Y-%%m-%%d %%H:%%i:%%s') as publish_time
                FROM position 
                WHERE position_id = %s
                FOR UPDATE
            """, (position_id,))

            position = cursor.fetchone()

            if not position:
                conn.rollback()
                return jsonify({
                    'success': False,
                    'error': '岗位不存在',
                    'code': 'POSITION_NOT_FOUND'
                }), 404

            if position['publish_status'] != '已发布':
                conn.rollback()
                return jsonify({
                    'success': False,
                    'error': '岗位未发布或已关闭',
                    'code': 'POSITION_NOT_AVAILABLE'
                }), 400

            # 4. 校验唯一性（同一学生同一岗位只能申请一次，但已撤回的申请可以重新申请）
            # 注意：允许超额申请，不检查名额限制，只有已通过人数达到配额时岗位才显示已满
            # 先检查是否存在非"已撤回"状态的申请
            cursor.execute("""
                SELECT COUNT(*) as existing_count 
                FROM application 
                WHERE student_id = %s AND position_id = %s
                AND application_status != '已撤回'
            """, (student_id, position_id))

            existing_result = cursor.fetchone()
            if existing_result['existing_count'] > 0:
                conn.rollback()
                return jsonify({
                    'success': False,
                    'error': '已申请过该岗位',
                    'code': 'ALREADY_APPLIED'
                }), 400

            # 6. 检查是否存在"已撤回"状态的申请记录
            cursor.execute("""
                SELECT application_id 
                FROM application 
                WHERE student_id = %s AND position_id = %s
                AND application_status = '已撤回'
            """, (student_id, position_id))

            withdrawn_application = cursor.fetchone()
            current_time = datetime.now()
            application_time = current_time

            if withdrawn_application:
                # 如果存在已撤回的申请，更新它而不是插入新记录
                application_id = withdrawn_application['application_id']
                
                # 生成新的申请号（格式：APP年份月份+自增ID）
                year_month = current_time.strftime('%Y%m')
                application_no = f"APP{year_month}{application_id:05d}"
                
                # 更新已撤回的申请记录
                cursor.execute("""
                    UPDATE application 
                    SET application_time = %s,
                        application_status = '待审核',
                        personal_statement = %s,
                        attachment = %s,
                        supervisor_feedback = %s,
                        updated_at = %s
                    WHERE application_id = %s
                """, (
                    application_time,
                    personal_statement,
                    attachment_url if attachment_url else None,
                    application_no,
                    current_time,
                    application_id
                ))
            else:
                # 如果不存在已撤回的申请，插入新记录
                cursor.execute("""
                    INSERT INTO application (
                        student_id,
                        position_id,
                        application_time,
                        application_status,
                        personal_statement,
                        attachment,
                        created_at,
                        updated_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    student_id,
                    position_id,
                    application_time,
                    '待审核',  # 初始状态
                    personal_statement,
                    attachment_url if attachment_url else None,  # 如果有附件URL则保存，否则为NULL
                    current_time,
                    current_time
                ))

                # 获取自增的申请ID
                application_id = cursor.lastrowid
                
                # 生成申请号（格式：APP年份月份+自增ID）
                year_month = current_time.strftime('%Y%m')
                application_no = f"APP{year_month}{application_id:05d}"
                
                # 更新申请号
                cursor.execute("""
                    UPDATE application SET supervisor_feedback = %s 
                    WHERE application_id = %s
                """, (application_no, application_id))

            conn.commit()

            # 计算当前剩余名额（用于返回，基于已通过人数）
            cursor.execute("""
                SELECT COUNT(*) as passed_count 
                FROM application 
                WHERE position_id = %s 
                AND application_status = '已通过'
            """, (position_id,))
            passed_result = cursor.fetchone()
            passed_count = passed_result['passed_count'] if passed_result else 0
            required_count = position['required_count'] or 0
            remaining_count = max(0, required_count - passed_count)

            # 记录操作日志
            cursor.execute("SELECT username FROM user WHERE user_id = %s", (current_user_id,))
            user_info = cursor.fetchone()
            username = user_info['username'] if user_info else 'unknown'
            ip_address = get_client_ip()
            add_operation_log(
                current_user_id,
                username,
                '申请管理',
                f'提交申请：岗位{position["position_name"]}（{position_id}），申请号：{application_no}',
                ip_address
            )

            # 返回成功响应
            return jsonify({
                'success': True,
                'message': '申请提交成功',
                'data': {
                    'application_id': application_id,
                    'application_no': application_no,
                    'position_id': position_id,
                    'position_name': position['position_name'],
                    'position_type': position['position_type'],
                    'student_id': student_id,
                    'student_name': student_name,
                    'application_time': application_time.strftime('%Y-%m-%d %H:%M:%S'),
                    'application_status': '待审核',
                    'personal_statement': personal_statement,
                    'attachment': attachment_url if attachment_url else None,  # 附件URL
                    'remaining_count': remaining_count  # 当前剩余名额（基于已通过人数）
                }
            }), 201

        except Exception as db_error:
            conn.rollback()
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '申请提交失败',
                'code': 'SUBMIT_FAILED'
            }), 500

        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"提交申请接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500


# 我的申请列表接口
@student_bp.route('/applications', methods=['GET'])
@jwt_required()
@student_required
def get_my_applications(**kwargs):
    """获取我的申请列表"""
    try:
        # 获取当前登录用户ID
        current_user_id = get_jwt_identity()

        # 获取查询参数
        status = request.args.get('status')  # 申请状态筛选
        position_type = request.args.get('position_type')  # 岗位类型筛选
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 10))

        # 验证分页参数
        if page < 1:
            page = 1
        if page_size < 1 or page_size > 100:
            page_size = 10

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # 1. 获取学生ID
            cursor.execute("""
                SELECT student_id FROM phd_student WHERE user_id = %s
            """, (current_user_id,))

            student_result = cursor.fetchone()
            if not student_result:
                return jsonify({
                    'success': False,
                    'error': '学生信息不存在',
                    'code': 'STUDENT_NOT_FOUND'
                }), 404

            student_id = student_result['student_id']

            # 2. 构建基础查询
            base_query = """
                SELECT 
                    a.application_id,
                    DATE_FORMAT(a.application_time, '%%Y-%%m-%%d %%H:%%i:%%s') as application_time,
                    a.application_status,
                    a.personal_statement,
                    a.attachment,
                    a.supervisor_feedback,

                    p.position_id,
                    p.position_name,
                    p.position_type,
                    DATE_FORMAT(p.publish_time, '%%Y-%%m-%%d %%H:%%i:%%s') as publish_time,
                    p.academic_year,
                    p.required_count,
                    p.workload_requirement,
                    p.salary_amount,

                    t.name as publisher_name,
                    t.title as publisher_title,
                    t.department as publisher_department

                FROM application a
                INNER JOIN position p ON a.position_id = p.position_id
                LEFT JOIN teacher t ON p.publisher_id = t.teacher_id
                WHERE a.student_id = %s
            """

            query_params = [student_id]

            # 添加筛选条件
            if status and status in ['待审核', '已通过', '已拒绝', '已撤回']:
                base_query += " AND a.application_status = %s"
                query_params.append(status)

            if position_type and position_type in ['助教', '助研']:
                base_query += " AND p.position_type = %s"
                query_params.append(position_type)

            # 3. 计算总数
            count_query = "SELECT COUNT(*) as total FROM (" + base_query + ") as subquery"
            cursor.execute(count_query, query_params)
            count_result = cursor.fetchone()
            total_count = count_result['total'] if count_result else 0

            # 4. 添加分页和排序（按申请时间倒序）
            base_query += " ORDER BY a.application_time DESC LIMIT %s OFFSET %s"
            offset = (page - 1) * page_size
            query_params.extend([page_size, offset])

            # 5. 执行查询
            cursor.execute(base_query, query_params)
            applications = cursor.fetchall()

            # 6. 查询每个岗位的申请统计并生成application_no
            enriched_applications = []
            for app in applications:
                # 查询该岗位的申请统计
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_applicants,
                        SUM(CASE WHEN application_status = '已通过' THEN 1 ELSE 0 END) as passed_count
                    FROM application 
                    WHERE position_id = %s
                """, (app['position_id'],))

                stats_result = cursor.fetchone()

                # 生成申请编号（格式：APP年月+ID，例如：APP20241200001）
                application_id = app['application_id']
                application_time = app['application_time']
                if application_time:
                    try:
                        from datetime import datetime
                        app_time = datetime.strptime(application_time, '%Y-%m-%d %H:%M:%S')
                        year_month = app_time.strftime('%Y%m')
                        application_no = f"APP{year_month}{application_id:05d}"
                    except:
                        application_no = str(application_id)
                else:
                    application_no = str(application_id)

                app_data = dict(app)
                app_data.update({
                    'application_no': application_no,  # 使用生成的申请编号
                    'total_applicants': stats_result['total_applicants'] if stats_result else 0,
                    'passed_count': stats_result['passed_count'] if stats_result else 0,
                    'competition_ratio': round(stats_result['total_applicants'] / max(app['required_count'], 1), 2)
                    if stats_result and app['required_count'] > 0 else 0.0
                })

                enriched_applications.append(app_data)

            # 7. 统计各状态数量
            cursor.execute("""
                SELECT 
                    application_status,
                    COUNT(*) as count
                FROM application 
                WHERE student_id = %s
                GROUP BY application_status
            """, (student_id,))

            status_stats = cursor.fetchall()

            # 构建状态统计
            status_summary = {
                'all': total_count,
                'pending': 0,
                'approved': 0,
                'rejected': 0,
                'withdrawn': 0
            }

            for stat in status_stats:
                if stat['application_status'] == '待审核':
                    status_summary['pending'] = stat['count']
                elif stat['application_status'] == '已通过':
                    status_summary['approved'] = stat['count']
                elif stat['application_status'] == '已拒绝':
                    status_summary['rejected'] = stat['count']
                elif stat['application_status'] == '已撤回':
                    status_summary['withdrawn'] = stat['count']

            cursor.close()
            conn.close()

            return jsonify({
                'success': True,
                'message': '获取申请列表成功',
                'data': {
                    'applications': enriched_applications,
                    'summary': status_summary,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total': total_count,
                        'total_pages': (total_count + page_size - 1) // page_size if page_size > 0 else 0
                    }
                }
            }), 200

        except Exception as e:
            cursor.close()
            conn.close()
            raise e

    except ValueError as e:
        return jsonify({
            'success': False,
            'error': '参数格式错误',
            'code': 'INVALID_PARAMETER'
        }), 400

    except Exception as e:
        print(f"获取申请列表失败: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '获取申请列表失败',
            'code': 'GET_APPLICATIONS_FAILED'
        }), 500


# 申请详情接口
@student_bp.route('/applications/<int:application_id>', methods=['GET'])
@jwt_required()
@student_required
def get_application_detail(application_id, **kwargs):
    """获取申请详情"""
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

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # 1. 获取学生ID
            cursor.execute("""
                SELECT student_id FROM phd_student WHERE user_id = %s
            """, (current_user_id,))

            student_result = cursor.fetchone()
            if not student_result:
                return jsonify({
                    'success': False,
                    'error': '学生信息不存在',
                    'code': 'STUDENT_NOT_FOUND'
                }), 404

            student_id = student_result['student_id']

            # 2. 查询申请详情（只允许查看自己的申请）
            cursor.execute("""
                SELECT 
                    a.application_id,
                    DATE_FORMAT(a.application_time, '%%Y-%%m-%%d %%H:%%i:%%s') as application_time,
                    a.application_status,
                    a.personal_statement,
                    a.attachment,
                    a.supervisor_feedback,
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

                    t.name as publisher_name,
                    t.title as publisher_title,
                    t.department as publisher_department,
                    t.office_phone as publisher_phone,

                    s.name as student_name,
                    s.major as student_major,
                    s.enrollment_year as student_enrollment_year,
                    s.current_gpa as student_gpa,
                    s.comprehensive_score as student_score

                FROM application a
                INNER JOIN position p ON a.position_id = p.position_id
                LEFT JOIN teacher t ON p.publisher_id = t.teacher_id
                INNER JOIN phd_student s ON a.student_id = s.student_id
                WHERE a.application_id = %s AND a.student_id = %s
            """, (application_id, student_id))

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

            # 4. 生成申请编号（基于application_id和application_time）
            # supervisor_feedback字段可能存储申请编号或老师批注
            supervisor_feedback = application['supervisor_feedback'] or ''
            application_no = None
            teacher_feedback = None
            
            # 检查supervisor_feedback是否是申请编号格式（APP开头，后跟11位数字：APP + 6位年月 + 5位ID）
            import re
            if supervisor_feedback and re.match(r'^APP\d{11}$', supervisor_feedback):
                # 是申请编号格式，使用它
                application_no = supervisor_feedback
                teacher_feedback = None  # 没有老师批注
            else:
                # supervisor_feedback是老师批注或为空，生成申请编号
                from datetime import datetime
                app_time = datetime.strptime(application['application_time'], '%Y-%m-%d %H:%M:%S')
                year_month = app_time.strftime('%Y%m')
                application_no = f"APP{year_month}{application['application_id']:05d}"
                # 如果supervisor_feedback不为空且不是申请编号，则是老师批注
                if supervisor_feedback and not supervisor_feedback.startswith('APP'):
                    teacher_feedback = supervisor_feedback

            # 5. 构建响应数据
            application_data = {
                'application_info': {
                    'application_id': application['application_id'],
                    'application_no': application_no,  # 使用生成的申请编号
                    'application_time': application['application_time'],
                    'application_status': application['application_status'],
                    'personal_statement': application['personal_statement'],
                    'attachment': application['attachment'],  # 附件URL
                    'supervisor_feedback': teacher_feedback,  # 老师批注（如果有）
                    'created_at': application['created_at'],
                    'updated_at': application['updated_at']
                },
                'student_info': {
                    'student_id': student_id,
                    'name': application['student_name'],
                    'major': application['student_major'],
                    'enrollment_year': application['student_enrollment_year'],
                    'gpa': float(application['student_gpa']) if application['student_gpa'] else 0.0,
                    'comprehensive_score': float(application['student_score']) if application['student_score'] else 0.0
                },
                'position_info': {
                    'position_id': application['position_id'],
                    'position_name': application['position_name'],
                    'position_type': application['position_type'],
                    'publish_time': application['publish_time'],
                    'academic_year': application['academic_year'],
                    'required_count': application['required_count'],
                    'workload_requirement': float(application['workload_requirement']) if application[
                        'workload_requirement'] else 0.0,
                    'salary_amount': float(application['salary_amount']) if application['salary_amount'] else 0.0,
                    'description': application['description'],
                    'requirements': application['requirements'],
                    'contact_info': application['contact_info']
                },
                'teacher_info': {
                    'name': application['publisher_name'],
                    'title': application['publisher_title'],
                    'department': application['publisher_department'],
                    'office_phone': application['publisher_phone']
                },
                'position_stats': {
                    'total_applicants': stats_result['total_applicants'] if stats_result else 0,
                    'passed_count': stats_result['passed_count'] if stats_result else 0,
                    'pending_count': stats_result['pending_count'] if stats_result else 0,
                    'rejected_count': stats_result['rejected_count'] if stats_result else 0,
                    'competition_ratio': round(stats_result['total_applicants'] / max(application['required_count'], 1),
                                               2)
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


# 撤回申请接口
@student_bp.route('/applications/<int:application_id>/cancel', methods=['PUT'])
@jwt_required()
@student_required
def cancel_application(application_id, **kwargs):
    """撤回申请（仅状态为"待审核"时可撤回）"""
    try:
        current_user_id = get_jwt_identity()
        
        if not application_id or application_id <= 0:
            return jsonify({
                'success': False,
                'error': '申请ID无效',
                'code': 'INVALID_APPLICATION_ID'
            }), 400

        conn, cursor = get_db_dict_cursor()
        conn.autocommit = False

        try:
            # 1. 获取学生ID
            cursor.execute("SELECT student_id FROM phd_student WHERE user_id = %s", (current_user_id,))
            student_result = cursor.fetchone()
            if not student_result:
                return jsonify({
                    'success': False,
                    'error': '学生信息不存在',
                    'code': 'STUDENT_NOT_FOUND'
                }), 404
            student_id = student_result['student_id']

            # 2. 验证申请是否存在且属于当前学生
            cursor.execute("""
                SELECT application_status 
                FROM application 
                WHERE application_id = %s AND student_id = %s
            """, (application_id, student_id))
            
            application = cursor.fetchone()
            if not application:
                return jsonify({
                    'success': False,
                    'error': '申请不存在或无权限操作',
                    'code': 'APPLICATION_NOT_FOUND'
                }), 404

            # 3. 验证申请状态（仅"待审核"状态可撤回）
            if application['application_status'] != '待审核':
                return jsonify({
                    'success': False,
                    'error': '只能撤回"待审核"状态的申请',
                    'code': 'INVALID_STATUS'
                }), 400

            # 4. 更新申请状态为"已撤回"
            current_time = datetime.now()
            cursor.execute("""
                UPDATE application 
                SET application_status = '已撤回',
                    updated_at = %s
                WHERE application_id = %s AND student_id = %s
            """, (current_time, application_id, student_id))

            conn.commit()

            # 记录操作日志
            cursor.execute("SELECT username FROM user WHERE user_id = %s", (current_user_id,))
            user_info = cursor.fetchone()
            username = user_info['username'] if user_info else 'unknown'
            ip_address = get_client_ip()
            # 获取岗位信息用于日志
            cursor.execute("""
                SELECT p.position_name, p.position_id
                FROM application a
                JOIN position p ON a.position_id = p.position_id
                WHERE a.application_id = %s
            """, (application_id,))
            app_info = cursor.fetchone()
            position_desc = app_info['position_name'] if app_info else f'岗位ID:{application_id}'
            add_operation_log(
                current_user_id,
                username,
                '申请管理',
                f'撤回申请：{position_desc}（申请ID：{application_id}）',
                ip_address
            )

            return jsonify({
                'success': True,
                'message': '申请撤回成功',
                'data': {
                    'application_id': application_id,
                    'application_status': '已撤回'
                }
            }), 200

        except Exception as db_error:
            conn.rollback()
            print(f"数据库操作失败: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '撤回申请失败',
                'code': 'DATABASE_ERROR'
            }), 500
        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"撤回申请接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500


#申请状态概览
# api/student.py 中添加

@student_bp.route('/applications/overview', methods=['GET'])
@jwt_required()
@student_required
def get_application_overview(**kwargs):
    """获取申请状态概览（各状态数量统计）"""
    try:
        # 获取当前登录用户ID
        current_user_id = get_jwt_identity()

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # 1. 获取学生ID
            cursor.execute("""
                SELECT student_id FROM phd_student WHERE user_id = %s
            """, (current_user_id,))

            student_result = cursor.fetchone()
            if not student_result:
                return jsonify({
                    'success': False,
                    'error': '学生信息不存在',
                    'code': 'STUDENT_NOT_FOUND'
                }), 404

            student_id = student_result['student_id']

            # 2. 统计各状态申请数量
            cursor.execute("""
                SELECT 
                    application_status,
                    COUNT(*) as count
                FROM application 
                WHERE student_id = %s
                GROUP BY application_status
            """, (student_id,))

            status_stats = cursor.fetchall()

            # 3. 查询最近的申请（最新3条）
            cursor.execute("""
                SELECT 
                    a.application_id,
                    a.application_status,
                    DATE_FORMAT(a.application_time, '%%Y-%%m-%%d %%H:%%i:%%s') as application_time,
                    p.position_name,
                    p.position_type,
                    t.name as publisher_name
                FROM application a
                INNER JOIN position p ON a.position_id = p.position_id
                LEFT JOIN teacher t ON p.publisher_id = t.teacher_id
                WHERE a.student_id = %s
                ORDER BY a.application_time DESC
                LIMIT 3
            """, (student_id,))

            recent_applications = cursor.fetchall()

            # 4. 计算总量和通过率
            total_count = 0
            approved_count = 0
            stats_dict = {
                'pending': 0,  # 待审核
                'approved': 0,  # 已通过
                'rejected': 0,  # 已拒绝
                'withdrawn': 0  # 已撤回
            }

            for stat in status_stats:
                total_count += stat['count']
                status = stat['application_status']

                if status == '待审核':
                    stats_dict['pending'] = stat['count']
                elif status == '已通过':
                    stats_dict['approved'] = stat['count']
                elif status == '已拒绝':
                    stats_dict['rejected'] = stat['count']
                elif status == '已撤回':
                    stats_dict['withdrawn'] = stat['count']

            # 计算通过率（已通过数 / 已审核数）
            reviewed_count = stats_dict['approved'] + stats_dict['rejected'] + stats_dict['withdrawn']
            approval_rate = 0.0
            if reviewed_count > 0:
                approval_rate = round(stats_dict['approved'] / reviewed_count * 100, 2)

            cursor.close()
            conn.close()

            # 构建响应
            return jsonify({
                'success': True,
                'message': '获取申请概览成功',
                'data': {
                    'summary': {
                        'total': total_count,
                        'pending': stats_dict['pending'],
                        'approved': stats_dict['approved'],
                        'rejected': stats_dict['rejected'],
                        'withdrawn': stats_dict['withdrawn'],
                        'approval_rate': approval_rate  # 通过率（%）
                    },
                    'status_distribution': {
                        '待审核': stats_dict['pending'],
                        '已通过': stats_dict['approved'],
                        '已拒绝': stats_dict['rejected'],
                        '已撤回': stats_dict['withdrawn']
                    },
                    'recent_applications': recent_applications
                }
            }), 200

        except Exception as e:
            cursor.close()
            conn.close()
            print(f"数据库查询错误: {e}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '查询申请概览失败',
                'code': 'DATABASE_ERROR'
            }), 500

    except Exception as e:
        print(f"获取申请概览接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

#获取登录日志
@student_bp.route('/logs/login', methods=['GET'])
@jwt_required()
@student_required
def get_login_logs(**kwargs):
    """获取登录记录（基于user表的last_login字段）"""
    try:
        # 获取当前登录用户ID
        current_user_id = get_jwt_identity()

        # 获取查询参数
        start_time = request.args.get('start_time', '').strip()
        end_time = request.args.get('end_time', '').strip()
        limit = int(request.args.get('limit', 20))  # 默认返回20条
        offset = int(request.args.get('offset', 0))

        # 验证参数
        if limit < 1 or limit > 100:
            limit = 20
        if offset < 0:
            offset = 0

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # 查询用户信息和最后一次登录时间
            cursor.execute("""
                SELECT 
                    user_id,
                    username,
                    user_type,
                    email,
                    phone,
                    active,
                    DATE_FORMAT(last_login, '%%Y-%%m-%%d %%H:%%i:%%s') as last_login,
                    DATE_FORMAT(created_at, '%%Y-%%m-%%d %%H:%%i:%%s') as created_at
                FROM user 
                WHERE user_id = %s
            """, (current_user_id,))

            user_info = cursor.fetchone()

            if not user_info:
                return jsonify({
                    'success': False,
                    'error': '用户不存在',
                    'code': 'USER_NOT_FOUND'
                }), 404

            cursor.close()
            conn.close()

            # 构建登录记录（只有最后一次）
            login_logs = []
            if user_info['last_login']:
                login_logs.append({
                    'login_time': user_info['last_login'],
                    'login_ip': '未知',  # 如果没有记录IP
                    'user_agent': '未知',
                    'login_status': '成功',
                    'login_type': '密码登录'
                })

            # 返回响应
            return jsonify({
                'success': True,
                'message': '获取登录记录成功',
                'data': {
                    'user_info': {
                        'user_id': user_info['user_id'],
                        'username': user_info['username'],
                        'user_type': user_info['user_type'],
                        'email': user_info['email'],
                        'phone': user_info['phone'],
                        'active': bool(user_info['active']),
                        'created_at': user_info['created_at']
                    },
                    'login_logs': login_logs,
                    'pagination': {
                        'total': len(login_logs),
                        'limit': limit,
                        'offset': offset
                    },
                    'filters': {
                        'start_time': start_time,
                        'end_time': end_time
                    }
                }
            }), 200

        except Exception as e:
            cursor.close()
            conn.close()
            print(f"数据库查询错误: {e}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '查询登录记录失败',
                'code': 'DATABASE_ERROR'
            }), 500

    except ValueError as e:
        return jsonify({
            'success': False,
            'error': '参数格式错误',
            'code': 'INVALID_PARAMETER'
        }), 400

    except Exception as e:
        print(f"获取登录记录接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500

# -------------------------- 1. 提交工作量接口: POST /api/student/workload --------------------------
@student_bp.route('/workload', methods=['POST'])
@jwt_required()
@student_required
def submit_workload(**kwargs):
    """
    提交工作量记录
    向workload表插入记录，包含日期、时长、内容、附件，自动计算workload_year（7月1日-次年6月30日为统计年）
    """
    try:
        # 1. 获取JWT中的用户ID，关联学生信息
        current_user_id = get_jwt_identity()
        data = request.get_json(force=True)

        # 2. 基础校验
        if not data:
            return jsonify({'success': False, 'error': '请求体必须为JSON', 'code': 'INVALID_JSON'}), 400

        # 必填字段：work_date、work_hours、work_content、position_id（关联岗位）
        required_fields = ['work_date', 'work_hours', 'work_content', 'position_id']
        missing_fields = [f for f in required_fields if f not in data or not data[f]]
        if missing_fields:
            return jsonify({'success': False, 'error': f'缺少字段：{",".join(missing_fields)}', 'code': 'MISSING_FIELDS'}), 400

        # 3. 字段校验与提取
        # 日期校验（YYYY-MM-DD，不能是未来日期）
        work_date_str = data['work_date'].strip()
        try:
            work_date = datetime.strptime(work_date_str, '%Y-%m-%d').date()
            if work_date > datetime.now().date():
                return jsonify({'success': False, 'error': '不能提交未来日期', 'code': 'FUTURE_DATE'}), 400
        except ValueError:
            return jsonify({'success': False, 'error': '日期格式错误（YYYY-MM-DD）', 'code': 'INVALID_DATE'}), 400

        # 时长校验（>0且≤24小时）
        try:
            work_hours = float(data['work_hours'])
            if work_hours <= 0 or work_hours > 24:
                return jsonify({'success': False, 'error': '时长需大于0且≤24小时', 'code': 'INVALID_HOURS'}), 400
        except ValueError:
            return jsonify({'success': False, 'error': '时长必须为数字', 'code': 'INVALID_HOURS'}), 400

        # 其他字段提取
        position_id = data['position_id'].strip()
        work_content = data['work_content'].strip()
        attachment = data.get('attachment', '')  # 附件可选，仅记录路径/URL（不实际实现上传）

        # 4. 计算workload_year（7月1日-次年6月30日为一个统计年）
        if work_date.month >= 7:
            workload_year = work_date.year
        else:
            workload_year = work_date.year - 1

        # 5. 数据库操作：获取student_id + 插入记录
        conn, cursor = get_db_dict_cursor()
        try:
            # 通过user_id获取student_id（关联phd_student表）
            cursor.execute("SELECT student_id FROM phd_student WHERE user_id = %s", (current_user_id,))
            student = cursor.fetchone()
            if not student:
                return jsonify({'success': False, 'error': '学生信息不存在', 'code': 'STUDENT_NOT_FOUND'}), 404
            student_id = student['student_id']

            # 插入workload表（状态默认待确认）
            current_time = datetime.now()
            cursor.execute("""
                INSERT INTO workload (
                    student_id, position_id, work_date, work_hours, work_content, 
                    attachment, workload_status, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                student_id, position_id, work_date, work_hours, work_content,
                attachment, '待确认', current_time, current_time
            ))
            workload_id = cursor.lastrowid
            conn.commit()

            # 记录操作日志
            cursor.execute("SELECT username FROM user WHERE user_id = %s", (current_user_id,))
            user_info = cursor.fetchone()
            username = user_info['username'] if user_info else 'unknown'
            ip_address = get_client_ip()
            # 获取岗位信息用于日志
            cursor.execute("SELECT position_name FROM position WHERE position_id = %s", (position_id,))
            pos_info = cursor.fetchone()
            position_name = pos_info['position_name'] if pos_info else position_id
            add_operation_log(
                current_user_id,
                username,
                '工作量管理',
                f'提交工作量：{position_name}，日期：{work_date_str}，时长：{work_hours}小时',
                ip_address
            )

            # 返回结果
            return jsonify({
                'success': True,
                'message': '工作量提交成功',
                'data': {
                    'workload_id': workload_id,
                    'student_id': student_id,
                    'work_date': work_date_str,
                    'work_hours': work_hours,
                    'attachment': attachment
                }
            }), 201

        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': '服务器异常', 'code': 'SERVER_ERROR'}), 500

# -------------------------- 2. 我的工作量列表接口: GET /api/student/workload --------------------------
@student_bp.route('/workload', methods=['GET'])
@jwt_required()
@student_required
def get_workload_list(**kwargs):
    """
    查询学生的工作量列表，按student_id和日期过滤（支持日期范围、年度筛选）
    """
    try:
        # 1. 获取用户信息与查询参数
        current_user_id = get_jwt_identity()
        # 可选过滤参数：workload_year、start_date、end_date、page、page_size
        workload_year = request.args.get('workload_year')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 10))

        # 2. 数据库操作：查询学生的工作量记录
        conn, cursor = get_db_dict_cursor()
        try:
            # 获取student_id
            cursor.execute("SELECT student_id FROM phd_student WHERE user_id = %s", (current_user_id,))
            student = cursor.fetchone()
            if not student:
                return jsonify({'success': False, 'error': '学生信息不存在', 'code': 'STUDENT_NOT_FOUND'}), 404
            student_id = student['student_id']

            # 构建查询语句（基础：按student_id过滤）
            query = """
                SELECT workload_id, student_id, position_id, work_date, work_hours, 
                       work_content, attachment, workload_year, workload_status
                FROM workload WHERE student_id = %s
            """
            params = [student_id]

            # 日期/年度过滤
            if workload_year:
                query += " AND workload_year = %s"
                params.append(workload_year)
            if start_date:
                query += " AND work_date >= %s"
                params.append(start_date)
            if end_date:
                query += " AND work_date <= %s"
                params.append(end_date)

            # 分页处理
            query += " ORDER BY work_date DESC LIMIT %s OFFSET %s"
            params.extend([page_size, (page - 1) * page_size])

            # 执行查询
            cursor.execute(query, params)
            workloads = cursor.fetchall()

            # 统计总数（用于分页）
            count_query = "SELECT COUNT(*) as total FROM workload WHERE student_id = %s"
            count_params = [student_id]
            if workload_year:
                count_query += " AND workload_year = %s"
                count_params.append(workload_year)
            if start_date:
                count_query += " AND work_date >= %s"
                count_params.append(start_date)
            if end_date:
                count_query += " AND work_date <= %s"
                count_params.append(end_date)
            cursor.execute(count_query, count_params)
            total = cursor.fetchone()['total']

            return jsonify({
                'success': True,
                'data': {
                    'workloads': workloads,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total': total,
                        'total_pages': (total + page_size - 1) // page_size
                    }
                }
            }), 200

        except Exception as e:
            raise e
        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': '服务器异常', 'code': 'SERVER_ERROR'}), 500

# -------------------------- 3. 重新提交工作量接口: PUT /api/student/workload/{id} --------------------------
@student_bp.route('/workload/<int:workload_id>', methods=['PUT'])
@jwt_required()
@student_required
def resubmit_workload(workload_id, **kwargs):
    """
    重新提交工作量（仅状态为“已驳回”时可更新），更新后状态重置为“待确认”
    """
    try:
        # 1. 获取用户信息与请求数据
        current_user_id = get_jwt_identity()
        data = request.get_json(force=True)

        # 2. 基础校验
        if not data:
            return jsonify({'success': False, 'error': '请求体必须为JSON', 'code': 'INVALID_JSON'}), 400

        # 3. 数据库操作：验证记录归属与状态 + 更新记录
        conn, cursor = get_db_dict_cursor()
        try:
            # 获取student_id
            cursor.execute("SELECT student_id FROM phd_student WHERE user_id = %s", (current_user_id,))
            student = cursor.fetchone()
            if not student:
                return jsonify({'success': False, 'error': '学生信息不存在', 'code': 'STUDENT_NOT_FOUND'}), 404
            student_id = student['student_id']

            # 验证记录：归属当前学生 + 状态为已驳回
            cursor.execute("""
                SELECT workload_status, work_date FROM workload 
                WHERE workload_id = %s AND student_id = %s
            """, (workload_id, student_id))
            workload = cursor.fetchone()
            if not workload:
                return jsonify({'success': False, 'error': '工作量记录不存在', 'code': 'WORKLOAD_NOT_FOUND'}), 404
            if workload['workload_status'] != '已驳回':
                return jsonify({'success': False, 'error': '仅驳回状态可重新提交', 'code': 'INVALID_STATUS'}), 403

            # 4. 处理更新字段（支持：日期、时长、内容、附件）
            updates = []
            params = []
            # 日期更新（可选，需重新计算workload_year）
            if 'work_date' in data and data['work_date']:
                work_date_str = data['work_date'].strip()
                try:
                    work_date = datetime.strptime(work_date_str, '%Y-%m-%d').date()
                    if work_date > datetime.now().date():
                        return jsonify({'success': False, 'error': '不能提交未来日期', 'code': 'FUTURE_DATE'}), 400
                    updates.append("work_date = %s")
                    params.append(work_date)
                except ValueError:
                    return jsonify({'success': False, 'error': '日期格式错误（YYYY-MM-DD）', 'code': 'INVALID_DATE'}), 400

            # 时长更新（可选）
            if 'work_hours' in data and data['work_hours']:
                try:
                    work_hours = float(data['work_hours'])
                    if work_hours <=0 or work_hours >24:
                        return jsonify({'success': False, 'error': '时长需大于0且≤24小时', 'code': 'INVALID_HOURS'}), 400
                    updates.append("work_hours = %s")
                    params.append(work_hours)
                except ValueError:
                    return jsonify({'success': False, 'error': '时长必须为数字', 'code': 'INVALID_HOURS'}), 400

            # 内容更新（可选）
            if 'work_content' in data and data['work_content']:
                work_content = data['work_content'].strip()
                updates.append("work_content = %s")
                params.append(work_content)

            # 附件更新（可选）
            if 'attachment' in data:
                attachment = data['attachment']
                updates.append("attachment = %s")
                params.append(attachment)

            # 无更新字段时返回错误
            if not updates:
                return jsonify({'success': False, 'error': '无更新字段', 'code': 'NO_FIELDS'}), 400

            # 强制更新：状态重置为待确认 + 更新时间
            updates.append("workload_status = '待确认'")
            updates.append("updated_at = %s")
            params.extend([datetime.now(), workload_id, student_id])

            # 执行更新
            cursor.execute(f"""
                UPDATE workload SET {', '.join(updates)} 
                WHERE workload_id = %s AND student_id = %s
            """, params)
            conn.commit()

            return jsonify({'success': True, 'message': '工作量重新提交成功', 'data': {'workload_id': workload_id}}), 200

        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': '服务器异常', 'code': 'SERVER_ERROR'}), 500

#我的奖学金列表
@student_bp.route('/scholarships', methods=['GET'])
@jwt_required()
@student_required
def get_my_scholarships(**kwargs):
    """学生奖学金列表接口：按student_id和academic_year过滤"""
    try:
        # 获取当前登录用户ID
        current_user_id = get_jwt_identity()
        
        # 1. 获取筛选参数（academic_year可选，分页参数）
        academic_year = request.args.get('academic_year')  # 如2023-2024
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        offset = (page - 1) * page_size

        conn, cursor = get_db_dict_cursor()
        try:
            # 2. 获取学生ID
            cursor.execute("SELECT student_id FROM phd_student WHERE user_id = %s", (current_user_id,))
            student_result = cursor.fetchone()
            if not student_result:
                return jsonify({'success': False, 'error': '学生信息不存在', 'code': 'STUDENT_NOT_FOUND'}), 404
            current_student_id = student_result['student_id']
            
            # 3. 获取筛选参数（payment_status可选）
            payment_status = request.args.get('payment_status', '').strip()
            
            # 4. 构建查询条件（基础：当前学生）
            query_condition = "s.student_id = %s"
            query_params = [current_student_id]
            # 补充academic_year筛选
            if academic_year:
                query_condition += " AND s.academic_year = %s"
                query_params.append(academic_year)
            # 补充payment_status筛选
            if payment_status:
                query_condition += " AND s.payment_status = %s"
                query_params.append(payment_status)

            # 4.1 查询总数
            cursor.execute(f"""
                SELECT COUNT(*) as total FROM scholarship s
                WHERE {query_condition}
            """, tuple(query_params))
            total = cursor.fetchone()['total']

            # 4.2 查询奖学金列表（按academic_year倒序）
            cursor.execute(f"""
                SELECT 
                    s.scholarship_id,
                    s.student_id,
                    s.position_id,
                    s.academic_year,
                    s.required_workload,
                    s.completed_workload,
                    s.base_amount,
                    s.adjustment_amount,
                    s.actual_amount,
                    s.payment_status,
                    s.payment_date,
                    s.adjustment_reason,
                    COALESCE(
                        p.position_name,
                        (SELECT GROUP_CONCAT(DISTINCT p2.position_name SEPARATOR '、')
                         FROM workload w2
                         JOIN position p2 ON w2.position_id = p2.position_id
                         WHERE w2.student_id = s.student_id 
                           AND w2.workload_status = '已确认'
                           AND p2.academic_year = s.academic_year
                         LIMIT 1)
                    ) AS position_name
                FROM scholarship s
                LEFT JOIN position p ON s.position_id = p.position_id
                WHERE {query_condition}
                ORDER BY s.academic_year DESC
                LIMIT %s OFFSET %s
            """, tuple(query_params + [page_size, offset]))
            scholarships = cursor.fetchall()

            # 4. 响应数据
            return jsonify({
                'success': True,
                'message': '获取奖学金列表成功',
                'data': {
                    'scholarships': scholarships,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total': total,
                        'total_pages': (total + page_size - 1) // page_size
                    }
                }
            }), 200

        except Exception as db_error:
            print(f"数据库错误: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '查询奖学金列表失败',
                'code': 'DATABASE_ERROR'
            }), 500
        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500


#奖学金明细，未使用
@student_bp.route('/scholarships/<int:scholarship_id>', methods=['GET'])
@jwt_required()
@student_required
def get_scholarship_detail(scholarship_id, **kwargs):
    """奖学金明细接口：关联工作量展示计算依据"""
    try:
        # 从 kwargs 中获取 current_student_id
        current_student_id = kwargs.get('current_student_id')
        if not current_student_id:
            return jsonify({'success': False, 'error': '学生信息不存在', 'code': 'STUDENT_NOT_FOUND'}), 404
        
        conn, cursor = get_db_dict_cursor()
        try:
            # 1. 验证奖学金归属（当前学生）
            cursor.execute("""
                SELECT 
                    s.*,
                    p.position_name,
                    p.salary_amount  # 岗位薪水
                FROM scholarship s
                LEFT JOIN position p ON s.position_id = p.position_id
                WHERE s.scholarship_id = %s AND s.student_id = %s
            """, (scholarship_id, current_student_id))
            scholarship = cursor.fetchone()
            if not scholarship:
                return jsonify({
                    'success': False,
                    'error': '奖学金记录不存在或无权限访问',
                    'code': 'INVALID_SCHOLARSHIP'
                }), 404

            # 2. 查询关联的工作量记录（该学生+对应岗位+统计周期内）
            cursor.execute("""
                SELECT 
                    w.workload_id,
                    w.work_date,
                    w.work_hours,
                    w.work_attitude_score,
                    w.work_content,
                    w.workload_status
                FROM workload w
                WHERE w.student_id = %s 
                  AND w.position_id = %s
                  AND w.work_date BETWEEN %s AND %s
                  AND w.workload_status = '已确认'  # 仅统计已确认的工作量
            """, (
                current_student_id,
                scholarship['position_id'],
                scholarship['statistics_period_start'],
                scholarship['statistics_period_end']
            ))
            workloads = cursor.fetchall()

            # 3. 计算依据整理（总时长、平均评分、金额计算）
            total_work_hours = sum([w['work_hours'] for w in workloads]) if workloads else 0.00
            total_scores = sum([w['work_attitude_score'] for w in workloads if w['work_attitude_score']]) if workloads else 0
            avg_score = total_scores / len(workloads) if workloads else 0.00

            calculation_basis = {
                'total_work_hours': total_work_hours,
                'average_score': round(avg_score, 2),
                'base_amount_calc': f"岗位薪水（{scholarship['salary_amount']}）× 完成工作量占比（{scholarship['completed_workload']}/{scholarship['required_workload']}）",
                'actual_amount_calc': f"基准金额（{scholarship['base_amount']}）+ 调整金额（{scholarship['adjustment_amount']}）",
                'adjustment_reason': scholarship['adjustment_reason'] or '无调整'
            }

            # 4. 响应数据
            return jsonify({
                'success': True,
                'message': '获取奖学金明细成功',
                'data': {
                    'scholarship_info': scholarship,
                    'related_workloads': workloads,
                    'calculation_basis': calculation_basis
                }
            }), 200

        except Exception as db_error:
            print(f"数据库错误: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '查询奖学金明细失败',
                'code': 'DATABASE_ERROR'
            }), 500
        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500     






#导出记录
@student_bp.route('/scholarships/export', methods=['POST'])
@jwt_required()
@student_required
def export_scholarships(**kwargs):
    """导出奖学金记录为Excel文件（支持按ID列表或筛选条件）"""
    try:
        # 从 kwargs 中获取 current_student_id
        current_student_id = kwargs.get('current_student_id')
        if not current_student_id:
            return jsonify({'success': False, 'error': '学生信息不存在', 'code': 'STUDENT_NOT_FOUND'}), 404
        
        # 1. 获取导出筛选条件（请求体）
        data = request.get_json(force=True) or {}
        scholarship_ids = data.get('scholarship_ids', [])  # 优先使用ID列表
        academic_year = data.get('academic_year')
        payment_status = data.get('payment_status')  # 待发放/已发放/发放失败

        conn, cursor = get_db_dict_cursor()
        try:
            # 2. 构建查询条件（优先使用scholarship_ids，否则使用筛选条件）
            if scholarship_ids and isinstance(scholarship_ids, list) and len(scholarship_ids) > 0:
                # 按ID列表导出，但要验证这些ID属于当前学生
                placeholders = ','.join(['%s'] * len(scholarship_ids))
                query_condition = f"s.student_id = %s AND s.scholarship_id IN ({placeholders})"
                query_params = [current_student_id] + scholarship_ids
            else:
                # 按筛选条件导出
                query_condition = "s.student_id = %s"
                query_params = [current_student_id]
                if academic_year:
                    query_condition += " AND s.academic_year = %s"
                    query_params.append(academic_year)
                if payment_status:
                    query_condition += " AND s.payment_status = %s"
                    query_params.append(payment_status)

            # 2.1 查询所有符合条件的记录（使用COALESCE聚合岗位名称，支持多岗位汇总）
            cursor.execute(f"""
                SELECT 
                    s.scholarship_id,
                    s.student_id,
                    COALESCE(
                        p.position_name,
                        (SELECT GROUP_CONCAT(DISTINCT p2.position_name SEPARATOR '、')
                         FROM workload w2
                         JOIN position p2 ON w2.position_id = p2.position_id
                         WHERE w2.student_id = s.student_id 
                           AND w2.workload_status = '已确认'
                           AND p2.academic_year = s.academic_year
                         LIMIT 1)
                    ) AS position_name,
                    s.academic_year,
                    s.required_workload,
                    s.completed_workload,
                    s.base_amount,
                    s.adjustment_amount,
                    s.actual_amount,
                    s.payment_status,
                    s.payment_date,
                    s.adjustment_reason
                FROM scholarship s
                LEFT JOIN position p ON s.position_id = p.position_id
                WHERE {query_condition}
                ORDER BY s.academic_year DESC
            """, tuple(query_params))
            records = cursor.fetchall()
            if not records:
                return jsonify({
                    'success': False,
                    'error': '无符合条件的奖学金记录可导出',
                    'code': 'NO_RECORDS'
                }), 400

            # 3. 生成Excel文件（使用openpyxl）
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "奖学金记录"

            # 3.1 写入表头
            headers = [
                '奖学金ID', '学号', '岗位名称', '学年', '要求工作量',
                '完成工作量', '基准金额', '调整金额', '实际金额',
                '发放状态', '发放日期', '调整原因'
            ]
            ws.append(headers)

            # 3.2 写入数据
            for record in records:
                row = [
                    record['scholarship_id'],
                    record['student_id'],
                    record['position_name'] or '无',
                    record['academic_year'],
                    record['required_workload'],
                    record['completed_workload'],
                    record['base_amount'],
                    record['adjustment_amount'],
                    record['actual_amount'],
                    record['payment_status'],
                    record['payment_date'] or '未发放',
                    record['adjustment_reason'] or '无'
                ]
                ws.append(row)

            # 3.3 保存到BytesIO流
            output = BytesIO()
            wb.save(output)
            output.seek(0)  # 重置流指针

            # 4. 返回文件（前端下载）
            return send_file(
                output,
                as_attachment=True,
                download_name=f"奖学金记录_{current_student_id}_{datetime.now().strftime('%Y%m%d')}.xlsx",
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )

        except Exception as db_error:
            print(f"数据库错误: {db_error}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': '导出奖学金记录失败',
                'code': 'DATABASE_ERROR'
            }), 500
        finally:
            cursor.close()
            conn.close()

    except Exception as e:
        print(f"接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '服务器异常',
            'code': 'SERVER_ERROR'
        }), 500
# 文件上传接口
import os
import uuid
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'}
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads')

def allowed_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@student_bp.route('/upload', methods=['POST'])
@jwt_required()
@student_required
def upload_file(**kwargs):
    """上传文件接口（用于申请附件等）"""
    try:
        # 确保上传目录存在
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        
        # 检查文件是否在请求中
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': '没有文件被上传',
                'code': 'NO_FILE'
            }), 400
        
        file = request.files['file']
        
        # 如果用户没有选择文件，浏览器会提交一个空文件
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': '没有选择文件',
                'code': 'NO_FILE_SELECTED'
            }), 400
        
        # 检查文件扩展名
        if not allowed_file(file.filename):
            return jsonify({
                'success': False,
                'error': '不支持的文件类型，仅支持：' + ', '.join(ALLOWED_EXTENSIONS),
                'code': 'INVALID_FILE_TYPE'
            }), 400
        
        # 检查文件大小（10MB限制）
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)  # 重置文件指针
        if file_size > 10 * 1024 * 1024:  # 10MB
            return jsonify({
                'success': False,
                'error': '文件大小不能超过10MB',
                'code': 'FILE_TOO_LARGE'
            }), 400
        
        # 生成安全的文件名
        filename = secure_filename(file.filename)
        # 添加UUID前缀以避免文件名冲突
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        
        # 根据文件类型创建子目录
        file_type = request.form.get('type', 'general')  # application, workload等
        type_folder = os.path.join(UPLOAD_FOLDER, file_type)
        os.makedirs(type_folder, exist_ok=True)
        
        # 保存文件
        file_path = os.path.join(type_folder, unique_filename)
        file.save(file_path)
        
        # 返回文件URL（相对于应用根目录）
        file_url = f"/uploads/{file_type}/{unique_filename}"
        
        return jsonify({
            'success': True,
            'message': '文件上传成功',
            'data': {
                'file_url': file_url,
                'file_name': filename,
                'file_size': file_size
            }
        }), 200
        
    except Exception as e:
        print(f"文件上传接口异常: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': '文件上传失败',
            'code': 'UPLOAD_ERROR'
        }), 500

# =====================
# 仪表盘图表数据接口
# =====================

@student_bp.route('/dashboard/workload-progress', methods=['GET'])
@jwt_required()
@student_required
def get_workload_progress(**kwargs):
    """
    学生端工作量进度条形图接口
    统计：正在做的岗位（application_status='已通过'）已积攒的工作量（已确认）/总工作量（workload_requirement）
    """
    conn, cursor = None, None
    try:
        # 获取当前登录学生信息
        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()
        
        # 获取学生ID
        cursor.execute("SELECT student_id FROM phd_student WHERE user_id = %s", (current_user_id,))
        student_result = cursor.fetchone()
        if not student_result:
            return jsonify({
                'success': False,
                'error': '学生信息不存在',
                'code': 'STUDENT_NOT_FOUND',
                'data': []
            }), 404
        
        student_id = student_result['student_id']
        
        # 查询正在做的岗位（申请状态为'已通过'）及工作量进度
        cursor.execute("""
            SELECT 
                p.position_id,
                p.position_name,
                p.position_type,
                p.workload_requirement as total_workload,
                COALESCE(SUM(CASE WHEN w.workload_status = '已确认' THEN w.work_hours ELSE 0 END), 0) as completed_workload
            FROM application a
            INNER JOIN position p ON a.position_id = p.position_id
            LEFT JOIN workload w ON a.position_id = w.position_id AND w.student_id = %s
            WHERE a.student_id = %s
                AND a.application_status = '已通过'
            GROUP BY p.position_id, p.position_name, p.position_type, p.workload_requirement
            ORDER BY p.position_name
        """, (student_id, student_id))
        
        results = cursor.fetchall()
        
        # 构建条形图数据
        bar_data = []
        for row in results:
            position_name = row['position_name']
            total_workload = float(row['total_workload'] or 0)
            completed_workload = float(row['completed_workload'] or 0)
            progress = (completed_workload / total_workload * 100) if total_workload > 0 else 0
            
            bar_data.append({
                'position_name': position_name,
                'position_id': row['position_id'],
                'position_type': row['position_type'],
                'completed_workload': completed_workload,
                'total_workload': total_workload,
                'progress': round(progress, 2)  # 进度百分比
            })
        
        return jsonify({
            'success': True,
            'data': bar_data if bar_data else []
        }), 200
        
    except Exception as e:
        print(f"获取工作量进度数据失败: {e}")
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


@student_bp.route('/dashboard/workload-calendar', methods=['GET'])
@jwt_required()
@student_required
def get_workload_calendar(**kwargs):
    """
    学生端日历打卡表接口
    统计：展示自己的工作记录，按日期（work_date）显示，类似日历打卡
    返回格式：{date: 'YYYY-MM-DD', hours: work_hours, status: workload_status, position_name: ...}
    """
    conn, cursor = None, None
    try:
        # 获取当前登录学生信息
        current_user_id = get_jwt_identity()
        conn, cursor = get_db_dict_cursor()
        
        # 获取学生ID
        cursor.execute("SELECT student_id FROM phd_student WHERE user_id = %s", (current_user_id,))
        student_result = cursor.fetchone()
        if not student_result:
            return jsonify({
                'success': False,
                'error': '学生信息不存在',
                'code': 'STUDENT_NOT_FOUND',
                'data': []
            }), 404
        
        student_id = student_result['student_id']
        
        # 查询工作量记录（最近3个月的数据，用于日历显示）
        # 格式：YYYY-MM-DD，包含工作日期、工作时长、状态、岗位名称
        cursor.execute("""
            SELECT 
                DATE_FORMAT(w.work_date, '%%Y-%%m-%%d') as date,
                w.work_hours,
                w.workload_status,
                w.work_content,
                p.position_name,
                p.position_type
            FROM workload w
            LEFT JOIN position p ON w.position_id = p.position_id
            WHERE w.student_id = %s
                AND w.work_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH)
            ORDER BY w.work_date DESC
        """, (student_id,))
        
        results = cursor.fetchall()
        
        # 构建日历数据：按日期分组，同一日期可能有多个工作量记录
        calendar_data = {}
        for row in results:
            date = row['date']
            hours = float(row['work_hours'] or 0)
            status = row['workload_status']
            position_name = row['position_name'] or '未知岗位'
            position_type = row['position_type'] or ''
            work_content = row['work_content'] or ''
            
            if date not in calendar_data:
                calendar_data[date] = {
                    'date': date,
                    'total_hours': 0,
                    'status_list': [],
                    'records': []
                }
            
            calendar_data[date]['total_hours'] += hours
            if status not in calendar_data[date]['status_list']:
                calendar_data[date]['status_list'].append(status)
            
            calendar_data[date]['records'].append({
                'hours': hours,
                'status': status,
                'position_name': position_name,
                'position_type': position_type,
                'work_content': work_content
            })
        
        # 转换为数组格式，并确定主要状态（优先显示已确认）
        calendar_list = []
        for date, data in sorted(calendar_data.items(), reverse=True):
            # 确定主要状态：已确认 > 待确认 > 已驳回
            main_status = '待确认'
            if '已确认' in data['status_list']:
                main_status = '已确认'
            elif '已驳回' in data['status_list']:
                main_status = '已驳回'
            
            calendar_list.append({
                'date': data['date'],
                'total_hours': round(data['total_hours'], 2),
                'status': main_status,
                'record_count': len(data['records']),
                'records': data['records']
            })
        
        return jsonify({
            'success': True,
            'data': calendar_list
        }), 200
        
    except Exception as e:
        print(f"获取日历打卡数据失败: {e}")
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
