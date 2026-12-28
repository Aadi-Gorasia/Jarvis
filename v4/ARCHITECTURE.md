# Cloud-first Jarvis v4

The earlier macOS assistant remains available. V4 uses OpenJarvis's actual inference adapters, message types and event primitives rather than duplicating an AI client. The desktop is a thin local tool and voice client; reasoning defaults to an explicitly selected free-tier hosted model. The local Ollama service can forward authorized cloud requests without an additional desktop API key. A separately deployable authenticated reasoning gateway supports OpenRouter's free router; it must have its own configured credentials.

## Trust boundaries

- Explicit cloud mode sends the current question to the chosen hosted inference provider. Local history, files, screen content and study records are not silently uploaded. Private tool results remain local unless a deliberately reviewed sharing action is added.
- Tools are registered by capability. Direct, explicit app and workspace operations are bounded; no arbitrary shell, credential access, security bypass or destructive operations.
- The gateway has no desktop execution authority, no public unauthenticated inference endpoint, and no personal memory database.
- Free tiers are quota-limited; quota errors are reported and the desktop may offer a local model. No paid-provider fallback is automatic.
- No secrets, machine paths or personal records are committed.

## Milestones
1. Provider routing and OpenJarvis engine integration.
2. Local tools, session storage, native client and personality configuration.
3. Authenticated cloud gateway, deployment configuration, automated tests and documentation.
4. Live verification on the desktop; publish the branch and record deployment prerequisites.
