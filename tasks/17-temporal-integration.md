# Task: Temporal Workflow Integration

## Goal
Implement proper Temporal workflow integration for AI agent tasks and timeline reconciliation.

## Files to Touch
- `services/temporal_worker/main.py` (worker implementation)
- `services/temporal_event_bridge/main.py` (event bridge)
- `services/shared/workflows/` (workflow definitions)
- `agents/intake-triage/main.py` (AI agent)
- `agents/timeline-reconciliation/main.py` (AI agent)

## Constraints
- Implement proper Temporal workflows
- Handle workflow failures gracefully
- Use correlation IDs in workflows
- Ensure workflows are deterministic

## Acceptance Criteria
- Temporal worker connects to Temporal server
- Workflows can be triggered and completed
- AI agents integrate with Temporal workflows
- Event bridge properly handles workflow events
- Workflows are testable and debuggable

## Out of Scope
- Complex workflow orchestration
- Workflow versioning
- Advanced error handling

## Test Steps
```bash
# Start Temporal services
docker-compose up -d temporal temporal-worker temporal-event-bridge

# Check Temporal UI
open http://localhost:8080

# Trigger a workflow
curl -X POST http://localhost:8000/evidence -d '{"trigger_workflow": true}'

# Check workflow status in Temporal UI
# Verify AI agents are processing tasks
```

## Rollback Notes
- Remove Temporal integration
- Restore synchronous processing
- Remove workflow definitions
