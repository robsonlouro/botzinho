import unittest

from fastapi import HTTPException

from app.mobile_api import MobileAuth, NoteCreateRequest, ReminderCreateRequest, TaskCreateRequest


class MobileApiTests(unittest.TestCase):
    def test_valid_bearer_token_creates_mobile_context(self):
        auth = MobileAuth(token="token-de-teste", user_id=123)

        context = auth.authenticate("Bearer token-de-teste")

        self.assertEqual(context.user_id, 123)
        self.assertEqual(context.channel, "mobile")

    def test_invalid_bearer_token_is_rejected(self):
        auth = MobileAuth(token="token-de-teste", user_id=123)

        with self.assertRaises(HTTPException) as error:
            auth.authenticate("Bearer token-incorreto")

        self.assertEqual(error.exception.status_code, 401)

    def test_unconfigured_mobile_api_is_not_open(self):
        auth = MobileAuth(token="", user_id=None)

        with self.assertRaises(HTTPException) as error:
            auth.authenticate(None)

        self.assertEqual(error.exception.status_code, 503)

    def test_task_payload_requires_non_empty_description(self):
        with self.assertRaises(ValueError):
            TaskCreateRequest(description="")

    def test_note_payload_requires_non_empty_content(self):
        with self.assertRaises(ValueError):
            NoteCreateRequest(content="")

    def test_note_payload_accepts_optional_tags(self):
        note = NoteCreateRequest(content="Ideia para o Theo", tags="produto,ideias")
        self.assertEqual(note.tags, "produto,ideias")

    def test_reminder_payload_requires_schedule(self):
        with self.assertRaises(ValueError):
            ReminderCreateRequest(description="Ligar para a mãe")

    def test_reminder_payload_accepts_datetime(self):
        reminder = ReminderCreateRequest(description="Ligar para a mãe", scheduled_at="2026-12-01T09:00:00")
        self.assertEqual(reminder.scheduled_at.hour, 9)


if __name__ == "__main__":
    unittest.main()
