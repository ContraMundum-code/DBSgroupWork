# 北京大学信息管理系博士生岗位奖学金管理系统

## 1. 项目概述

本项目是一个基于 Flask 的博士生岗位奖学金管理系统，用于管理博士生岗位申请、奖学金发放、工作量审核等业务流程。系统采用前后端不分离架构，后端使用 Flask 提供 API 接口和页面渲染，前端使用原生 HTML/CSS/JavaScript。

### 整体架构

- **后端框架**：Flask（Python Web 框架）
- **数据库**：MySQL（本地数据库）
- **认证方式**：JWT（JSON Web Token）
- **运行方式**：单进程 Flask 开发服务器
- **架构模式**：MVC 模式，使用蓝图（Blueprint）组织路由

系统支持三种用户角色：
- **学生端**：岗位申请、奖学金查询、工作量提交 已有用户名：B8888889 密码：weitong2018
- **教师端**：岗位发布、申请审核、工作量审核、奖学金设置  已有用户名T009 密码：weitong2018
- **管理员端**：用户管理、岗位管理、奖学金管理、系统配置、操作日志  已有用户名（硬编码，未存入数据库）：admin001；密码：Admin@123456

---

## 2. 运行环境与依赖

### 编程语言与框架

- **Python 3.x**
- **Flask**：Web 框架

### 外部依赖包

项目依赖的主要 Python 包如下（建议使用 `pip install` 安装）：

| 包名 | 用途 | 版本要求 |
|------|------|----------|
| `Flask` | Web 框架核心 | - |
| `Flask-SQLAlchemy` | ORM 数据库操作 | - |
| `Flask-JWT-Extended` | JWT 身份认证 | - |
| `Flask-CORS` | 跨域资源共享 | - |
| `PyMySQL` | MySQL 数据库驱动 | - |
| `bcrypt` | 密码加密 | - |
| `openpyxl` | Excel 文件处理 | - |
| `pandas` | 数据处理与导出 | - |
| `PyJWT` | JWT 令牌生成与验证 | - |
| `werkzeug` | 文件上传工具（Flask 内置） | - |

**安装命令**：
```bash
pip install Flask Flask-SQLAlchemy Flask-JWT-Extended Flask-CORS PyMySQL bcrypt openpyxl pandas PyJWT
```

---

## 3. 项目目录结构

```
DBSgroupWork/
├── api/                          # API 路由模块
│   ├── __init__.py
│   ├── auth.py                   # 认证相关接口（登录）
│   ├── student.py                # 学生端接口
│   ├── teacher.py                # 教师端接口
│   └── admin.py                  # 管理员端接口
├── db/                           # 数据库模块
│   ├── __init__.py
│   └── db_connection.py          # 数据库连接配置
├── database/                     # 数据库文件
│   └── database_export.sql       # 数据库初始化 SQL 文件
├── templates/                    # HTML 模板文件
│   ├── index.html                # 登录页
│   ├── register_student.html     # 学生注册页
│   ├── register_teacher.html     # 教师注册页
│   ├── student/                  # 学生端页面
│   │   ├── dashboard.html
│   │   ├── positions.html
│   │   ├── position-detail.html
│   │   ├── applications.html
│   │   ├── application-detail.html
│   │   ├── profile.html
│   │   ├── scholarships.html
│   │   └── workload.html
│   ├── teacher/                  # 教师端页面
│   │   ├── dashboard.html
│   │   ├── positions.html
│   │   ├── position-detail.html
│   │   ├── publish.html
│   │   ├── applications.html
│   │   ├── application-detail.html
│   │   ├── workload-review.html
│   │   ├── workload-detail.html
│   │   ├── history.html
│   │   └── profile.html
│   └── admin/                    # 管理员端页面
│       ├── dashboard.html
│       ├── user-management.html
│       ├── position-management.html
│       ├── scholarship-management.html
│       └── system-config.html
├── static/                       # 静态资源文件
│   ├── common.css                # 公共样式
│   ├── common.js                 # 公共脚本
│   └── pku_logo.png              # 校徽图片
├── uploads/                      # 文件上传目录
│   └── application/              # 申请附件存储
├── utils/                        # 工具函数模块，本项目暂未用到
├── app.py                        # Flask 应用主入口
└── README.md                     # 项目说明文档
```

