import argparse
import csv
import json
import time

from thorlabs_ipm import (
    AVERAGE_TIME_OPTIONS,
    DEFAULT_AVERAGE_TIME_MS,
    DEFAULT_CARD,
    DEFAULT_HOST,
    DEFAULT_PORT,
    DEFAULT_WAVELENGTH_NM,
    IpmClient,
    closest_average_time_option,
    format_measurement,
)


CSV_FIELDS = [
    "timestamp",
    "power_dbm",
    "s1",
    "s2",
    "s3",
    "dop_percent",
    "azimuth_deg",
    "ellipticity_deg",
    "raw",
]


def parse_args():
    parser = argparse.ArgumentParser(description="Thorlabs IPM5300/TXP measurement client")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--card", default=DEFAULT_CARD)
    parser.add_argument("--wavelength-nm", type=float, default=DEFAULT_WAVELENGTH_NM)
    parser.add_argument("--average-time-ms", type=float, default=DEFAULT_AVERAGE_TIME_MS)
    parser.add_argument("--skip-open", action="store_true", help="Skip the initial IPM card-open command")
    parser.add_argument("--skip-init", action="store_true", help="Skip initialization and assume the session is ready")
    parser.add_argument("--full-init", action="store_true", help="Replay the longer initialization sequence captured from the vendor software")
    parser.add_argument("--debug", action="store_true", help="Print each command and response")
    parser.add_argument("--count", type=int, default=1, help="Number of measurements to read; 0 means forever")
    parser.add_argument("--interval", type=float, default=0.2, help="Delay between measurements")
    parser.add_argument("--jsonl", action="store_true", help="Print each measurement as JSON Lines")
    parser.add_argument("--csv", help="Append measurements to this CSV file")
    parser.add_argument("--no-raw", action="store_true", help="Hide raw protocol frame in plain-text output")
    return parser.parse_args()


def main():
    args = parse_args()
    average_option = closest_average_time_option(args.average_time_ms)

    csv_file = None
    csv_writer = None
    try:
        if args.csv:
            csv_file = open(args.csv, "a", newline="", encoding="utf-8")
            csv_writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
            if csv_file.tell() == 0:
                csv_writer.writeheader()

        with IpmClient.connect(args.host, args.port, debug=args.debug) as client:
            print(f"Connected to {args.host}:{args.port}")

            if not args.skip_open:
                client.open_card(args.card)
                print(f"Opened IPM card: {args.card}")

            if not args.skip_init:
                client.initialize(
                    wavelength_nm=args.wavelength_nm,
                    average_time_ms=args.average_time_ms,
                    full_init=args.full_init,
                )
                print(
                    "Initialized measurement stream "
                    f"(wavelength={args.wavelength_nm:g} nm, "
                    f"average_time={average_option['ms']:g} ms)"
                )

            index = 0
            while args.count == 0 or index < args.count:
                measurement = client.query_measurement()

                if args.jsonl:
                    print(json.dumps(measurement, ensure_ascii=False))
                else:
                    print(format_measurement(measurement, include_raw=not args.no_raw))

                if csv_writer:
                    csv_writer.writerow({field: measurement[field] for field in CSV_FIELDS})
                    csv_file.flush()

                index += 1
                if args.count == 0 or index < args.count:
                    time.sleep(args.interval)
    finally:
        if csv_file:
            csv_file.close()


if __name__ == "__main__":
    main()
