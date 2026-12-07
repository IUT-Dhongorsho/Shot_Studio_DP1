# Shot Studio
## Project Overview, Architecture & Technical Decisions

**Document Purpose:** Provide a comprehensive project context for AI coding agents, developers, and technical contributors.

**Project Type:** Design Project-I (SWE 4506)  
**Architecture:** Client–Server, Modular Monolith  
**Design Pattern:** Model–Controller–Service (MCS)

---

# 1. Project Overview

## 1.1 What is Shot Studio?

Shot Studio is a general-purpose, prompt-to-3D-animation generation platform.

It allows users to describe an animation or scene using natural language. An integrated Large Language Model (LLM) interprets the prompt and generates a structured scene specification containing:

- 3D objects and character requirements.
- Character and object positioning.
- Environment and background configurations.
- Camera positioning and movements.
- Lighting and material specifications.
- Animation sequences.
- Keyframe configurations.
- Rendering configurations.

The backend processes this specification and translates it into Blender operations using the Blender Python API (`bpy`).

Blender constructs the 3D scene, configures animations, and renders the final video.

### Example User Prompt

> Generate an animation of a lady in her early 20s promoting a skincare product.

### Expected Workflow

1. User submits a natural-language prompt.
2. LLM interprets the prompt.
3. LLM generates a structured scene specification.
4. Backend validates the specification.
5. Appropriate 3D assets are selected.
6. Animation sequences and additional keyframes are configured.
7. Blender constructs the scene.
8. Blender renders the animation.
9. The resulting video becomes available to the user.

## 1.2 Product Positioning

Shot Studio is intended to be a **general-purpose text-to-3D-animation generator**.

It should not be restricted to advertisement generation.

Potential future specialized modes include:

- Cinematic Mode.
- Advertisement Mode.
- Product Showcase Mode.
- Character Animation Mode.

These are potential extensions, not mandatory initial features.

---

# 2. Core Technical Concept

The central concept behind Shot Studio is:

**Natural Language → Structured Scene Specification → Blender Scene → Animation → Rendered Video**

The LLM is responsible for interpreting creative intent and generating scene instructions.

The application is responsible for translating those instructions into reliable Blender operations.

The LLM should not directly control Blender through unrestricted, arbitrary code execution.

Instead, it should produce structured data that the backend validates and interprets.

This separation is fundamental to the architecture.

---

# 3. Technology Stack (Finalized)

The following technologies have been selected.

## 3.1 Frontend

| Technology | Responsibility |
|---|---|
| React | UI development |
| Vite | Development server and build tooling |
| TypeScript | Static typing |
| React Router | Client-side routing |
| Tailwind CSS | Styling |
| shadcn/ui | UI components |
| Zustand | Client-side global state |
| TanStack Query | Server-state management |
| Axios | HTTP communication |
| React Hook Form | Form management |
| Zod | Frontend schema validation |

**Important:** The frontend uses React + Vite, NOT Next.js.

The frontend communicates with the backend through REST APIs.

## 3.2 Backend

| Technology | Responsibility |
|---|---|
| Python | Primary backend language |
| Django | Backend application framework |
| Django REST Framework | REST API development |
| Django ORM | Database operations |
| Pydantic | Scene specification validation |
| drf-spectacular | OpenAPI/Swagger documentation |

The backend follows the Model–Controller–Service (MCS) architectural pattern.

## 3.3 Database and Background Processing

| Technology | Responsibility |
|---|---|
| PostgreSQL | Persistent application data |
| Redis | Message broker and caching |
| Celery | Asynchronous task execution |

PostgreSQL is the primary application database.

Redis and Celery handle asynchronous generation and rendering workflows.

Kafka is NOT required for the initial implementation.

## 3.4 LLM Integration

| Component | Technology |
|---|---|
| Integration | Python |
| Communication | Provider-specific APIs behind a common interface |
| Output | Structured JSON |
| Validation | Pydantic |

The LLM integration must be provider-independent.

Potential providers include:

- OpenAI.
- Google Gemini.
- Ollama (local inference).

The application should not depend directly on one provider's implementation.

Initially, hosted LLM APIs are preferred. Local inference can be introduced later.

## 3.5 3D Generation and Rendering

| Technology | Responsibility |
|---|---|
| Blender | 3D scene construction |
| Blender Python API (`bpy`) | Programmatic scene manipulation |
| Cycles | High-quality rendering |
| Eevee | Faster preview rendering |
| NVIDIA OptiX | GPU rendering acceleration |
| FFmpeg | Video encoding and processing |

### Development Hardware

The primary development GPU is:

