# test_final.py - 保存为这个文件名
import requests
import json
import sys

# 测试配置
BASE_URL = "http://localhost:5000"


def print_response(response, test_name):
    """打印响应信息"""
    print(f"\n{'=' * 60}")
    print(f"测试: {test_name}")
    print(f"状态码: {response.status_code}")

    try:
        json_data = response.json()
        print("响应内容:")
        print(json.dumps(json_data, indent=2, ensure_ascii=False))
        return json_data
    except json.JSONDecodeError:
        print(f"响应内容（非JSON）:")
        print(response.text[:500])
        return {"text": response.text, "status_code": response.status_code}

    print('=' * 60)


def main():
    """主测试函数"""
    print("🚀 开始测试个人资料接口")
    print(f"测试服务器: {BASE_URL}")

    # 1. 测试服务器状态
    print("\n🧪 测试服务器状态")
    try:
        response = requests.get(f"{BASE_URL}/", timeout=5)
        result = print_response(response, "服务器状态")
        if response.status_code == 200:
            print("✅ 服务器正常运行")
        else:
            print(f"⚠️  服务器状态: {response.status_code}")
    except Exception as e:
        print(f"❌ 无法连接到服务器: {e}")
        print("请先启动Flask应用: python app.py")
        return

    # 2. 测试注册
    print("\n🧪 测试注册")
    register_data = {
        "student_id": "B1234599",
        "username": "test_user_999",
        "password": "Test123456",
        "name": "测试用户999",
        "email": "test999@example.com",
        "phone": "13800138999",
        "enrollment_year": 2024,
        "major": "计算机科学",
        "gender": "M"
    }

    try:
        response = requests.post(
            f"{BASE_URL}/api/student/auth/student/register",
            json=register_data,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        result = print_response(response, "注册测试")

        if response.status_code == 201:
            print("✅ 注册成功")
        else:
            print(f"⚠️  注册返回: {response.status_code}")
            # 如果是409冲突，用户已存在，继续测试登录
    except Exception as e:
        print(f"❌ 注册失败: {e}")

    # 3. 测试登录 - 尝试多个可能的登录路径
    print("\n🧪 测试登录")
    login_data = {
        "username": "test_user_999",
        "password": "Test123456"
    }

    # 尝试不同的登录路径
    login_paths = [
        "/api/student/auth/login",  # 学生专用登录
        "/api/auth/login",  # 通用登录
        "/auth/login",  # 根路径登录
        "/login"  # 简单路径
    ]

    token = None
    for path in login_paths:
        try:
            print(f"尝试登录路径: {path}")
            response = requests.post(
                f"{BASE_URL}{path}",
                json=login_data,
                headers={"Content-Type": "application/json"},
                timeout=10
            )

            if response.status_code != 404:
                result = print_response(response, f"登录测试 - {path}")

                if response.status_code == 200:
                    json_data = response.json()
                    if json_data.get("success") and json_data.get("data", {}).get("access_token"):
                        token = json_data["data"]["access_token"]
                        print(f"✅ 登录成功，获取到Token")
                        break
                else:
                    print(f"⚠️  路径 {path} 返回: {response.status_code}")
            else:
                print(f"⚠️  路径 {path} 不存在 (404)")

        except Exception as e:
            print(f"❌ 路径 {path} 请求失败: {e}")

    if not token:
        print("\n❌ 所有登录路径都失败，无法获取Token")
        print("请检查:")
        print("1. 登录接口是否正确实现")
        print("2. 登录接口路径是什么")
        print("3. 查看Flask应用的日志")
        return

    # 4. 测试获取个人资料
    print("\n🧪 测试获取个人资料")
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(
            f"{BASE_URL}/api/student/profile",
            headers=headers,
            timeout=10
        )
        result = print_response(response, "个人资料测试")

        if response.status_code == 200:
            print("✅ 个人资料接口正常")
        else:
            print(f"⚠️  个人资料接口返回: {response.status_code}")
    except Exception as e:
        print(f"❌ 个人资料请求失败: {e}")

    # 5. 测试异常情况
    print("\n🧪 测试无效Token")
    bad_headers = {
        "Authorization": "Bearer invalid_token_123",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(
            f"{BASE_URL}/api/student/profile",
            headers=bad_headers,
            timeout=10
        )
        result = print_response(response, "无效Token测试")
    except Exception as e:
        print(f"❌ 无效Token请求失败: {e}")

    print("\n🧪 测试没有Token")
    try:
        response = requests.get(
            f"{BASE_URL}/api/student/profile",
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        result = print_response(response, "无Token测试")
    except Exception as e:
        print(f"❌ 无Token请求失败: {e}")

    print("\n🎉 测试完成！")


if __name__ == "__main__":
    main()