# 北京大学信息管理系博士生岗位奖学金管理系统

## 1. 项目概述

本项目是一个基于 Flask 的博士生岗位奖学金管理系统，用于管理博士生岗位申请、奖学金发放、工作量审核等业务流程。系统采用前后端不分离架构，后端使用 Flask 提供 API 接口和页面渲染，前端使用原生 HTML/CSS/JavaScript 和 ECharts 数据可视化。

### 整体架构

- **后端框架**：Flask（Python Web 框架）
- **数据库**：MySQL（本地数据库，使用 PyMySQL 直接操作）
- **认证方式**：JWT（JSON Web Token）
- **运行方式**：单进程 Flask 开发服务器
- **配置管理**：环境变量（`.env` 文件，使用 `python-dotenv`）
- **架构模式**：基于 Flask 蓝图的三层架构
  - **表现层（View）**：`templates/` - HTML 模板，使用 Flask 的 `render_template` 渲染
  - **业务层（Controller/Service）**：`api/` - 路由处理、业务逻辑和数据访问，使用蓝图（Blueprint）组织
  - **数据层（Data）**：`db/db_connection.py` - 数据库连接管理，使用 PyMySQL 进行原生 SQL 操作
- **数据访问方式**：直接使用原生 SQL，未使用 ORM 框架
- **数据可视化**：ECharts 5.x（CDN 引入）

系统支持三种用户角色：
- **学生端**：岗位申请、奖学金查询、工作量提交、数据可视化仪表盘
  - 测试账号：用户名 `B8888889`，密码 `weitong2018`
- **教师端**：岗位发布、申请审核、工作量审核、奖学金设置、数据可视化仪表盘
  - 测试账号：用户名 `T009`，密码 `weitong2018`
- **管理员端**：用户管理、岗位管理、奖学金管理、系统配置、操作日志、数据可视化仪表盘
  - 测试账号：用户名 `admin001`，密码 `Admin@123456`（存储在数据库中）

---

## 2. 运行环境与依赖

### 编程语言与框架

- **Python 3.7+**
- **Flask**：Web 框架

### 外部依赖包

项目依赖的主要 Python 包如下（所有依赖已在 `requirements.txt` 中指定）：

| 包名 | 用途 | 版本 |
|------|------|------|
| `Flask` | Web 框架核心 | 3.1.2 |
| `Flask-JWT-Extended` | JWT 身份认证 | 4.7.1 |
| `Flask-CORS` | 跨域资源共享 | 6.0.2 |
| `PyMySQL` | MySQL 数据库驱动 | 1.1.1 |
| `python-bcrypt` | 密码加密（bcrypt 算法） | 0.3.2 |
| `python-dotenv` | 环境变量管理 | 1.0.0 |
| `openpyxl` | Excel 文件处理 | 3.1.5 |
| `pandas` | 数据处理与导出 | 2.3.3 |
| `PyJWT` | JWT 令牌生成与验证 | 2.10.1 |
| `Werkzeug` | WSGI 工具库（Flask 内置） | 3.1.4 |

**安装命令**：
```bash
pip install -r requirements.txt
```

---

## 3. 项目目录结构