**NVIDIA GeForce RTX 3060 12GB (Zotac Twin Edge).**

Rendering configurations will initially be optimized and benchmarked against this GPU.

The application should nevertheless keep rendering profiles configurable rather than hardcoding RTX 3060-specific settings throughout the codebase.

## 3.6 Deployment and Development Tools

| Technology | Responsibility |
|---|---|
| Git | Version control |
| GitHub | Repository hosting |
| Docker | Application containerization |
| Docker Compose | Local infrastructure orchestration |
| Ubuntu | Primary development environment |

Blender GPU rendering will initially run through a native Ubuntu worker rather than requiring Blender to run inside Docker.

---

# 4. Architecture

## 4.1 Overall Architecture

Shot Studio follows a Client–Server architecture with a modular backend.

```text
                  USER
                    |
                    v
          React + Vite + TypeScript
                    |
                    | REST API
                    v
          Django REST Framework
                    |
          +---------+---------+
          |                   |
          v                   v
      PostgreSQL          Redis
          |                   |
          |                   v
          |                 Celery
          |                   |
          |             +-----+------+
          |             |            |
          |             v            v
          |        Generation    Rendering
          |          Worker       Worker
          |             |            |
          |             v            v
          |          LLM API       Blender
          |                          |
          |                          v
          |                       FFmpeg
          |                          |
          +--------------------------+
                                     |
                                     v
                              Generated Video
                                     |
                                     v
                              Frontend Client
```

This is a logical architecture. The initial implementation does not require separate microservices.

## 4.2 MCS Pattern

The backend follows three primary layers.

### Model

Responsible for application data representation and database persistence.

Examples:

- User
- Project
- Generation
- RenderJob

Django ORM is used for database operations.

### Controller

Responsible for:

- Receiving HTTP requests.
- Validating incoming API requests.
- Calling appropriate services.
- Returning HTTP responses.

Controllers should not contain complicated business logic.

### Service

Responsible for application business logic.

Examples:

- Prompt processing.
- LLM communication.
- Scene specification generation.
- Scene validation.
- Asset selection.
- Animation planning.
- Blender automation.
- Rendering management.

Services should remain modular and independently testable.

---

# 5. Proposed Repository Structure

The following is the agreed architectural blueprint.

