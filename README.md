# DBS Group Work

## 项目说明
数据库课程小组作业，基于 Flask + MySQL/TiDB 的管理系统。

**大家务必熟悉git开发流程和命令，commit之前检查自己的代码能否跑通，是否有错误，commit时要加简短描述，告知他人你的改动**



## 文件说明：
_init_.py是python项目的包头文件（指示所在文件夹是一个包，可以为空）
```
GroupWork/
├── __init__.py               # 应用初始化配置，包含Flask实例及登录管理器设置
├── isrgrootx1.pem            # TiDB云数据库CA文件，用于提供连接云数据库权限
├── app.py                    # 主程序入口，配置数据库连接、注册蓝图、启动应用
├── api/                      # 接口模块，每个接口文件都应该在文件里创建蓝图，再在app.py注册对应的蓝图
│   ├── __init__.py           # 接口模块初始化
│   ├── job.py                # 岗位管理接口（创建、查询、更新、删除岗位）
│   ├── student.py            # 学生信息管理接口（增删改查学生数据）
│   ├── application.py        # 申请管理接口（提交申请、审核、撤销等）
│   ├── user.py               # 用户管理接口（注册、密码修改、个人信息查询）
│   ├── admin.py              # 管理员接口（预留）
│   ├── teacher.py            # 教师接口（预留）
│   ├── scholarship.py        # 奖学金/津贴统计接口（预留）
│   └── login.py              # 登录相关接口（隐含于用户认证逻辑）
├── db/                       # 数据库相关
│   ├── __init__.py           # 数据库模块初始化
│   ├── db_connection.py      # 数据库连接及基础操作函数
│   ├── models.py             # 数据模型定义（User等核心表结构）
│   └── procedures/           # 数据库存储过程
│       └── user_procedures.sql # 用户相关存储过程（登录验证、信息更新等）
├── utils/                    # 工具模块（用于写复用工具，给API引用）
│   ├── __init__.py           # 工具模块初始化
│   └── export.py             # 数据导出工具（支持xls和csv格式）
├── static/                   # 静态资源
│   ├── css/                  # 样式表
│   │   ├── styles.css        # 自定义样式
│   │   └── bootstrap.min.css # Bootstrap样式库
│   └── js/                   # JavaScript脚本
│       └── scripts.js        # 前端交互逻辑（表单提交、登录状态检查等）
└── templates/                # 网页模板
│   ├── base.html             # 基础模板（导航栏、页脚等公共部分）
│   └── home.html             # 首页模板
├── db_operator.ipynb         # 这是我（张诚）个人用来在vs code方便操作数据库的工具文件，不属于本项目主干
```
## 本项目依赖外部包（必需检查版本对应）
```
# 核心Web框架
flask==2.0.1  # Web应用框架
Flask-RESTX 1.3.2 #生成API说明/测试网址

# 数据库相关
flask-sqlalchemy==2.5.1  # Flask的SQLAlchemy扩展（ORM工具），映射数据库模型到业务对象
mysql-connector-python==8.0.26  # MySQL数据库连接器
pymysql==1.0.2  # MySQL的Python驱动（用于SQLAlchemy连接）

# 用户认证
flask-login==0.5.0  # 处理用户会话管理

# 数据处理与导出
pandas==1.3.3  # 数据处理库（用于export.py中的导出功能）
openpyxl==3.0.9  # 处理Excel文件（xls/xlsx格式）
csv==1.0  # CSV文件处理（Python标准库，可能无需额外安装）

# Web相关工具
werkzeug==2.0.1  # WSGI工具库（Flask依赖，提供密码哈希等功能）
jquery==3.7.1  # 前端JavaScript库（静态资源中引用）
bootstrap==4.5.3  # 前端UI框架（静态资源中引用）
```

## 运行方式
本地终端打开项目目录后
```bash
python app.py
```