```
7-张诚-代码/
├── api/                          # API 路由模块（业务层）
│   ├── __init__.py
│   ├── auth.py                   # 认证相关接口（登录、注册）
│   ├── student.py                # 学生端接口
│   ├── teacher.py                # 教师端接口
│   └── admin.py                  # 管理员端接口
├── db/                           # 数据库模块（数据层）
│   ├── __init__.py
│   └── db_connection.py          # 数据库连接配置（从环境变量读取）
├── database/                     # 数据库文件
│   ├── database_export.sql       # 数据库初始化 SQL 文件
│   ├── init_admin_user.sql       # 管理员账号初始化脚本
│   └── generate_admin_hash.py    # 管理员密码哈希生成工具
├── templates/                    # HTML 模板文件（表现层）
│   ├── index.html                # 登录页
│   ├── register_student.html     # 学生注册页
│   ├── register_teacher.html     # 教师注册页
│   ├── student/                  # 学生端页面
│   │   ├── dashboard.html        # 学生仪表盘（含 ECharts 图表）
│   │   ├── positions.html        # 岗位列表
│   │   ├── position-detail.html  # 岗位详情
│   │   ├── applications.html     # 我的申请
│   │   ├── application-detail.html # 申请详情
│   │   ├── profile.html          # 个人资料
│   │   ├── scholarships.html     # 奖学金查询
│   │   └── workload.html         # 工作量管理
│   ├── teacher/                  # 教师端页面
│   │   ├── dashboard.html        # 教师仪表盘（含 ECharts 图表）
│   │   ├── positions.html        # 岗位管理
│   │   ├── position-detail.html  # 岗位详情
│   │   ├── publish.html          # 发布岗位
│   │   ├── applications.html     # 申请审核
│   │   ├── application-detail.html # 申请详情
│   │   ├── workload-review.html  # 工作量审核
│   │   ├── workload-detail.html  # 工作量详情
│   │   ├── history.html          # 历史记录
│   │   └── profile.html          # 个人资料
│   └── admin/                    # 管理员端页面
│       ├── dashboard.html        # 管理员仪表盘（含 ECharts 图表）
│       ├── user-management.html  # 用户管理
│       ├── position-management.html # 岗位管理
│       ├── scholarship-management.html # 奖学金管理
│       └── system-config.html    # 系统配置
├── static/                       # 静态资源文件
│   ├── common.css                # 公共样式
│   ├── common.js                 # 公共脚本（含 API 调用工具）
│   ├── pku_logo.png              # 校徽图片
│   └── im_logo.jpg               # 信息管理系 Logo
├── uploads/                      # 文件上传目录
│   └── application/              # 申请附件存储
├── utils/                        # 工具函数模块（暂未使用）
├── .env                          # 环境变量配置文件（不提交到版本控制）
├── .env.example                  # 环境变量配置模板
├── .gitignore                    # Git 忽略文件配置
├── app.py                        # Flask 应用主入口
├── requirements.txt              # Python 依赖包列表
└── README.md                     # 项目说明文档
```

### 目录功能说明

- **`api/`**：业务层，包含所有 API 接口路由、业务逻辑和数据访问（原生 SQL），按角色分为学生、教师、管理员三个蓝图
- **`db/`**：数据层，数据库连接配置和管理（使用 PyMySQL，从环境变量读取配置）
- **`database/`**：数据库初始化 SQL 文件和辅助脚本
- **`templates/`**：表现层，HTML 模板，按角色组织子目录，包含 ECharts 数据可视化仪表盘
- **`static/`**：静态资源，CSS、JavaScript、图片等
- **`uploads/`**：用户上传的文件存储目录

---

## 4. 快速开始

### 4.1 环境准备

1. **安装 Python 3.7+**
2. **安装 MySQL 8.0+**（确保 MySQL 服务已启动）
3. **克隆或下载项目代码**

### 4.2 安装依赖

```bash
pip install -r requirements.txt
```

### 4.3 配置环境变量

1. **复制环境变量模板**：
   ```bash
   cp .env.example .env
   ```

2. **编辑 `.env` 文件**，填入实际配置：
   ```env
   # =====================
   # 数据库配置
   # =====================
   DB_HOST=127.0.0.1
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your_database_password  # ⚠️ 替换为你的 MySQL 密码
   DB_NAME=phd_scholarship_system
   DB_CHARSET=utf8mb4

   # =====================
   # JWT 配置
   # =====================
   JWT_SECRET_KEY=your-super-secret-jwt-key-change-this  # ⚠️ 生产环境必须更改
   JWT_ACCESS_TOKEN_EXPIRES=86400  # 令牌有效期（秒），默认 24 小时

   # =====================
   # Flask 配置
   # =====================
   SECRET_KEY=your-flask-secret-key-change-this  # ⚠️ 生产环境必须更改（开发环境可用 'dev'）
   FLASK_ENV=development
   ```

3. **生成安全的密钥**（推荐）：
   ```bash
   # 生成 JWT 密钥和 Flask 密钥
   python3 -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_urlsafe(32)); print('SECRET_KEY=' + secrets.token_urlsafe(32))"
   ```
   将生成的密钥填入 `.env` 文件。