### 目录功能说明

- **`api/`**：所有 API 接口路由，按角色分为学生、教师、管理员三个蓝图
- **`db/`**：数据库连接配置，使用 PyMySQL 和 SQLAlchemy
- **`database/`**：数据库初始化 SQL 文件
- **`templates/`**：HTML 模板，按角色组织子目录
- **`static/`**：CSS、JavaScript、图片等静态资源
- **`uploads/`**：用户上传的文件存储目录
- **`utils/`**：通用工具函数，暂无内容

---

## 4. API 接口文档（精简版）

### 认证接口 (`/api/auth`)

| 方法 | URL | 功能说明 |
|------|-----|----------|
| POST | `/api/auth/auth/login` | 用户登录（学生/教师/管理员） |

### 学生端接口 (`/api/student`)

| 方法 | URL | 功能说明 |
|------|-----|----------|
| POST | `/api/student/auth/student/register` | 学生注册 |
| GET | `/api/student/profile` | 获取学生个人信息 |
| PUT | `/api/student/profile` | 更新学生个人信息 |
| GET | `/api/student/positions` | 获取岗位列表 |
| GET | `/api/student/positions/<position_id>` | 获取岗位详情 |
| POST | `/api/student/applications` | 提交岗位申请 |
| GET | `/api/student/applications` | 获取申请列表 |
| GET | `/api/student/applications/<application_id>` | 获取申请详情 |
| PUT | `/api/student/applications/<application_id>/cancel` | 取消申请 |
| GET | `/api/student/applications/overview` | 获取申请概览 |
| GET | `/api/student/logs/login` | 获取登录日志 |
| POST | `/api/student/workload` | 提交工作量 |
| GET | `/api/student/workload` | 获取工作量列表 |
| PUT | `/api/student/workload/<workload_id>` | 更新工作量 |
| GET | `/api/student/scholarships` | 获取奖学金列表 |
| GET | `/api/student/scholarships/<scholarship_id>` | 获取奖学金详情 |
| POST | `/api/student/scholarships/export` | 导出奖学金数据 |
| POST | `/api/student/upload` | 上传文件 |

### 教师端接口 (`/api/teacher`)

| 方法 | URL | 功能说明 |
|------|-----|----------|
| POST | `/api/teacher/auth/teacher/register` | 教师注册 |
| GET | `/api/teacher/profile` | 获取教师个人信息 |
| PUT | `/api/teacher/profile` | 更新教师个人信息 |
| POST | `/api/teacher/positions` | 创建岗位 |
| GET | `/api/teacher/positions` | 获取岗位列表 |
| PUT | `/api/teacher/positions/<position_id>` | 更新岗位信息 |
| POST | `/api/teacher/positions/<position_id>/publish` | 发布岗位 |
| POST | `/api/teacher/positions/<position_id>/close` | 关闭岗位 |
| GET | `/api/teacher/students/<student_id>/details` | 获取学生详情 |
| GET | `/api/teacher/applications/<application_id>` | 获取申请详情 |
| GET | `/api/teacher/applications` | 获取申请列表 |
| PUT | `/api/teacher/applications/batch-review` | 批量审核申请 |
| GET | `/api/teacher/workload` | 获取工作量列表 |
| PUT | `/api/teacher/workload/<workload_id>/review` | 审核工作量 |
| POST | `/api/teacher/scholarships/set` | 设置奖学金 |

### 管理员端接口 (`/api/admin`)

