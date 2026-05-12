# MindBridge AI 3D Portal and Teacher RAG Upgrade

This version focuses on a refined production-like interface and student-specific teacher support.

## UI changes

- Branding remains MindBridge AI.
- The login page now shows only a clean login form without demo account text.
- Account name, role and logout are available in the top right area after login.
- The application has a stronger 3D visual system using depth cards, perspective transforms, floating panels and CSS animations.
- Role portals remain separated for students, teachers, parents, counsellors and admin.

## Student portal

Students can view their predicted wellbeing, stress and anxiety estimates, explanation factors, trend chart, support plan, timeline and student-facing RAG chatbot.

## Teacher portal

Teachers can open an assigned student profile and use the teacher mitigation chatbot. The chatbot uses:

- Latest predictive model result
- Model explanation factors
- Recommended intervention plan
- Recent chat memory
- Student past daily check-in results
- Teacher-focused RAG records
- Groq response generation when the API key is configured

## Backend context upgrade

The RAG service now injects a recent student result timeline into the teacher chatbot prompt so teacher questions are answered with student-specific historical context.
