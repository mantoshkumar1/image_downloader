import errno
import logging
import os
import unittest
from unittest.mock import patch

import cfg
from implementation.app_constants import (
    IMAGE_SAVE_DIR, LOG_DIR, LOG_LEVEL, MAX_DOWNLOAD_REATTEMPTS, SYSTEM_PROXY, URL_TIMEOUT,
)
from settings import configure_application, get_cmdline_args, verify_cfg


class SettingsTestCase(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(cfg.APP_CFG, {
            IMAGE_SAVE_DIR: "protected/images", LOG_DIR: "protected/logs",
            URL_TIMEOUT: -1, MAX_DOWNLOAD_REATTEMPTS: -1,
            SYSTEM_PROXY: (), LOG_LEVEL: "invalid",
        }))

    def test_setting(self):
        self.addCleanup(logging.getLogger().setLevel, logging.getLogger().level)
        for code in (errno.EROFS, errno.EACCES):
            with self.subTest(code=code), patch.dict(cfg.APP_CFG), patch("settings.configure_logging"):
                def mkdir(path, exist_ok):
                    if path.startswith("protected/"):
                        raise OSError(code, os.strerror(code))

                with patch("settings.os.makedirs", side_effect=mkdir) as create:
                    configure_application()
                    create.assert_any_call("./downloaded_images", exist_ok=True)
                    create.assert_any_call("./logs", exist_ok=True)
                self.assertEqual(cfg.APP_CFG, {
                    IMAGE_SAVE_DIR: "./downloaded_images", LOG_DIR: "./logs",
                    URL_TIMEOUT: 2, MAX_DOWNLOAD_REATTEMPTS: 0,
                    SYSTEM_PROXY: None, LOG_LEVEL: "INFO",
                })

    def test_disk_full_is_reported(self):
        with patch("settings.os.makedirs", side_effect=OSError(errno.ENOSPC, "disk full")):
            with self.assertRaises(OSError) as error:
                verify_cfg()
            self.assertEqual(error.exception.errno, errno.ENOSPC)

    def test_missing_directories(self):
        cfg.APP_CFG.pop(IMAGE_SAVE_DIR)
        cfg.APP_CFG[LOG_DIR] = None
        with patch("settings.os.makedirs") as create:
            verify_cfg()
            create.assert_any_call("./downloaded_images", exist_ok=True)
            create.assert_any_call("./logs", exist_ok=True)

    @staticmethod
    def test_valid_cmdline_args ( ):
        """
        It tests how get_cmdline_args accepts valid args
        Please look into corresponding function get_cmdline_args in settings.py.
        :return:
        """
        file_descriptor = get_cmdline_args ( [ "--file", "./implementation/unittest/mock_image_urls.txt" ] )
        file_descriptor.close ( )
        assert file_descriptor

    def test_invalid_cmdline_args ( self ):
        """
        It tests how get_cmdline_args rejects invalid args
        Please look into corresponding function get_cmdline_args in settings.py.
        # Reference: https://stackoverflow.com/questions/129507/how-do-you-test-that-a-python-function-throws-an-exception?utm_medium=organic&utm_source=google_rich_qa&utm_campaign=google_rich_qa
        :return:
        """
        self.assertRaises ( SystemExit, lambda: get_cmdline_args ( [ ] ) )
