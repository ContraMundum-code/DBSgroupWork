# GroupWork/db/db_connection.py
#本项目数据库连接实际使用SQLAlchemy+pymysql

import logging
import mysql.connector #实际没有使用
from mysql.connector import Error, pooling #实际没有使用
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()  # ORM 要用的 db 实例


# 设置日志记录
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class DatabaseConnection:
    def __init__(self, pool_name, host, user, password, database, pool_size=5):
        self.pool = None
        self.connect(pool_name, host, user, password, database, pool_size)

    def connect(self, pool_name, host, user, password, database, pool_size):
        try:
            self.pool = pooling.MySQLConnectionPool(
                pool_name=pool_name,
                pool_size=pool_size,
                host=host,
                user=user,
                password=password,
                database=database
            )
            logging.info("MySQL连接池创建成功")
        except Error as e:
            logging.error(f"连接池创建失败: {e}")
            raise #抛出异常

    def get_connection(self):
        try:
            return self.pool.get_connection()#pooling.MySQLConnectionPool内置方法
        except Error as e:
            logging.error(f"获取连接失败: {e}")
            raise

    @staticmethod
    def is_connection_valid(connection):
        """
        检查数据库连接是否仍然有效。
        """
        try:
            return connection.is_connected()
        except Error:
            return False

    @staticmethod
    def reconnect_if_needed(connection):
        """
        如果连接无效，则尝试重新连接。
        """
        if not DatabaseConnection.is_connection_valid(connection):
            logging.info("连接无效，尝试重新连接...")
            connection.reconnect(attempts=3, delay=2)  # 尝试重连3次，每次延迟2秒

    def execute_query(self, query, params=None, commit=False):

        connection = self.get_connection()
        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)#以字典形式返回结果
            cursor.execute(query, params)
            if commit:
                connection.commit()
            else:
                result = cursor.fetchall() if cursor.with_rows else None#有行则全部返回
                return result
        except Error as e:
            logging.error(f"执行查询失败: {e}")
            if commit:
                connection.rollback()  # 回滚事务
            raise
        finally:
            if cursor:
                cursor.close()
            connection.close() #关闭连接，归还连接池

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
        'pool_name': "our_pool",
        'host': 'gateway01.us-east-1.prod.aws.tidbcloud.com',
        'user': '398y3w4cZsCUvVU.root',
        'password': 'qDV1P6NFJKfDLVAl',
        'database': 'phd_scholarship_system'
    }
    return DatabaseConnection(**config) # **config 表示解包：把字典里的键值对展开成关键字参数



def close_connections():
    # 在这个版本中，每个连接都是从连接池获取并在使用后立即关闭，因此这里不需要显式地关闭所有连接。
    pass