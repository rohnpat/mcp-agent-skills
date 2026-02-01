# [PROJECT NAME] Development Guidelines

Auto-generated from all feature plans. Last updated: [DATE]

**Constitution**: All development must comply with `.specify/memory/constitution.md` principles.

## Active Technologies

[EXTRACTED FROM ALL PLAN.MD FILES]

## Project Structure

```text
[ACTUAL STRUCTURE FROM PLANS]
```

## Commands

[ONLY COMMANDS FOR ACTIVE TECHNOLOGIES]

## Code Style

[LANGUAGE-SPECIFIC, ONLY FOR LANGUAGES IN USE]

**Quality Standards** (Constitution Principles I & II):
- Functions max 50 lines, cyclomatic complexity < 10
- No code duplication after second occurrence
- Descriptive names only (no abbreviations except industry-standard)
- Comments explain "why" not "what"

## Performance Requirements

[FROM CONSTITUTION PRINCIPLE III]
- API endpoints: 200ms p95 response time
- Memory: 100MB per process limit
- Script execution: 60s timeout maximum
- Database queries must use indexes

## Testing Requirements

[FROM CONSTITUTION PRINCIPLE IV]
- Integration tests for critical paths
- Contract tests for API/interface changes
- Tests must be independent and fail-first
- No flaky tests (fix within 24h or disable)

## Recent Changes

[LAST 3 FEATURES AND WHAT THEY ADDED]

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
