# Mac Workspace / Jarvis
A native macOS productivity workspace and voice control assistant. This subproject is separate from the original Jarvis project at the repository root.

## Source history
See [release history](CHANGELOG.md). Public snapshots omit personal configuration, account information, local logs and signed binaries. Identifiers and greetings are generalized, so the public source is not byte-identical to the private native builds.

## Build
Requires a compatible macOS SDK, Xcode command-line tools and macOS support for the imported frameworks (including Foundation Models, where supported). Review the source and build script before running. The build script stages a candidate by default; it does not require installing over a running app. Grant microphone, speech, Calendar, Reminders and Accessibility access only when desired. Voice processing is local when supported; cloud integrations are opt-in. Configure project aliases and paths in local configuration, never in Git. The browser extension can be loaded separately for optional focus features. Use system controls to stop listening or end a focus session.

## Scope
The assistant supports workflows, keyboard navigation, calendar context, reviewed actions and typed requests. It does not have unrestricted system authority. Device-specific permission persistence, live speech quality and sleep/wake reliability require testing on the target machine.
