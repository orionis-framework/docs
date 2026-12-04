"""Atomically publish inventory tables in the format used by the release audit."""

import csv


def write(path, fields, records):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8", newline="") as stream:
        output = csv.DictWriter(
            stream, fieldnames=fields, delimiter="\t", lineterminator="\n"
        )
        output.writeheader()
        output.writerows(records)
    tmp.replace(path)
