import os
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
temp = tempfile.TemporaryDirectory()
os.environ.update(JWT_SECRET="test" * 10, ECHO_DB=temp.name+"/test.db",
                  GEMINI_MODEL="mock", GEMINI_API_KEY="mock")
import app


class Studio(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()
        self.login(self.id())
        self.payload = dict(content="Example", platforms=app.FORMATS[:3])
        app.app.config.update(BUDGET=50, LIMIT=50)

    def login(self, name):
        values = dict(username=name, password="testpass")
        self.assertEqual(self.client.post("/register", json=values).status_code, 201)
        self.assertEqual(self.client.post("/login", json=values).status_code, 200)

    def test_isolation(self):
        data = dict(self.payload, assets={})
        res = self.client.post("/campaigns", json=dict(data=data)).json
        url = "/campaigns/"+str(res["id"])
        self.assertEqual(self.client.get(url).json["data"], data)
        update = dict(version=1, data=data)
        self.assertEqual(self.client.put(url,json=update).status_code, 200)
        self.assertEqual(self.client.put(url,json=update).status_code, 409)
        self.login("another")
        for method in ("GET","PUT","DELETE"):
            self.assertEqual(self.client.open(url,method=method,json=update).status_code,404)

    @patch("provider.generate", side_effect=["one", requests.Timeout(), "three", "two"])
    def test_retry(self, mock):
        results = self.client.post("/repurpose",json=self.payload).json["results"]
        self.assertEqual([r["content"] for r in results], ["one","","three"])
        self.assertTrue(results[1]["error"])
        self.payload["platforms"] = [results[1]["platform"]]
        self.assertEqual(self.client.post("/repurpose",json=self.payload).json["results"][0]["content"],"two")
        self.assertEqual(mock.call_count,4)
        self.assertEqual(self.client.get("/api-status").json["daily_usage"],4)

    @patch("provider.generate", return_value="ok")
    def test_last_slot(self, mock):
        app.app.config["LIMIT"] = 1
        cookie = self.client.get_cookie("session").value

        def run(_):
            client = app.app.test_client()
            client.set_cookie("session",cookie)
            return client.post("/repurpose",json=self.payload).status_code
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(list(pool.map(run,range(2))),[200,200])
        self.assertEqual(mock.call_count,1)
        app.init_db()
        self.assertEqual(self.client.get("/api-status").json["daily_usage"],1)

    def test_invalid(self):
        self.payload["platforms"] = ["invalid"]
        self.assertEqual(self.client.post("/repurpose",json=self.payload).status_code,400)
        self.assertEqual(app.app.test_client().get("/campaigns").status_code,401)


if __name__ == "__main__":
    unittest.main()