### 4.4 初始化数据库

1. **创建数据库**：
   ```bash
   mysql -u root -p
   ```
   ```sql
   CREATE DATABASE IF NOT EXISTS phd_scholarship_system CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;
   ```

2. **导入数据库结构**：
   ```bash
   mysql -u root -p phd_scholarship_system < database/database_export.sql
   ```

3. **初始化管理员账号**：
   ```bash
   # 生成管理员密码哈希
   python3 database/generate_admin_hash.py Admin@123456
   ```
   
   将生成的 bcrypt 哈希值替换到 `database/init_admin_user.sql` 中的占位符，然后执行：
   ```bash
   mysql -u root -p phd_scholarship_system < database/init_admin_user.sql
   ```

   或者直接使用 MySQL 客户端执行脚本：
   ```sql
   USE phd_scholarship_system;
   SOURCE database/init_admin_user.sql;
   ```

### 4.5 启动应用

```bash
python app.py
```

应用将在 `http://127.0.0.1:5000` 启动。

### 4.6 访问系统

- **登录页**：`http://127.0.0.1:5000/`
- **测试账号**：
  - 学生：`B8888889` / `weitong2018`
  - 教师：`T009` / `weitong2018`
  - 管理员：`admin001` / `Admin@123456`

---

## 5. 主要功能

### 5.1 学生端功能

- **岗位申请**：浏览岗位、查看详情、提交申请、上传附件、取消申请
- **奖学金查询**：查看奖学金发放情况、导出奖学金数据
- **工作量管理**：提交工作量记录、查看工作量历史、工作量进度可视化
- **个人资料管理**：查看和更新个人信息
- **数据可视化仪表盘**：
  - 工作量进度条形图（已积累工作量/总工作量）
  - 工作量日历打卡表（按日期显示工作记录）

### 5.2 教师端功能

- **岗位发布**：创建岗位、发布/关闭岗位、管理岗位信息
- **申请审核**：查看申请列表、审核申请（通过/拒绝）、查看学生详情
- **工作量审核**：审核学生提交的工作量、评分、确认工作量
- **奖学金设置**：为学生设置奖学金金额
- **数据可视化仪表盘**：
  - 岗位申请热力图（按学年和岗位类型统计申请数量）
  - 奖学金分布饼图（按发放状态统计）
  - 工作量完成趋势折线图（最近 12 个月的工作量统计）

### 5.3 管理员端功能

- **用户管理**：查看用户列表、用户详情、激活/禁用用户、创建教师账号
- **岗位管理**：查看所有岗位、岗位详情、发布/关闭岗位
- **奖学金管理**：计算奖学金、手动设置奖学金、批量发布奖学金、导出奖学金数据
- **系统配置**：查看和更新系统配置参数
- **操作日志**：查看系统操作日志、导出日志
- **数据可视化仪表盘**：
  - 岗位申请热力图（全站数据统计）
  - 奖学金分布饼图（全站数据统计）
  - 工作量完成趋势折线图（全站数据统计）

---

## 6. API 接口说明

### 6.1 认证接口 (`/api/auth`)

| 方法 | URL | 功能说明 | 认证 |
|------|-----|----------|------|
| POST | `/api/auth/auth/login` | 用户登录（学生/教师/管理员） | 否 |

### 6.2 学生端接口 (`/api/student`)

