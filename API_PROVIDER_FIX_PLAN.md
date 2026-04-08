# AI 服务商配置修复方案

## 问题分析

当前实现存在以下问题：

1. **_add_provider 方法**：只添加到表格，**不保存到数据库**
2. **_delete_selected 方法**：只从表格删除，**不从数据库删除**
3. **用户预期**：添加/删除操作应该立即生效并保存到数据库

## 修复方案

### 1. 修改 _add_provider 方法

添加服务商时立即保存到数据库：

```python
def _add_provider(self):
    """添加新服务商并保存到数据库"""
    name = self.name_edit.text().strip()
    if not name:
        QMessageBox.warning(self, "提示", "请输入服务商名称")
        return
    
    if not self.db_manager:
        QMessageBox.warning(self, "错误", "数据库未初始化，无法保存")
        return
    
    ptype = self.type_combo.currentText().split(" ")[0]
    
    # 添加到表格
    self._add_row(
        name=name,
        ptype=ptype,
        url=self.url_edit.text().strip(),
        model=self.model_edit.text().strip(),
        key=self.key_edit.text().strip(),
    )
    
    # 立即保存到数据库
    try:
        self.db_manager.save_api_provider({
            "name": name,
            "provider_type": ptype,
            "config": {
                "api_url": self.url_edit.text().strip(),
                "model": self.model_edit.text().strip(),
                "api_key": self.key_edit.text().strip(),
            },
            "enabled": True,
        })
        QMessageBox.information(self, "成功", f"服务商 '{name}' 已添加并保存！")
    except Exception as e:
        QMessageBox.warning(self, "保存失败", f"无法保存到数据库：{e}")
        # 回滚：删除刚添加的行
        self.table.removeRow(self.table.rowCount() - 1)
        return
    
    # 清空输入
    self.name_edit.clear()
    self.url_edit.clear()
    self.model_edit.clear()
    self.key_edit.clear()
```

### 2. 修改 _delete_selected 方法

删除服务商时立即从数据库删除：

```python
def _delete_selected(self):
    """删除选中行并从数据库删除"""
    if not self.db_manager:
        QMessageBox.warning(self, "错误", "数据库未初始化，无法删除")
        return
    
    rows = set(item.row() for item in self.table.selectedItems())
    if not rows:
        QMessageBox.warning(self, "提示", "请先选择要删除的服务商")
        return
    
    # 确认删除
    reply = QMessageBox.question(
        self,
        "确认删除",
        f"确定要删除选中的 {len(rows)} 个服务商吗？\n此操作不可恢复！",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No
    )
    
    if reply != QMessageBox.StandardButton.Yes:
        return
    
    # 从数据库删除
    deleted_count = 0
    for row in sorted(rows, reverse=True):
        name_item = self.table.item(row, 0)
        if name_item:
            name = name_item.text()
            try:
                # 从数据库删除
                with self.db_manager.get_connection() as conn:
                    conn.execute("DELETE FROM api_providers WHERE name = ?", (name,))
                    conn.commit()
                deleted_count += 1
            except Exception as e:
                QMessageBox.warning(self, "删除失败", f"无法从数据库删除 '{name}': {e}")
                continue
        
        # 从表格删除
        self.table.removeRow(row)
    
    QMessageBox.information(self, "成功", f"已成功删除 {deleted_count} 个服务商")
```

### 3. 修改 _save_and_close 方法

简化为只关闭对话框，因为数据已经即时保存：

```python
def _save_and_close(self):
    """关闭对话框（数据已即时保存）"""
    if not self.db_manager:
        QMessageBox.warning(
            self,
            "警告",
            "数据库未初始化！\n请重启应用程序。"
        )
        return
    
    QMessageBox.information(
        self,
        "提示",
        "所有更改已自动保存！\n配置将在下次启动时生效。"
    )
    self.accept()
```

## 预期效果

修复后：
1. 用户点击"添加服务商" → 立即保存到数据库，显示成功提示
2. 用户点击"删除选中" → 立即从数据库删除，显示确认对话框
3. 用户点击"保存并关闭" → 只是关闭对话框，数据已自动保存
4. 重新打开程序 → 所有配置自动加载

## 数据库表结构

api_providers 表已存在，包含以下字段：
- id: 主键
- name: 服务商名称（唯一）
- provider_type: 类型（llm/music 等）
- config: JSON 配置（api_url, model, api_key）
- enabled: 是否启用
- created_at: 创建时间
- updated_at: 更新时间
