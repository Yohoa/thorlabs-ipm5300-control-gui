# Contributing

Contributions are welcome, especially:

- Confirming protocol behavior on other IPM5300/TXP devices.
- Adding offline Three.js vendoring.
- Improving documentation and screenshots.
- Adding safe read-only metadata queries.
- Adding tests for protocol decoding.

## Development Notes

- Keep instrument-write commands conservative.
- Preserve raw data fields when adding calibrated or derived values.
- Document every newly understood protocol command in `PROTOCOL_CONVENTIONS.md`.
- Avoid committing captured lab data, `.pcapng` files, logs, or CSV outputs.

## Testing

Basic syntax check:

```powershell
py -B -m py_compile .\thorlabs_ipm.py .\thorlabs_ipm_demo.py .\thorlabs_ipm_web.py
```

Start the GUI:

```powershell
py -B .\thorlabs_ipm_web.py --bind 127.0.0.1 --http-port 8765
```
