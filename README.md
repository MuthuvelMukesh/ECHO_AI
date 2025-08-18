# 🚀 Echo AI - Content Repurposing Platform

![Echo AI](https://img.shields.io/badge/Echo%20AI-Content%20Repurposing-blue?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.8+-green?style=for-the-badge&logo=python)
![Flask](https://img.shields.io/badge/Flask-2.0+-red?style=for-the-badge&logo=flask)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6+-yellow?style=for-the-badge&logo=javascript)

## 📖 Overview

Echo AI is a powerful content repurposing platform that transforms your original content into platform-specific posts using Google's Gemini AI. Create engaging content for LinkedIn, Instagram, YouTube, and 10+ other platforms with just one click!

### ✨ Key Features

- **🎯 Smart Content Suites**: Complete content packages for LinkedIn, Instagram, and YouTube
- **🔧 Granular Control**: Choose individual components (titles, captions, scripts, etc.)
- **⚡ Real-time Processing**: Instant content generation with live progress indicators
- **🛡️ Rate Limiting**: Built-in protection with 50 requests/day limit
- **💾 Auto-save**: Never lose your work with automatic draft saving
- **📊 Usage Tracking**: Monitor your daily API usage in real-time
- **🔐 Secure Authentication**: JWT-based user management
- **📱 Responsive Design**: Works perfectly on desktop, tablet, and mobile

### 🌟 Supported Platforms

**Premium Content Suites:**
- LinkedIn (feed posts, headlines, about sections, articles)
- Instagram (captions, reels, bio, stories, hashtags)
- YouTube (titles, descriptions, scripts, thumbnails)

**Individual Platforms:**
- Twitter/X, Facebook, TikTok, Snapchat
- Blog articles, Email newsletters, Google Ads
- Pinterest, Reddit, and more!

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Google Gemini API key
- Git (for cloning)

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/echo-ai.git
cd echo-ai
```

### 2. Set Up Backend

```bash
cd backend
pip install flask flask-cors sqlite3 bcrypt pyjwt python-dotenv requests
```

### 3. Configure Environment

Create a `.env` file in the `backend` directory:

```env
GEMINI_API_KEY=your_gemini_api_key_here
JWT_SECRET=your_random_jwt_secret_here
```

**🔑 Get Your Gemini API Key:**
1. Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Create a new API key
3. Copy and paste it into your `.env` file

### 4. Run the Application

```bash
python app.py
```

Open your browser and navigate to `http://localhost:5000`

## 📂 Project Structure

```
echo-ai/
├── backend/
│   ├── app.py              # Main Flask application
│   ├── .env                # Environment variables (create this)
│   └── users.db            # SQLite database (auto-created)
├── frontend/
│   └── index.html          # Complete web interface
├── .github/                # GitHub templates and workflows
├── README.md               # This file
├── QUICKSTART.md           # Quick setup guide
├── CONTRIBUTING.md         # Contribution guidelines
├── requirements.txt        # Python dependencies
├── setup.sh                # Automated setup script
└── .gitignore             # Git ignore rules
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GEMINI_API_KEY` | Your Google Gemini API key | ✅ Yes |
| `JWT_SECRET` | Random string for JWT tokens | ✅ Yes |

### Rate Limiting

- **Per-minute limits**: 5 repurpose requests, 10 auth requests, 30 general requests
- **Daily limit**: 50 Gemini API calls to protect against overuse
- **Auto-reset**: Counters reset automatically at midnight

## 🎯 Usage Guide

### 1. **Create Account**
- Click "Get Started" or "Login"
- Register with username and password
- Your session will be saved securely

### 2. **Choose Content Type**
- **Complete Suites**: Get full content packages for major platforms
- **Individual Components**: Select specific elements you need

### 3. **Customize Output**
- **Tone**: Professional, Casual, Friendly, Authoritative
- **Length**: Short, Standard, Detailed
- **Platforms**: Mix and match as needed

### 4. **Generate & Copy**
- Click "Repurpose Content"
- Review generated content
- Copy with one-click buttons

## 🛡️ Security Features

- **JWT Authentication**: Secure user sessions
- **Rate Limiting**: Protection against abuse
- **Input Validation**: Content length and format checks
- **Error Handling**: Comprehensive error management
- **CORS Protection**: Secure cross-origin requests

## 📊 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/register` | POST | Create new user account |
| `/login` | POST | User authentication |
| `/verify` | GET | Verify JWT token |
| `/repurpose` | POST | Generate content |
| `/api-status` | GET | Check daily usage |
| `/health` | GET | Server health check |

## 🎨 Customization

### Adding New Platforms

1. Update the platform selection in `frontend/index.html`
2. Add corresponding prompts in `backend/app.py`
3. Configure appropriate token limits

### Modifying Themes

The interface uses CSS custom properties for easy theming:

```css
:root {
    --primary-gold: #e3b923;
    --secondary-red: #d32f2f;
    --background: #121212;
    --text: #ffffff;
}
```

## 🚨 Troubleshooting

### Common Issues

**"Invalid API Key" Error:**
- Verify your Gemini API key in `.env`
- Check if the key has proper permissions
- Ensure no extra spaces in the key

**Server Won't Start:**
- Check if port 5000 is available
- Verify Python version (3.8+)
- Install missing dependencies

**Database Errors:**
- Delete `users.db` to reset
- Check file permissions
- Ensure SQLite is available

**Daily Limit Reached:**
- Wait until next day for reset
- Check usage with `/api-status` endpoint
- Consider optimizing your requests

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Google Gemini AI](https://ai.google.dev/) for powerful content generation
- [Flask](https://flask.palletsprojects.com/) for the robust backend framework
- [Team Technovia](https://technovia.com) for development and support

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/echo-ai/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/echo-ai/discussions)
- **Email**: support@technovia.com

---

**Made with ❤️ by Team Technovia**

Transform your content. Amplify your reach. Echo your voice across every platform.