| 方法 | URL | 功能说明 | 认证 |
|------|-----|----------|------|
| POST | `/api/student/auth/student/register` | 学生注册 | 否 |
| GET | `/api/student/profile` | 获取学生个人信息 | 是 |
| PUT | `/api/student/profile` | 更新学生个人信息 | 是 |
| GET | `/api/student/positions` | 获取岗位列表 | 是 |
| GET | `/api/student/positions/<position_id>` | 获取岗位详情 | 是 |
| POST | `/api/student/applications` | 提交岗位申请 | 是 |
| GET | `/api/student/applications` | 获取申请列表 | 是 |
| GET | `/api/student/applications/<application_id>` | 获取申请详情 | 是 |
| PUT | `/api/student/applications/<application_id>/cancel` | 取消申请 | 是 |
| GET | `/api/student/applications/overview` | 获取申请概览 | 是 |
| GET | `/api/student/logs/login` | 获取登录日志 | 是 |
| POST | `/api/student/workload` | 提交工作量 | 是 |
| GET | `/api/student/workload` | 获取工作量列表 | 是 |
| PUT | `/api/student/workload/<workload_id>` | 更新工作量 | 是 |
| GET | `/api/student/scholarships` | 获取奖学金列表 | 是 |
| GET | `/api/student/scholarships/<scholarship_id>` | 获取奖学金详情 | 是 |
| POST | `/api/student/scholarships/export` | 导出奖学金数据 | 是 |
| POST | `/api/student/upload` | 上传文件 | 是 |
| GET | `/api/student/dashboard/workload-progress` | 获取工作量进度数据（仪表盘） | 是 |
| GET | `/api/student/dashboard/work-calendar` | 获取工作量日历数据（仪表盘） | 是 |

### 6.3 教师端接口 (`/api/teacher`)

| 方法 | URL | 功能说明 | 认证 |
|------|-----|----------|------|
| POST | `/api/teacher/auth/teacher/register` | 教师注册 | 否 |
| GET | `/api/teacher/profile` | 获取教师个人信息 | 是 |
| PUT | `/api/teacher/profile` | 更新教师个人信息 | 是 |
| POST | `/api/teacher/positions` | 创建岗位 | 是 |
| GET | `/api/teacher/positions` | 获取岗位列表（本人发布） | 是 |
| PUT | `/api/teacher/positions/<position_id>` | 更新岗位信息 | 是 |
| POST | `/api/teacher/positions/<position_id>/publish` | 发布岗位 | 是 |
| POST | `/api/teacher/positions/<position_id>/close` | 关闭岗位 | 是 |
| GET | `/api/teacher/students/<student_id>/details` | 获取学生详情 | 是 |
| GET | `/api/teacher/applications` | 获取申请列表（本人岗位） | 是 |
| GET | `/api/teacher/applications/<application_id>` | 获取申请详情 | 是 |
| PUT | `/api/teacher/applications/batch-review` | 批量审核申请 | 是 |
| GET | `/api/teacher/workload` | 获取工作量列表（本人岗位） | 是 |
| PUT | `/api/teacher/workload/<workload_id>/review` | 审核工作量 | 是 |
| POST | `/api/teacher/scholarships/set` | 设置奖学金 | 是 |
| GET | `/api/teacher/dashboard/position-heatmap` | 获取岗位申请热力图数据 | 是 |
| GET | `/api/teacher/dashboard/scholarship-pie` | 获取奖学金分布饼图数据 | 是 |
| GET | `/api/teacher/dashboard/workload-trend` | 获取工作量趋势折线图数据 | 是 |

### 6.4 管理员端接口 (`/api/admin`)

| 方法 | URL | 功能说明 | 认证 |
|------|-----|----------|------|
| GET | `/api/admin/users` | 获取用户列表 | 是 |
| GET | `/api/admin/users/<user_id>` | 获取用户详情 | 是 |
| PUT | `/api/admin/users/<user_id>/status` | 更新用户状态 | 是 |
| POST | `/api/admin/teachers` | 创建教师账号 | 是 |
| GET | `/api/admin/positions` | 获取岗位列表（所有） | 是 |
| GET | `/api/admin/positions/<position_id>` | 获取岗位详情 | 是 |
| POST | `/api/admin/positions/<position_id>/publish` | 发布岗位 | 是 |
| PUT | `/api/admin/positions/<position_id>` | 更新岗位信息 | 是 |
| POST | `/api/admin/positions/<position_id>/close` | 关闭岗位 | 是 |
| GET | `/api/admin/scholarships` | 获取奖学金列表 | 是 |
| POST | `/api/admin/scholarships/calculate` | 计算奖学金 | 是 |
| PUT | `/api/admin/scholarships/manual` | 手动设置奖学金 | 是 |
| PUT | `/api/admin/scholarships/<scholarship_id>/publish` | 发布奖学金 | 是 |
| PUT | `/api/admin/scholarships/batch-publish` | 批量发布奖学金 | 是 |
| GET/POST | `/api/admin/scholarships/export` | 导出奖学金数据 | 是 |
| GET | `/api/admin/logs` | 获取操作日志 | 是 |
| GET | `/api/admin/logs/export` | 导出操作日志 | 是 |
| GET | `/api/admin/config` | 获取系统配置 | 是 |
| PUT | `/api/admin/config` | 更新系统配置 | 是 |
| GET | `/api/admin/dashboard/position-heatmap` | 获取岗位申请热力图数据（全站） | 是 |
| GET | `/api/admin/dashboard/scholarship-pie` | 获取奖学金分布饼图数据（全站） | 是 |
| GET | `/api/admin/dashboard/workload-trend` | 获取工作量趋势折线图数据（全站） | 是 |

