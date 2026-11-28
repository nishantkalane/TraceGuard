import importlib
import os
import unittest
from unittest.mock import patch

import config as config_module


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.original_config = config_module.Config

    def tearDown(self):
        config_module.Config = self.original_config

    def test_debug_flag_is_case_insensitive(self):
        with patch.dict(os.environ, {"FLASK_DEBUG": "TrUe"}):
            reloaded_config = importlib.reload(config_module).Config

        self.assertTrue(reloaded_config.DEBUG)

    def test_debug_flag_only_enables_for_true(self):
        for value in ("false", "1", "yes", ""):
            with self.subTest(value=value):
                with patch.dict(os.environ, {"FLASK_DEBUG": value}):
                    reloaded_config = importlib.reload(config_module).Config

                self.assertFalse(reloaded_config.DEBUG)


if __name__ == "__main__":
    unittest.main()
