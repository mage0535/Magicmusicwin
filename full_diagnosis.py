#!/usr/bin/env python3
"""完整诊断 AI 服务配置问题"""

import sys
from PyQt6.QtWidgets import QApplication, QPushButton
from db.database import DatabaseManager
from ui.admin.api_config import APIConfigDialog

print("=" * 60)
print("AI 服务配置完整诊断")
print("=" * 60)

app = QApplication(sys.argv)
db = DatabaseManager()

# 步骤 1: 检查数据库连接和表
print("\n[步骤 1] 检查数据库...")
print(f"    数据库路径：{db._db_path}")
print(f"    数据库存在：{db._db_path.exists()}")

with db.get_connection() as conn:
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='api_providers'"
    )
    result = cursor.fetchone()
    if result:
        print(f"    api_providers 表：存在")
    else:
        print(f"    api_providers 表：不存在！")

# 步骤 2: 检查当前数据
print("\n[步骤 2] 检查当前数据...")
providers = db.get_api_providers(enabled_only=False)
print(f"    数据库中有 {len(providers)} 个服务商")
for p in providers:
    print(f"      - {p['name']} ({p['provider_type']})")

# 步骤 3: 创建对话框并检查
print("\n[步骤 3] 创建对话框...")
dialog = APIConfigDialog(db)
print(f"    对话框创建：成功")
print(f"    db_manager: {dialog.db_manager is not None}")
print(f"    表格初始行数：{dialog.table.rowCount()}")

# 步骤 4: 模拟添加服务商
print("\n[步骤 4] 模拟添加服务商...")
test_name = f"DiagTest_{len(providers)}"
dialog.name_edit.setText(test_name)
dialog.type_combo.setCurrentText("LLM - 文字生成")
dialog.url_edit.setText("https://diag.test.com/v1")
dialog.model_edit.setText("diag-model")
dialog.key_edit.setText("diag-key-123")

# 找到添加按钮
buttons = dialog.findChildren(QPushButton)
add_btn = None
for btn in buttons:
    if "添加" in btn.text():
        add_btn = btn
        break

if add_btn:
    print(f"    找到添加按钮：{add_btn.text()}")
    print(f"    点击前表格行数：{dialog.table.rowCount()}")
    print(f"    点击前数据库记录：{len(db.get_api_providers())}")

    # 点击按钮
    add_btn.click()

    print(f"    点击后表格行数：{dialog.table.rowCount()}")
    providers_after = db.get_api_providers(enabled_only=False)
    print(f"    点击后数据库记录：{len(providers_after)}")

    # 检查新记录
    found = False
    for p in providers_after:
        if test_name in p["name"]:
            found = True
            print(f"    [OK] 在数据库中找到新记录:")
            print(f"        名称：{p['name']}")
            print(f"        类型：{p['provider_type']}")
            print(f"        URL: {p['config'].get('api_url', 'N/A')}")
            print(f"        模型：{p['config'].get('model', 'N/A')}")
            print(f"        启用：{p['enabled']}")
            break

    if not found:
        print(f"    [ERROR] 在数据库中未找到新记录！")
        print(f"    所有记录：")
        for p in providers_after:
            print(f"      - {p['name']}")
else:
    print(f"    [ERROR] 未找到添加按钮")

# 步骤 5: 模拟关闭并重新打开
print("\n[步骤 5] 模拟关闭并重新打开...")
dialog.accept()
dialog.deleteLater()

dialog2 = APIConfigDialog(db)
print(f"    重新打开后表格行数：{dialog2.table.rowCount()}")
providers_final = db.get_api_providers(enabled_only=False)
print(f"    重新打开后数据库记录：{len(providers_final)}")

# 检查记录是否还在
found2 = False
for p in providers_final:
    if test_name in p["name"]:
        found2 = True
        print(f"    [OK] 重新打开后记录仍然存在")
        break

if not found2:
    print(f"    [ERROR] 重新打开后记录丢失！")

# 步骤 6: 结论
print("\n[步骤 6] 诊断结论:")
if found and found2:
    print("    [PASS] AI 服务配置功能正常")
    print("    数据保存和加载都正常")
else:
    print("    [FAIL] AI 服务配置功能有问题")
    if not found:
        print("      - 点击添加按钮后数据未保存到数据库")
    if found and not found2:
        print("      - 数据保存到数据库但重新打开后丢失")
        print("      - 可能是 _load_providers 方法有问题")

# 清理
dialog2.deleteLater()

print("\n" + "=" * 60)
print("诊断完成")
print("=" * 60)
