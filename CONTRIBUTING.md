# Contributing to RepoGraph

Thank you for your interest in contributing to RepoGraph! This document provides guidelines for contributing.

## Development Setup

```bash
# Clone the repository
git clone https://github.com/gitstq/RepoGraph.git
cd RepoGraph

# Install in development mode
pip install -e .

# Run tests
python -m pytest tests/ -v

# Install optional dependencies
pip install -r requirements.txt
```

## Commit Message Convention

We follow [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` New features
- `fix:` Bug fixes
- `docs:` Documentation updates
- `refactor:` Code refactoring
- `test:` Test additions or modifications
- `chore:` Build process or auxiliary tool changes

## Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes with conventional commit messages
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Issue Reporting

When reporting issues, please include:

- **OS and Python version**
- **RepoGraph version**
- **Steps to reproduce**
- **Expected vs actual behavior**
- **Sample code or repository** (if applicable)

## Code Style

- Follow PEP 8
- Use type annotations
- Add docstrings to public functions and classes
- Keep functions focused and small
