# Database Schema

## users
Stores login identity and role.

- id
- email
- name
- role
- password_hash
- created_at

## students
Stores student profile.

- id
- user_id
- roll_no
- name
- age
- gender
- academic_year
- department

## teacher_students
Maps teachers to their students.

- teacher_user_id
- student_id

## parent_students
Maps parents to their own children.

- parent_user_id
- student_id
- relation

## daily_checkins
Stores one daily wellbeing record per student per date.

Input fields:

- attendance
- study_hours
- assignment_load
- exam_pressure
- sleep_hours
- screen_time
- caffeine_intake
- physical_activity
- facial_emotion
- mood_state
- heart_rate
- previous_intervention
- response_score
- reward_score
- final_state

Prediction fields:

- stress_score_pred
- anxiety_score_pred
- stress_level_pred
- anxiety_level_pred
- risk_tier
- recommended_intervention
