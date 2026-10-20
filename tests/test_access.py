import os
import unittest
from unittest.mock import patch

from app.core.access import AccessPolicy


class AccessPolicyTests(unittest.TestCase):
    def test_empty_environment_allows_users_for_compatibility(self):
        with patch.dict(os.environ, {}, clear=True):
            policy = AccessPolicy.from_environment("AUTHORIZED_TELEGRAM_USER_IDS")

        self.assertTrue(policy.allows(123))

    def test_allowlist_restricts_users(self):
        with patch.dict(os.environ, {"AUTHORIZED_TELEGRAM_USER_IDS": "123, 456"}, clear=True):
            policy = AccessPolicy.from_environment("AUTHORIZED_TELEGRAM_USER_IDS")

        self.assertTrue(policy.allows(123))
        self.assertTrue(policy.allows(456))
        self.assertFalse(policy.allows(789))


if __name__ == "__main__":
    unittest.main()
