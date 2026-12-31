# Start offline

Open RECALL.html, or run python app.py and visit http://127.0.0.1:8765/. See CHECKLIST.md. Use the recorded proof for judging. Never send credentials in chat.

## Optional integration reference

The original Meko Cloud run is complete. No key is bundled. No Cloud calls are part of the replay, receipt checker or smoke tests. Only with separate authorization for a new test, use a dedicated synthetic datapack, enable conversation search, check remaining free quota and use the minimum conversation read/write privileges. Meko API keys are account-wide. Keep any future temporary key private and revoke it after use.

verify.py is an optional launcher. Its cloud mode prompts in a terminal for the pack UUID and a hidden read/write key. Browser and local modes are experimental. Its SDK bootstrap can install mcp==1.29.0. verify_context.py writes a policy and up to 30 decisions. verify_remote.py checks readback. resume_trace.py was used for the recorded recovery and must not be rerun against the archive. verify_cloud.py tests only artifact storage. New runs can consume quota. The updated retry path has not been exercised against Cloud since recovery.

[Official MCP reference](https://docs.mekodata.ai/reference/mcp-server/) · [API key scope](https://docs.mekodata.ai/use-meko/api-keys/)
