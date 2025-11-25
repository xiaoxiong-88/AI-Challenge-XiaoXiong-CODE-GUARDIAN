#!/usr/bin/env python3
"""
知识库数据准备脚本
为AI Code Review系统准备向量数据库知识库
"""

import json
import os
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def create_security_knowledge_base():
    """创建安全漏洞知识库"""
    security_knowledge = [
        {
            "id": "security-001",
            "type": "security_vulnerability",
            "title": "SQL注入漏洞",
            "description": "当用户输入直接拼接到SQL查询中时可能导致SQL注入，攻击者可以执行恶意SQL语句",
            "language": ["python", "java", "php", "javascript"],
            "severity": "high",
            "patterns": [
                "SELECT.*\\+.*\\{",
                "query.*\\+.*'",
                "execute.*\\+.*query",
                "f\"SELECT.*\\+.*\\{.*\\}\""
            ],
            "remediation": "使用参数化查询或ORM框架，避免字符串拼接",
            "examples": [
                "def get_user(id):\n    query = f\"SELECT * FROM users WHERE id = {id}\"\n    return execute_query(query)",
                "def authenticate(username, password):\n    sql = \"SELECT * FROM users WHERE username = '\" + username + \"' AND password = '\" + password + \"'\"\n    cursor.execute(sql)"
            ]
        },
        {
            "id": "security-002", 
            "type": "security_vulnerability",
            "title": "硬编码敏感信息",
            "description": "在代码中直接硬编码数据库凭据、API密钥等敏感信息，可能导致信息泄露",
            "language": ["python", "java", "javascript", "go"],
            "severity": "high",
            "patterns": [
                "password.*=.*[\"'].*[\"']",
                "api_key.*=.*[\"'].*[\"']",
                "secret.*=.*[\"'].*[\"']",
                "token.*=.*[\"'].*[\"']"
            ],
            "remediation": "使用环境变量或配置文件管理敏感信息，确保配置文件不被提交到版本控制",
            "examples": [
                "DB_PASSWORD = \"hardcoded_password_123\"",
                "API_KEY = \"sk-1234567890abcdef\"",
                "SECRET_KEY = \"super_secret_key_here\""
            ]
        },
        {
            "id": "security-003",
            "type": "security_vulnerability", 
            "title": "XSS跨站脚本攻击",
            "description": "未对用户输入进行适当的HTML转义，可能导致跨站脚本攻击",
            "language": ["python", "javascript", "php", "java"],
            "severity": "high",
            "patterns": [
                "innerHTML.*=.*\\+",
                "outerHTML.*=.*\\+",
                "return.*f\"<.*>.*\\+.*</.*>\"",
                "response\\.write.*\\+.*"
            ],
            "remediation": "对用户输入进行HTML转义或使用安全的模板引擎",
            "examples": [
                "def render_comment(comment):\n    return f\"<div>{comment}</div>\"",
                "def display_user_input(input_text):\n    return f\"<span>{input_text}</span>\""
            ]
        },
        {
            "id": "security-004",
            "type": "security_vulnerability",
            "title": "反序列化漏洞",
            "description": "使用不安全的反序列化方法可能导致远程代码执行",
            "language": ["python", "java", "csharp"],
            "severity": "high", 
            "patterns": [
                "pickle\\.loads",
                "marshal\\.loads",
                "yaml\\.load.*without.*SafeLoader",
                "json\\.loads.*user.*input"
            ],
            "remediation": "使用安全的序列化格式，避免pickle和marshal处理不受信任的数据",
            "examples": [
                "data = pickle.loads(user_input)",
                "obj = yaml.load(untrusted_data)",
                "result = marshal.loads(malicious_data)"
            ]
        },
        {
            "id": "security-005",
            "type": "security_vulnerability",
            "title": "路径遍历漏洞",
            "description": "未验证用户输入的文件路径，可能导致访问系统任意文件",
            "language": ["python", "java", "php", "nodejs"],
            "severity": "medium",
            "patterns": [
                "open.*\\+.*\\.\\.\\/",
                "os\\.path\\.join.*user.*input",
                "read.*\\+.*\\.\\.",
                "filepath.*=.*\\.\\."
            ],
            "remediation": "验证和规范化文件路径，限制访问目录范围",
            "examples": [
                "def read_file(filename):\n    with open(f\"../data/{filename}\") as f:\n        return f.read()",
                "def get_config(path):\n    return open(path).read()"
            ]
        }
    ]
    return security_knowledge

