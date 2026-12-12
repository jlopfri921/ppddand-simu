import os
import unittest
from unittest.mock import patch

from db import database_url


class DatabaseConfigurationTests(unittest.TestCase):
    settings = {
        "PGUSER": "test-user",
        "PGPASSWORD": "synthetic:@/%?# secret",
        "PGHOST": "db",
        "PGDATABASE": "test-db",
    }

    def test_valid_configuration_preserves_special_characters(self):
        with patch.dict(os.environ, self.settings, clear=True):
            url = database_url()
            self.assertEqual(url.drivername, "postgresql+psycopg")
            self.assertEqual(url.password, self.settings["PGPASSWORD"])
            self.assertEqual(url.username, self.settings["PGUSER"])
            self.assertEqual(url.host, self.settings["PGHOST"])
            self.assertEqual(url.database, self.settings["PGDATABASE"])
            self.assertNotIn(self.settings["PGPASSWORD"], str(url))
            self.assertIn("***", str(url))

    def test_each_missing_or_blank_setting(self):
        for key in self.settings:
            for value in (None, "", "   "):
                with self.subTest(key=key, value=value):
                    settings = dict(self.settings)
                    if value is None:
                        del settings[key]
                    else:
                        settings[key] = value
                    with patch.dict(os.environ, settings, clear=True):
                        with self.assertRaises(RuntimeError) as error:
                            database_url()
                        self.assertEqual(str(error.exception), "Missing database configuration: " + key)
                        self.assertNotIn(self.settings["PGPASSWORD"], str(error.exception))

    def test_all_missing_settings(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "^Missing database configuration: PGUSER, PGPASSWORD, PGHOST, PGDATABASE$"):
                database_url()


if __name__ == "__main__":
    unittest.main()
