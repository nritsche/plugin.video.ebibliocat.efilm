import os
import tempfile
import unittest
from unittest.mock import patch

from tests.kodi_stubs import install

install()

from resources.lib.ebibliocat.errors import Cancelled
from resources.lib.ebibliocat.storage import file_lock


class StorageAbortTest(unittest.TestCase):
    def test_abort_while_waiting_for_local_lock_preserves_owner(self):
        with tempfile.TemporaryDirectory() as directory:
            with file_lock(directory, "test"):
                with patch("resources.lib.ebibliocat.storage.xbmc.Monitor") as monitor:
                    monitor.return_value.waitForAbort.return_value = True
                    with self.assertRaises(Cancelled):
                        with file_lock(directory, "test"):
                            self.fail("Aborted waiter acquired the lock")
                    monitor.return_value.waitForAbort.assert_called_once_with(0.05)
            with file_lock(directory, "test", timeout=0):
                pass

    @unittest.skipIf(os.name == "nt", "POSIX process lock")
    def test_abort_while_waiting_for_process_lock_releases_resources(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("fcntl.flock", side_effect=BlockingIOError):
                with patch("resources.lib.ebibliocat.storage.xbmc.Monitor") as monitor:
                    monitor.return_value.waitForAbort.return_value = True
                    with patch("resources.lib.ebibliocat.storage.os.close", wraps=os.close) as close:
                        with self.assertRaises(Cancelled):
                            with file_lock(directory, "test"):
                                self.fail("Aborted waiter acquired the lock")
                        close.assert_called_once()
                    monitor.return_value.waitForAbort.assert_called_once_with(0.05)
            with file_lock(directory, "test", timeout=0):
                pass