| 方法 | URL | 功能说明 |
|------|-----|----------|
| GET | `/api/admin/users` | 获取用户列表 |
| GET | `/api/admin/users/<user_id>` | 获取用户详情 |
| PUT | `/api/admin/users/<user_id>/status` | 更新用户状态 |
| POST | `/api/admin/teachers` | 创建教师账号 |
| POST | `/api/admin/scholarships/calculate` | 计算奖学金 |
| PUT | `/api/admin/scholarships/manual` | 手动设置奖学金 |
| PUT | `/api/admin/scholarships/<scholarship_id>/publish` | 发布奖学金 |
| PUT | `/api/admin/scholarships/batch-publish` | 批量发布奖学金 |
| GET/POST | `/api/admin/scholarships/export` | 导出奖学金数据 |
| GET | `/api/admin/positions` | 获取岗位列表 |
| GET | `/api/admin/positions/<position_id>` | 获取岗位详情 |
| POST | `/api/admin/positions/<position_id>/publish` | 发布岗位 |
| PUT | `/api/admin/positions/<position_id>` | 更新岗位信息 |
| POST | `/api/admin/positions/<position_id>/close` | 关闭岗位 |
| GET | `/api/admin/scholarships` | 获取奖学金列表 |
| GET | `/api/admin/logs` | 获取操作日志 |
| GET | `/api/admin/logs/export` | 导出操作日志 |
| GET | `/api/admin/config` | 获取系统配置 |
| PUT | `/api/admin/config` | 更新系统配置 |

**注意**：所有需要认证的接口均需在请求头中携带 JWT Token：
```
Authorization: Bearer <token>
```

---

## 5. Web 入口说明

### 项目首页

- **登录页**：`http://127.0.0.1:5000/`

### 学生端页面

| 页面 | URL |
|------|-----|
| 学生注册 | `http://127.0.0.1:5000/register/student` |
| 学生仪表盘 | `http://127.0.0.1:5000/student/dashboard` |
| 岗位列表 | `http://127.0.0.1:5000/student/positions` |
| 岗位详情 | `http://127.0.0.1:5000/student/position-detail` |
| 我的申请 | `http://127.0.0.1:5000/student/applications` |
| 申请详情 | `http://127.0.0.1:5000/student/application-detail` |
| 个人资料 | `http://127.0.0.1:5000/student/profile` |
| 奖学金查询 | `http://127.0.0.1:5000/student/scholarships` |
| 工作量管理 | `http://127.0.0.1:5000/student/workload` |

### 教师端页面

| 页面 | URL |
|------|-----|
| 教师注册 | `http://127.0.0.1:5000/register/teacher` |
| 教师仪表盘 | `http://127.0.0.1:5000/teacher/dashboard` |
| 岗位管理 | `http://127.0.0.1:5000/teacher/positions` |
| 岗位详情 | `http://127.0.0.1:5000/teacher/position-detail` |
| 发布岗位 | `http://127.0.0.1:5000/teacher/publish` |
| 申请审核 | `http://127.0.0.1:5000/teacher/applications` |
| 申请详情 | `http://127.0.0.1:5000/teacher/application-detail` |
| 工作量审核 | `http://127.0.0.1:5000/teacher/workload-review` |
| 工作量详情 | `http://127.0.0.1:5000/teacher/workload-detail` |
| 历史记录 | `http://127.0.0.1:5000/teacher/history` |
| 个人资料 | `http://127.0.0.1:5000/teacher/profile` |

### 管理员端页面

| 页面 | URL |
|------|-----|
| 管理员仪表盘 | `http://127.0.0.1:5000/admin/dashboard` |
| 用户管理 | `http://127.0.0.1:5000/admin/user-management` |
| 岗位管理 | `http://127.0.0.1:5000/admin/position-management` |
| 奖学金管理 | `http://127.0.0.1:5000/admin/scholarship-management` |
| 系统配置 | `http://127.0.0.1:5000/admin/system-config` |

---

## 6. 数据库说明

### 数据库初始化

**重要提示**：本项目目前仅支持本地运行，需要在本地 MySQL 数据库中初始化数据库。

#### 数据库文件

- **位置**：`database/database_export.sql`
- **用途**：包含完整的数据库表结构定义和初始数据
- **数据库名**：`phd_scholarship_system`

#### 初始化步骤

1. **确保 MySQL 服务已启动**

2. **登录 MySQL**：
   ```bash
   mysql -u root -p
   ```

3. **创建数据库**（如果不存在）：
   ```sql
   CREATE DATABASE IF NOT EXISTS phd_scholarship_system CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;
   ```

4. **导入 SQL 文件**：
   ```bash
   mysql -u root -p phd_scholarship_system < database/database_export.sql
   ```
   或在 MySQL 命令行中：
   ```sql
   USE phd_scholarship_system;
   SOURCE database/database_export.sql;
   ```

