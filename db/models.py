# db/models.py
from db.db_connection import db
from datetime import datetime

# ----------------------
# User（user）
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
    active = db.Column(db.Boolean, default=True)  # 原 is_active，防止和 UserMixin 冲突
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
# Student（phd_student）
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
# Teacher（teacher）
# ----------------------
from flask_login import UserMixin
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
#  Job（position）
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
#  Application（application）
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