import unittest

from app import _valid_host_header, _valid_origin_header


class LocalRequestSecurityTests(unittest.TestCase):
    def test_accepts_only_expected_loopback_hosts(self):
        self.assertTrue(_valid_host_header("127.0.0.1:8765"))
        self.assertTrue(_valid_host_header("LOCALHOST:8765"))
        self.assertFalse(_valid_host_header("evil.example:8765"))
        self.assertFalse(_valid_host_header("127.0.0.1:9999"))
        self.assertFalse(_valid_host_header("127.0.0.1"))

    def test_origin_must_match_host(self):
        self.assertTrue(_valid_origin_header("http://127.0.0.1:8765", "127.0.0.1:8765"))
        self.assertTrue(_valid_origin_header("http://localhost:8765", "localhost:8765"))
        self.assertFalse(_valid_origin_header("https://127.0.0.1:8765", "127.0.0.1:8765"))
        self.assertFalse(_valid_origin_header("http://attacker.example", "127.0.0.1:8765"))
        self.assertFalse(_valid_origin_header("http://localhost:8765", "127.0.0.1:8765"))

    def test_originless_local_tools_remain_supported(self):
        self.assertTrue(_valid_origin_header("", "127.0.0.1:8765"))


if __name__ == "__main__":
    unittest.main()
