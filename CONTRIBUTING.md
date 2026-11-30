# Contributing to Litho App Studio

Thank you for your interest in contributing to Litho App Studio.

Litho App Studio is a Windows-oriented application for creating printable lithophanes and 3D models. Contributions to the Python backend, frontend, installation scripts, documentation, and user experience are welcome.

## Before You Start

Please check the existing GitHub issues before starting work. If you want to propose a new feature, open an issue first so the idea can be discussed.

## Project Structure

- `backend/` contains the FastAPI backend and lithophane processing code.
- `frontend/` contains the browser interface and local Three.js files.
- `backend/requirements.txt` lists the Python dependencies for the backend.
- `start.bat` starts the application on Windows.
- `install_3d_engine.bat` installs the optional Hunyuan3D-2mini engine and its dependencies.
- `download_models.py` helps download the required model files.
- `README.md` contains installation and usage instructions.

## Development Setup

Clone the repository:

```bash
git clone https://github.com/hanicore/litho-app-stadio.git
cd litho-app-stadio
```

For lithophane features only, install the backend dependencies:

```bash
python -m pip install -r backend\requirements.txt
```

On Windows, start the application with:

```text
start.bat
```

The application should then be available at:

```text
http://127.0.0.1:8000
```

The Image to 3D and Text to 3D features require the optional Hunyuan3D-2mini engine, an NVIDIA GPU, additional dependencies, and model files. Follow the instructions in `README.md` and run `install_3d_engine.bat` when you want to install those features.

## Branches

Do not make changes directly on the `main` branch. Create a separate branch for your work:

```bash
git checkout main
git pull origin main
git checkout -b feature/short-description
```

For a bug fix, use a branch such as:

```bash
git checkout -b fix/short-description
```

For documentation changes, use a branch such as:

```bash
git checkout -b docs/short-description
```

## Making Changes

Keep changes focused and easy to review. Before committing, make sure that:

- The application starts correctly with `start.bat`.
- Backend changes do not break the existing API.
- Frontend changes work in a modern browser.
- Documentation is updated when necessary.
- Temporary files, generated 3D files, virtual environments, model weights, and secrets are not committed.

Do not commit `.env` files, API tokens, passwords, model files, virtual environments, or generated output files.

## Testing

At minimum, test the affected feature locally. For backend changes, verify that the application starts and that the relevant endpoint responds correctly. For frontend changes, test image upload, preview, and the affected user interface flow when applicable.

If a feature requires the optional 3D engine, clearly state whether it was tested with the real engine and an NVIDIA GPU or only with the basic backend setup.

## Commit Messages

Use short and descriptive commit messages. Good examples include:

- `Fix STL export issue`
- `Improve 3D preview`
- `Update installation instructions`
- `Fix image positioning`
- `Add lithophane validation`

Avoid vague messages such as `update`, `changes`, `fix`, or `stuff`.

## Pull Requests

Push your feature branch to GitHub:

```bash
git push -u origin your-branch-name
```

Then open a Pull Request against the `main` branch.

A good Pull Request should explain:

- What was changed.
- Why the change was needed.
- How it was tested.
- Whether the optional 3D engine was required for testing.
- Any known limitations.

Please keep each Pull Request focused on one main purpose.

## Bug Reports

When reporting a bug, include:

- A clear description of the problem.
- Steps to reproduce it.
- What you expected to happen.
- What actually happened.
- Your Python version.
- Your Windows version.
- Whether an NVIDIA GPU and the optional 3D engine were used.
- Relevant screenshots or error messages.

## Feature Requests

Before proposing a feature, check whether a similar request already exists. Describe what the feature should do, why it would be useful, and how it would improve the printing workflow.

## Code Quality

Prefer clear names, small focused functions, and simple solutions. Avoid unnecessary dependencies. Add comments only when they provide useful context. Keep frontend changes compatible with the local, offline-friendly setup of the project.

## Project Scope and Licensing

Keep contributions focused on printable lithophanes, 3D model generation, preview, export, installation, and documentation. Review the project README and the Hunyuan3D license information before distributing or selling generated models.

## Questions

If you are unsure about an implementation, open a GitHub issue before making a large change.

Thank you for helping improve Litho App Studio.
