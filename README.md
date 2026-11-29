# Lumio — AI-Powered Adaptive Learning Platform

**Learning that adapts to you.**

Lumio is an AI-powered adaptive learning platform designed to make education more personalized, accessible and effective.

Instead of delivering the same learning experience to every student, Lumio aims to understand individual learning needs, identify knowledge gaps, evaluate performance and adapt learning pathways based on each student's progress.

Our goal is to help students learn at their own pace through personalized learning experiences, intelligent assessments and targeted interventions.

## About the Project

Traditional learning systems often follow a one-size-fits-all approach. Students have different learning speeds, strengths, weaknesses and educational needs, yet they are frequently given the same materials and assessments.

Lumio is being developed to address this challenge through adaptive learning technology.

The platform combines student profiling, diagnostic assessments, performance analysis and AI-assisted learning to create a more responsive educational experience.

## Core Features

### 1. Student Onboarding
- Student registration and authentication.
- Personalized student profiles.
- Collection of learning preferences and relevant academic information.

### 2. Adaptive Learning
- Personalized learning pathways.
- Identification of knowledge gaps.
- Learning recommendations based on student performance.
- Continuous adjustment of learning difficulty and learning progression.

### 3. Intelligent Assessment
- Diagnostic assessments to evaluate existing knowledge.
- Analysis of student responses.
- Identification of misconceptions and areas requiring improvement.
- Performance tracking.

### 4. Personalized Learning Dashboard
- Student learning overview.
- Learning progress and performance insights.
- Access to personalized learning experiences.

### 5. AI-Assisted Learning
The planned AI capabilities include:
- Context-aware explanations.
- Targeted practice questions.
- Personalized learning interventions.
- Adaptive recommendations based on learning performance.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React |
| Language | TypeScript |
| Frontend tooling | Vite |
| Backend | Python |
| Backend framework | FastAPI |
| API communication | REST API |
| AI integration | Under development |

## Project Architecture

Lumio is organized as a monorepo containing the frontend and backend.

```text
Lumio/
│
├── herhackbackend/
│   ├── app/
│   │   └── routers/
│   │       ├── learning.py
│   │       └── students.py
│   ├── tests/
│   │   └── test_integration.py
│   └── main.py
│
├── lumio---adaptive-learning/
│   ├── src/
│   │   ├── components/
│   │   │   ├── screens/
│   │   │   └── ScreenSwitcher.tsx
│   │   ├── services/
│   │   ├── types/
│   │   └── App.tsx
│   └── tsconfig.json
│
└── README.md
```

*The structure above highlights the principal project areas and is not an exhaustive directory listing.*

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js
- npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/adeboyejoaliyah-a09/Lumio.git
cd Lumio
```

### 2. Set Up the Frontend

```bash
cd lumio---adaptive-learning
npm install
npm run dev
```

### 3. Set Up the Backend

Open another terminal:

```bash
cd herhackbackend
```

Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the backend dependencies using the project's dependency manifest, then start the FastAPI application using its configured entry point.

*Backend installation and environment configuration instructions will be finalized alongside the backend dependency manifest.*

## Development Status

**Lumio is currently under active development.**

Current development priorities include:

- Frontend and backend integration.
- Authentication and student account management.
- Student dashboard development.
- Learning and student API development.
- Adaptive learning engine implementation.
- AI-assisted assessment and personalized learning.

Features described as planned or under development should not be interpreted as production-ready functionality.

## Vision

We envision a future where every student has access to a learning experience that understands their needs, adapts to their abilities and supports their academic growth.

Lumio aims to make personalized education more accessible through intelligent and adaptive technology.

**Learn differently. Learn personally. Learn with Lumio.**

---

## Contributing

Contributions, ideas and feedback are welcome as Lumio continues to evolve.

## License

The licensing terms for this project have not yet been established.

---

**Built with a vision to transform how students learn.**

