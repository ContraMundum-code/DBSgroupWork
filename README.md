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
├── utils/                        # 工具函数模块
│   ├── auth_decorators.py        # 认证装饰器
│   ├── jwt_manager.py            # JWT 管理工具
│   ├── password.py               # 密码处理工具
│   └── export.py                 # 数据导出工具
├── app.py                        # Flask 应用主入口
├── generate_secret.py            # 密钥生成工具
└── README.md                     # 项目说明文档
```

### 目录功能说明

- **`api/`**：所有 API 接口路由，按角色分为学生、教师、管理员三个蓝图
- **`db/`**：数据库连接配置，使用 PyMySQL 和 SQLAlchemy
- **`database/`**：数据库初始化 SQL 文件
- **`templates/`**：HTML 模板，按角色组织子目录
- **`static/`**：CSS、JavaScript、图片等静态资源
- **`uploads/`**：用户上传的文件存储目录
- **`utils/`**：通用工具函数，包括认证、JWT、导出等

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

**最后更新**：2025年12月

