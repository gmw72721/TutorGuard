# TutorGuard Frontend

Professor/admin Vite app for the TutorGuard MVP.

## Backend Connection

The frontend reads backend data through `src/lib/apiClient.ts`. Set the API base URL with:

```bash
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

`frontend/.env.example` contains the local default. The app does not use hardcoded dashboard/course/assignment/question data; pages fetch through React Query and show loading, empty, and error states when the backend is unavailable.

## Adaptive Policy-Bounded Tutoring

The Test as Student page displays adaptive metadata from the backend, including tutoring stage, whether the stage is a ceiling, student state, and recommended response mode.

Examples and controls describe allowed disclosure, not fixed scripts. The UI should not imply that the tutor must use exact wording.

## Local Commands

```bash
npm install
npm run dev
npm run build
npm run check:api
```

Run `npm run check:api` while the FastAPI backend is running to verify the same route family used by the dashboard and editor screens.

## Rich Analytics UI

The Analytics page should help professors understand:
- what students struggle with
- why questions are difficult
- whether difficulty is conceptual or policy-related
- what misconceptions appear repeatedly
- what help students request versus what TutorGuard allows
- which controls are producing friction or preventing leaks
- what assignment topics need reteaching
- what actions the professor should take next

The frontend should not claim analytics are true grades or true learning outcomes.
Success metrics are proxies.

## Document Retrieval UI

Professors can:
- upload lecture notes, rubrics, solutions, approved examples, and other materials
- configure exposure policy and visibility per material
- explicitly enable/disable OpenAI File Search retrieval on approved materials
- check sync status and material technical properties
- preview OpenAI File Search retrieval inside the Question Policy Editor
- view when Test as Student has used retrieval, seeing citations instead of bare text