```text
shot-studio/
│
├── client/                             # React frontend
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/                   # API communication
│   │   ├── contexts/
│   │   ├── utils/
│   │   └── assets/
│   │
│   └── package.json
│
│
├── server/                             # Django backend
│   │
│   ├── config/                         # Application configuration
│   │
│   ├── controllers/
│   │   ├── auth_controller.py
│   │   ├── project_controller.py
│   │   ├── generation_controller.py
│   │   └── render_controller.py
│   │
│   ├── models/                         # Database models
│   │   ├── user.py
│   │   ├── project.py
│   │   ├── generation.py
│   │   └── render_job.py
│   │
│   ├── repositories/                   # Database access abstraction
│   │   ├── project_repository.py
│   │   └── generation_repository.py
│   │
│   ├── services/
│   │   │
│   │   ├── auth/
│   │   ├── project/
│   │   │
│   │   ├── llm/
│   │   │   ├── base_client.py
│   │   │   ├── openai_client.py
│   │   │   ├── gemini_client.py
│   │   │   ├── ollama_client.py
│   │   │   ├── llm_factory.py
│   │   │   ├── inference.py
│   │   │   ├── prompt_templates.py
│   │   │   └── response_parser.py
│   │   │
│   │   ├── generation/
│   │   │   ├── prompt_processor.py
│   │   │   ├── scene_generator.py
│   │   │   ├── scene_validator.py
│   │   │   └── specification_parser.py
│   │   │
│   │   ├── animation/
│   │   │   ├── animation_planner.py
│   │   │   ├── animation_selector.py
│   │   │   ├── keyframe_generator.py
│   │   │   ├── keyframe_validator.py
│   │   │   └── animation_registry.py
│   │   │
│   │   ├── blender/
│   │   │   ├── blender_executor.py
│   │   │   ├── scene_builder.py
│   │   │   ├── object_manager.py
│   │   │   ├── animation_manager.py
│   │   │   ├── camera_manager.py
│   │   │   └── lighting_manager.py
│   │   │
│   │   ├── rendering/
│   │   │   ├── render_manager.py
│   │   │   ├── render_profiles.py
│   │   │   └── video_processor.py
│   │   │
│   │   └── asset_manager/
│   │       ├── asset_loader.py
│   │       ├── asset_registry.py
│   │       └── asset_selector.py
│   │
│   ├── tasks/
│   │   ├── generation_tasks.py
│   │   └── rendering_tasks.py
│   │
│   ├── routes/
│   │   ├── auth_routes.py
│   │   ├── project_routes.py
│   │   ├── generation_routes.py
│   │   └── render_routes.py
│   │
│   ├── utils/
│   ├── tests/
│   ├── requirements.txt
│   └── main.py
│
│
├── models/                             # Actual 3D assets
│   │
│   ├── characters/
│   │   ├── male/
│   │   ├── female/
│   │   ├── animated/
│   │   └── realistic/
│   │
│   ├── objects/
│   │   ├── cosmetics/
│   │   ├── furniture/
│   │   └── miscellaneous/
│   │
│   ├── environments/
│   │
│   ├── animations/
│   │   ├── idle/
│   │   ├── walking/
│   │   ├── gestures/
│   │   └── product_presentation/
│   │
│   └── materials/
│
│
├── storage/                            # Generated application files
│   ├── projects/
│   ├── renders/
│   ├── temporary/
│   └── thumbnails/
│
│
├── docs/
│   ├── architecture/
│   ├── api/
│   └── srs/
│
│
├── scripts/
│
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

### Important Directory Distinction

There are two separate `models` directories serving different purposes.

**`server/models/`**

Contains Django application/database models.

**Root `models/`**

Contains actual 3D resources consumed by Blender.

These directories must never be treated as interchangeable.

### Structure Evolution

The Blender automation layer initially resides inside `server/services/blender/`.

If rendering and scene generation become sufficiently independent, it can later be extracted into a separate `blender-worker/` application.

This extraction is optional and should not introduce unnecessary complexity during initial development.

---

# 6. 3D Asset Management Strategy

## 6.1 Character Generation

Shot Studio will use open-source, community-created 3D models rather than attempting to generate realistic human characters entirely through procedural geometry.

Character assets will be organized into categories, including:

- Male characters.
- Female characters.
- Animated/stylized characters.
- Realistic characters.

The asset manager will discover, select, and load appropriate assets based on the generated scene specification.

## 6.2 Other Asset Categories

The asset repository will also contain:

- Product models.
- Furniture and miscellaneous objects.
- Environments.
- Animation assets.
- Materials and textures.

## 6.3 Asset Registry

The asset manager should maintain metadata for available assets.

Suggested metadata:

- Asset ID.
- Asset category.
- File path.
- File format.
- License information.
- Supported animations.
- Compatibility information.

Large 3D assets should not necessarily be committed directly to Git. Git LFS or external asset storage can be considered.

Open-source asset licensing must be respected.

---

# 7. Animation Generation Strategy

This is one of Shot Studio's most important design considerations.

The system will use a **hybrid animation generation approach**.

It combines predefined animation sequences with LLM-generated keyframes.

## 7.1 Predefined Animations

Community-created or internally maintained animation assets will provide reusable movements.

Examples:

- Idle.
- Walking.
- Hand gestures.
- Product presentation.
- Basic character movements.

## 7.2 LLM-Generated Keyframes

The LLM will have creative control over additional animation instructions.

For example, it may determine:

- When a character should point towards a product.
- When an object should move.
- When the camera should change position.
- When a character should perform a particular gesture.

These instructions will be represented as structured keyframe specifications.

## 7.3 Animation Validation

Generated keyframes must be validated before Blender execution.

The validation layer should consider:

- Valid target objects.
- Frame boundaries.
- Animation duration.
- Supported transformations.
- Keyframe ordering.
- Permitted movement ranges.
- Compatibility with selected animation assets.

The objective is to reduce invalid animations and avoid expensive rendering attempts caused by preventable mistakes.

**Important design principle:** LLM creativity should be preserved within a controlled animation system.

The system should not simply restrict the LLM to selecting predefined animations. It should allow additional creative keyframes while maintaining validation and predictable execution.

---

# 8. Scene Generation Pipeline

The following pipeline represents the intended generation architecture.

```text
USER PROMPT
     |
     v
PROMPT PROCESSING
     |
     v
LLM INTERPRETATION
     |
     v
STRUCTURED SCENE SPECIFICATION
     |
     v
SPECIFICATION VALIDATION
     |
     v
ASSET SELECTION
     |
     v
ANIMATION PLANNING
     |
     +----------------------+
     |                      |
     v                      v
