# db/db_connection.py
import pymysql
import logging
from flask_sqlalchemy import SQLAlchemy
from flask import current_app

# 创建全局的 db 实例（给Flask-SQLAlchemy用）
db = SQLAlchemy()

# 设置日志记录
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class DatabaseConnection:
    """本地MySQL数据库连接类"""

    def __init__(self, config=None):
        """初始化数据库连接"""
        self.config = config or self.get_local_config()

    @staticmethod
    def get_local_config():
        """获取本地开发配置"""
        return {
            'host': '127.0.0.1',
            'port': 3306,
            'user': 'root',  # ⚠️ 改为你的用户名
            'password': '526819wysycyA@',  # ⚠️ 改为你的密码
            'database': 'phd_scholarship_system',
            'charset': 'utf8mb4',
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
__all__ = ['db', 'db_connection', 'DatabaseConnection', 'get_db_connection']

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