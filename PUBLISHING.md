# Publishing To GitHub

Suggested repository name:

```text
thorlabs-ipm5300-control-gui
```

Suggested description:

```text
Open-source Python and Three.js GUI for controlling and logging a Thorlabs IPM5300 inline polarimeter over LAN.
```

Suggested topics:

```text
thorlabs, polarimeter, ipm5300, photonics, lab-automation, python, threejs, instrumentation
```

## Option A: Create The Repository On GitHub.com

1. Go to GitHub and create a new public repository named:

   ```text
   thorlabs-ipm5300-control-gui
   ```

2. Do not initialize it with a README, license, or `.gitignore`; this project already has those.

3. Run these commands from this folder:

   ```powershell
   git remote add origin https://github.com/<your-github-username>/thorlabs-ipm5300-control-gui.git
   git push -u origin main
   ```

## Option B: Use GitHub CLI

Install and log in:

```powershell
winget install --id GitHub.cli
gh auth login
```

Create and push:

```powershell
gh repo create thorlabs-ipm5300-control-gui --public --source . --remote origin --push --description "Open-source Python and Three.js GUI for controlling and logging a Thorlabs IPM5300 inline polarimeter over LAN."
```

## Release Checklist

- Confirm `README.md` starts with the correct version.
- Confirm `thorlabs_ipm_web.py` has the matching `APP_VERSION`.
- Confirm no lab data, `.pcapng`, `.csv`, `.log`, or `__pycache__` files are staged.
- Tag the first public version:

  ```powershell
  git tag v1.3
  git push origin v1.3
  ```