PREDEFINED ANIMATIONS   GENERATED KEYFRAMES
     |                      |
     +----------+-----------+
                |
                v
       ANIMATION VALIDATION
                |
                v
       BLENDER SCENE BUILDER
                |
                v
        SCENE CONSTRUCTION
                |
                v
         RENDER CONFIGURATION
                |
                v
           GPU RENDERING
                |
                v
          VIDEO PROCESSING
                |
                v
           FINAL VIDEO
```

Every major stage should be independently testable.

The scene specification should act as the contract between LLM inference and Blender automation.

---

# 9. Asynchronous Processing Architecture

Rendering is computationally expensive and must not execute inside normal HTTP request-response cycles.

Celery and Redis will handle asynchronous tasks.

## 9.1 Logical Task Queues

Two logical queues are initially planned:

| Queue | Responsibility |
|---|---|
| Generation | Prompt interpretation, LLM calls, scene specification generation |
| Rendering | Blender execution, GPU rendering, video processing |

## 9.2 Job Lifecycle

A generation/rendering job should have a trackable lifecycle.

Suggested states:

```text
PENDING
   |
   v
PROCESSING
   |
   v
SCENE_GENERATED
   |
   v
VALIDATING
   |
   v
RENDER_QUEUED
   |
   v
RENDERING
   |
   v
