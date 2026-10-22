# Contributing to Retail Revenue Decomposition

Thank you for considering contributing to this project! This document provides guidelines for contributing.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone <your-fork-url>`
3. Create a new branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Run tests: `make test`
6. Commit your changes: `git commit -m "Add your feature"`
7. Push to your fork: `git push origin feature/your-feature-name`
8. Open a Pull Request

## Development Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Download data
make data

# Run tests
make test

# Execute notebooks
make notebooks
```

## Code Standards

### Python Code Style
- Follow PEP 8
- Use type hints for function parameters and return values
- Write docstrings for all public functions (Google style)
- Keep functions small and focused
- Use meaningful variable names

### Testing
- Write tests for new functionality
- Ensure all tests pass before submitting PR
- Aim for high code coverage
- Use hypothesis for property-based tests when applicable

### Commit Messages
- Use clear, descriptive commit messages
- Start with a verb (Add, Fix, Update, Remove, etc.)
- Keep first line under 72 characters
- Add detailed description if needed

Example:
```
Add LMDI decomposition validation

- Implement exactness property test
- Add symmetry check
- Include edge case handling for zero revenue
```

## Types of Contributions

### Bug Reports
- Use the issue tracker
- Include steps to reproduce
- Include expected vs actual behavior
- Include system information (OS, Python version)

### Feature Requests
- Describe the feature and its use case
- Explain why it would be useful
- Be open to discussion

### Code Contributions
- Decomposition methods
- Data processing improvements
- Visualization enhancements
- Documentation improvements
- Test coverage improvements

### Documentation
- Fix typos and grammar
- Improve clarity
- Add examples
- Translate to other languages

## Pull Request Process

1. **Before submitting:**
   - Run `make test` and ensure all tests pass
   - Update documentation if needed
   - Add tests for new features
   - Update CHANGELOG.md (if exists)

2. **PR Description:**
   - Describe what changed and why
   - Link related issues
   - Include screenshots for UI changes
   - Mention breaking changes

3. **Review Process:**
   - Maintainers will review your PR
   - Address feedback promptly
   - Be patient and respectful

4. **After Merge:**
   - Delete your feature branch
   - Update your fork

## Code of Conduct

### Our Standards
- Be respectful and inclusive
- Welcome newcomers
- Focus on constructive feedback
- Assume good intentions

### Unacceptable Behavior
- Harassment or discrimination
- Trolling or insulting comments
- Personal or political attacks
- Publishing others' private information

## Questions?

- Open an issue with the "question" label
- Check existing issues and documentation first

## License

By contributing, you agree that your contributions will be licensed under the MIT License (code) and that you respect the CC BY 4.0 license of the dataset.
