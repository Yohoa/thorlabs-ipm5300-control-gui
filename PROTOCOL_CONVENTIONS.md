# Protocol And Data Conventions

Version: 1.3

These notes document the reverse-engineered protocol subset used by this project. The goal is practical reproducibility, not a complete vendor protocol specification.

## Connection

- Instrument host: `192.168.144.128`
- Instrument TCP port: `2402`
- Local host observed in the lab: `192.168.144.1`
- Vendor executable observed: `TXP_Polarization_Tools.exe`
- Device shown by protocol: `IPM5300 inline polarimeter`
- Card string observed: `CARDIS-P53 at 192.168.248.1`

The protocol is ASCII CSV-like text over TCP. Lines are terminated with CRLF:

```text
\r\n
```

## Message Shape

Request:

```text
<seq>,<command>,<arguments...>\r\n
```

Response:

```text
<seq>,,<values...>\r\n
```

Simple acknowledgements may look like:

```text
<seq>,\r\n
```

The sequence id is uppercase hexadecimal. The client starts around `0x40`, increments by one per command, and wraps after `0xFF` back to `0x01`.

## Startup Sequence Used Here

Open the IPM card:

```text
<seq>,1,"IPM","CARDIS-P53 at 192.168.248.1",1,
```

Initial setup:

```text
<seq>,4
<seq>,5,E00
<seq>,F,927C0
```

Poll status with command `10` until the response is no longer busy. In captured traffic, busy responses looked like:

```text
<seq>,,,1
```

Ready responses looked like either:

```text
<seq>,,
```

or:

```text
<seq>,,10000001,
```

Apply measurement settings:

```text
<seq>,4011,
<seq>,4019,<wavelength_float32_be_hex>
<seq>,4031,,<average_time_index_hex>,
<seq>,4011,
```

## Measurement Query

The project performs:

```text
<seq>,10
<seq>,4038,
```

The `4038` response contains seven big-endian IEEE754 float32 values encoded as 8-character hex strings:

```text
<seq>,,<P>,<s1>,<s2>,<s3>,<DOP>,<Az>,<El>
```

Field order:

1. `power_dbm`
2. `s1`
3. `s2`
4. `s3`
5. `dop_percent`
6. `azimuth_deg`
7. `ellipticity_deg`

Example:

```text
AF,,C1D9C290,BE152434,BF79102C,3E37E26C,42BDF5D6,C2450737,40A58510
```

Decoded approximately:

```text
P=-27.22 dBm
s1=-0.146
s2=-0.973
s3=0.180
DOP=94.98 %
Az=-49.26 deg
El=5.17 deg
```

## Wavelength Convention

GUI and CLI accept wavelength in nanometers:

```text
wavelength_nm
```

The instrument command `4019` expects meters encoded as big-endian float32 hex:

```text
wavelength_m = wavelength_nm * 1e-9
```

Example:

```text
1550 nm -> 1.55e-6 m -> 35D00998
```

Command:

```text
<seq>,4019,35D00998
```

## Average-Time Convention

GUI and CLI accept:

```text
average_time_ms
```

The instrument command uses an index:

```text
<seq>,4031,,<index_hex>,
```

Known options:

| Index | Time |
|---:|---:|
| `0` | `0.001 ms` |
| `1` | `0.003 ms` |
| `2` | `0.01 ms` |
| `3` | `0.03 ms` |
| `4` | `0.1 ms` |
| `5` | `0.3 ms` |
| `6` | `1 ms` |
| `7` | `3 ms` |
| `8` | `10 ms` |
| `9` | `30 ms` |
| `A` | `100 ms` |
| `B` | `300 ms` |
| `C` | `1000 ms` |
| `D` | `3000 ms` |
| `E` | `10000 ms` |

The client chooses the closest known option.

## Data Naming Conventions

Use units in field names:

- `timestamp`: local ISO 8601 timestamp with timezone.
- `power_dbm`: optical power in dBm.
- `s1`, `s2`, `s3`: raw Stokes coordinates returned by the instrument.
- `dop_percent`: degree of polarization in percent.
- `azimuth_deg`: polarization azimuth in degrees.
- `ellipticity_deg`: polarization ellipticity in degrees.
- `raw_values`: list of raw 8-character float32 hex strings.
- `raw`: full raw protocol response line.

GUI CSV exports add:

- `cal_s1`
- `cal_s2`
- `cal_s3`
- `calibration`

These calibrated fields are display coordinates after applying the browser-local sphere calibration matrix. They do not replace raw data.

## Sphere Calibration Convention

Calibration is a 3D rotation matrix applied only in the browser display layer:

```text
calibrated_vector = calibration_matrix * raw_vector
```

The current project supports:

- `Current -> +S3`
- `Logged Mean -> +S3`
- `Clear Calibration`

Browser storage key:

```text
thorlabs_ipm_sphere_calibration_v1
```

The calibration object includes:

- `enabled`
- `matrix`
- `label`
- `source`
- `createdAt`

## Known Protocol Commands Used

| Command | Purpose in this project |
|---|---|
| `1,"IPM",...` | open IPM card/session |
| `4` | startup command observed in vendor sequence |
| `5,E00` | startup command observed in vendor sequence |
| `F,927C0` | startup command observed in vendor sequence |
| `10` | status / keepalive |
| `32,` | serial/device info query in captured traffic |
| `33,` | device name query |
| `4011,` | apply/start/commit style command observed around settings |
| `4019,<hex>` | set wavelength |
| `4031,,<idx>,` | set average time index |
| `4038,` | read current measurement |
| `4034,<idx>` | average-time option metadata query in captured traffic |
| `4068,` | power range metadata query in captured traffic |

Commands beyond this subset should be treated as unknown until captured and compared.

## Error/Status Notes

Captured responses such as:

```text
<seq>,12
<seq>,23
```

appeared when commands were sent too early before the instrument was ready. The client therefore waits for readiness after the initial `4`, `5,E00`, and `F,927C0` startup commands.
