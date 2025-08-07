# Contributing to Biomedical Landscape Analyzer

Thank you for considering contributing to the Biomedical Landscape Analyzer! This project aims to make biomedical literature analysis more accessible and efficient through AI-powered automation.

## 🤝 How to Contribute

### Reporting Bugs
- Use the GitHub issue tracker
- Check if the bug has already been reported
- Provide detailed reproduction steps
- Include environment information

### Suggesting Features
- Open a feature request issue
- Explain the use case and benefits
- Consider implementation complexity
- Discuss potential breaking changes

### Code Contributions

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Make your changes**
4. **Add tests** if applicable
5. **Update documentation** if needed
6. **Commit your changes**: `git commit -m 'feat: add amazing feature'`
7. **Push to the branch**: `git push origin feature/amazing-feature`
8. **Open a Pull Request**

## 📝 Development Guidelines

### Code Style
- Follow PEP 8 for Python code
- Use type hints where possible
- Add docstrings to functions and classes
- Keep functions focused and small

### Commit Messages
Follow conventional commits format:
- `feat:` for new features
- `fix:` for bug fixes
- `docs:` for documentation changes
- `test:` for adding tests
- `refactor:` for code refactoring

### Testing
- Write tests for new functionality
- Ensure all tests pass before submitting PR
- Aim for good test coverage

### Documentation
- Update README for significant changes
- Add docstrings to new functions/classes
- Update API documentation if needed

## 🏗️ Development Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/biomedical-landscape-analyzer.git
   cd biomedical-landscape-analyzer
   ```

2. **Set up environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```bash
   cp .env.template .env
   # Add your API keys to .env
   ```

4. **Run tests**:
   ```bash
   pytest
   ```

5. **Run the application**:
   ```bash
   python main.py run
   ```

## 🎯 Areas for Contribution

### High Priority
- Additional data sources beyond PubMed
- Enhanced visualization capabilities
- Performance optimizations
- Mobile-responsive UI improvements
- Docker containerization

### Medium Priority
- Additional export formats
- Collaboration features
- API rate limiting improvements
- Enhanced error handling
- Integration tests

### Low Priority
- UI/UX enhancements
- Additional analysis algorithms
- Documentation improvements
- Code refactoring

## 🔐 Security

For security vulnerabilities, please email directly rather than opening a public issue.

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.

## ❓ Questions?

Feel free to open an issue with the "question" label or reach out directly.

Thank you for helping make biomedical research more accessible! 🧬📊