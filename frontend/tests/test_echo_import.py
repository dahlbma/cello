import unittest
from pathlib import Path

from frontend.echo_import import (
    group_echo_rows_by_plate,
    infer_echo_plate_size,
    read_echo_details,
)


class EchoImportTests(unittest.TestCase):
    def test_infers_plate_size_from_echo_destination_type(self):
        self.assertEqual(infer_echo_plate_size('Nunc 96_0.5_ml'), '96')
        self.assertEqual(infer_echo_plate_size('384LDV_Dest'), '384')
        self.assertEqual(infer_echo_plate_size('1536LDV_Dest'), '1536')
        self.assertEqual(infer_echo_plate_size('Unknown destination'), '')
        self.assertEqual(infer_echo_plate_size('96/384 transfer plate'), '')

    def test_reads_mixed_plate_sizes_from_example_file(self):
        example_path = Path(__file__).parents[1] / 'blandade_destinationsplattor.csv'

        rows = read_echo_details(example_path)
        groups = group_echo_rows_by_plate(rows)

        plate_sizes = {plate_id: plate_size for plate_id, plate_size, _ in groups}
        self.assertEqual(plate_sizes['P110474'], '384')
        self.assertEqual(plate_sizes['P114119'], '96')
        self.assertGreater(len(groups[0][2]), 1)
        self.assertGreater(len(groups[1][2]), 1)

    def test_groups_interleaved_rows_without_mixing_plate_types(self):
        rows = [
            ['P100001', 'A01', 'C1', 'B1', 'DMSO', '1', '100', '384'],
            ['P100002', 'A01', 'C1', 'B1', 'DMSO', '1', '50', '96'],
            ['P100001', 'A02', 'C2', 'B2', 'DMSO', '1', '100', '384'],
        ]

        groups = group_echo_rows_by_plate(rows)

        self.assertEqual(
            groups,
            [
                (
                    'P100001',
                    '384',
                    [
                        ['P100001', 'A01', 'C1', 'B1', 'DMSO', '1', '100'],
                        ['P100001', 'A02', 'C2', 'B2', 'DMSO', '1', '100'],
                    ],
                ),
                (
                    'P100002',
                    '96',
                    [['P100002', 'A01', 'C1', 'B1', 'DMSO', '1', '50']],
                ),
            ],
        )

    def test_rejects_conflicting_sizes_for_the_same_plate(self):
        rows = [
            ['P100001', 'A01', 'C1', 'B1', 'DMSO', '1', '100', '384'],
            ['P100001', 'A02', 'C2', 'B2', 'DMSO', '1', '100', '96'],
        ]

        with self.assertRaisesRegex(ValueError, 'different plate sizes'):
            group_echo_rows_by_plate(rows)


if __name__ == '__main__':
    unittest.main()