5. **验证导入**：
   ```sql
   SHOW TABLES;
   ```

### 数据库连接配置

#### 配置文件位置

数据库连接配置在两个文件中：

1. **`app.py`**（第 20-23 行）：
   ```python
   password = "526819wysycyA@"
   encoded_password = quote(password)
   app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://root:{encoded_password}@127.0.0.1:3306/phd_scholarship_system"
   ```

2. **`db/db_connection.py`**（第 22-33 行）：
   ```python
   return {
       'host': '127.0.0.1',
       'port': 3306,
       'user': 'root',
       'password': 'zc20050629',
       'database': 'phd_scholarship_system',
       ...
   }
   ```

#### 配置要求

**⚠️ 重要**：运行项目前，必须修改以下配置以匹配你的本地 MySQL 环境：

- **用户名**：默认为 `root`，需与你的 MySQL 用户名一致
- **密码**：需修改为你的 MySQL 密码
  - 修改 `app.py` 第 20 行的 `password` 变量
  - 修改 `db/db_connection.py` 第 28 行的 `password` 字段
- **主机**：`127.0.0.1`（本地）
- **端口**：`3306`（MySQL 默认端口）
- **数据库名**：`phd_scholarship_system`

**注意**：两个文件中的密码配置必须保持一致，否则会导致数据库连接失败。

---

## 7. 其他必要说明

### 启动步骤

1. **安装依赖**：
   ```bash
   pip install Flask Flask-SQLAlchemy Flask-JWT-Extended Flask-CORS PyMySQL bcrypt openpyxl pandas PyJWT
   ```

2. **配置数据库**：
   - 修改 `app.py` 和 `db/db_connection.py` 中的数据库连接信息
   - 确保 MySQL 服务已启动
   - 导入 `database/database_export.sql` 初始化数据库

3. **启动应用**：
   ```bash
   python app.py
   ```

4. **访问系统**：
   - 打开浏览器访问：`http://127.0.0.1:5000`

### 注意事项

#### 端口配置

- **默认端口**：`5000`
- **主机地址**：`127.0.0.1`（仅本地访问）
- 如需修改，编辑 `app.py` 第 187 行：
  ```python
  app.run(debug=True, host='127.0.0.1', port=5000)
  ```

#### JWT 配置

- **密钥**：`app.py` 第 30 行 `JWT_SECRET_KEY`（生产环境需修改）
- **过期时间**：24 小时（86400 秒）
- **Token 位置**：请求头 `Authorization: Bearer <token>`

#### CORS 配置

- 当前配置允许所有跨域请求（`CORS(app)`）
- 生产环境建议限制允许的源

#### 文件上传

- **上传目录**：`uploads/application/`
- **访问路径**：`/uploads/<filename>`
- 确保 `uploads/` 目录存在且有写权限

#### 管理员账号

- **默认管理员账号**：`admin001`
- **默认密码**：`Admin@123456`
- 配置位置：`api/auth.py` 第 10-12 行

#### 常见问题

1. **数据库连接失败**：
   - 检查 MySQL 服务是否启动
   - 确认用户名、密码、数据库名配置正确
   - 确认两个配置文件中的密码一致

2. **端口被占用**：
   - 修改 `app.py` 中的端口号
   - 或关闭占用 5000 端口的进程

3. **导入错误**：
   - 确认所有依赖包已安装
   - 检查 Python 版本（建议 3.7+）

4. **文件上传失败**：
   - 检查 `uploads/` 目录是否存在
   - 确认目录有写权限

5. **JWT Token 无效**：
   - 检查 Token 是否过期（24 小时）
   - 确认请求头格式正确：`Authorization: Bearer <token>`

---

## 项目信息

- **项目名称**：北京大学信息管理系博士生岗位奖学金管理系统
- **开发框架**：Flask
- **数据库**：MySQL
- **运行环境**：本地开发环境

---

**最后更新**：2025年12月24日



# Peking University Department of Information Management PhD Position Scholarship Management System

## 1. Project Overview

