# db/db_connection.py
import pymysql
from pymysql import cursors
import logging
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()  # ORM 要用的 db 实例

# 设置日志记录
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class DatabaseConnection:
    def __init__(self, host, user, password, database, pool_size=5):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.pool_size = pool_size
        self.pool = []

    def get_connection(self):
        """获取数据库连接（简单版本，没有真正的连接池）"""
        try:
            connection = pymysql.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
            return connection
        except Exception as e:
            logging.error(f"获取连接失败: {e}")
            raise

    @staticmethod
    def is_connection_valid(connection):
        """检查数据库连接是否仍然有效"""
        try:
            connection.ping(reconnect=True)
            return True
        except:
            return False

    def execute_query(self, query, params=None, commit=False):
        connection = self.get_connection()
        cursor = None
        try:
            cursor = connection.cursor()
            cursor.execute(query, params)
            if commit:
                connection.commit()
            else:
                result = cursor.fetchall() if cursor.description else None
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

    def insert_record(self, table_name, columns, values):
        placeholders = ', '.join(['%s'] * len(columns))
        columns_str = ', '.join(columns)
        query = f"INSERT INTO {table_name} ({columns_str}) VALUES ({placeholders})"
        params = tuple(values)
        self.execute_query(query, params, commit=True)

    def update_record(self, table_name, set_values, where_condition):
        set_clause = ', '.join([f"{key} = %s" for key in set_values.keys()])
        query = f"UPDATE {table_name} SET {set_clause} WHERE {where_condition}"
        params = list(set_values.values())
        self.execute_query(query, params, commit=True)

    def delete_record(self, table_name, where_condition):
        query = f"DELETE FROM {table_name} WHERE {where_condition}"
        self.execute_query(query, commit=True)

    def fetch_all(self, table_name, fields, condition):
        fields_str = ', '.join(fields)
        query = f"SELECT {fields_str} FROM {table_name} WHERE {condition}"
        return self.execute_query(query)

    def fetch_one(self, table_name, fields, condition):
        fields_str = ', '.join(fields)
        query = f"SELECT {fields_str} FROM {table_name} WHERE {condition} LIMIT 1"
        results = self.execute_query(query)
        return results[0] if results else None


def create_db_connection():
    config = {
        'host': 'gateway01.us-east-1.prod.aws.tidbcloud.com',
        'user': '398y3w4cZsCUvVU.root',
        'password': 'qDV1P6NFJKfDLVAl',
        'database': 'phd_scholarship_system'
    }
    return DatabaseConnection(**config)


def close_connections():
    pass