**注意**：所有需要认证的接口均需在请求头中携带 JWT Token：
```
Authorization: Bearer <token>
```

---

## 7. 数据可视化功能

### 7.1 学生仪表盘

- **工作量进度条形图**：展示当前活跃岗位的已积累工作量与总工作量对比
- **工作量日历打卡表**：按月显示工作记录，点击日期可查看详情

### 7.2 教师仪表盘

- **岗位申请热力图**：按学年（X轴）和岗位类型（Y轴）统计申请数量
- **奖学金分布饼图**：按发放状态（待发放/已发放/发放失败）统计金额和百分比
- **工作量完成趋势折线图**：最近 12 个月的工作量完成情况（仅统计本人发布的岗位）

### 7.3 管理员仪表盘

- **岗位申请热力图**：全站数据统计（所有岗位）
- **奖学金分布饼图**：全站数据统计（所有奖学金）
- **工作量完成趋势折线图**：全站数据统计（所有岗位）

**技术实现**：
- 前端：ECharts 5.x（通过 CDN 引入）
- 后端：Flask API 提供 JSON 数据接口
- 数据源：MySQL 数据库直接查询

---

## 8. 安全配置

### 8.1 环境变量配置

本项目使用环境变量管理敏感配置信息，避免硬编码安全问题：

- **数据库密码**：从 `.env` 文件的 `DB_PASSWORD` 读取
- **JWT 密钥**：从 `.env` 文件的 `JWT_SECRET_KEY` 读取（**生产环境必须更改**）
- **Flask 密钥**：从 `.env` 文件的 `SECRET_KEY` 读取（**生产环境必须更改**）

### 8.2 管理员账号

管理员账号已从硬编码改为数据库存储：
- **用户名**：`admin001`
- **密码**：`Admin@123456`（存储在数据库中，使用 bcrypt 加密）
- **初始化**：运行 `database/init_admin_user.sql` 脚本创建管理员账号

### 8.3 密码加密

- 所有用户密码使用 **bcrypt** 算法加密存储
- 兼容旧数据中的 scrypt 格式（仅警告，建议迁移到 bcrypt）

### 8.4 安全建议

1. **生产环境**：
   - 使用强随机字符串作为 `JWT_SECRET_KEY` 和 `SECRET_KEY`
   - 定期更换密钥
   - 限制数据库访问权限
   - 使用 HTTPS 协议

2. **`.env` 文件**：
   - 已添加到 `.gitignore`，不会提交到版本控制
   - 使用 `.env.example` 作为配置模板

---

## 9. 数据库说明

### 9.1 数据库初始化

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

5. **初始化管理员账号**：
   ```bash
   # 生成管理员密码哈希
   python3 database/generate_admin_hash.py Admin@123456
   ```
   
   将生成的 bcrypt 哈希值替换到 `database/init_admin_user.sql` 中，然后执行：
   ```bash
   mysql -u root -p phd_scholarship_system < database/init_admin_user.sql
   ```

6. **验证导入**：
   ```sql
   SHOW TABLES;
   ```

### 9.2 数据库连接配置

#### 配置文件位置

