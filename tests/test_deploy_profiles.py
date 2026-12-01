from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from pc import deploy


class DeployProfileTests(unittest.TestCase):
    def test_s3_deployment_uses_s3_hardware_files_and_shared_runtime(self):
        root = Path(__file__).resolve().parents[1]
        with patch.object(sys, "argv", ["pc.deploy", "--board", "s3", "--port", "MOCK"]), \
                patch("pc.deploy.subprocess.run") as run:
            deploy.main()
        command = run.call_args_list[0].args[0]
        self.assertIn("resume", command)
        copies = [command[index:index + 4]
                  for index, value in enumerate(command[:-3]) if value == "fs"]
        sources = [Path(copy[2]) for copy in copies]
        self.assertIn(root / "s3lcd" / "board_config.py", sources)
        self.assertIn(root / "s3lcd" / "s3_display.py", sources)
        self.assertIn(root / "s3lcd" / "vendor" / "axs15231b.py", sources)
        self.assertIn(root / "s3lcd" / "vendor" / "_axs15231b_init.py", sources)
        self.assertIn(root / "s3lcd" / "vendor" / "axs15231.py", sources)
        self.assertIn(root / "c6lcd" / "buddy_ble.py", sources)
        self.assertNotIn(root / "c6lcd" / "st7789.py", sources)
        self.assertEqual(len(run.call_args_list), 2)  # file copy, then a soft reset


if __name__ == "__main__":
    unittest.main()
