import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import database
from app.core.context import UserContext
from app.models import Base
from app.services.tasks import TaskService


class TaskServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(cls.engine)
        database.SessionLocal = sessionmaker(bind=cls.engine)
        cls.service = TaskService()

    def test_context_key_is_stable_per_channel_and_user(self):
        telegram = UserContext(user_id=42, channel="telegram")
        android = UserContext(user_id=42, channel="android")

        self.assertEqual(telegram.key(), "telegram:42")
        self.assertNotEqual(telegram.key(), android.key())

    def test_tasks_are_isolated_between_users(self):
        first_user = UserContext(user_id=1001, channel="telegram")
        second_user = UserContext(user_id=2002, channel="android")

        first_id = self.service.create(first_user, "tarefa privada 1")
        self.service.create(second_user, "tarefa privada 2")

        first_tasks = self.service.list_open(first_user)
        second_tasks = self.service.list_open(second_user)

        self.assertEqual([task.id for task in first_tasks], [first_id])
        self.assertEqual([task.descricao for task in second_tasks], ["tarefa privada 2"])

    def test_user_cannot_complete_another_users_task(self):
        owner = UserContext(user_id=3003, channel="telegram")
        other_user = UserContext(user_id=4004, channel="telegram")
        task_id = self.service.create(owner, "não pode ser concluída por outro usuário")

        self.service.complete(other_user, task_id)

        self.assertEqual(len(self.service.list_open(owner)), 1)

        self.service.complete(owner, task_id)
        self.assertEqual(self.service.list_open(owner), [])

    def test_user_can_delete_own_task_but_not_another_users_task(self):
        owner = UserContext(user_id=5005, channel="telegram")
        other_user = UserContext(user_id=6006, channel="telegram")
        task_id = self.service.create(owner, "apagar somente pelo dono")

        self.assertFalse(self.service.delete(other_user, task_id))
        self.assertEqual(len(self.service.list_open(owner)), 1)
        self.assertTrue(self.service.delete(owner, task_id))
        self.assertEqual(self.service.list_open(owner), [])

    def test_owner_can_delete_multiple_tasks(self):
        owner = UserContext(user_id=7007, channel="telegram")
        task_ids = [self.service.create(owner, "primeira tarefa"), self.service.create(owner, "segunda tarefa")]

        deleted = [self.service.delete(owner, task_id) for task_id in task_ids]

        self.assertEqual(deleted, [True, True])
        self.assertEqual(self.service.list_open(owner), [])


if __name__ == "__main__":
    unittest.main()
