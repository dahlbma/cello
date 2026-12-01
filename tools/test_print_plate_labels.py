import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.printPlateLabels import (
    DEFAULT_CUPS_SERVER,
    DEFAULT_PRINTER,
    read_plate_ids,
    print_plate_labels,
)


class PrintPlateLabelsTest(unittest.TestCase):
    def test_read_plate_ids_ignores_blank_lines_and_normalizes_case(self):
        with tempfile.TemporaryDirectory() as directory:
            input_file = Path(directory) / "plates.txt"
            input_file.write_text(
                "p113954\n\n P113955 \nP113954\n",
                encoding="utf-8",
            )

            self.assertEqual(
                read_plate_ids(input_file),
                ["P113954", "P113955", "P113954"],
            )

    def test_read_plate_ids_reports_invalid_line_number(self):
        with tempfile.TemporaryDirectory() as directory:
            input_file = Path(directory) / "plates.txt"
            input_file.write_text("P113954\nP113955^XA\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, r"plates\.txt:2: invalid plate ID"):
                read_plate_ids(input_file)

    @mock.patch("tools.printPlateLabels.subprocess.run")
    def test_print_plate_labels_submits_one_zpl_job(self, run):
        count = print_plate_labels(["p113954", "P113955"])

        self.assertEqual(count, 2)
        run.assert_called_once()
        command = run.call_args.args[0]
        options = run.call_args.kwargs
        self.assertEqual(
            command,
            [
                "lp",
                "-h",
                DEFAULT_CUPS_SERVER,
                "-d",
                DEFAULT_PRINTER,
                "-t",
                "Cello plate labels",
            ],
        )
        self.assertTrue(options["check"])
        self.assertTrue(options["text"])
        self.assertEqual(options["input"].count("^XA"), 2)
        self.assertIn("^FO230,20^FDP113954^FS", options["input"])
        self.assertIn("^FD>:P>P113955^FS", options["input"])


if __name__ == "__main__":
    unittest.main()
