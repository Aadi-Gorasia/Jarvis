# Jarvis V4

A local-first personal technical assistant with an optional cloud reasoning route, built on real [OpenJarvis](https://github.com/open-jarvis/OpenJarvis) SDK components (pinned upstream commit in requirements.txt).

**Status:** development branch. Local operation does not require a cloud account. Hosted inference and infrastructure are not live until an eligible authorized account, free allowance and credentials are independently verified. No provider charges or paid fallback are authorized by this project.

## Requirements

- Python supported by the pinned OpenJarvis release; install requirements into a virtual environment.
- Local Ollama with a supported installed model (default `qwen2.5:3b`).
- macOS for the AppKit desktop client. Voice is optional and requires locally installed sounddevice, numpy, faster-whisper, openwakeword and cached models.

## Run
```sh
python -m pip install -r requirements.txt
python -m jarvis_v4.cli --doctor
python -m jarvis_v4.cli "system status"
python -m jarvis_v4.cli
```

The SDK can also be reused from an existing OpenJarvis virtual environment. Set `JARVIS_V4_PYTHON` for the native client to that interpreter when necessary.

## Local configuration

The private default config lives at `~/Library/Application Support/Jarvis V4/config.json`. Override its location with `JARVIS_V4_CONFIG`; override state with `JARVIS_V4_STATE`. Never commit personal records or keys.

Example:
```json
{
  "mode": "local",
  "local_model": "qwen2.5:3b",
  "humor": 30,
  "projects": {"example": "~/Projects/example"},
  "websites": {"portfolio": "https://example.com"},
  "cloud_enabled": false
}
```

Use “remember that …”, “show memory”, “list projects”, “open portfolio”, or “example git status”. Project data is read-only; model-generated shell commands and unrestricted permissions are deliberately unsupported.

## Hosting and cloud
Oracle and other CPU VMs can host a control plane, not a free frontier model. This release keeps desktop capabilities local. Cloud routing is disabled unless configured for an eligible, authorized account; availability and free allowance are not guaranteed. The implemented adapter is experimental, hasn't sent a live request, and has a local daily request cap (which is not a provider billing guarantee).

See [architecture](ARCHITECTURE.md) for boundaries and [OpenJarvis](https://github.com/open-jarvis/OpenJarvis) for upstream license and attribution.

## Native desktop

Build the app on macOS with `desktop/build.command`, then launch with `Start.command`. An existing OpenJarvis Python environment can be reused; otherwise create a Python 3.12 virtual environment in `.venv` and install `requirements.txt`. The release build is ad-hoc signed for local use, not notarized for distribution.

Use `Doctor.command` to verify the runtime, check model availability, run the unit suite and verify the local signature. For local macOS preferences, choose Jarvis V4 → Preferences. Stop interrupts active work and switches off the microphone. Voice permissions still require the OS's normal consent.

## References

- [Command guide](docs/COMMANDS.md)
- [Deployment and verification matrix](docs/DEPLOYMENT.md)
- [Linux service template](deploy/README.md)
- [Architecture](ARCHITECTURE.md)

The regression workflow uses a standard GitHub-hosted runner on the public repository and has passed the Linux test job. It installs the pinned SDK and uses only synthetic or mocked inputs.
