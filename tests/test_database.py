# -*- coding: utf-8 -*-
"""
数据库模块测试

测试 DatabaseManager 的核心功能：
- 项目创建和查询
- Agent 管理
- Skill 存储
- API 提供商配置
"""

import unittest
import tempfile
import os
import shutil
import time

from db.database import DatabaseManager


class TestDatabaseManager(unittest.TestCase):
    """DatabaseManager 单元测试"""

    def setUp(self):
        """测试前准备：创建临时数据库"""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.db = DatabaseManager(self.db_path)

    def tearDown(self):
        """测试后清理"""
        # 等待一下让文件释放
        time.sleep(0.1)
        try:
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except PermissionError:
            # Windows 下文件可能被锁定，忽略
            pass

    def test_database_initialization(self):
        """测试数据库初始化"""
        self.assertTrue(os.path.exists(self.db_path))
        self.assertTrue(os.path.exists(self.db._db_dir))

    def test_create_project(self):
        """测试创建项目"""
        project_data = {
            "title": "测试歌曲",
            "description": "这是一个测试项目",
            "genre": "pop",
        }
        project_id = self.db.create_project(project_data)
        self.assertIsNotNone(project_id)
        self.assertIsInstance(project_id, str)
        self.assertTrue(project_id.startswith("proj_"))

    def test_get_project(self):
        """测试获取项目"""
        project_data = {"title": "测试项目", "genre": "pop"}
        project_id = self.db.create_project(project_data)

        project = self.db.get_project(project_id)
        self.assertIsNotNone(project)
        self.assertEqual(project["title"], "测试项目")

    def test_get_all_projects(self):
        """测试获取所有项目"""
        self.db.create_project({"title": "项目1", "genre": "pop"})
        self.db.create_project({"title": "项目2", "genre": "rock"})

        projects = self.db.get_all_projects()
        self.assertGreaterEqual(len(projects), 2)

    def test_delete_project(self):
        """测试删除项目"""
        project_id = self.db.create_project({"title": "待删除", "genre": "pop"})

        self.db.delete_project(project_id)
        project = self.db.get_project(project_id)

        self.assertIsNone(project)

    def test_chat_history(self):
        """测试聊天历史"""
        project_id = self.db.create_project({"title": "测试", "genre": "pop"})

        # 添加聊天记录
        self.db.add_chat_message(
            project_id=project_id, sender="user", message="你好", is_user=True
        )
        self.db.add_chat_message(
            project_id=project_id,
            sender="Magic",
            message="你好！有什么可以帮你的？",
            is_user=False,
        )

        # 获取聊天历史
        history = self.db.get_chat_history(project_id)
        self.assertEqual(len(history), 2)
        self.assertTrue(history[0]["is_user"])
        self.assertFalse(history[1]["is_user"])

    def test_json_field_handling(self):
        """测试 JSON 字段处理"""
        project_data = {
            "title": "JSON 测试",
            "genre": "pop",
            "music_params": {"tempo": 120, "key": "C"},
        }
        project_id = self.db.create_project(project_data)

        project = self.db.get_project(project_id)
        # 验证 JSON 字段存在
        self.assertIsNotNone(project.get("music_params"))


class TestDatabaseManagerAdvanced(unittest.TestCase):
    """高级测试：并发和边界情况"""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_adv.db")
        self.db = DatabaseManager(self.db_path)

    def tearDown(self):
        time.sleep(0.1)
        try:
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except PermissionError:
            pass

    def test_empty_project_list(self):
        """测试空项目列表"""
        projects = self.db.get_all_projects()
        self.assertEqual(len(projects), 0)

    def test_nonexistent_project(self):
        """测试不存在的项目"""
        project = self.db.get_project("proj_nonexistent")
        self.assertIsNone(project)

    def test_invalid_project_id_type(self):
        """测试无效的项目 ID 类型"""
        # 传入 None 应该返回 None
        project = self.db.get_project(None)
        self.assertIsNone(project)


class TestDatabaseManagerAgents(unittest.TestCase):
    """Agent 相关测试"""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_agents.db")
        self.db = DatabaseManager(self.db_path)

    def tearDown(self):
        time.sleep(0.1)
        try:
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except PermissionError:
            pass

    def test_save_and_get_agent(self):
        """测试 Agent 存储和获取"""
        agent_data = {
            "name": "Magic",
            "role": "director",
            "config": {"enabled": True},
            "enabled": 1,
        }
        self.db.upsert("agents", agent_data, ["name"])

        agents = self.db.query("agents")
        self.assertGreater(len(agents), 0)


class TestDatabaseManagerAPI(unittest.TestCase):
    """API 提供商相关测试"""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_api.db")
        self.db = DatabaseManager(self.db_path)

    def tearDown(self):
        time.sleep(0.1)
        try:
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except PermissionError:
            pass

    def test_save_and_get_api_provider(self):
        """测试 API 提供商配置"""
        provider_data = {
            "name": "OpenAI",
            "provider_type": "llm",
            "config": '{"api_key": "test-key", "model": "gpt-4"}',
            "enabled": 1,
        }
        self.db.upsert("api_providers", provider_data, ["name"])

        providers = self.db.query("api_providers")
        self.assertGreater(len(providers), 0)


if __name__ == "__main__":
    unittest.main()
