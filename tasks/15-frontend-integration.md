# Task: Frontend Integration with Real APIs

## Goal
Update the frontend to use real API endpoints instead of mock data, implement proper polling, and ensure no mock data in production builds.

## Files to Touch
- `web/case-dashboard/src/api/` (API client updates)
- `web/case-dashboard/src/components/` (remove mock data)
- `web/case-dashboard/src/hooks/` (polling implementation)
- `web/case-dashboard/.env` (API configuration)

## Constraints
- Use API Gateway endpoints for all data
- Implement capped backoff polling (1s → 2s → 4s; max 30s)
- Remove all mock data from production code
- Handle loading states properly

## Acceptance Criteria
- Frontend connects to real API endpoints
- Polling works with capped backoff
- No mock data in production build
- Loading screens work correctly with real data
- End-to-end workflow completes successfully

## Out of Scope
- UI/UX improvements
- Advanced error handling
- Offline functionality

## Test Steps
```bash
# Start frontend
cd web/case-dashboard
npm start

# Test API integration
# Open browser to http://localhost:3002
# Create a case, upload evidence, create storyboard
# Verify data persists and loads correctly

# Test polling behavior
# Start a render job and verify UI updates
# Check browser network tab for polling requests

# Verify no mock data
grep -r "MOCK\|mock\|Mock" src/ --exclude-dir=node_modules
```

## Rollback Notes
- Restore mock data usage
- Remove API integration
- Restore original polling behavior
