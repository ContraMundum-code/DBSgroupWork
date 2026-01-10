#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成管理员密码哈希的辅助脚本
用于生成 'Admin@123456' 的 bcrypt 哈希值，以便插入到数据库中
"""

import bcrypt
import sys

def generate_password_hash(password):
    """生成 bcrypt 密码哈希"""
    # 生成 bcrypt 哈希
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    return password_hash.decode('utf-8')

def main():
    # 默认管理员密码
    admin_password = 'Admin@123456'
    
    if len(sys.argv) > 1:
        admin_password = sys.argv[1]
    
    print("=" * 60)
    print("生成管理员密码哈希")
    print("=" * 60)
    print(f"密码: {admin_password}")
    
    try:
        hash_value = generate_password_hash(admin_password)
        print(f"\n生成的 bcrypt 哈希值:")
        print(hash_value)
        print("\n" + "=" * 60)
        print("SQL 插入语句:")
        print("=" * 60)
        print(f"""
INSERT INTO `user` (`username`, `password_hash`, `user_type`, `email`, `phone`, `active`, `created_at`)
VALUES ('admin001', '{hash_value}', 'admin', 'admin001@university.edu.cn', '13800000001', 1, NOW())
ON DUPLICATE KEY UPDATE 
    password_hash = '{hash_value}',
    user_type = 'admin',
    active = 1;
        """)
        print("=" * 60)
        return hash_value
    except Exception as e:
        print(f"❌ 生成哈希失败: {e}")
        print("\n请确保已安装 bcrypt 模块:")
        print("  pip install python-bcrypt")
        sys.exit(1)

if __name__ == '__main__':
    main()