def create_code_quality_knowledge_base():
    """创建代码质量知识库"""
    quality_knowledge = [
        {
            "id": "quality-001",
            "type": "code_quality",
            "title": "DRY原则违反",
            "description": "代码重复违反了Don't Repeat Yourself原则，增加维护成本",
            "category": "maintainability",
            "severity": "medium",
            "patterns": [
                "def.*\\(.*\\):.*return.*",
                "def.*\\(.*\\):.*return.*"
            ],
            "refactoring": "提取公共函数或使用装饰器模式",
            "examples": [
                "def validate_email(email):\n    if '@' not in email:\n        return False\n    return True",
                "def validate_phone(phone):\n    if '@' not in phone:\n        return False\n    return True"
            ]
        },
        {
            "id": "quality-002",
            "type": "code_quality",
            "title": "未使用的导入",
            "description": "导入但未使用的模块或函数，影响代码清洁度",
            "category": "cleanliness",
            "severity": "low",
            "patterns": [
                "import.*math",
                "from.*os.*import.*path",
                "import.*re",
                "from.*datetime.*import.*date"
            ],
            "refactoring": "移除未使用的导入语句",
            "examples": [
                "import math\n\ndef calculate_sum(a, b):\n    return a + b",
                "from os import path\n\ndef get_filename():\n    return \"test.txt\""
            ]
        },
        {
            "id": "quality-003",
            "type": "code_quality",
            "title": "函数过长",
            "description": "单个函数承担过多职责，影响可读性和维护性",
            "category": "maintainability",
            "severity": "medium",
            "patterns": [
                "def.*\\(.*\\):.*\\n.*\\n.*\\n.*\\n.*\\n.*\\n.*\\n.*\\n.*\\n",
                "def.*\\(.*\\):.*return.*if.*else.*if.*else"
            ],
            "refactoring": "将长函数拆分为多个小函数，每个函数专注单一职责",
            "examples": [
                "def process_user_data(user):\n    # 验证用户输入\n    # 处理业务逻辑\n    # 更新数据库\n    # 发送通知\n    # 记录日志"
            ]
        },
        {
            "id": "quality-004",
            "type": "code_quality", 
            "title": "魔法数字",
            "description": "代码中使用未解释的数字常量，影响可读性",
            "category": "readability",
            "severity": "low",
            "patterns": [
                "\\b\\d+\\b.*\\*.*\\b\\d+\\b",
                "range\\(\\d+\\)",
                "if.*x.*>.*\\d+.*:"
            ],
            "refactoring": "使用命名常量替代魔法数字",
            "examples": [
                "if age > 18:\n    print(\"adult\")",
                "for i in range(100):\n    process_item(i)",
                "timeout = 30"
            ]
        },
        {
            "id": "quality-005",
            "type": "code_quality",
            "title": "重复代码块",
            "description": "相同的代码逻辑在多处重复，违反DRY原则",
            "category": "maintainability", 
            "severity": "medium",
            "patterns": [
                "if.*condition.*:.*return.*result",
                "if.*condition.*:.*return.*result"
            ],
            "refactoring": "提取公共逻辑到独立函数",
            "examples": [
                "def validate_email(email):\n    if '@' in email:\n        return True\n    return False\n\ndef validate_phone(phone):\n    if '@' in phone:\n        return True\n    return False"
            ]
        }
    ]
    return quality_knowledge

