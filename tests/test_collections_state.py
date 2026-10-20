import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import database
from app.core.confirmations import ConfirmationStore
from app.core.context import UserContext
from app.models import Base
from app.services.collections import HabitService, ListService


class CollectionsAndStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(cls.engine)
        database.SessionLocal = sessionmaker(bind=cls.engine)
        cls.habits = HabitService()
        cls.lists = ListService()

    def test_lists_are_isolated_between_users(self):
        owner = UserContext(user_id=8001, channel="telegram")
        other_user = UserContext(user_id=8002, channel="android")
        list_id = self.lists.create(owner, "compras")

        self.lists.add_items(owner, list_id, ["cafe"])
        self.lists.add_items(other_user, list_id, ["item indevido"])

        self.assertEqual([item.conteudo for item in self.lists.items(owner, list_id)], ["cafe"])
        self.assertEqual(self.lists.get(other_user, "compras"), None)

    def test_habits_are_isolated_between_users(self):
        owner = UserContext(user_id=9001, channel="telegram")
        other_user = UserContext(user_id=9002, channel="telegram")
        habit_id = self.habits.create(owner, "caminhar")

        self.habits.log(other_user, habit_id)
        self.assertEqual(self.habits.list_active(other_user), [])
        self.assertEqual(self.habits.streak(owner, habit_id), 0)

        self.habits.log(owner, habit_id)
        self.assertEqual(self.habits.streak(owner, habit_id), 1)

    def test_confirmation_store_isolated_by_user_and_channel(self):
        store = ConfirmationStore()
        telegram = UserContext(user_id=42, channel="telegram")
        android = UserContext(user_id=42, channel="android")

        store.set(telegram, "delete_note", {"id": 1})

        self.assertTrue(store.has(telegram))
        self.assertFalse(store.has(android))
        self.assertEqual(store.pop(telegram), {"action": "delete_note", "data": {"id": 1}})
        self.assertIsNone(store.pop(android))


if __name__ == "__main__":
    unittest.main()
