import csv
import re


ECHO_IMPORT_HEADERS = (
    'Destination Plate Barcode',
    'Destination Plate Type',
    'Destination Well',
    'Sample ID',
    'Sample Name',
    'Fluid Type',
    'Sample Comment',
    'Actual Volume',
)


def infer_echo_plate_size(destination_plate_type):
    """Return the supported plate size embedded in an Echo plate type."""
    matches = set(
        re.findall(
            r'(?<!\d)(1536|384|96)(?!\d)',
            str(destination_plate_type or ''),
        )
    )
    if len(matches) != 1:
        return ''
    return matches.pop()


def normalize_echo_well(well):
    """Normalize an Echo well name to a zero-filled column number."""
    match = re.match(r'^([A-Za-z]+)(\d+)$', str(well or '').strip())
    if not match:
        return str(well or '').strip()
    return f'{match.group(1).upper()}{int(match.group(2)):02d}'


def read_echo_details(file_path):
    """
    Read Echo details and append the inferred plate size to each import row.

    Rows are returned as:
    [plate id, well, compound id, batch, form, concentration,
     volume, plate size]
    """
    import_data = []
    in_details_section = False
    headers = None

    with open(file_path, 'r', encoding='utf-8-sig', newline='') as echo_file:
        reader = csv.reader(echo_file)
        for values in reader:
            stripped_values = [value.strip() for value in values]
            if not in_details_section:
                if stripped_values and stripped_values[0] == '[DETAILS]':
                    in_details_section = True
                continue

            if headers is None:
                if not stripped_values or not any(stripped_values):
                    continue
                headers = stripped_values
                missing_headers = set(ECHO_IMPORT_HEADERS).difference(headers)
                if missing_headers:
                    missing = ', '.join(sorted(missing_headers))
                    raise ValueError(f'Echo details are missing columns: {missing}')
                continue

            if not stripped_values or not any(stripped_values):
                break

            row = dict(zip(headers, stripped_values))
            plate_id = row.get('Destination Plate Barcode', '')
            well = normalize_echo_well(row.get('Destination Well', ''))

            if not plate_id or not well:
                continue

            import_data.append([
                plate_id,
                well,
                row.get('Sample ID', ''),
                row.get('Sample Name', ''),
                row.get('Fluid Type', ''),
                row.get('Sample Comment', ''),
                row.get('Actual Volume', ''),
                infer_echo_plate_size(row.get('Destination Plate Type', '')),
            ])

    if not in_details_section or headers is None:
        raise ValueError('Echo file does not contain a [DETAILS] section')

    return import_data


def group_echo_rows_by_plate(rows):
    """Group 8-column Echo import rows by plate while preserving plate order."""
    grouped_rows = {}
    plate_order = []

    for row in rows:
        if len(row) != 8:
            raise ValueError('Echo import rows must include an inferred plate size')

        plate_id = str(row[0]).strip()
        plate_size = str(row[7]).strip()
        if not plate_id:
            raise ValueError('Echo import row is missing a plate ID')
        if plate_size not in ('96', '384', '1536'):
            raise ValueError(
                f'Could not determine plate size for destination plate {plate_id}'
            )

        if plate_id not in grouped_rows:
            grouped_rows[plate_id] = {
                'plate_size': plate_size,
                'rows': [],
            }
            plate_order.append(plate_id)
        elif grouped_rows[plate_id]['plate_size'] != plate_size:
            raise ValueError(
                f'Destination plate {plate_id} has different plate sizes in the Echo file'
            )

        grouped_rows[plate_id]['rows'].append(list(row[:7]))

    return [
        (
            plate_id,
            grouped_rows[plate_id]['plate_size'],
            grouped_rows[plate_id]['rows'],
        )
        for plate_id in plate_order
    ]