This project is a Flask-based PhD position scholarship management system for managing PhD position applications, scholarship distribution, workload review, and other business processes. The system adopts a non-separated frontend-backend architecture, with Flask providing API interfaces and page rendering on the backend, and native HTML/CSS/JavaScript on the frontend.

## 2. Development Strategy and Design Decisions

The database schema of this project was designed at an early stage following Third Normal Form (3NF) principles, with core entities and relationships clearly defined to ensure data consistency and structural correctness. After the initial schema was finalized, subsequent development focused on stabilizing application functionality rather than continuously evolving the database structure.

During implementation, most business rules, state transitions, and validation logic were handled at the application layer. This design choice reduced the cost and risk associated with frequent schema modifications and simplified coordination between different functional modules. As a result, the database primarily serves as a reliable persistence layer, while higher-level business logic is implemented in the service and presentation layers.

Advanced database-level mechanisms such as stored procedures and triggers were deliberately minimized. For a system of this scale, centralizing business logic in the application layer improves readability, debuggability, and development efficiency, especially under limited development time and evolving functional requirements.

Overall, the project adopts an application-driven design approach commonly used in small-to-medium web systems, prioritizing system completeness, maintainability, and iterative development over deep database-side optimization.

### Overall Architecture

- **Backend Framework**: Flask (Python Web Framework)
- **Database**: MySQL (Local Database)
- **Authentication**: JWT (JSON Web Token)
- **Running Mode**: Single-process Flask Development Server
- **Architecture Pattern**: MVC pattern, using Blueprints to organize routes

The system supports three user roles:
- **Student**: Position application, scholarship inquiry, workload submission. Existing username: B8888889, password: weitong2018
- **Teacher**: Position publishing, application review, workload review, scholarship setting. Existing username: T009, password: weitong2018
- **Administrator**: User management, position management, scholarship management, system configuration, operation logs. Existing username (hardcoded, not stored in database): admin001; password: Admin@123456

---

## 2. Runtime Environment and Dependencies

### Programming Language and Framework

- **Python 3.x**
- **Flask**: Web Framework

### External Dependencies

The main Python packages required by the project are as follows (recommended to install using `pip install`):

| Package Name | Purpose | Version Requirement |
|--------------|---------|---------------------|
| `Flask` | Web Framework Core | - |
| `Flask-SQLAlchemy` | ORM Database Operations | - |
| `Flask-JWT-Extended` | JWT Authentication | - |
| `Flask-CORS` | Cross-Origin Resource Sharing | - |
| `PyMySQL` | MySQL Database Driver | - |
| `bcrypt` | Password Encryption | - |
| `openpyxl` | Excel File Processing | - |
| `pandas` | Data Processing and Export | - |
| `PyJWT` | JWT Token Generation and Verification | - |
| `werkzeug` | File Upload Utility (Built-in Flask) | - |

**Installation Command**:
```bash
pip install Flask Flask-SQLAlchemy Flask-JWT-Extended Flask-CORS PyMySQL bcrypt openpyxl pandas PyJWT
```

---

## 3. Project Directory Structure

```
DBSgroupWork/
├── api/                          # API Route Modules
│   ├── __init__.py
│   ├── auth.py                   # Authentication Related Interfaces (Login)
│   ├── student.py                # Student End Interfaces
│   ├── teacher.py                # Teacher End Interfaces
│   └── admin.py                  # Administrator End Interfaces
├── db/                           # Database Module
│   ├── __init__.py
│   └── db_connection.py          # Database Connection Configuration
├── database/                     # Database Files
│   └── database_export.sql       # Database Initialization SQL File
├── templates/                    # HTML Template Files
│   ├── index.html                # Login Page
│   ├── register_student.html     # Student Registration Page
│   ├── register_teacher.html     # Teacher Registration Page
│   ├── student/                  # Student End Pages
│   │   ├── dashboard.html
│   │   ├── positions.html
│   │   ├── position-detail.html
│   │   ├── applications.html
│   │   ├── application-detail.html
│   │   ├── profile.html
│   │   ├── scholarships.html
│   │   └── workload.html
│   ├── teacher/                  # Teacher End Pages
│   │   ├── dashboard.html
│   │   ├── positions.html
│   │   ├── position-detail.html
│   │   ├── publish.html
│   │   ├── applications.html
│   │   ├── application-detail.html
│   │   ├── workload-review.html
│   │   ├── workload-detail.html
│   │   ├── history.html
│   │   └── profile.html
│   └── admin/                    # Administrator End Pages
│       ├── dashboard.html
│       ├── user-management.html
│       ├── position-management.html
│       ├── scholarship-management.html
│       └── system-config.html
├── static/                       # Static Resource Files
│   ├── common.css                # Common Styles
│   ├── common.js                 # Common Scripts
│   └── pku_logo.png              # University Logo Image
├── uploads/                      # File Upload Directory
│   └── application/              # Application Attachment Storage
├── utils/                        # Utility Function Module (Not Used in This Project)
├── app.py                        # Flask Application Main Entry
└── README.md                     # Project Documentation
```

