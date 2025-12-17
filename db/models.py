# db/models.py
from db.db_connection import db
from datetime import datetime

# ----------------------
# 1.User（user）
# ----------------------
from flask_login import UserMixin
from werkzeug.security import check_password_hash

class User(db.Model, UserMixin):
    __tablename__ = 'user'

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    user_type = db.Column(db.String(20), index=True)
    email = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    active = db.Column(db.Boolean, default=True)  
    last_login = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    # Flask-Login 所需
    @property
    def is_active(self):
        return self.active

    def get_id(self):
        return self.user_id


# ----------------------
# 2.Student（phd_student）
# ----------------------
class Student(db.Model):
    __tablename__ = 'phd_student'

    student_id = db.Column(db.String(20), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    enrollment_year = db.Column(db.Integer, nullable=False)
    major = db.Column(db.String(50))
    gender = db.Column(db.Enum('M', 'F'), nullable=False)
    archive_transferred = db.Column(db.Boolean, default=True)
    is_full_time = db.Column(db.Boolean, default=True)
    has_salary = db.Column(db.Boolean, default=True)
    is_delayed = db.Column(db.Boolean, default=False)
    supervisor_id = db.Column(db.String(20))
    student_status = db.Column(db.Enum('在读', '休学', '退学', '毕业'), default='在读')
    current_gpa = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# ----------------------
# 3.Teacher（teacher）
# ----------------------

class Teacher(db.Model, UserMixin):
    __tablename__ = 'teacher'

    teacher_id = db.Column(db.String(20), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id', ondelete='CASCADE'))
    name = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(50))
    department = db.Column(db.String(50))
    office_phone = db.Column(db.String(20))
    def get_id(self):
        return self.teacher_id

# ----------------------
# 4. Job（position）
# ----------------------
class Job(db.Model):
    __tablename__ = 'position'

    position_id = db.Column(db.String(20), primary_key=True)
    position_name = db.Column(db.String(100), nullable=False)
    position_type = db.Column(db.Enum('助教', '助研'), nullable=False)
    publisher_id = db.Column(db.String(20), db.ForeignKey('teacher.teacher_id', ondelete='CASCADE'))
    publish_status = db.Column(db.Enum('草稿', '已发布', '已关闭'), default='草稿')
    publish_time = db.Column(db.DateTime, default=datetime.utcnow)
    academic_year = db.Column(db.String(20))
    required_count = db.Column(db.Integer)
    workload_requirement = db.Column(db.Float)
    salary_amount = db.Column(db.Float)
    description = db.Column(db.Text)
    requirements = db.Column(db.Text)
    contact_info = db.Column(db.String(100))

# ----------------------
#  5. Application（application）
# ----------------------
class Application(db.Model):
    __tablename__ = 'application'

    application_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    student_id = db.Column(db.String(20), db.ForeignKey('phd_student.student_id', ondelete='CASCADE'), nullable=False)
    position_id = db.Column(db.String(20), db.ForeignKey('position.position_id', ondelete='CASCADE'), nullable=False)
    application_time = db.Column(db.DateTime, default=datetime.utcnow)
    application_status = db.Column(db.Enum('待审核', '已通过', '已拒绝', '已撤回'), default='待审核')
    personal_statement = db.Column(db.Text)
    supervisor_feedback = db.Column(db.Text)

    __table_args__ = (
        db.UniqueConstraint('student_id', 'position_id', name='uq_student_position'),
    )



# ----------------------#  
# 6. Course（course）
# ----------------------
class Course(db.Model):
    __tablename__ = 'course'

    course_code = db.Column(db.String(20), primary_key=True, comment='课程代码')
    course_name = db.Column(db.String(100), nullable=False, comment='课程名称')
    course_type = db.Column(db.String(10), nullable=True, comment='课程类型')
    credit = db.Column(db.Numeric(3, 1), nullable=False, comment='学分')
    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        comment='创建时间'
    )

    def __repr__(self):
        return f"<Course {self.course_code} - {self.course_name}>"

# ----------------------
# 7. CourseScore（course_score）
# ----------------------
class CourseScore(db.Model):
    __tablename__ = 'course_score'

    score_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='成绩ID')
    student_id = db.Column(db.String(20), db.ForeignKey('phd_student.student_id', ondelete='CASCADE'), nullable=False, comment='学号')
    course_code = db.Column(db.String(20), db.ForeignKey('course.course_code', ondelete='CASCADE'), nullable=False, comment='课程代码')
    semester = db.Column(db.String(10), nullable=True, comment='学期')
    score = db.Column(db.Numeric(5, 2), nullable=True, comment='成绩(百分制)')
    grade_point = db.Column(db.Numeric(3, 2), nullable=True, comment='绩点')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')

    __table_args__ = (
        db.UniqueConstraint('student_id', 'course_code', 'semester', name='uniq_student_course_semester'),
    )

    def __repr__(self):
        return f"<CourseScore {self.student_id} {self.course_code} {self.semester}>"