def create_performance_knowledge_base():
    """创建性能优化知识库"""
    performance_knowledge = [
        {
            "id": "performance-001",
            "type": "performance",
            "title": "O(n²)算法复杂度",
            "description": "嵌套循环导致算法复杂度过高，影响大数据量性能",
            "category": "algorithm_efficiency",
            "severity": "medium",
            "patterns": [
                "for.*in.*:",
                "  for.*in.*:",
                "    if.*\\[.*\\].*\\[.*\\]"
            ],
            "optimization": "使用更高效的算法或数据结构",
            "examples": [
                "def bubble_sort(arr):\n    n = len(arr)\n    for i in range(n):\n        for j in range(0, n-i-1):\n            if arr[j] > arr[j+1]:\n                arr[j], arr[j+1] = arr[j+1], arr[j]\n    return arr"
            ]
        },
        {
            "id": "performance-002",
            "type": "performance",
            "title": "数据库N+1查询",
            "description": "在循环中执行数据库查询，导致性能问题",
            "category": "database_efficiency",
            "severity": "high",
            "patterns": [
                "for.*in.*:",
                "  .*\\.(query|execute|select|update|insert)",
                "cursor\\.execute.*for.*in"
            ],
            "optimization": "使用批量查询或预加载相关数据",
            "examples": [
                "for user in users:\n    orders = db.execute(f\"SELECT * FROM orders WHERE user_id = {user.id}\")",
                "for item in items:\n    result = db.query(Item).filter(Item.id == item.id).first()"
            ]
        },
        {
            "id": "performance-003",
            "type": "performance",
            "title": "内存泄漏风险",
            "description": "未正确关闭资源或清理内存，可能导致内存泄漏",
            "category": "memory_management",
            "severity": "high",
            "patterns": [
                "open\\(.*\\).*without.*close",
                "connect\\(.*\\).*without.*close",
                "cursor\\.execute.*without.*close"
            ],
            "optimization": "使用with语句或确保资源正确释放",
            "examples": [
                "f = open(\"file.txt\")\ncontent = f.read()\n# 未关闭文件",
                "conn = database.connect()\nresult = conn.query(\"SELECT * FROM table\")\n# 未关闭连接"
            ]
        },
        {
            "id": "performance-004",
            "type": "performance",
            "title": "字符串拼接效率低",
            "description": "在循环中使用字符串拼接，影响性能",
            "category": "string_efficiency",
            "severity": "low",
            "patterns": [
                "for.*in.*:",
                "  .*\\+.*\\+",
                "result.*=.*\"\".*\\+.*\\+"
            ],
            "optimization": "使用列表和join方法或字符串构建器",
            "examples": [
                "result = \"\"\nfor item in items:\n    result += item.name + \", \""
            ]
        },
        {
            "id": "performance-005",
            "type": "performance",
            "title": "不必要的同步操作",
            "description": "在可以异步操作的地方使用同步操作，影响并发性能",
            "category": "concurrency",
            "severity": "medium",
            "patterns": [
                "requests\\.get",
                "urllib\\.request",
                "time\\.sleep.*in.*loop"
            ],
            "optimization": "使用异步库如aiohttp、asyncio",
            "examples": [
                "def fetch_data(urls):\n    results = []\n    for url in urls:\n        response = requests.get(url)\n        results.append(response.json())\n    return results"
            ]
        }
    ]
    return performance_knowledge