COMPLETED
```

Failure states should also be supported.

For example:

- GENERATION_FAILED
- VALIDATION_FAILED
- RENDER_FAILED
- CANCELLED

The backend should maintain job status and progress information in PostgreSQL.

Redis handles task distribution, not the authoritative persistence of application job records.

## 9.3 GPU Resource Management

The initial Blender rendering worker should use concurrency of 1.

This prevents multiple rendering processes from competing for the RTX 3060's 12GB VRAM.

Preview rendering should be supported to identify scene problems before expensive final rendering.

---

# 10. Rendering Strategy

The primary rendering hardware is the NVIDIA RTX 3060 12GB.

The application will support configurable rendering profiles.

Initial proposed profiles:

| Setting | Preview | Standard | High Quality |
|---|---|---|---|
| Resolution | 720p | 1080p | 1080p |
| Samples | 16–32 | 64 | 128–256 |
| Engine | Eevee | Cycles | Cycles |
| GPU | RTX 3060 | RTX 3060 | RTX 3060 |
| Denoising | Enabled | Enabled | Enabled |

These are starting configurations, not guaranteed optimal settings.

Actual performance should be established through benchmarking.

### Rendering Principles

1. Prioritize preview rendering before final rendering.
2. Keep render configurations independent of scene-generation logic.
3. Benchmark rendering performance on the RTX 3060.
4. Use GPU acceleration where supported.
5. Keep resolution, sample count, and quality configurable.
6. Avoid unnecessary rendering retries.
7. Pin the Blender version used during development.

---

# 11. Development Principles and Architectural Constraints

AI coding agents and developers working on Shot Studio should follow these principles.

## 11.1 Maintain Separation of Concerns

- Controllers handle HTTP requests.
- Models represent application data.
- Services contain business logic.
- Tasks handle asynchronous execution.
- Blender modules handle scene construction and rendering.
- Frontend components handle presentation and interaction.

Do not mix these responsibilities.

## 11.2 LLM Must Not Directly Execute Arbitrary Blender Code

The LLM should generate structured scene specifications.

The backend validates and interprets those specifications.

Blender automation should use controlled Python operations.

Never treat LLM output as inherently trustworthy or executable.

## 11.3 Modular Services

LLM integration, animation planning, asset management, Blender automation, and rendering must remain logically independent.

Avoid creating one massive generation service that handles the entire pipeline.

## 11.4 Avoid Premature Microservices

The initial architecture is a modular monolith.

Do not introduce Kafka, Kubernetes, or distributed microservices without a demonstrated requirement.

## 11.5 GPU Resource Awareness

The RTX 3060 is a shared and limited computational resource.

Rendering tasks must be scheduled and controlled.

Do not assume unlimited GPU concurrency.

## 11.6 Maintainability

- Use meaningful module and variable names.
- Keep functions focused.
- Avoid unnecessary abstractions.
- Document important interfaces.
- Maintain automated tests.
- Use Git branches and pull requests.
- Track bugs and tasks through an issue tracker.

---

# 12. Proposed Initial Development Scope

The following is the recommended MVP scope. Individual features can be adjusted after requirements analysis and supervisor approval.

| Feature | Priority |
|---|---|
| Prompt submission | Must have |
| LLM prompt interpretation | Must have |
| Structured scene specification | Must have |
| Scene specification validation | Must have |
| 3D asset selection | Must have |
| Procedural object generation | Must have |
| Character asset integration | Must have |
| Camera and lighting configuration | Must have |
| Predefined animation integration | Must have |
| LLM-generated keyframes | Must have |
| Animation validation | Must have |
| Blender scene construction | Must have |
| RTX 3060 rendering integration | Must have |
| Video export | Must have |
| Render progress tracking | Should have |
| Multiple scene templates | Should have |
| Interactive scene editing | Future scope |
| Cinematic Mode | Future scope |
| Advertisement Mode | Future scope |

---

# 13. Recommended Development Order

Implementation should proceed incrementally.

| Phase | Work |
|---|---|
| 1 | Initialize React, Django and PostgreSQL |
| 2 | Implement authentication and project management |
| 3 | Implement provider-independent LLM integration |
| 4 | Define structured scene specification schema |
| 5 | Implement Pydantic validation |
| 6 | Implement 3D asset registry and selection |
| 7 | Implement basic Blender scene generation |
| 8 | Implement predefined animation integration |
| 9 | Implement LLM-generated keyframes and validation |
| 10 | Integrate Celery and Redis |
| 11 | Implement GPU rendering and FFmpeg processing |
| 12 | Integrate frontend with generation pipeline |
| 13 | Testing, optimization and deployment |

Development should be incremental. Each phase should produce independently testable functionality.

---

# 14. Important Decisions: Finalized vs Not Yet Finalized

AI agents must distinguish architectural decisions from implementation details that remain open.

## Finalized Decisions

| Decision | Status |
|---|---|
| Project name: Shot Studio | FINALIZED |
| General-purpose text-to-3D-animation platform | FINALIZED |
| Client–Server architecture | FINALIZED |
| MCS backend architecture | FINALIZED |
| React + Vite + TypeScript | FINALIZED |
| Django + Django REST Framework | FINALIZED |
| PostgreSQL | FINALIZED |
| Django ORM | FINALIZED |
| Redis + Celery | FINALIZED |
| Pydantic for scene validation | FINALIZED |
| Provider-independent LLM integration | FINALIZED |
| Blender Python API | FINALIZED |
| Cycles / Eevee | FINALIZED |
| FFmpeg | FINALIZED |
| RTX 3060 12GB as development GPU | FINALIZED |
| Root-level 3D asset repository | FINALIZED |
| Hybrid predefined + generated-keyframe animation | FINALIZED |
| Open-source community character assets | FINALIZED |
| Modular monolith | FINALIZED |
| Asynchronous rendering | FINALIZED |

## Implementation Details Still Open

The following have not been conclusively selected:

1. Specific LLM provider and model.
2. Exact structured scene specification schema.
3. Specific open-source character and animation repositories.
4. Blender version.
5. Exact PostgreSQL database schema.
6. Exact REST API endpoints.
7. Authentication mechanism.
8. Final rendering benchmarks and optimal profiles.
9. Exact frontend page layouts.
10. Final deployment environment and storage strategy.

Agents should not arbitrarily assume these decisions have already been made.

---

# 15. Instructions for AI Coding Agents

When working on Shot Studio, follow these instructions:

1. Read this document before making architectural decisions.
2. Respect the finalized technology stack.
3. Follow the proposed repository organization.
4. Maintain the MCS separation in the Django backend.
5. Keep LLM integration independent of the chosen provider.
6. Use structured scene specifications rather than unrestricted generated Blender scripts.
7. Validate LLM output before passing instructions to Blender.
8. Keep animation planning and keyframe validation separate.
9. Treat the root `models/` directory as the 3D asset repository.
10. Keep rendering asynchronous.
11. Account for the RTX 3060's limited VRAM and rendering capacity.
12. Avoid introducing unnecessary dependencies or infrastructure.
13. Do not implement future features unless explicitly requested.
14. Prefer incremental, testable implementations over large, tightly coupled changes.
15. If an implementation decision conflicts with this document, explain the conflict before changing the architecture.

---

# 16. Project's Central Engineering Philosophy

Shot Studio is not simply an LLM wrapper around Blender.

Its core engineering challenge is to transform creative natural-language instructions into reliable, structured, executable 3D scenes.

The system must balance three objectives:

**Creativity:** The LLM should have enough flexibility to interpret prompts and produce interesting scenes and animations.

**Reliability:** Generated specifications, assets, and keyframes must be validated before expensive operations begin.

**Performance:** Scene construction and rendering should efficiently utilize available computational resources, particularly the RTX 3060 GPU.

The architecture should preserve these three objectives throughout development.

---

**End of Project Context**

*This document represents the current agreed-upon project direction. Update it whenever the team explicitly finalizes or changes an architectural decision.*
