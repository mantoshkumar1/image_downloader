import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from requests import Response

import cfg
from implementation.app_constants import IMAGE_SAVE_DIR, LOG_DIR


class OfflineTestCase(unittest.TestCase):
    """Use real request preparation and local files, with no network traffic."""

    payload = b"image fixture"

    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.output = root / "images"
        self.output.mkdir()
        logs = root / "logs"
        logs.mkdir()
        self.enterContext(patch.dict(cfg.APP_CFG, {
            IMAGE_SAVE_DIR: str(self.output), LOG_DIR: str(logs),
        }))
        self.enterContext(patch("requests.adapters.HTTPAdapter.send", side_effect=self.respond))

    def respond(self, request, **kwargs):
        response = Response()
        response.status_code = 200
        response.url = request.url
        response.request = request
        suffix = Path(request.url).suffix
        response.headers["Content-Type"] = {
            ".png": "image/png", ".mp4": "video/mp4",
        }.get(suffix, "text/html")
        response.raw = BytesIO(self.payload if request.method == "GET" else b"")
        return response
