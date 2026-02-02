# mcp-agent-skills

Model Context Protocol (MCP) server that exposes a dynamic agent-skills system. Agents discover skills at runtime, read their instructions, and then execute scripts in a sandboxed environment.  

![Infographics](./assets/infographics.png)

## Overview

- Progressive disclosure: agents call `list_skills`, read `SKILL.md`, then execute scripts.
- Two backends: local filesystem or S3-compatible object store with caching.
- Sandboxed execution: scripts run inside the container with strict path validation.

## Architecture

- `server.py`: MCP server exposing the tools.
- `skill_store.py`: local + object store backends, cache-on-demand for S3.
- `skills/`: skill folders following the agentskills.io spec.

```mermaid
flowchart TB
    subgraph Agent["AI Agent / Client"]
        A1[list_skills]
        A2[read_skill_instructions]
        A3[run_skill_script]
    end

    subgraph MCPServer["MCP Server (Docker Container)"]
        direction TB
        S1[server.py<br/>FastMCP Server]
        S2[skill_store.py]
        
        subgraph Backends["Storage Backends"]
            B1[LocalSkillStore<br/>Filesystem]
            B2[ObjectSkillStore<br/>S3-Compatible]
        end
        
        subgraph Skills["Skills Repository"]
            SK1[SKILL.md<br/>Metadata & Instructions]
            SK2[scripts/<br/>Executable Code]
        end
    end

    Agent -->|HTTP/MCP| MCPServer
    S1 --> S2
    S2 --> Backends
    Backends --> Skills

    style Agent fill:#e1f5fe
    style MCPServer fill:#fff3e0
    style Skills fill:#e8f5e9
```

### Skill Lifecycle

```mermaid
sequenceDiagram
    participant A as AI Agent
    participant M as MCP Server
    participant S as Skills Store

    A->>M: list_skills()
    M->>S: Scan for SKILL.md files
    S-->>M: Return skill metadata
    M-->>A: Available skills list

    A->>M: read_skill_instructions(skill_name)
    M->>S: Read SKILL.md content
    S-->>M: Return instructions
    M-->>A: SKILL.md content

    A->>M: run_skill_script(skill, script, args)
    M->>S: Validate & execute script
    S-->>M: Return output
    M-->>A: STDOUT/STDERR
```

## Quick Start (Local Filesystem)

1. Copy config and set local backend:

```bash
cp .env.example .env
```

2. Run the server with Docker Compose:

```bash
docker compose -f docker-compose.local.yml up --build
```

The server listens on `http://localhost:8018` using MCP streamable HTTP transport.

## Object Store Backend (S3-Compatible)

Use `SKILLS_BACKEND=object_store` and set `OBJECT_STORE_*` variables. For LocalStack setup and workflows, see:

- `docs/localstack-s3-setup.md`

Example compose file for LocalStack:

```bash
docker compose -f docker-compose.localstack.yml up --build
```

## Skills Layout

```
skills/
└── my-new-skill/
    ├── SKILL.md
    └── scripts/
        ├── run_task.py
        └── helper.sh
```

`SKILL.md` should include frontmatter:

```
---
name: my-new-skill
description: Short, one-line description.
---
```

## MCP Tools

- `list_skills()`: list available skills and descriptions.
- `read_skill_instructions(skill_name)`: return the `SKILL.md` content.
- `run_skill_script(skill_name, script_name, args)`: execute `.py`, `.sh`, or `.js` scripts (60s timeout).

## Configuration

Core environment variables (see `.env.example`):

| Variable | Default | Description |
| --- | --- | --- |
| `SKILLS_DIR` | `/data/skills` | Skill directory for local backend |
| `SKILLS_BACKEND` | `local` | `local` or `object_store`/`s3` |
| `SKILLS_CACHE_DIR` | `/data/cache` | Cache path for object store |
| `OBJECT_STORE_ENDPOINT` | - | S3 endpoint (host:port) |
| `OBJECT_STORE_ACCESS_KEY` | - | S3 access key |
| `OBJECT_STORE_SECRET_KEY` | - | S3 secret key |
| `OBJECT_STORE_REGION` | `us-east-1` | S3 region |
| `OBJECT_STORE_BUCKET` | - | S3 bucket containing skills |
| `OBJECT_STORE_SECURE` | `false` | Use HTTPS for S3 connection |

## Security Notes

### Script Execution Security

- **Path Traversal Prevention**: All script paths are validated to ensure scripts can only be executed from within their respective skill's `scripts/` directory. Uses `Path.resolve()` and `Path.is_relative_to()` checks to prevent access outside the allowed boundary.
- **Skill Name Validation**: Skill names are validated to prevent path traversal attacks. Prohibits `..`, `/`, and `\` characters in skill names.
- **Script Timeout**: All scripts are executed with a 60-second timeout to prevent runaway processes.
- **Extension Whitelist**: Only `.py`, `.sh`, and `.js` file extensions are allowed for script execution.

### Object Store Security

- **Credential Validation**: Server validates object store credentials at startup and will fail fast if insecure defaults are detected.

### Container Security

- The server runs in a containerized environment with the MCP server and skill storage backends isolated from the host system.
- When using the object store backend, skills are cached locally but synchronized from remote S3-compatible storage.

### Security Best Practices

1. **Never use default credentials** in production environments
2. **Use HTTPS** for object store connections (`OBJECT_STORE_SECURE=true`)
3. **Restrict skill script permissions** to read-only where possible
4. **Monitor script execution** for unexpected behavior or timeouts
5. **Keep skill dependencies updated** and audit third-party code in scripts

### Known Limitations

- Scripts run within the same container as the MCP server (no additional process isolation)
- No built-in resource limits (CPU, memory) on individual script executions
- No network isolation for scripts (they can access external resources if the container has network access)

## Future Enhancements

The following features are planned for future releases:

### 1. Team-Specific Skills Directories

Support for team-specific skills directories that allow teams to maintain their own specialized skills while still accessing shared global skills.

- Multiple skills directories with priority-based resolution (team skills override global)
- Team isolation with separate directory structures
- Optional team context parameter for all MCP tools
- Backward compatibility with existing single-directory configuration


### 2. Worker Container for Script Isolation

Dedicated worker container that isolates skill script execution with support for additional languages and better resource management.

- HTTP REST API for script execution (stateless, simple, testable)
- TypeScript support via `tsx` runtime
- Per-script resource limits and timeouts
- Read-only volume mounts for security
- Container security hardening (non-root user, dropped capabilities)
- Independent scaling of worker instances
- Defense-in-depth path validation


### 3. AWS STS Assume Role Authentication

Migration from static AWS access keys to AWS STS (Security Token Service) assume role authentication for enhanced security.

- Support for three authentication methods:
  - **Static keys**: Existing access key/secret key (backward compatible)
  - **STS assume role**: Temporary credentials via role assumption
  - **IAM instance role**: Automatic credential detection on EC2/ECS/EKS
- Automatic credential refresh before expiration
- Cross-account access support
- Session duration configuration (900-43200 seconds)
- External ID support for additional security
- CloudTrail audit logging  

### 4. Additional Future Enhancements

- **Skill inheritance**: Allow team skills to extend/override only parts of global skills
- **Access control**: Add authentication to restrict team skill access
- **Dynamic reload**: Watch for changes in team directories without restart
- **Worker pooling**: Multiple worker replicas with load balancing
- **Streaming output**: WebSocket/SSE for real-time script output



