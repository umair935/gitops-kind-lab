import json
import os
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

os.environ["READY_AFTER_SECONDS"] = "0.3"
os.environ["MESSAGE"] = "hi"
import main  # noqa: E402


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        main.STARTED = time.time()
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), main.Handler)
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.url + path) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_endpoints(self):
        code, body = self.get("/readyz")
        self.assertEqual(code, 503)
        time.sleep(0.35)
        self.assertEqual(self.get("/readyz")[0], 200)
        code, body = self.get("/")
        self.assertEqual(json.loads(body)["message"], "hi")
        self.assertEqual(self.get("/healthz")[0], 200)
        self.assertIn(b"hello_requests_total", self.get("/metrics")[1])
        self.assertEqual(self.get("/nope")[0], 404)


if __name__ == "__main__":
    unittest.main()
