import socket
import struct
import time
from datetime import datetime, timezone


DEFAULT_HOST = "192.168.144.128"
DEFAULT_PORT = 2402
DEFAULT_CARD = "CARDIS-P53 at 192.168.248.1"
DEFAULT_WAVELENGTH_NM = 1550.0
DEFAULT_AVERAGE_TIME_MS = 10.0


INITIAL_SETUP_COMMANDS = [
    "4",
    "5,E00",
    "F,927C0",
]


AVERAGE_TIME_OPTIONS = [
    {"index": 0x0, "microseconds": 1, "ms": 0.001},
    {"index": 0x1, "microseconds": 3, "ms": 0.003},
    {"index": 0x2, "microseconds": 10, "ms": 0.01},
    {"index": 0x3, "microseconds": 30, "ms": 0.03},
    {"index": 0x4, "microseconds": 100, "ms": 0.1},
    {"index": 0x5, "microseconds": 300, "ms": 0.3},
    {"index": 0x6, "microseconds": 1000, "ms": 1.0},
    {"index": 0x7, "microseconds": 3000, "ms": 3.0},
    {"index": 0x8, "microseconds": 10000, "ms": 10.0},
    {"index": 0x9, "microseconds": 30000, "ms": 30.0},
    {"index": 0xA, "microseconds": 100000, "ms": 100.0},
    {"index": 0xB, "microseconds": 300000, "ms": 300.0},
    {"index": 0xC, "microseconds": 1000000, "ms": 1000.0},
    {"index": 0xD, "microseconds": 3000000, "ms": 3000.0},
    {"index": 0xE, "microseconds": 10000000, "ms": 10000.0},
]


CAPTURED_FULL_INIT_COMMANDS = [
    "32,",
    "4020",
    "401A",
    "4034,",
    "4034,1",
    "4034,2",
    "4034,3",
    "4034,4",
    "4034,5",
    "4034,6",
    "4034,7",
    "4034,8",
    "4034,9",
    "4034,A",
    "4034,B",
    "4034,C",
    "4034,D",
    "4034,E",
    "4011,",
    "4043",
    "4032,",
    "4034,2",
    "4034,3",
    "4034,4",
    "4034,5",
    "4034,6",
    "4034,7",
    "4034,8",
    "4034,9",
    "4034,A",
    "4034,B",
    "4032,1",
    "4034,",
    "4034,1",
    "4034,2",
    "4034,3",
    "4034,4",
    "4034,5",
    "4034,6",
    "4034,7",
    "4034,8",
    "4034,9",
    "4034,A",
    "4034,B",
    "4034,C",
    "4034,D",
    "4034,E",
    "4034,6",
    "10",
    "4068,",
    "33,",
]


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="milliseconds")


def encode_float32_be(value):
    return struct.pack(">f", float(value)).hex().upper()


def decode_float32_be(hex_value):
    return struct.unpack(">f", bytes.fromhex(hex_value))[0]


def wavelength_nm_to_hex(wavelength_nm):
    return encode_float32_be(float(wavelength_nm) * 1e-9)


def closest_average_time_option(average_time_ms):
    target = float(average_time_ms)
    return min(AVERAGE_TIME_OPTIONS, key=lambda option: abs(option["ms"] - target))


def read_line(sock, timeout=3.0):
    sock.settimeout(timeout)
    chunks = []

    while True:
        data = sock.recv(1)
        if not data:
            raise ConnectionError("Connection closed while waiting for a line")

        chunks.append(data)
        if data == b"\n":
            return b"".join(chunks).decode("ascii", errors="replace").strip()


class IpmClient:
    def __init__(self, sock, sequence=0x40, debug=False):
        self.sock = sock
        self.sequence = sequence
        self.debug = debug

    @classmethod
    def connect(cls, host=DEFAULT_HOST, port=DEFAULT_PORT, timeout=3.0, debug=False):
        sock = socket.create_connection((host, int(port)), timeout=timeout)
        return cls(sock, debug=debug)

    def close(self):
        self.sock.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()

    def next_seq(self):
        seq = f"{self.sequence:X}"
        self.sequence += 1
        if self.sequence > 0xFF:
            self.sequence = 1
        return seq

    def read_response(self, seq):
        while True:
            line = read_line(self.sock)
            if self.debug:
                print(f"< {line}")
            if line and line.split(",", 1)[0] == seq:
                return line

    def send(self, body):
        seq = self.next_seq()
        line = f"{seq},{body}"
        if self.debug:
            print(f"> {line}")
        self.sock.sendall((line + "\r\n").encode("ascii"))
        return self.read_response(seq)

    def open_card(self, card=DEFAULT_CARD):
        response = self.send(f'1,"IPM","{card}",1,')
        expected = f"{int(response.split(',', 1)[0], 16):X},"
        if response != expected:
            raise RuntimeError(f"Unexpected open-card response: {response!r}")
        return response

    def wait_until_ready(self, attempts=150, interval=0.1):
        last_response = None

        for _ in range(attempts):
            last_response = self.send("10")
            parts = last_response.split(",")

            if len(parts) < 4 or parts[3] != "1":
                return last_response

            time.sleep(interval)

        raise TimeoutError(f"Instrument did not become ready; last status was {last_response!r}")

    def initialize(self, wavelength_nm=DEFAULT_WAVELENGTH_NM, average_time_ms=DEFAULT_AVERAGE_TIME_MS, full_init=False):
        for body in INITIAL_SETUP_COMMANDS:
            self.send(body)

        self.wait_until_ready()

        if full_init:
            for body in CAPTURED_FULL_INIT_COMMANDS:
                self.send(body)

        self.apply_settings(wavelength_nm=wavelength_nm, average_time_ms=average_time_ms)

    def apply_settings(self, wavelength_nm=None, average_time_ms=None):
        responses = {}

        self.send("4011,")

        if wavelength_nm is not None:
            wavelength_hex = wavelength_nm_to_hex(wavelength_nm)
            responses["wavelength"] = self.send(f"4019,{wavelength_hex}")

        if average_time_ms is not None:
            option = closest_average_time_option(average_time_ms)
            responses["average_time"] = self.send(f"4031,,{option['index']:X},")
            responses["average_time_option"] = option

        responses["apply"] = self.send("4011,")
        return responses

    def query_measurement(self):
        self.send("10")
        line = self.send("4038,")

        parts = line.split(",")
        if len(parts) < 9 or parts[1] != "":
            raise RuntimeError(f"Unexpected measurement response: {line!r}")

        raw_values = parts[2:9]
        values = [decode_float32_be(value) for value in raw_values]
        return {
            "timestamp": now_iso(),
            "power_dbm": values[0],
            "s1": values[1],
            "s2": values[2],
            "s3": values[3],
            "dop_percent": values[4],
            "azimuth_deg": values[5],
            "ellipticity_deg": values[6],
            "raw_values": raw_values,
            "raw": line,
        }

    def query_device_name(self):
        return self.send("33,")

    def query_serial_info(self):
        return self.send("32,")


def format_measurement(measurement, include_raw=True):
    text = (
        "{timestamp}  "
        "P={power_dbm:.2f} dBm, "
        "s1={s1:.3f}, s2={s2:.3f}, s3={s3:.3f}, "
        "DOP={dop_percent:.2f} %, "
        "Az={azimuth_deg:.2f} deg, El={ellipticity_deg:.2f} deg"
    ).format(**measurement)

    if include_raw:
        text += f"  raw={measurement['raw']}"

    return text
