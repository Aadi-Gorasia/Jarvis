# Jarvis V4 architecture

An original desktop command center using the pinned Apache-2.0 OpenJarvis upstream SDK for real model transport, event bus and tool types. The prior implementation stays on main.

- Mac client: native AppKit, explicit push-to-talk and optional local wake word.
- Model routing: local Ollama, plus an optional hosted OpenAI-compatible adapter for an eligible, explicitly authorized account with verified free allowance. The default is offline/local. No paid fallback.
- Capability boundary: local tools read configured project files, Git state, study data and explicit memory; user-authored commands can open configured apps/sites. The model cannot execute shell or arbitrary desktop actions. Cloud only receives the current explicitly confirmed prompt and built-in system instruction, never private context automatically. No cloud tools are exposed.
- State: local SQLite with private permissions, task list, explicit memory, bounded context history, usage counters and task events.
- Cloud hosting: CPU-only infrastructure can host a backend but is not equivalent to frontier inference. Oracle's current Always Free A1 allocation is 2 OCPUs and 12 GB; identity/payment verification is required and idle resources can be reclaimed. No Oracle tenancy was authorized or provisioned. See [Oracle Always Free documentation](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) and [Oracle FAQ](https://www.oracle.com/in/cloud/free/faq/).
- Deployment remains explicitly separate from desktop permissions. Do not expose a desktop control port or raw shell to the internet.

- Portable self-hosted gateway: loopback-only authenticated text inference with a strict schema, one active inference, durable daily quota, and a separate HTTPS client adapter. No data sync or desktop control. See deployment notes.