# ----------------------
# 8. Workload（workload）
# ----------------------
class Workload(db.Model):
    __tablename__ = 'workload'

    workload_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='工作量ID')
    student_id = db.Column(db.String(20), db.ForeignKey('phd_student.student_id', ondelete='CASCADE'), nullable=False, comment='学号')
    position_id = db.Column(db.String(20), db.ForeignKey('position.position_id', ondelete='CASCADE'), nullable=False, comment='岗位ID')
    work_date = db.Column(db.Date, nullable=False, comment='工作日期')
    work_hours = db.Column(db.Numeric(4, 2), nullable=False, comment='工作时长(小时)')
    work_content = db.Column(db.Text, nullable=True, comment='工作内容')
    workload_status = db.Column(db.Enum('待确认', '已确认'), default='待确认', comment='状态')
    supervisor_comment = db.Column(db.Text, nullable=True, comment='负责人评语')
    work_attitude_score = db.Column(db.Integer, nullable=True, comment='工作态度评分(1-5分)')
    confirmed_by = db.Column(db.String(50), nullable=True, comment='确认人')
    confirmation_time = db.Column(db.DateTime, nullable=True, comment='确认时间')
    workload_year = db.Column(db.Integer, comment='工作量统计年度(数据库生成)')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    __table_args__ = (
        db.Index('idx_workload_student', 'student_id', 'work_date'),
    )

    def __repr__(self):
        return f"<Workload {self.student_id} {self.work_date}>"

# ----------------------
# 9. Scholarship（scholarship）
# ----------------------

class Scholarship(db.Model):
    __tablename__ = 'scholarship'

    scholarship_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='奖学金ID')
    student_id = db.Column(db.String(20), db.ForeignKey('phd_student.student_id', ondelete='CASCADE'), nullable=False, comment='学号')
    position_id = db.Column(db.String(20), db.ForeignKey('position.position_id', ondelete='SET NULL'), nullable=True, comment='关联岗位ID')
    academic_year = db.Column(db.String(9), nullable=False, comment='学年')

    required_workload = db.Column(db.Numeric(5, 2), nullable=True, comment='要求工作量(小时/年)')
    completed_workload = db.Column(db.Numeric(5, 2), nullable=True, comment='完成工作量(小时/年)')

    base_amount = db.Column(db.Numeric(10, 2), nullable=False, comment='基准金额(元)')
    adjustment_amount = db.Column(db.Numeric(10, 2), default=0, comment='调整金额(元)')
    actual_amount = db.Column(db.Numeric(10, 2), nullable=True, comment='实际发放金额(元)')

    payment_status = db.Column(db.Enum('待发放', '已发放', '发放失败'), default='待发放', comment='发放状态')
    payment_date = db.Column(db.Date, nullable=True, comment='发放日期')

    adjustment_reason = db.Column(db.Text, nullable=True, comment='调整原因')

    statistics_period_start = db.Column(db.Date, nullable=True, comment='统计周期开始日期')
    statistics_period_end = db.Column(db.Date, nullable=True, comment='统计周期结束日期')
    statistics_time = db.Column(db.DateTime, default=datetime.utcnow, comment='统计时间')

    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    __table_args__ = (
        db.UniqueConstraint('student_id', 'academic_year', name='uniq_student_academic_year'),
    )

    def __repr__(self):
        return f"<Scholarship {self.student_id} {self.academic_year}>"




# ----------------------
# 10.ResearchAchievement（research_achievement）
# ----------------------
class ResearchAchievement(db.Model):
    __tablename__ = 'research_achievement'

    achievement_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='成果ID')
    student_id = db.Column(db.String(20), db.ForeignKey('phd_student.student_id', ondelete='CASCADE'), nullable=False, comment='学号')

    achievement_type = db.Column(db.String(20), nullable=False, comment='成果类型')
    title = db.Column(db.String(500), nullable=False, comment='成果标题')
    publication_source = db.Column(db.String(200), nullable=True, comment='发表源')

    author_rank = db.Column(db.Integer, nullable=True, comment='作者排名')
    total_authors = db.Column(db.Integer, nullable=True, comment='总作者数')
    publication_date = db.Column(db.Date, nullable=True, comment='发表日期')

    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')

    def __repr__(self):
        return f"<ResearchAchievement {self.student_id} {self.achievement_type}>"


# ----------------------
# 11.TrainingProgress（training_progress）
# ----------------------

class TrainingProgress(db.Model):
    __tablename__ = 'training_progress'

    progress_id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='进度ID')
    student_id = db.Column(db.String(20), db.ForeignKey('phd_student.student_id', ondelete='CASCADE'), nullable=False, comment='学号')

    milestone_name = db.Column(db.String(100), nullable=False, comment='环节名称')
    milestone_type = db.Column(db.Enum('开题报告', '中期考核', '预答辩', '答辩'), nullable=False, comment='环节类型')

    required_by_year = db.Column(db.Integer, nullable=True, comment='要求完成年份')
    planned_date = db.Column(db.Date, nullable=True, comment='计划日期')
    actual_date = db.Column(db.Date, nullable=True, comment='实际日期')

    completion_status = db.Column(db.Enum('未开始', '进行中', '已完成', '延期'), default='未开始', comment='完成状态')
    completion_score = db.Column(db.Numeric(5, 2), nullable=True, comment='完成评分')

    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    def __repr__(self):
        return f"<TrainingProgress {self.student_id} {self.milestone_type}>"