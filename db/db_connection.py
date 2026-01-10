# db/db_connection.py
import pymysql
import logging
import os
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

# 加载环境变量（从 .env 文件）
load_dotenv()

# 创建全局的 db 实例（给Flask-SQLAlchemy用）
db = SQLAlchemy()  #本项目目前没有使用orm框架，暂时这个没有被使用

# 设置日志记录
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class DatabaseConnection:
    """本地MySQL数据库连接类"""

    def __init__(self, config=None):
        """初始化数据库连接"""
        self.config = config or self.get_local_config()

    @staticmethod
    def get_local_config():
        """
        获取数据库配置（从环境变量读取）
        如果环境变量未设置，使用默认值（仅用于开发测试）
        """
        db_password = os.getenv('DB_PASSWORD')
        if not db_password:
            logging.warning('⚠️ DB_PASSWORD 环境变量未设置，请确保在 .env 文件中配置数据库密码')
        
        return {
            'host': os.getenv('DB_HOST', '127.0.0.1'),
            'port': int(os.getenv('DB_PORT', 3306)),
            'user': os.getenv('DB_USER', 'root'),
            'password': db_password or '',  # 从环境变量读取，可以为空（用于无密码的MySQL）
            'database': os.getenv('DB_NAME', 'phd_scholarship_system'),
            'charset': os.getenv('DB_CHARSET', 'utf8mb4'),
            'cursorclass': pymysql.cursors.DictCursor,
            'autocommit': False,  # 手动控制事务
        }

    def get_connection(self):
        """获取数据库连接"""
        try:
            connection = pymysql.connect(**self.config)
            logging.info(f"数据库连接成功: {self.config['host']}:{self.config['port']}")
            return connection
        except Exception as e:
            logging.error(f"获取连接失败: {e}")
            raise

    def execute_query(self, query, params=None, commit=False):
        """执行SQL查询"""
        connection = self.get_connection()
        cursor = None
        try:
            cursor = connection.cursor()
            cursor.execute(query, params)
            if commit:
                connection.commit()
                logging.info(f"执行成功（已提交）: {query[:50]}...")
            else:
                result = cursor.fetchall() if cursor.description else None
                logging.info(f"查询成功: {query[:50]}...")
                return result
        except Exception as e:
            logging.error(f"执行查询失败: {e}")
            if commit:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            connection.close()

    def test_connection(self):
        """测试数据库连接"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT 1 as test")
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            logging.info("✅ 数据库连接测试成功")
            return True
        except Exception as e:
            logging.error(f"❌ 数据库连接测试失败: {e}")
            return False


# 创建一个全局的数据库连接实例
db_connection = DatabaseConnection()


def get_db_connection():
    """获取原始pymysql连接（兼容旧代码）"""
    config = DatabaseConnection.get_local_config()
    try:
        connection = pymysql.connect(**config)
        return connection
    except Exception as e:
        logging.error(f"获取连接失败: {e}")
        raise
def get_db_dict_cursor():
    """
    获取返回字典格式的数据库游标
    """
    conn = get_db_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    return conn, cursor


# 导出需要的对象
__all__ = [ 'get_db_connection', 'get_db_dict_cursor']

# 如果直接运行，测试连接
if __name__ == "__main__":
    print("测试数据库连接...")
    if db_connection.test_connection():
        print("✅ 数据库连接正常")
    else:
        print("❌ 数据库连接失败")
        print("\n请检查:")
        print("1. MySQL服务是否启动")
        print("2. 用户名密码是否正确")
        print("3. 数据库是否存在")
        print("\n配置信息:")
        config = db_connection.get_local_config()
        for key in ['host', 'port', 'user', 'database']:
            print(f"  {key}: {config[key]}")