def create_business_logic_knowledge_base():
    """创建业务逻辑知识库"""
    business_knowledge = [
        {
            "id": "business-001",
            "type": "business_logic",
            "title": "空值处理逻辑",
            "description": "未正确处理空值或边界条件，可能导致运行时错误",
            "domain": "web_application",
            "severity": "high",
            "patterns": [
                "if.*==.*None",
                "if.*len.*==.*0",
                "return.*\\.get\\(",
                "dict\\[.*\\].*without.*check"
            ],
            "validation": "添加适当的空值检查和默认值处理",
            "examples": [
                "def get_user_name(user):\n    return user['name']",
                "def process_data(data):\n    if data == None:\n        return \"default\"",
                "def calculate_total(items):\n    return sum(items)"
            ]
        },
        {
            "id": "business-002",
            "type": "business_logic",
            "title": "边界条件处理不完整",
            "description": "未考虑输入数据的边界情况，可能导致意外行为",
            "domain": "data_processing",
            "severity": "medium",
            "patterns": [
                "if.*>.*0.*:",
                "if.*<.*0.*:",
                "range\\(\\d+\\)"
            ],
            "validation": "添加边界条件检查和异常处理",
            "examples": [
                "def calculate_average(numbers):\n    return sum(numbers) / len(numbers)",
                "def get_element(items, index):\n    return items[index]",
                "def divide(a, b):\n    return a / b"
            ]
        },
        {
            "id": "business-003",
            "type": "business_logic",
            "title": "数据验证不充分",
            "description": "对输入数据的验证不够严格，可能导致数据完整性问题",
            "domain": "input_validation",
            "severity": "medium",
            "patterns": [
                "def.*\\(.*\\):.*pass",
                "if.*type.*==.*:",
                "assert.*without.*message"
            ],
            "validation": "添加全面的数据验证和类型检查",
            "examples": [
                "def process_user(user):\n    # 没有验证user对象的结构",
                "def save_data(data):\n    # 没有验证data的完整性",
                "def update_config(config):\n    # 没有验证config的格式"
            ]
        },
        {
            "id": "business-004",
            "type": "business_logic",
            "title": "业务规则不一致",
            "description": "代码实现与业务需求描述不一致，可能导致功能错误",
            "domain": "business_rules",
            "severity": "high",
            "patterns": [
                "TODO.*implement",
                "FIXME.*logic",
                "HACK.*temporary"
            ],
            "validation": "确保代码实现与业务需求文档一致",
            "examples": [
                "def calculate_discount(price):\n    # TODO: 实现折扣逻辑\n    return price",
                "# FIXME: 临时解决方案，需要重新设计",
                "# HACK: 快速修复，后续需要重构"
            ]
        },
        {
            "id": "business-005",
            "type": "business_logic",
            "title": "异常处理不当",
            "description": "异常处理过于宽泛或不恰当，可能掩盖真实问题",
            "domain": "error_handling",
            "severity": "medium",
            "patterns": [
                "except.*:",
                "  pass",
                "except.*Exception",
                "raise.*Exception"
            ],
            "validation": "使用具体的异常类型和适当的错误处理",
            "examples": [
                "try:\n    result = dangerous_operation()\nexcept:\n    pass",
                "try:\n    process_data()\nexcept Exception:\n    return \"error\"",
                "def validate_input(data):\n    if not data:\n        raise Exception(\"Invalid data\")"
            ]
        }
    ]
    return business_knowledge

def save_knowledge_base():
    """保存知识库到JSON文件"""
    # 创建数据目录
    os.makedirs("data", exist_ok=True)
    
    # 生成各类知识库
    security_kb = create_security_knowledge_base()
    quality_kb = create_code_quality_knowledge_base() 
    performance_kb = create_performance_knowledge_base()
    business_kb = create_business_logic_knowledge_base()
    
    # 合并所有知识库
    all_knowledge = security_kb + quality_kb + performance_kb + business_kb
    
    # 保存到文件
    knowledge_file = "data/knowledge_base.json"
    with open(knowledge_file, 'w', encoding='utf-8') as f:
        json.dump(all_knowledge, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 知识库已保存到: {knowledge_file}")
    print(f"📊 总计知识条目: {len(all_knowledge)}")
    print(f"🔒 安全漏洞: {len(security_kb)}")
    print(f"📝 代码质量: {len(quality_kb)}")
    print(f"⚡ 性能优化: {len(performance_kb)}")
    print(f"💼 业务逻辑: {len(business_kb)}")
    
    return all_knowledge

if __name__ == "__main__":
    save_knowledge_base()