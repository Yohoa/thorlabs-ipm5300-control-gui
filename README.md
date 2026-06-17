# Thorlabs IPM5300 Control GUI

Version: 1.3

A small open-source Python + browser GUI for controlling and logging data from a Thorlabs/TXP IPM5300 inline polarimeter over its LAN protocol.

This project was created because the vendor GUI is useful but not always convenient for automated experiments. It provides a lightweight web interface, a command-line logger, and protocol notes for people who want to build their own lab automation around the instrument.

> This project is not affiliated with, endorsed by, or supported by Thorlabs.

## Features

- TCP client for the IPM5300 LAN protocol.
- Three.js Poincare sphere with interactive rotation.
- Live optical power, DOP, Stokes vector, azimuth, and ellipticity display.
- `Start Logging` / `Stop Logging` data-point recording on the sphere.
- Timestamped raw protocol logging.
- CSV export with raw and calibrated Stokes fields.
- Browser-local sphere calibration stored in `localStorage`.
- Configurable wavelength and averaging time.
- Command-line logger for unattended data collection.
- Protocol and data-convention documentation.

## Repository Contents

```text
thorlabs_ipm.py             Protocol client and measurement decoding
thorlabs_ipm_demo.py        Command-line measurement logger
thorlabs_ipm_web.py         HTTP server and Three.js GUI
run_gui.bat                 Windows helper to start the GUI
PROTOCOL_CONVENTIONS.md     Reverse-engineered protocol notes
requirements.txt            Dependency note
LICENSE                     MIT license
CHANGELOG.md                Release notes
CONTRIBUTING.md             Contribution guide
SECURITY.md                 Safety and vulnerability reporting notes
PUBLISHING.md               GitHub publishing instructions
```

## Requirements

- Windows with Python available through `py`.
- A browser with WebGL support.
- Network access to `unpkg.com` for Three.js `0.160.0`.
- The polarimeter reachable on the LAN.

No extra Python packages are required.

The current defaults are:

```text
Instrument host: 192.168.144.128
Instrument port: 2402
Card string:     CARDIS-P53 at 192.168.248.1
```

These values can be edited in the GUI.

## Quick Start

Clone the repository or copy this folder, then run:

```powershell
py -B .\thorlabs_ipm_web.py --bind 127.0.0.1 --http-port 8765
```

Open:

```text
http://127.0.0.1:8765
```

On Windows, you can also double-click:

```text
run_gui.bat
```

If the GUI cannot connect, close the vendor Thorlabs software first. The instrument may allow only one TCP client at a time.

## Command-Line Examples

Read 5 samples:

```powershell
py -B .\thorlabs_ipm_demo.py --count 5
```

Log forever every 0.5 s and append to CSV:

```powershell
py -B .\thorlabs_ipm_demo.py --count 0 --interval 0.5 --csv ipm_log.csv
```

Set wavelength and averaging time:

```powershell
py -B .\thorlabs_ipm_demo.py --count 10 --wavelength-nm 1550 --average-time-ms 10
```

JSON Lines output:

```powershell
py -B .\thorlabs_ipm_demo.py --count 10 --jsonl
```

## GUI Notes

The `Measurement Settings` area is split into:

- `Current Config`: the currently applied connection and runtime configuration.
- `Set New Config`: editable fields that are applied with `Connect` or `Apply Settings`.

The Poincare sphere is Three.js-only. If Three.js cannot load, the GUI will show an error instead of falling back to a static canvas.

## Sphere Calibration

Sphere calibration is display-only. It does not change instrument settings or raw measurements.

- `Current -> +S3`: maps the current Stokes vector to `+S3`.
- `Logged Mean -> +S3`: maps the mean of logged vectors to `+S3`.
- `Clear Calibration`: restores the identity display transform.

Calibration is saved in browser `localStorage`:

```text
thorlabs_ipm_sphere_calibration_v1
```

CSV exports include both raw and calibrated Stokes fields:

```text
s1, s2, s3, cal_s1, cal_s2, cal_s3
```

## Protocol Documentation

See:

```text
PROTOCOL_CONVENTIONS.md
```

That file documents the observed message shape, startup sequence, measurement command `4038`, wavelength encoding, averaging-time indices, and data-field naming conventions.

## Safety

The known safe workflow is:

- Open the instrument session.
- Configure wavelength.
- Configure averaging time.
- Read measurements.

The GUI includes an advanced raw-command field for debugging. Do not send unknown write commands unless you have captured and understood the protocol behavior first. Be especially careful with commands that might reset, calibrate, save settings, or write persistent memory.

## Troubleshooting

Find a stale GUI server:

```powershell
netstat -ano | findstr :8765
```

Stop the relevant Python PID:

```powershell
Stop-Process -Id <PID>
```

Check whether the instrument TCP connection exists:

```powershell
netstat -ano | findstr 192.168.144.128
```

## License

MIT. See `LICENSE`.
