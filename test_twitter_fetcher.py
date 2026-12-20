import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient


def response(status, **body):
    result = Mock(status_code=status, text="test response")
    result.json.return_value = body
    return result


class FetcherTest(unittest.TestCase):
    def setUp(self):
        script = Path(__file__).resolve().with_name("twitter_fetcher_api.py")
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(directory.name)
        with patch.dict(os.environ, TWITTER_API_KEY="fake"), patch("dotenv.load_dotenv"):
            module = runpy.run_path(str(script))
        self.service = module["fetcher_service"]
        self.client = TestClient(module["app"])
        self.addCleanup(self.client.close)
        self.get = self.enterContext(patch("requests.get"))
        self.enterContext(patch("requests.post", side_effect=AssertionError("unexpected inference")))

    def run_cycle(self):
        self.service.is_running = True

        def sleep(seconds):
            if seconds >= 60:  # Stop a normal polling loop after one cycle.
                self.service.is_running = False

        with patch("time.sleep", side_effect=sleep) as wait:
            self.service.run_continuous_fetching()
        return [call.args[0] for call in wait.call_args_list]

    def test_discontinued_stops_all_brands_and_blocks_restart(self):
        self.get.return_value = response(410, code="service_discontinued")
        waits = self.run_cycle()
        self.assertEqual(self.get.call_count, 1)
        self.assertEqual(waits, [3])
        status = self.client.get("/status").json()
        self.assertFalse(status["is_running"])
        self.assertTrue(status["service_discontinued"])
        self.assertIsNone(status["last_fetch"])
        with patch.object(self.service, "start_fetching") as start:
            self.assertEqual(self.client.post("/start").json(), {"status": "service_discontinued"})
            start.assert_not_called()

    def test_shutdown_on_next_page_preserves_saved_data(self):
        self.service.save_to_database(dict(post_id="1", title="saved", content="saved",
            keywords_mentioned=[], created_utc="2025-12-01", score=1, num_comments=0, brand="apple"), {})
        self.get.side_effect = [
            response(200, tweets=[], has_next_page=True, next_cursor="next"),
            response(410, code="service_discontinued"),
        ]
        self.run_cycle()
        self.assertEqual(self.get.call_count, 2)
        self.assertEqual(self.get.call_args.kwargs["params"]["cursor"], "next")
        self.assertEqual(self.client.get("/data").json()[0]["title"], "saved")

    def test_unrelated_gone_response_does_not_disable_fetcher(self):
        self.get.return_value = response(410, code="other")
        self.assertIn(300, self.run_cycle())
        self.assertEqual(self.get.call_count, 4)
        self.assertFalse(self.client.get("/status").json()["service_discontinued"])

    def test_rate_limit_then_normal_empty_pages(self):
        self.get.side_effect = [response(429)] + [response(200, tweets=[])] * 4
        self.assertIn(30, self.run_cycle())
        self.assertEqual(self.get.call_count, 5)
        status = self.client.get("/status").json()
        self.assertFalse(status["service_discontinued"])
        self.assertIsNotNone(status["last_fetch"])

    def test_last_fetch_stays_at_previous_cycle(self):
        self.get.return_value = response(200, tweets=[])
        self.run_cycle()
        previous = self.client.get("/status").json()["last_fetch"]
        self.get.return_value = response(410, code="service_discontinued")
        self.run_cycle()
        self.assertEqual(self.client.get("/status").json()["last_fetch"], previous)
        self.assertFalse(self.service.start_fetching())
