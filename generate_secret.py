# generate_secret.py
import secrets

# 生成64字符的随机密钥
secret_key = secrets.token_hex(32)
print(f"生成的JWT密钥: {secret_key}")
print("\n复制上面的密钥到 app.py 的 JWT_SECRET_KEY 配置中")