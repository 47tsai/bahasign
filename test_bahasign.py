"""bahasign 判定邏輯測試（不連網，mock session/post）。"""

import os
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault("USER_ACCOUNT", "test")
os.environ.setdefault("USER_PASSWORD", "test")

import bahasign as b


def fake_session(payloads):
    """login 回 BAHARUNE，之後 signin_request 依序回 payloads。"""
    session = MagicMock()
    login_resp = MagicMock()
    login_resp.cookies.get.return_value = "rune"
    login_resp.raise_for_status.return_value = None
    session.post.return_value = login_resp
    return session, list(payloads)


class SignInEvidenceTest(unittest.TestCase):
    def run_sign_in(self, payloads):
        session, queue = fake_session(payloads)
        with patch.object(b.requests, "Session", return_value=session), patch.object(
            b, "signin_request", side_effect=queue
        ):
            return b.sign_in()

    def test_success_with_days(self):
        status, days = self.run_sign_in([{"data": {"days": 5}}])
        self.assertEqual((status, days), ("success", 5))

    def test_empty_payload_not_success(self):
        with self.assertRaises(b.SignInError):
            self.run_sign_in([{}])

    def test_empty_data_not_success(self):
        with self.assertRaises(b.SignInError):
            self.run_sign_in([{"data": {}}])

    def test_data_without_days_still_success(self):
        status, days = self.run_sign_in([{"data": {"ok": True}}])
        self.assertEqual((status, days), ("success", None))

    def test_already_signed(self):
        status, days = self.run_sign_in(
            [
                {"error": {"message": "今天您已經簽到過了喔"}},
                {"data": {"days": 7}},
            ]
        )
        self.assertEqual((status, days), ("already_signed", 7))

    def test_other_error_raises(self):
        with self.assertRaises(b.SignInError):
            self.run_sign_in([{"error": {"message": "系統忙碌"}}])

    def test_extract_days_rejects_bool_and_negative(self):
        self.assertIsNone(b.extract_days({"data": {"days": True}}))
        self.assertIsNone(b.extract_days({"data": {"days": -1}}))
        self.assertEqual(b.extract_days({"data": {"days": 0}}), 0)


if __name__ == "__main__":
    unittest.main()