### Directory Function Description

- **`api/`**: All API interface routes, divided into three blueprints by role: student, teacher, administrator
- **`db/`**: Database connection configuration, using PyMySQL and SQLAlchemy
- **`database/`**: Database initialization SQL file
- **`templates/`**: HTML templates, organized by role in subdirectories
- **`static/`**: Static resources such as CSS, JavaScript, images
- **`uploads/`**: Directory for storing user-uploaded files
- **`utils/`**: General utility functions, currently empty

---

## 4. API Interface Documentation (Simplified Version)

### Authentication Interface (`/api/auth`)

| Method | URL | Function Description |
|--------|-----|---------------------|
| POST | `/api/auth/auth/login` | User Login (Student/Teacher/Administrator) |

### Student End Interface (`/api/student`)

| Method | URL | Function Description |
|--------|-----|---------------------|
| POST | `/api/student/auth/student/register` | Student Registration |
| GET | `/api/student/profile` | Get Student Personal Information |
| PUT | `/api/student/profile` | Update Student Personal Information |
| GET | `/api/student/positions` | Get Position List |
| GET | `/api/student/positions/<position_id>` | Get Position Details |
| POST | `/api/student/applications` | Submit Position Application |
| GET | `/api/student/applications` | Get Application List |
| GET | `/api/student/applications/<application_id>` | Get Application Details |
| PUT | `/api/student/applications/<application_id>/cancel` | Cancel Application |
| GET | `/api/student/applications/overview` | Get Application Overview |
| GET | `/api/student/logs/login` | Get Login Logs |
| POST | `/api/student/workload` | Submit Workload |
| GET | `/api/student/workload` | Get Workload List |
| PUT | `/api/student/workload/<workload_id>` | Update Workload |
| GET | `/api/student/scholarships` | Get Scholarship List |
| GET | `/api/student/scholarships/<scholarship_id>` | Get Scholarship Details |
| POST | `/api/student/scholarships/export` | Export Scholarship Data |
| POST | `/api/student/upload` | Upload File |

### Teacher End Interface (`/api/teacher`)

| Method | URL | Function Description |
|--------|-----|---------------------|
| POST | `/api/teacher/auth/teacher/register` | Teacher Registration |
| GET | `/api/teacher/profile` | Get Teacher Personal Information |
| PUT | `/api/teacher/profile` | Update Teacher Personal Information |
| POST | `/api/teacher/positions` | Create Position |
| GET | `/api/teacher/positions` | Get Position List |
| PUT | `/api/teacher/positions/<position_id>` | Update Position Information |
| POST | `/api/teacher/positions/<position_id>/publish` | Publish Position |
| POST | `/api/teacher/positions/<position_id>/close` | Close Position |
| GET | `/api/teacher/students/<student_id>/details` | Get Student Details |
| GET | `/api/teacher/applications/<application_id>` | Get Application Details |
| GET | `/api/teacher/applications` | Get Application List |
| PUT | `/api/teacher/applications/batch-review` | Batch Review Applications |
| GET | `/api/teacher/workload` | Get Workload List |
| PUT | `/api/teacher/workload/<workload_id>/review` | Review Workload |
| POST | `/api/teacher/scholarships/set` | Set Scholarship |

### Administrator End Interface (`/api/admin`)

