<!--
Sync Impact Report - Constitution Update
========================================
Version Change: N/A → 1.0.0
Date: 2026-02-01

Modified Principles:
- NEW: I. Code Quality First
- NEW: II. Maintainability & Clarity
- NEW: III. Performance Requirements
- NEW: IV. Testing Discipline
- NEW: V. Documentation Standards

Added Sections:
- Core Principles (5 principles)
- Quality Gates
- Development Standards
- Governance

Removed Sections:
- None (initial version)

Templates Requiring Updates:
✅ plan-template.md - Constitution Check section already references this file
✅ spec-template.md - Requirements section aligns with quality principles
✅ tasks-template.md - Task categorization supports testing and quality gates
✅ No commands directory exists yet

Follow-up TODOs:
- None - all placeholders filled
-->

# Agent Skills MCP Constitution

## Core Principles

### I. Code Quality First

**Non-negotiable rules:**

- All code MUST pass linting and type checking before commit
- No code duplication - extract reusable functions/classes after second occurrence
- Cyclomatic complexity MUST stay below 10 per function/method
- File length MUST NOT exceed 500 lines - refactor into modules if exceeded
- Functions MUST do one thing - maximum 50 lines, preferably under 30
- Magic numbers/strings MUST be replaced with named constants

**Rationale:** Quality issues compound exponentially. Enforcing quality at the
source prevents technical debt from accumulating and keeps the codebase
maintainable as it grows.

### II. Maintainability & Clarity

**Non-negotiable rules:**

- Variable/function names MUST be descriptive - no abbreviations except
  industry-standard (e.g., `url`, `api`, `id`)
- Comments MUST explain "why" not "what" - code should be self-documenting
- Dependencies MUST be pinned to specific versions
- Deprecated patterns MUST be migrated within one sprint of deprecation notice
- Every module MUST have a clear, single responsibility
- Interfaces/contracts MUST be defined before implementation

**Rationale:** Code is read 10x more than written. Optimizing for readability
and clear intent reduces onboarding time, debugging time, and maintenance cost.

### III. Performance Requirements

**Non-negotiable rules:**

- API endpoints MUST respond within 200ms (p95) for standard operations
- Database queries MUST use indexes - no full table scans in production
- Memory usage MUST stay below 100MB per container/process for this MCP server
- Script execution MUST timeout at 60 seconds maximum
- Resource cleanup MUST be explicit - no reliance on garbage collection for
  critical resources (files, connections, locks)
- Performance tests MUST be run for changes affecting critical paths

**Rationale:** Performance is a feature. Users perceive systems with <200ms
response times as instant. Performance issues discovered late require
architectural changes that are costly and risky.

### IV. Testing Discipline

**Non-negotiable rules:**

- Critical paths MUST have integration tests covering happy path + key edge
  cases
- Contract changes MUST have contract tests validating backward compatibility
- Tests MUST be independent - no shared state, no execution order dependencies
- Tests MUST fail first - verify tests fail before implementing the fix/feature
- Test coverage MUST be maintained or improved - no net decrease
- Flaky tests MUST be fixed within 24 hours or disabled with tracking issue

**Rationale:** Tests are executable documentation and safety nets. Integration
tests catch system-level issues. Contract tests prevent breaking changes.
Disciplined testing enables confident refactoring and rapid iteration.

### V. Documentation Standards

**Non-negotiable rules:**

- Public APIs/functions MUST have docstrings describing: purpose, parameters,
  return values, exceptions
- README MUST be accurate - update simultaneously with code changes affecting
  setup/usage
- Architecture decisions MUST be documented in ADRs (Architecture Decision
  Records)
- Breaking changes MUST be documented in CHANGELOG with migration guide
- Configuration options MUST be documented with examples in .env.example
- Every skill MUST have frontmatter with name and description in SKILL.md

**Rationale:** Documentation prevents knowledge silos. Self-documenting systems
enable autonomous operation by both humans and AI agents. Outdated documentation
is worse than no documentation - creates false confidence.

## Quality Gates

**GATE 1 - Pre-Implementation:**
- Constitution principles reviewed
- Performance requirements identified
- Testing strategy defined
- Complexity justified if violating simplicity rules

**GATE 2 - Pre-Commit:**
- All tests passing (if tests exist)
- Linting and type checking passing
- Code review completed (for multi-person teams)
- Documentation updated

**GATE 3 - Pre-Deploy:**
- Integration tests passing in staging environment
- Performance benchmarks within targets
- Backward compatibility verified (if applicable)
- CHANGELOG updated with user-facing changes

## Development Standards

### Code Organization

- Follow single project structure for this MCP server:
  - `src/` - production code
  - `tests/` - all test types (contract, integration, unit)
  - `skills/` - skill definitions following agentskills.io spec
  - `docs/` - user and developer documentation

### Dependency Management

- Pin all dependencies to specific versions in requirements.txt / package.json
- Document reason for adding new dependencies
- Review dependencies quarterly for security updates
- Remove unused dependencies immediately

### Security Requirements

- No secrets in code or environment variable defaults
- Validate all external inputs (user data, file paths, script arguments)
- Use principle of least privilege for file system access
- Log security events (authentication failures, path validation rejections)

### Performance Optimization

- Profile before optimizing - no premature optimization
- Cache expensive operations with TTL
- Use connection pooling for database/object store connections
- Implement pagination for list operations returning >100 items

## Governance

**Constitution Authority:**

This constitution supersedes all other development practices, conventions, and
guidelines. When in conflict, constitution principles take precedence.

**Amendment Process:**

1. Propose amendment with justification and impact analysis
2. Identify all affected templates, docs, and code
3. Create migration plan if breaking change
4. Update constitution version following semantic versioning
5. Propagate changes to dependent artifacts within same commit

**Versioning Policy:**

- **MAJOR**: Backward incompatible principle removal or redefinition
- **MINOR**: New principle added or section materially expanded
- **PATCH**: Clarifications, wording improvements, typo fixes

**Compliance Review:**

- All feature specifications MUST include Constitution Check section
- All implementation plans MUST verify compliance before Phase 0 research
- Code reviews MUST verify adherence to applicable principles
- Violations MUST be documented in Complexity Tracking table with justification

**Complexity Justification:**

When a principle must be violated (e.g., function exceeds 50 lines, cyclomatic
complexity above 10), document in the implementation plan:

- Which principle is violated
- Why the violation is necessary
- What simpler alternatives were considered and why rejected
- Mitigation plan to minimize impact

**Version**: 1.0.0 | **Ratified**: 2026-01-20 | **Last Amended**: 2026-02-01
