# utils/jwt_manager.py
import jwt
from datetime import datetime, timedelta
from flask import current_app

def generate_token(user_id, username, user_type):
    """生成JWT令牌"""
    payload = {
        'identity': str(user_id),  # 必须添加这个字段，Flask-JWT-Extended 要求
        'user_id': user_id,
        'username': username,
        'user_type': user_type,
        'exp': datetime.utcnow() + timedelta(hours=24),  # 24小时过期
        'iat': datetime.utcnow()
    }
    token = jwt.encode(
        payload,
        current_app.config['JWT_SECRET_KEY'],
        algorithm='HS256'
    )
    return token

def verify_token(token):
    """验证JWT令牌"""
    try:
        payload = jwt.decode(
            token,
            current_app.config['JWT_SECRET_KEY'],
            algorithms=['HS256']
        )
        return payload
    except jwt.ExpiredSignatureError:
        return None  # 令牌过期
    except jwt.InvalidTokenError:
        return None  # 无效令牌