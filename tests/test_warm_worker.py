import os
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "github发布" / "源码"))
import hd2_lobby_browser as core


def fake_worker(connection):
    connection.send(("ready", None))
    command, options = connection.recv()
    if command == "query":
        connection.send(("result", ({"ok": True, "rooms": [], "count": 0},
                                    os.getpid(), {}, "", 0, "")))
    connection.close()


class WorkerTests(unittest.TestCase):
    def wait_ready(self, steam):
        with steam._worker_condition:
            ready = steam._worker_condition.wait_for(
                lambda: steam._warm_slot is not None or
                (not steam._warming and bool(steam._worker_error)), timeout=65)
            self.assertTrue(ready, "worker startup timed out")
            self.assertIsNotNone(steam._warm_slot, steam._worker_error)
            return steam._warm_slot[0].pid

    def test_idle_worker_does_not_initialize_steam(self):
        steam = core.SteamLobbies()
        try:
            steam.warm_worker()
            self.assertNotEqual(self.wait_ready(steam), os.getpid())
            self.assertFalse(steam.ok)
        finally:
            steam.close_worker()

    def test_worker_replaced_after_each_query(self):
        steam = core.SteamLobbies()
        with patch.object(core, "_steam_query_worker", fake_worker):
            try:
                steam.warm_worker()
                first = self.wait_ready(steam)
                self.assertTrue(steam.search(planets=[1])["ok"])
                self.assertEqual(steam.self_id, first)
                second = self.wait_ready(steam)
                self.assertNotEqual(first, second)
                self.assertTrue(steam.search(planets=[1])["ok"])
                self.assertEqual(steam.self_id, second)
                self.assertFalse(steam.ok)
            finally:
                steam.close_worker()


if __name__ == "__main__":
    unittest.main()
