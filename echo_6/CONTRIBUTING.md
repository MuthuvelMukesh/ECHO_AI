# 📋 Contributing to Echo AI

We love your input! We want to make contributing to Echo AI as easy and transparent as possible, whether it's:

- Reporting a bug
- Discussing the current state of the code
- Submitting a fix
- Proposing new features
- Becoming a maintainer

## 🚀 Development Process

We use GitHub to host code, to track issues and feature requests, as well as accept pull requests.

### 1. Fork & Clone
```bash
# Fork the repository on GitHub, then:
git clone https://github.com/yourusername/echo-ai.git
cd echo-ai
```

### 2. Set Up Development Environment
```bash
# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example backend/.env
# Edit backend/.env with your API keys
```

### 3. Create a Branch
```bash
git checkout -b feature/amazing-feature
```

### 4. Make Your Changes
- Write clean, documented code
- Follow existing code style
- Add tests if applicable
- Update documentation

### 5. Test Your Changes
```bash
# Test the application
cd backend
python app.py

# Open http://localhost:5000 and test functionality
```

### 6. Commit & Push
```bash
git add .
git commit -m "feat: add amazing feature"
git push origin feature/amazing-feature
```

### 7. Submit a Pull Request
- Use our PR template
- Describe your changes clearly
- Reference any related issues

## 📝 Pull Request Guidelines

### Title Format
Use conventional commit format:
- `feat:` for new features
- `fix:` for bug fixes
- `docs:` for documentation
- `style:` for formatting
- `refactor:` for code restructuring
- `test:` for adding tests

### Description Template
```markdown
## What does this PR do?
Brief description of changes

## How to test?
Step-by-step testing instructions

## Screenshots (if applicable)
Before/after images

## Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] Tested on multiple browsers/devices
```

## 🐛 Bug Reports

Great bug reports tend to have:

- **Quick summary**: One-line description
- **Environment**: OS, Python version, browser
- **Steps to reproduce**: Be specific!
- **Expected behavior**: What should happen
- **Actual behavior**: What actually happens
- **Screenshots**: If applicable
- **Additional context**: Logs, error messages

### Bug Report Template
```markdown
**Environment:**
- OS: [e.g., Windows 10, macOS 12.0, Ubuntu 20.04]
- Python: [e.g., 3.9.0]
- Browser: [e.g., Chrome 98, Firefox 97]

**Bug Description:**
A clear description of what the bug is.

**Steps to Reproduce:**
1. Go to '...'
2. Click on '...'
3. Scroll down to '...'
4. See error

**Expected Behavior:**
What you expected to happen.

**Screenshots:**
If applicable, add screenshots to help explain your problem.

**Additional Context:**
Add any other context about the problem here.
```

## ✨ Feature Requests

We love feature ideas! When proposing a new feature:

1. **Search existing issues** first
2. **Describe the problem** you're trying to solve
3. **Propose your solution** with examples
4. **Consider alternatives** and their trade-offs
5. **Think about implementation** complexity

### Feature Request Template
```markdown
**Problem Statement:**
What problem does this feature solve?

**Proposed Solution:**
How would you like this to work?

**Alternatives Considered:**
What other options did you consider?

**Additional Context:**
Screenshots, mockups, or examples.
```

## 🎨 Code Style Guidelines

### Python (Backend)
- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/)
- Use meaningful variable names
- Add docstrings to functions
- Keep functions small and focused

```python
def generate_content(platform: str, content: str, tone: str) -> str:
    """
    Generate platform-specific content using AI.
    
    Args:
        platform: Target platform name
        content: Original content to repurpose
        tone: Desired tone (professional, casual, etc.)
        
    Returns:
        Generated content string
    """
    # Implementation here
```

### JavaScript (Frontend)
- Use modern ES6+ features
- Prefer `const` and `let` over `var`
- Use meaningful function and variable names
- Add comments for complex logic

```javascript
/**
 * Fetch and display daily API usage statistics
 */
async function checkDailyUsage() {
    try {
        const response = await fetch(`${API_BASE_URL}/api-status`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        // Handle response
    } catch (error) {
        console.error('Failed to check usage:', error);
    }
}
```

### CSS
- Use BEM methodology for class names
- Organize properties logically
- Use custom properties for theming
- Mobile-first responsive design

```css
.platform-selector {
    display: grid;
    gap: 1rem;
}

.platform-selector__item {
    padding: 0.75rem;
    border-radius: 0.5rem;
}

.platform-selector__item--selected {
    background: var(--primary-color);
}
```

## 🔧 Development Setup

### Required Tools
- Python 3.8+
- Git
- Code editor (VS Code recommended)
- Web browser for testing

### Recommended VS Code Extensions
- Python
- Pylint
- Prettier
- Live Server
- GitLens

### Environment Setup
```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Set up pre-commit hooks (optional)
pip install pre-commit
pre-commit install
```

## 🧪 Testing

### Manual Testing
- Test all user flows (registration, login, content generation)
- Test on different browsers and devices
- Verify error handling and edge cases
- Check rate limiting functionality

### Automated Testing
```bash
# Run API tests
python test_api.py

# Run content generation tests
python test_repurpose.py
```

## 📚 Documentation

When adding features, please update:
- README.md (if user-facing)
- DEVELOPMENT.md (if developer-facing)
- Code comments and docstrings
- API documentation (if endpoints change)

## 🏷️ Issue Labels

We use these labels to categorize issues:

- `bug` - Something isn't working
- `enhancement` - New feature or request
- `good first issue` - Good for newcomers
- `help wanted` - Extra attention is needed
- `documentation` - Improvements to docs
- `question` - Further information is requested

## 🎯 Project Roadmap

### Current Priorities
1. **Platform Expansion**: Add more social media platforms
2. **AI Improvements**: Better prompt engineering
3. **User Experience**: Enhanced interface and workflows
4. **Performance**: Optimize API calls and caching
5. **Mobile App**: Native mobile applications

### Future Ideas
- Team collaboration features
- Content calendar integration
- Analytics and insights
- White-label solutions
- Enterprise features

## 🤝 Community

### Getting Help
- 📖 Read the documentation first
- 🔍 Search existing issues
- 💬 Join our discussions
- 📧 Email: support@technovia.com

### Code of Conduct
- Be respectful and inclusive
- Provide constructive feedback
- Help others learn and grow
- Follow our community guidelines

## 🏆 Recognition

Contributors will be:
- Added to our contributors list
- Mentioned in release notes
- Invited to our contributor community
- Given priority support

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

**Thank you for contributing to Echo AI! 🚀**

Together, we're building the future of content repurposing!
