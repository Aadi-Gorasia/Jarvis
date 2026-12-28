# Runtime service template

This directory contains a provider-neutral Linux service template for the loopback inference gateway. It assumes an independently authorized host, a provisioned Python 3.12 OpenJarvis environment, a separately installed and configured Ollama server bound to loopback, and a model already available on the host. It does not create cloud accounts, access payment resources, install agents, expose ports, or grant computer permissions.

The service configuration assumes:
- source installed at `/opt/jarvis/v4`;
- Python environment at `/opt/jarvis/.venv`;
- a private operator-managed environment file at `/etc/jarvis/gateway.env`;
- managed private, durable state under `/var/lib/jarvis-gateway`;
- a local inference worker reachable on loopback port 11434.

The template runs with a dynamic non-root user, restricted filesystem permissions and loopback-only networking. It is intentionally disconnected from user personal files, the desktop and external providers. Inference is authentication-gated and quota-limited.

For remote usage, a qualified infrastructure administrator must independently validate the host, configure a separate TLS reverse proxy and check the end-to-end connection using synthetic prompts. The service itself is not publicly exposed. No private prompt, model-provider credential or local study data is included here.

The service template has not yet been started on a real Linux host. Validate the runtime paths, systemd features, model availability, network policy and resource limits in the chosen environment before activation. The gateway can serve a modest CPU model; inference speed and model quality depend on the separately available hardware.
