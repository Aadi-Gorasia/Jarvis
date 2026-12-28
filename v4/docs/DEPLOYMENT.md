# Deployment boundary

The local desktop is independent of the cloud service. It works without credentials and the model never receives a desktop shell, keychain access, or arbitrary network control. Private conversation history, projects, school records and notes are not synced or uploaded.

## Portable gateway

`python -m jarvis_v4.gateway` starts a loopback-only OpenAI-compatible inference service for a local Ollama model on an independently authorized host. It accepts only nonstreaming text prompts with an exact configured model. It rejects tools, large requests and concurrent inference; it enforces a daily limit, disables request logging and requires bearer authentication for inference. Its only unauthenticated route is a minimal health check. It never obtains or uses a cloud-provider API token and does not create cloud resources.

Parameters are documented in the gateway module. The service fails closed without a long private token. Do not put tokens in the repository, app bundle, screenshots or logs. Keep it bound to loopback; if a qualified infrastructure administrator exposes it, a TLS reverse proxy with strict body limits and rate limits is required. Directly exposing Ollama or the desktop application is unsupported.

The native client's self-hosted adapter accepts an explicit HTTPS origin only. All outbound inference is opt-in; it sends a single prompt and built-in system instruction, never local history or project results. The server is not a remote desktop controller. The local request cap is a resource guard, not a billing guarantee.

## Verification matrix

| Check | Current status |
|---|---|
| OpenJarvis SDK installed and imported on macOS | Verified |
| Native AppKit client signed and launched | Verified |
| Fresh local inference through SDK | Verified with Qwen 2.5 3B |
| Local project and JEE read-only integrations | Verified |
| App opening through bounded direct action | Verified with Calculator |
| Gateway request schema, authentication, quota and client interoperability | Unit tested using synthetic input and mock transport |
| Linux regression suite | Passed on GitHub Actions |
| Host provisioning, public TLS endpoint and real remote model | Pending independently authorized infrastructure |
| Voice dependencies, cached local models and macOS speech voice | Verified present; live microphone capture requires explicit local permission and was not exercised |
| Model latency, load and durability on remote hardware | Pending live evaluation |

Free CPU hosting does not provide frontier inference. Hosting eligibility, account access, available capacity and billing state must be established independently before deployment. There is no automated account setup, paid fallback, or implicit transmission of private data.

See the [Linux service template](../deploy/README.md) for the isolated runtime layout. It has not been tested on a deployed server.
