# Security And Lab Safety

This project controls laboratory instrumentation over a reverse-engineered TCP protocol. Treat it as experimental lab software.

## Supported Use

The currently documented safe subset is:

- Open the IPM session.
- Set wavelength.
- Set averaging time.
- Read measurements.

Avoid sending unknown write commands to a connected instrument. Unknown commands may reset the device, alter calibration, change persistent settings, or affect the experiment.

## Reporting Issues

If you find a protocol command that has side effects, document:

- Instrument model and firmware/software version if known.
- Exact command and response.
- The observed side effect.
- Whether the effect persisted after reconnect/reboot.

Do not publish private lab IP ranges, unpublished experimental data, or proprietary vendor files in public issues.
