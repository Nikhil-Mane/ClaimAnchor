import http.client
import json
import threading
import unittest

from claimanchor.web.server import MAX_BODY_BYTES, MAX_SENTENCES, Handler, create_server

VALID = {"reference": "Refunds are allowed within 30 days.",
         "answer": "Refunds are allowed within 60 days."}


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_log = Handler.log_message
        Handler.log_message = lambda *args: None
        cls.server = create_server("127.0.0.1", 0)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        Handler.log_message = cls.original_log

    def request(self, method, path, body=None, content_type="application/json"):
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.server.server_port, timeout=10)
        try:
            headers = {"Content-Type": content_type} if body is not None else {}
            connection.request(method, path, body, headers)
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    def post(self, payload, **kwargs):
        body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        status, _, data = self.request("POST", "/api/check", body, **kwargs)
        return status, json.loads(data)

    def test_pages_and_security_headers(self):
        for path in ("/", "/style.css", "/app.js", "/favicon.svg", "/health", "/api/example"):
            with self.subTest(path):
                status, headers, body = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertTrue(body)
                self.assertIn("default-src 'self'", headers["Content-Security-Policy"])

    def test_other_files_are_not_served(self):
        for path in ("/nope", "/../server.py", "/static/../server.py", "/%2e%2e/cli.py"):
            with self.subTest(path):
                self.assertEqual(self.request("GET", path)[0], 404)

    def test_check(self):
        status, report = self.post(VALID)
        self.assertEqual(status, 200)
        self.assertEqual(report["claims"][0]["verdict"], "unsupported")
        _, report = self.post({**VALID, "extended": True})
        self.assertEqual(report["claims"][0]["verdict"], "contradicted")

    def test_bad_requests(self):
        many = "A fact. " * (MAX_SENTENCES + 1)
        cases = [
            (b"not json", 400),
            ([1, 2], 400),
            ({"reference": 1, "answer": "x"}, 400),
            ({**VALID, "extended": "yes"}, 400),
            ({**VALID, "answer": "  "}, 400),
            ({**VALID, "reference": ""}, 400),
            ({**VALID, "answer": many}, 413),
            (b"x" * (MAX_BODY_BYTES + 1), 413),
        ]
        for payload, expected in cases:
            with self.subTest(str(payload)[:40]):
                try:
                    status, data = self.post(payload)
                except ConnectionError:
                    # The server may close before an oversized body is fully sent.
                    self.assertGreater(len(payload), MAX_BODY_BYTES)
                    continue
                self.assertEqual(status, expected)
                self.assertIn("error", data)

    def test_content_type_is_enforced(self):
        self.assertEqual(self.post(VALID, content_type="text/plain")[0], 415)

    def test_busy_port_is_refused(self):
        with self.assertRaises(OSError):
            create_server("127.0.0.1", self.server.server_port).server_close()

    def test_unknown_post_path(self):
        self.assertEqual(self.request("POST", "/x", b"{}")[0], 404)


if __name__ == "__main__":
    unittest.main()
