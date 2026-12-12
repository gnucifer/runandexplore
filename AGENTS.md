Run & Explore
Project overview

Run & Explore is a private, mobile-friendly travel application for planning exploratory running routes, discovering interesting places along the way and finding suitable showering and bathing facilities near the destination.

The application should combine practical geographical functionality with a distinctive, whimsical Japanese kawaii visual identity.
Project documentation

The following documents define the project:

    docs/REQUIREMENTS.md: Functional requirements, technical capabilities and application behaviour.

    docs/DESIGN.md: Artistic direction, visual identity, interface design and mascot guidelines.

    docs/IMPLEMENTATION.md: Current implementation plan, progress, outstanding tasks and significant technical decisions.

Consult the relevant documentation before implementing or modifying functionality.

For initial implementation or substantial architectural changes, read the complete requirements and design documents.

For smaller changes, read the relevant sections rather than unnecessarily loading all project documentation.

Treat the requirements and design documents as authoritative specifications unless explicitly instructed otherwise.
Technology stack

Prefer:

    Python 3.

    Flask as a thin HTTP interface.

    Requests for external HTTP communication.

    Jinja2 templates.

    Vanilla JavaScript.

    HTMX only where it meaningfully simplifies implementation.

    Tailwind CSS and DaisyUI.

    Leaflet.

    Valhalla for routing.

    OpenStreetMap and Overpass for place discovery.

    Optional Google Places integration where permitted.

    Gunicorn.

    Docker and Docker Compose.

Avoid introducing additional frameworks or dependencies without a concrete justification.
Engineering principles

Prioritise elegant, compact, readable and maintainable code.

The application should be comfortably maintainable by a single experienced developer.

Prefer:

    Ordinary Python functions and straightforward control flow.

    Small, focused modules.

    Clear separation of responsibilities.

    Simple data structures.

    Dataclasses where they provide meaningful clarity.

    Independently testable application logic.

    Sensible defaults.

    Reusable components where genuine reuse exists.

Avoid:

    Unnecessary abstraction and speculative generalisation.

    Complex class hierarchies.

    Enterprise architectural patterns.

    Generic service and repository layers without a concrete purpose.

    Dependency injection frameworks.

    Microservices.

    SPA frameworks.

    Unnecessary asynchronous programming.

    Background workers, Redis and message queues without a demonstrated requirement.

    Persistent storage for transient search results.

    Duplicating application logic between Python and JavaScript.

Use synchronous HTTP requests by default. Introduce bounded concurrency where it provides a meaningful performance improvement.

Do not sacrifice functionality, reliability or usability merely to reduce the line count.
Application architecture

Keep Flask-specific code primarily concerned with HTTP handling, input validation and presentation.

Keep routing, geographical calculations, external API communication, discovery and filtering logic independent of the web framework wherever practical.

Keep decorative components, illustration assets and mascot behaviour separate from functional application logic.

Introduce persistent storage only where a concrete feature requires it. Prefer SQLite when appropriate.
Visual identity

The application must have an original, cohesive, whimsical Japanese kawaii aesthetic.

Avoid generic dashboard styling and conventional fitness tracker aesthetics.

Follow docs/DESIGN.md when creating or modifying visible interface components.

Maintain consistent design tokens, typography, colours, illustration styles and reusable components.

Prioritise mobile usability, outdoor readability, accessibility and performance.
External APIs

Verify external API capabilities and current usage policies before implementing integrations.

Do not invent unsupported API parameters or assume that unavailable geographical attributes are known.

Keep provider endpoints configurable.

Keep credentials exclusively on the server.

Implement bounded API usage, reasonable timeouts, limited retries and graceful error handling.

Respect provider attribution, storage, licensing and export restrictions.

Keep the application useful without Google Places.

Do not perform live billable API requests during automated testing.
Development workflow

For substantial implementation tasks:

    Review the relevant project documentation.

    Establish or update a concise implementation plan.

    Implement incrementally.

    Test important functionality.

    Update docs/IMPLEMENTATION.md.

Maintain docs/IMPLEMENTATION.md as a concise record of:

    Completed work.

    Outstanding tasks.

    Current implementation status.

    Significant architectural decisions.

    Known limitations.

    Unresolved technical or licensing issues.

Keep documentation consistent with the actual implementation.

Make reasonable technical and artistic decisions independently. Avoid requesting approval for minor implementation choices.

Do not stop after producing a plan unless explicitly instructed to do so or a genuinely blocking decision requires user input.
Testing

Prioritise focused tests for meaningful application behaviour, particularly:

    Geographical calculations.

    Route geometry.

    Routing and waypoint logic.

    Discovery and filtering.

    API request budgets.

    Input validation.

    External API error handling.

Mock external API responses.

Run relevant tests before considering an implementation task complete.
Deployment and security

The application is intended for private use behind an HTTPS reverse proxy providing HTTP Basic Authentication.

Do not introduce a separate authentication or user management system without an explicit requirement.

Use environment variables for secrets and deployment-specific configuration.

Do not commit credentials or personal configuration containing sensitive information.

Provide straightforward Docker-based deployment and clear setup documentation.