| Method | URL | Function Description |
|--------|-----|---------------------|
| GET | `/api/admin/users` | Get User List |
| GET | `/api/admin/users/<user_id>` | Get User Details |
| PUT | `/api/admin/users/<user_id>/status` | Update User Status |
| POST | `/api/admin/teachers` | Create Teacher Account |
| POST | `/api/admin/scholarships/calculate` | Calculate Scholarship |
| PUT | `/api/admin/scholarships/manual` | Manually Set Scholarship |
| PUT | `/api/admin/scholarships/<scholarship_id>/publish` | Publish Scholarship |
| PUT | `/api/admin/scholarships/batch-publish` | Batch Publish Scholarship |
| GET/POST | `/api/admin/scholarships/export` | Export Scholarship Data |
| GET | `/api/admin/positions` | Get Position List |
| GET | `/api/admin/positions/<position_id>` | Get Position Details |
| POST | `/api/admin/positions/<position_id>/publish` | Publish Position |
| PUT | `/api/admin/positions/<position_id>` | Update Position Information |
| POST | `/api/admin/positions/<position_id>/close` | Close Position |
| GET | `/api/admin/scholarships` | Get Scholarship List |
| GET | `/api/admin/logs` | Get Operation Logs |
| GET | `/api/admin/logs/export` | Export Operation Logs |
| GET | `/api/admin/config` | Get System Configuration |
| PUT | `/api/admin/config` | Update System Configuration |

**Note**: All interfaces requiring authentication must include JWT Token in the request header:
```
Authorization: Bearer <token>
```

---

## 5. Web Entry Instructions

### Project Homepage

- **Login Page**: `http://127.0.0.1:5000/`

### Student End Pages

| Page | URL |
|------|-----|
| Student Registration | `http://127.0.0.1:5000/register/student` |
| Student Dashboard | `http://127.0.0.1:5000/student/dashboard` |
| Position List | `http://127.0.0.1:5000/student/positions` |
| Position Details | `http://127.0.0.1:5000/student/position-detail` |
| My Applications | `http://127.0.0.1:5000/student/applications` |
| Application Details | `http://127.0.0.1:5000/student/application-detail` |
| Personal Profile | `http://127.0.0.1:5000/student/profile` |
| Scholarship Inquiry | `http://127.0.0.1:5000/student/scholarships` |
| Workload Management | `http://127.0.0.1:5000/student/workload` |

### Teacher End Pages

| Page | URL |
|------|-----|
| Teacher Registration | `http://127.0.0.1:5000/register/teacher` |
| Teacher Dashboard | `http://127.0.0.1:5000/teacher/dashboard` |
| Position Management | `http://127.0.0.1:5000/teacher/positions` |
| Position Details | `http://127.0.0.1:5000/teacher/position-detail` |
| Publish Position | `http://127.0.0.1:5000/teacher/publish` |
| Application Review | `http://127.0.0.1:5000/teacher/applications` |
| Application Details | `http://127.0.0.1:5000/teacher/application-detail` |
| Workload Review | `http://127.0.0.1:5000/teacher/workload-review` |
| Workload Details | `http://127.0.0.1:5000/teacher/workload-detail` |
| History | `http://127.0.0.1:5000/teacher/history` |
| Personal Profile | `http://127.0.0.1:5000/teacher/profile` |

### Administrator End Pages

| Page | URL |
|------|-----|
| Administrator Dashboard | `http://127.0.0.1:5000/admin/dashboard` |
| User Management | `http://127.0.0.1:5000/admin/user-management` |
| Position Management | `http://127.0.0.1:5000/admin/position-management` |
| Scholarship Management | `http://127.0.0.1:5000/admin/scholarship-management` |
| System Configuration | `http://127.0.0.1:5000/admin/system-config` |

---

## 6. Database Instructions

### Database Initialization

**Important Note**: This project currently only supports local operation and requires initializing the database in a local MySQL database.

#### Database File

- **Location**: `database/database_export.sql`
- **Purpose**: Contains complete database table structure definitions and initial data
- **Database Name**: `phd_scholarship_system`

#### Initialization Steps

1. **Ensure MySQL Service is Running**

2. **Login to MySQL**:
   ```bash
   mysql -u root -p
   ```

