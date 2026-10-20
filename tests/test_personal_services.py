import unittest
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import database
from app.core.context import UserContext
from app.models import Base
from app.services.personal import ExpenseService, NoteService, ReminderService


class PersonalServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(cls.engine)
        database.SessionLocal = sessionmaker(bind=cls.engine)
        cls.expenses = ExpenseService()
        cls.notes = NoteService()
        cls.reminders = ReminderService()

    def test_expenses_are_isolated_between_users(self):
        first_user = UserContext(user_id=5001, channel="telegram")
        second_user = UserContext(user_id=5002, channel="android")

        self.expenses.create(first_user, "cafe", 8.5, "alimentacao")
        self.expenses.create(second_user, "uber", 25.0, "transporte")

        first_total, first_expenses = self.expenses.list(first_user)
        second_total, second_expenses = self.expenses.list(second_user)

        self.assertEqual(first_total, 8.5)
        self.assertEqual([expense.descricao for expense in first_expenses], ["cafe"])
        self.assertEqual(second_total, 25.0)
        self.assertEqual([expense.descricao for expense in second_expenses], ["uber"])

    def test_notes_are_isolated_between_users(self):
        first_user = UserContext(user_id=6001, channel="telegram")
        second_user = UserContext(user_id=6002, channel="telegram")

        self.notes.create(first_user, "nota privada", "pessoal")
        self.notes.create(second_user, "outra nota", "trabalho")

        self.assertEqual([note.conteudo for note in self.notes.list(first_user)], ["nota privada"])
        self.assertEqual([note.conteudo for note in self.notes.list(second_user)], ["outra nota"])

    def test_reminders_are_isolated_between_users(self):
        first_user = UserContext(user_id=7001, channel="telegram")
        second_user = UserContext(user_id=7002, channel="android")
        scheduled_at = datetime(2026, 12, 1, 9, 0)

        self.reminders.create(first_user, "consulta", scheduled_at)
        self.reminders.create(second_user, "reuniao", scheduled_at)

        self.assertEqual([r.descricao for r in self.reminders.list_active(first_user)], ["consulta"])
        self.assertEqual([r.descricao for r in self.reminders.list_active(second_user)], ["reuniao"])


if __name__ == "__main__":
    unittest.main()
