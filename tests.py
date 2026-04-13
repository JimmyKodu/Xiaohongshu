"""
Unit tests for xhs_registration_time.py

Tests cover:
- decode_uid_timestamp: pure timestamp-decoding logic (no network)
- query_registration_time + _search_users: patched with mock HTTP responses
- load_cookies: file-loading helpers
- CLI arg parsing via main()
"""

import datetime
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

import requests as req_module

from xhs_registration_time import (
    decode_uid_timestamp,
    load_cookies,
    main,
    query_registration_time,
)


# ---------------------------------------------------------------------------
# decode_uid_timestamp
# ---------------------------------------------------------------------------

class TestDecodeUidTimestamp(unittest.TestCase):

    def test_known_uid(self):
        """
        "5d1b3b6f" hex == 1562065775 decimal.
        UTC:  2019-07-02 11:09:35 UTC
        """
        uid = "5d1b3b6f000000000100053a"
        result = decode_uid_timestamp(uid)
        self.assertEqual(result.year, 2019)
        self.assertEqual(result.month, 7)
        self.assertEqual(result.day, 2)
        self.assertEqual(result.hour, 11)
        self.assertEqual(result.minute, 9)
        self.assertEqual(result.second, 35)
        self.assertEqual(result.tzinfo, datetime.timezone.utc)

    def test_another_known_uid(self):
        """
        "653c9473" hex == 1698352243 decimal.
        UTC:  2023-10-26 17:10:43 UTC  (rounded to second)
        """
        uid = "653c947306d63694e76c8b21"
        result = decode_uid_timestamp(uid)
        self.assertEqual(result.year, 2023)
        self.assertEqual(result.month, 10)
        self.assertEqual(result.tzinfo, datetime.timezone.utc)

    def test_wrong_length_raises(self):
        with self.assertRaises(ValueError):
            decode_uid_timestamp("abcdef")

    def test_non_hex_raises(self):
        with self.assertRaises(ValueError):
            decode_uid_timestamp("Z" * 24)

    def test_returns_utc_timezone(self):
        uid = "64cabc3d000000002401f6b8"
        result = decode_uid_timestamp(uid)
        self.assertIsNotNone(result.tzinfo)


# ---------------------------------------------------------------------------
# load_cookies
# ---------------------------------------------------------------------------

class TestLoadCookies(unittest.TestCase):

    def test_loads_valid_json(self):
        data = {"web_session": "abc", "a1": "xyz"}
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as fh:
            json.dump(data, fh)
            path = fh.name
        try:
            result = load_cookies(path)
            self.assertEqual(result, data)
        finally:
            os.unlink(path)

    def test_returns_none_for_missing_file(self):
        result = load_cookies("/tmp/definitely_does_not_exist_xhs.json")
        self.assertIsNone(result)

    def test_returns_none_for_invalid_json(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as fh:
            fh.write("NOT VALID JSON {{")
            path = fh.name
        try:
            result = load_cookies(path)
            self.assertIsNone(result)
        finally:
            os.unlink(path)


# ---------------------------------------------------------------------------
# query_registration_time (mocked HTTP)
# ---------------------------------------------------------------------------

_MOCK_USER = {
    "userid": "5d1b3b6f000000000100053a",
    "red_id": "123456789",
    "nickname": "Test User",
}

_MOCK_RESPONSE_SUCCESS = {
    "success": True,
    "data": {"users": [_MOCK_USER]},
}

_MOCK_RESPONSE_EMPTY = {
    "success": True,
    "data": {"users": []},
}

_MOCK_RESPONSE_FAILURE = {
    "success": False,
    "msg": "Unauthorized",
}


def _make_mock_response(payload: dict, status_code: int = 200) -> MagicMock:
    mock_resp = MagicMock()
    mock_resp.status_code = status_code
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = payload
    return mock_resp


class TestQueryRegistrationTime(unittest.TestCase):

    @patch("xhs_registration_time.requests.Session.get")
    def test_successful_query(self, mock_get):
        mock_get.return_value = _make_mock_response(_MOCK_RESPONSE_SUCCESS)
        # Should not raise and should print registration time
        buf = io.StringIO()
        with redirect_stdout(buf):
            query_registration_time("123456789", cookies={"web_session": "x"})
        output = buf.getvalue()
        self.assertIn("2019", output)
        self.assertIn("Test User", output)

    @patch("xhs_registration_time.requests.Session.get")
    def test_empty_user_list(self, mock_get):
        mock_get.return_value = _make_mock_response(_MOCK_RESPONSE_EMPTY)
        buf = io.StringIO()
        with redirect_stdout(buf):
            query_registration_time("999999999")
        output = buf.getvalue()
        self.assertIn("未找到", output)

    @patch("xhs_registration_time.requests.Session.get")
    def test_api_error_response(self, mock_get):
        mock_get.return_value = _make_mock_response(_MOCK_RESPONSE_FAILURE)
        buf = io.StringIO()
        with redirect_stdout(buf):
            query_registration_time("123456789")
        output = buf.getvalue()
        # Should warn about API error or no users found
        self.assertTrue(
            "未找到" in output or "API" in output or "error" in output.lower()
        )

    @patch("xhs_registration_time.requests.Session.get")
    def test_network_error(self, mock_get):
        mock_get.side_effect = req_module.exceptions.ConnectionError("offline")
        buf = io.StringIO()
        with redirect_stdout(buf):
            query_registration_time("123456789")
        output = buf.getvalue()
        self.assertIn("未找到", output)


# ---------------------------------------------------------------------------
# CLI (main)
# ---------------------------------------------------------------------------

class TestCLI(unittest.TestCase):

    @patch("xhs_registration_time.query_registration_time")
    @patch("xhs_registration_time.load_cookies", return_value=None)
    def test_main_passes_red_id(self, _mock_load, mock_query):
        main(["123456789"])
        mock_query.assert_called_once_with("123456789", None)

    @patch("xhs_registration_time.query_registration_time")
    @patch("xhs_registration_time.load_cookies", return_value={"web_session": "x"})
    def test_main_passes_cookies(self, _mock_load, mock_query):
        main(["123456789", "--cookies", "my_cookies.json"])
        mock_query.assert_called_once_with("123456789", {"web_session": "x"})

    def test_main_no_args_exits(self):
        with self.assertRaises(SystemExit):
            main([])


if __name__ == "__main__":
    unittest.main()