数据库连接配置从环境变量读取，配置在 `.env` 文件中（详见 4.3 节）。

代码位置：`db/db_connection.py`

#### 配置要求

**⚠️ 重要**：运行项目前，必须在 `.env` 文件中配置数据库连接信息：

- **主机**：`DB_HOST`（默认：`127.0.0.1`）
- **端口**：`DB_PORT`（默认：`3306`）
- **用户名**：`DB_USER`（默认：`root`）
- **密码**：`DB_PASSWORD`（**必须设置**）
- **数据库名**：`DB_NAME`（默认：`phd_scholarship_system`）
- **字符集**：`DB_CHARSET`（默认：`utf8mb4`）

---

## 10. Web 入口说明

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

## 11. 常见问题

### 11.1 环境变量未设置

**错误**：`ValueError: ⚠️ JWT_SECRET_KEY 环境变量未设置`

**解决方案**：
- 确保 `.env` 文件存在于项目根目录
- 检查 `.env` 文件是否包含 `JWT_SECRET_KEY` 配置
- 确保已运行 `pip install python-dotenv`

### 11.2 数据库连接失败

**错误**：`获取连接失败: Access denied for user...`

**解决方案**：
- 检查 MySQL 服务是否启动
- 检查 `.env` 文件中的 `DB_USER` 和 `DB_PASSWORD` 是否正确
- 确认数据库 `phd_scholarship_system` 已创建
- 验证数据库用户权限

### 11.3 端口被占用

**错误**：`Address already in use`

**解决方案**：
- 修改 `app.py` 中的端口号
- 或关闭占用 5000 端口的进程：
  ```bash
  # macOS/Linux
  lsof -ti:5000 | xargs kill -9
  
  # Windows
  netstat -ano | findstr :5000
  taskkill /PID <PID> /F
  ```

### 11.4 管理员无法登录

**错误**：`用户名或密码错误`

**解决方案**：
- 检查数据库中是否存在 `admin001` 用户
- 检查密码哈希格式是否正确（应以 `$2b$` 开头）
- 运行 `database/init_admin_user.sql` 重新创建管理员账号

### 11.5 JWT Token 无效

**错误**：`无效的令牌` 或 `令牌已过期`

**解决方案**：
- 检查 Token 是否过期（默认 24 小时）
- 确认请求头格式正确：`Authorization: Bearer <token>`
- 检查 `JWT_SECRET_KEY` 是否更改（更改后需要重新登录）

### 11.6 文件上传失败

**错误**：`文件上传失败`

**解决方案**：
- 检查 `uploads/` 目录是否存在
- 确认目录有写权限：
  ```bash
  chmod -R 755 uploads/
  ```

### 11.7 依赖包安装失败

**错误**：`ModuleNotFoundError` 或 `ImportError`

**解决方案**：
- 确认所有依赖包已安装：`pip install -r requirements.txt`
- 检查 Python 版本（建议 3.7+）
- 使用虚拟环境隔离依赖：
  ```bash
  python3 -m venv venv
  source venv/bin/activate  # macOS/Linux
  # 或 venv\Scripts\activate  # Windows
  pip install -r requirements.txt
  ```

---

## 12. 项目信息

- **项目名称**：北京大学信息管理系博士生岗位奖学金管理系统
- **开发框架**：Python + Flask
- **数据库**：MySQL
- **运行环境**：本地开发环境
- **认证方式**：JWT (JSON Web Token)
- **配置管理**：环境变量（`.env` 文件）
- **数据可视化**：ECharts 5.x

---

## 13. 更新日志

### 2026-01-11

- ✅ 数据库密码改为环境变量配置
- ✅ JWT 密钥改为环境变量配置
- ✅ 管理员账号从硬编码改为数据库存储
- ✅ 添加 `python-dotenv` 依赖
- ✅ 创建 `.env.example` 配置模板
- ✅ 更新 `.gitignore` 忽略 `.env` 文件
- ✅ 添加数据可视化仪表盘功能（ECharts）
- ✅ 添加管理员账号初始化脚本
- ✅ 添加密码哈希生成工具

---

**最后更新**：2026年01月11日
