# UI Upgrade Notes

The frontend has been upgraded from a single dashboard page into a multi-page product-style interface.

## Public pages

- Home: project landing page and value proposition
- About: dataset/model purpose and context
- Platform: architecture, roles, and data flow
- Privacy: safety and access-control principles
- Login: demo-user login screen

## Authenticated pages

- Dashboard: global overview of visible students, metrics, risk distribution, and priority follow-up
- Students: searchable student directory
- Student Detail: per-student trend page with stress/anxiety charts and latest intervention
- Analytics: role-filtered analytics and department coverage
- Daily Check-in: form for submitting or updating daily wellbeing data
- Interventions: guidance for low, moderate, high, and critical risk levels

## No backend change required

The UI uses the existing backend endpoints:

- POST /auth/login
- GET /dashboard
- GET /students
- GET /students/{student_id}/checkins
- POST /daily-checkins

## Run

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL, usually http://localhost:5173.
