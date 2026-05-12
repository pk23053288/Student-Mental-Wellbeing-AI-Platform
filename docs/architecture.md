# Architecture

## System goal
The system converts daily student data into actionable wellbeing analytics for teachers and parents while maintaining strict data isolation.

## Main modules

1. Authentication and RBAC
   - JWT-based login.
   - Roles: admin, teacher, parent, student.
   - Access rules are enforced in backend service functions.

2. Student registry
   - Stores demographic and academic profile.
   - Links students to teachers and parents using mapping tables.

3. Daily check-in pipeline
   - Student, parent, or teacher submits daily records.
   - Backend validates ranges.
   - ML service predicts stress/anxiety scores and levels.
   - Rule layer converts predictions into risk tiers.
   - Intervention engine recommends next action.

4. Analytics dashboard
   - Shows visible students only.
   - Displays latest risk tier, trends, and intervention recommendation.

5. ML training pipeline
   - Trains tabular ensemble models for regression and classification.
   - Saves a deployable joblib artifact.
   - Backend uses fallback rules when trained artifact is absent.

## Recommended production upgrades

- Replace SQLite with PostgreSQL.
- Add audit logs for every viewed student profile.
- Encrypt sensitive psychological fields at rest.
- Add counselor role and escalation workflow.
- Add notifications through email, SMS, or WhatsApp.
- Add temporal model after collecting 30+ daily records per student.