3. **Create Database** (if it doesn't exist):
   ```sql
   CREATE DATABASE IF NOT EXISTS phd_scholarship_system CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;
   ```

4. **Import SQL File**:
   ```bash
   mysql -u root -p phd_scholarship_system < database/database_export.sql
   ```
   Or in MySQL command line:
   ```sql
   USE phd_scholarship_system;
   SOURCE database/database_export.sql;
   ```

5. **Verify Import**:
   ```sql
   SHOW TABLES;
   ```

### Database Connection Configuration

#### Configuration File Locations

Database connection configuration is in two files:

1. **`app.py`** (Lines 20-23):
   ```python
   password = "526819wysycyA@"
   encoded_password = quote(password)
   app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://root:{encoded_password}@127.0.0.1:3306/phd_scholarship_system"
   ```

2. **`db/db_connection.py`** (Lines 22-33):
   ```python
   return {
       'host': '127.0.0.1',
       'port': 3306,
       'user': 'root',
       'password': 'zc20050629',
       'database': 'phd_scholarship_system',
       ...
   }
   ```

#### Configuration Requirements

**⚠️ Important**: Before running the project, you must modify the following configurations to match your local MySQL environment:

- **Username**: Default is `root`, must match your MySQL username
- **Password**: Must be modified to your MySQL password
  - Modify the `password` variable on line 20 of `app.py`
  - Modify the `password` field on line 28 of `db/db_connection.py`
- **Host**: `127.0.0.1` (Local)
- **Port**: `3306` (MySQL default port)
- **Database Name**: `phd_scholarship_system`

**Note**: The password configurations in both files must be consistent, otherwise database connection will fail.

---

## 7. Other Necessary Instructions

### Startup Steps

1. **Install Dependencies**:
   ```bash
   pip install Flask Flask-SQLAlchemy Flask-JWT-Extended Flask-CORS PyMySQL bcrypt openpyxl pandas PyJWT
   ```

2. **Configure Database**:
   - Modify database connection information in `app.py` and `db/db_connection.py`
   - Ensure MySQL service is running
   - Import `database/database_export.sql` to initialize the database

3. **Start Application**:
   ```bash
   python app.py
   ```

4. **Access System**:
   - Open browser and visit: `http://127.0.0.1:5000`

### Important Notes

#### Port Configuration

- **Default Port**: `5000`
- **Host Address**: `127.0.0.1` (Local access only)
- To modify, edit line 187 of `app.py`:
  ```python
  app.run(debug=True, host='127.0.0.1', port=5000)
  ```

#### JWT Configuration

- **Secret Key**: `JWT_SECRET_KEY` on line 30 of `app.py` (must be modified for production environment)
- **Expiration Time**: 24 hours (86400 seconds)
- **Token Location**: Request header `Authorization: Bearer <token>`

#### CORS Configuration

- Current configuration allows all cross-origin requests (`CORS(app)`)
- Production environment should restrict allowed origins

#### File Upload

- **Upload Directory**: `uploads/application/`
- **Access Path**: `/uploads/<filename>`
- Ensure `uploads/` directory exists and has write permissions

#### Administrator Account

- **Default Administrator Username**: `admin001`
- **Default Password**: `Admin@123456`
- Configuration Location: Lines 10-12 of `api/auth.py`

#### Common Issues

1. **Database Connection Failure**:
   - Check if MySQL service is running
   - Verify username, password, and database name are configured correctly
   - Ensure passwords in both configuration files are consistent

2. **Port Occupied**:
   - Modify port number in `app.py`
   - Or close the process occupying port 5000

3. **Import Errors**:
   - Verify all dependency packages are installed
   - Check Python version (recommended 3.7+)

4. **File Upload Failure**:
   - Check if `uploads/` directory exists
   - Verify directory has write permissions

5. **JWT Token Invalid**:
   - Check if token has expired (24 hours)
   - Verify request header format is correct: `Authorization: Bearer <token>`

---

## Project Information

- **Project Name**: Peking University Department of Information Management PhD Position Scholarship Management System
- **Development Framework**: Flask
- **Database**: MySQL
- **Runtime Environment**: Local Development Environment

---

**Last Updated**: December 24, 2025





