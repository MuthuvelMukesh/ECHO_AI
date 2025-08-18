from flask import Flask, request, jsonify, make_response, send_from_directory, send_file
from flask_cors import CORS
import sqlite3
import bcrypt
import jwt
import os
from dotenv import load_dotenv
import requests
from datetime import datetime, timedelta
import logging
import time
from collections import defaultdict, deque

# Setup logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Rate limiting setup
class RateLimiter:
    def __init__(self):
        # Store request timestamps for each IP
        self.requests = defaultdict(deque)
        # Store daily API usage (date -> count)
        self.daily_api_usage = {}
        # Different limits for different endpoints
        self.limits = {
            'repurpose': {'max_requests': 5, 'window': 60},  # 5 requests per minute
            'auth': {'max_requests': 10, 'window': 60},      # 10 auth requests per minute
            'general': {'max_requests': 30, 'window': 60},   # 30 general requests per minute
            'daily_api': {'max_requests': 50, 'window': 86400}  # 50 API requests per day
        }
    
    def is_allowed(self, client_ip, endpoint_type='general'):
        now = time.time()
        limit_config = self.limits.get(endpoint_type, self.limits['general'])
        window = limit_config['window']
        max_requests = limit_config['max_requests']
        
        # Clean old requests outside the window
        client_requests = self.requests[client_ip]
        while client_requests and client_requests[0] < now - window:
            client_requests.popleft()
        
        # Check if limit exceeded
        if len(client_requests) >= max_requests:
            return False
        
        # Add current request
        client_requests.append(now)
        return True
    
    def get_retry_after(self, client_ip, endpoint_type='general'):
        if not self.requests[client_ip]:
            return 0
        
        window = self.limits.get(endpoint_type, self.limits['general'])['window']
        oldest_request = self.requests[client_ip][0]
        return max(0, int(window - (time.time() - oldest_request)))
    
    def check_daily_api_limit(self):
        """Check if daily API limit (50 requests) has been reached"""
        today = datetime.now().strftime('%Y-%m-%d')
        current_usage = self.daily_api_usage.get(today, 0)
        
        if current_usage >= 50:
            # Calculate seconds until next day
            now = datetime.now()
            tomorrow = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
            seconds_until_reset = int((tomorrow - now).total_seconds())
            return False, seconds_until_reset
        
        return True, 0
    
    def increment_daily_api_usage(self):
        """Increment the daily API usage counter"""
        today = datetime.now().strftime('%Y-%m-%d')
        self.daily_api_usage[today] = self.daily_api_usage.get(today, 0) + 1
        
        # Clean up old days (keep only last 7 days)
        cutoff_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        self.daily_api_usage = {
            date: count for date, count in self.daily_api_usage.items() 
            if date > cutoff_date
        }
        
        return self.daily_api_usage[today]

rate_limiter = RateLimiter()

def check_rate_limit(endpoint_type='general'):
    """Decorator to check rate limits"""
    def decorator(f):
        def wrapper(*args, **kwargs):
            client_ip = request.environ.get('HTTP_X_FORWARDED_FOR', request.environ.get('REMOTE_ADDR', 'unknown'))
            
            if not rate_limiter.is_allowed(client_ip, endpoint_type):
                retry_after = rate_limiter.get_retry_after(client_ip, endpoint_type)
                logger.warning(f"Rate limit exceeded for {client_ip} on {endpoint_type}")
                return jsonify({
                    'error': 'Rate limit exceeded',
                    'retry_after': retry_after,
                    'message': f'Too many requests. Please wait {retry_after} seconds.'
                }), 429
            
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

# Initialize Flask app
app = Flask(__name__)
CORS(app, resources={r"/*": {
    "origins": ["http://localhost:5000", "http://127.0.0.1:5000"],
    "methods": ["GET", "POST", "OPTIONS"],
    "allow_headers": ["Content-Type", "Authorization"]
}})
logger.info("CORS configured for http://localhost:5000")

# Load environment variables
env_path = os.path.join(os.path.dirname(__file__), '.env')
if not os.path.exists(env_path):
    logger.error(f".env file not found at {env_path}")
    raise FileNotFoundError(f".env file not found at {env_path}")
load_dotenv(env_path)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
JWT_SECRET = os.getenv("JWT_SECRET")

# Validate environment variables
if not GEMINI_API_KEY:
    logger.error("GEMINI_API_KEY is missing or empty in .env file")
    raise EnvironmentError("Missing GEMINI_API_KEY")
if not JWT_SECRET:
    logger.error("JWT_SECRET is missing or empty in .env file")
    raise EnvironmentError("Missing JWT_SECRET")
logger.info("Environment variables loaded successfully")

# Initialize database
def init_db():
    try:
        with sqlite3.connect("users.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )''')
            conn.commit()
            logger.info("Database initialized successfully at users.db")
    except sqlite3.Error as e:
        logger.error(f"Database initialization error: {e}")
        raise

try:
    init_db()
except Exception as e:
    logger.error(f"Failed to initialize database: {e}")
    raise

# Generate token
def generate_token(user_id):
    try:
        payload = {
            'user_id': user_id,
            'exp': datetime.utcnow() + timedelta(hours=24)
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
        logger.info(f"Generated token for user_id: {user_id}")
        return token
    except Exception as e:
        logger.error(f"Token generation error: {e}")
        raise

# Health check
@app.route('/health', methods=['GET'])
def health():
    try:
        with sqlite3.connect("users.db", timeout=10) as conn:
            conn.execute('SELECT 1')
        # Test Gemini API connectivity
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
        response = requests.get(endpoint, timeout=5)
        if response.status_code == 200:
            logger.info("Health check successful: Database and Gemini API accessible")
            return jsonify({'status': 'healthy', 'message': 'Server is running, database and Gemini API are accessible'}), 200
        else:
            logger.warning(f"Health check: Gemini API connectivity issue. Status: {response.status_code}, Response: {response.text}")
            return jsonify({'status': 'partial', 'message': 'Server and database are running, but Gemini API connectivity failed', 'gemini_status': response.status_code}), 200
    except sqlite3.Error as e:
        logger.error(f"Health check failed: Database error - {e}")
        return jsonify({'status': 'unhealthy', 'error': 'Database connection failed'}), 500
    except requests.exceptions.RequestException as e:
        logger.warning(f"Health check: Gemini API connectivity failed - {e}")
        return jsonify({'status': 'partial', 'message': 'Server and database are running, but Gemini API connectivity failed', 'error': str(e)}), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

# Register
@app.route('/register', methods=['POST'])
@check_rate_limit('auth')
def register():
    try:
        data = request.get_json()
        username = data.get("username")
        password = data.get("password")

        if not username or not password:
            logger.warning("Registration attempt with missing username or password")
            return jsonify({"error": "Username and password are required"}), 400

        if len(username) < 3 or len(password) < 6:
            logger.warning("Registration attempt with invalid input length")
            return jsonify({"error": "Username must be at least 3 characters and password at least 6 characters"}), 400

        with sqlite3.connect("users.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("SELECT username FROM users WHERE username = ?", (username,))
            if c.fetchone():
                logger.warning(f"Registration failed: Username {username} already exists")
                return jsonify({"error": "Username already exists"}), 400

            hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed))
            conn.commit()
            logger.info(f"User {username} registered successfully")
            return jsonify({"message": "Registered successfully! Please log in."}), 201
    except sqlite3.Error as e:
        logger.error(f"Database error during registration: {e}")
        return jsonify({"error": "Database error. Please try again later."}), 500
    except Exception as e:
        logger.error(f"Registration error: {e}")
        return jsonify({"error": "Server error. Please try again later."}), 500

# Login
@app.route('/login', methods=['POST'])
@check_rate_limit('auth')
def login():
    try:
        data = request.get_json()
        username = data.get("username")
        password = data.get("password")

        if not username or not password:
            logger.warning("Login attempt with missing username or password")
            return jsonify({"error": "Username and password are required"}), 400

        with sqlite3.connect("users.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("SELECT id, password FROM users WHERE username = ?", (username,))
            user = c.fetchone()
            if not user:
                logger.warning(f"Login failed: No account found for username {username}")
                return jsonify({"error": "No account found"}), 401
            if bcrypt.checkpw(password.encode('utf-8'), user[1]):
                token = generate_token(user[0])
                logger.info(f"User {username} logged in successfully")
                return jsonify({"message": "Login successful!", "token": token}), 200
            else:
                logger.warning(f"Login failed for username {username}: Invalid password")
                return jsonify({"error": "Invalid password"}), 401
    except sqlite3.Error as e:
        logger.error(f"Database error during login: {e}")
        return jsonify({"error": "Database error. Please try again later."}), 500
    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({"error": "Server error. Please try again later."}), 500

# Verify token
@app.route('/verify', methods=['GET'])
def verify():
    try:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header or not auth_header.startswith("Bearer "):
            logger.warning("Token verification failed: Missing or invalid Authorization header")
            return jsonify({"error": "Invalid token"}), 401

        token = auth_header.replace("Bearer ", "")
        jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        logger.info("Token verified successfully")
        return jsonify({"message": "Token is valid"}), 200
    except jwt.ExpiredSignatureError:
        logger.warning("Token verification failed: Token expired")
        return jsonify({"error": "Token has expired"}), 401
    except jwt.InvalidTokenError:
        logger.warning("Token verification failed: Invalid token")
        return jsonify({"error": "Invalid token"}), 401
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        return jsonify({"error": "Server error"}), 500

# API usage status
@app.route('/api-status', methods=['GET'])
def api_status():
    try:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header or not auth_header.startswith("Bearer "):
            return jsonify({"error": "Authentication required"}), 401

        token = auth_header.replace("Bearer ", "")
        jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        
        today = datetime.now().strftime('%Y-%m-%d')
        current_usage = rate_limiter.daily_api_usage.get(today, 0)
        remaining = max(0, 50 - current_usage)
        
        api_allowed, seconds_until_reset = rate_limiter.check_daily_api_limit()
        
        return jsonify({
            "daily_usage": current_usage,
            "daily_limit": 50,
            "remaining": remaining,
            "limit_reached": not api_allowed,
            "reset_in_seconds": seconds_until_reset if not api_allowed else 0
        }), 200
        
    except jwt.ExpiredSignatureError:
        return jsonify({"error": "Token has expired"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"error": "Invalid token"}), 401
    except Exception as e:
        logger.error(f"API status error: {e}")
        return jsonify({"error": "Server error"}), 500

# Handle OPTIONS for repurpose
@app.route('/repurpose', methods=['OPTIONS'])
def repurpose_options():
    response = make_response()
    response.headers['Access-Control-Allow-Origin'] = 'http://localhost:8000'
    response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    logger.info("Handled OPTIONS request for /repurpose")
    return response, 200

# Repurpose content with Gemini 1.5 Flash
@app.route('/repurpose', methods=['POST'])
@check_rate_limit('repurpose')
def repurpose():
    try:
        logger.info(f"Received request to /repurpose from origin: {request.headers.get('Origin')}, Headers: { {k: v for k, v in request.headers.items() if k != 'Authorization'} }, Payload: {request.get_json()}")
        auth_header = request.headers.get("Authorization", "")
        if not auth_header or not auth_header.startswith("Bearer "):
            logger.warning("Repurpose request failed: Missing or invalid Authorization header")
            return jsonify({"error": "Authentication required"}), 401

        token = auth_header.replace("Bearer ", "")
        try:
            jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            logger.warning("Repurpose request failed: Token expired")
            return jsonify({"error": "Token has expired"}), 401
        except jwt.InvalidTokenError:
            logger.warning("Repurpose request failed: Invalid token")
            return jsonify({"error": "Invalid token"}), 401

        data = request.get_json()
        content = data.get("content")
        tone = data.get("tone")
        length = data.get("length")
        platforms = data.get("platforms", [])

        if not content or not platforms:
            logger.warning("Repurpose request failed: Missing content or platforms")
            return jsonify({"error": "Content and at least one platform are required"}), 400

        # Check daily API limit before processing
        api_allowed, seconds_until_reset = rate_limiter.check_daily_api_limit()
        if not api_allowed:
            hours_until_reset = seconds_until_reset // 3600
            minutes_until_reset = (seconds_until_reset % 3600) // 60
            
            logger.warning("Daily API limit reached (50 requests per day)")
            return jsonify({
                "error": "Daily API limit reached",
                "message": f"You've reached the daily limit of 50 requests. Please come back tomorrow!",
                "reset_time": f"{hours_until_reset} hours and {minutes_until_reset} minutes",
                "retry_after": seconds_until_reset
            }), 429

        results = []
        endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY
        }

        for platform in platforms:
            try:
                # Generate specific prompts for different platform types
                if platform == "LinkedIn Content Suite":
                    prompt = f"""Create comprehensive LinkedIn content based on this content with a {tone} tone and {length} length:

Original Content: {content}

Generate a complete LinkedIn content package including:
1. Main feed post (text-only format)
2. Professional headline optimization
3. About section summary
4. Engagement comment template
5. Connection request message
6. Article outline for long-form content

Format each section clearly with headers."""

                elif platform == "Instagram Content Suite":
                    prompt = f"""Create comprehensive Instagram content based on this content with a {tone} tone and {length} length:

Original Content: {content}

Generate a complete Instagram content package including:
1. Feed post caption with storytelling
2. Reels script with hook and CTA
3. Bio optimization with keywords
4. Story content ideas
5. Hashtag strategy (15-20 relevant hashtags)
6. Engagement comment templates

Format each section clearly with headers and include emoji suggestions."""

                elif platform == "YouTube Content Suite":
                    prompt = f"""Create comprehensive YouTube content based on this content with a {tone} tone and {length} length:

Original Content: {content}

Generate a complete YouTube content package including:
1. Video title (engaging and SEO-optimized)
2. Video description with timestamps
3. Video script outline (hook, main content, CTA)
4. Thumbnail text suggestions
5. Comment pinned message
6. Channel description update

Format each section clearly with headers."""

                # LinkedIn individual components
                elif platform == "LinkedIn Main Feed Post":
                    prompt = f"Create a professional LinkedIn feed post based on this content with a {tone} tone and {length} length. Focus on engagement and professional value:\n\n{content}"
                elif platform == "LinkedIn Headline Optimization":
                    prompt = f"Create an optimized LinkedIn professional headline based on this content with a {tone} tone. Make it compelling and keyword-rich:\n\n{content}"
                elif platform == "LinkedIn About Section":
                    prompt = f"Write a compelling LinkedIn About section summary based on this content with a {tone} tone. Include achievements and value proposition:\n\n{content}"
                elif platform == "LinkedIn Engagement Comment":
                    prompt = f"Create an engaging LinkedIn comment template based on this content with a {tone} tone. Make it thoughtful and conversation-starting:\n\n{content}"
                elif platform == "LinkedIn Connection Request":
                    prompt = f"Write a personalized LinkedIn connection request message based on this content with a {tone} tone. Keep it professional and brief:\n\n{content}"
                elif platform == "LinkedIn Article Outline":
                    prompt = f"Create a detailed LinkedIn article outline based on this content with a {tone} tone and {length} detail level. Include sections and key points:\n\n{content}"

                # Instagram individual components
                elif platform == "Instagram Feed Caption":
                    prompt = f"Create an engaging Instagram feed post caption based on this content with a {tone} tone and {length} length. Include storytelling elements and call-to-action:\n\n{content}"
                elif platform == "Instagram Reels Script":
                    prompt = f"Write an Instagram Reels script based on this content with a {tone} tone. Include hook, main content, and strong CTA:\n\n{content}"
                elif platform == "Instagram Bio Optimization":
                    prompt = f"Create an optimized Instagram bio based on this content with a {tone} tone. Include keywords and clear value proposition:\n\n{content}"
                elif platform == "Instagram Story Ideas":
                    prompt = f"Generate Instagram Story content ideas based on this content with a {tone} tone. Provide 5-7 story concepts:\n\n{content}"
                elif platform == "Instagram Hashtag Strategy":
                    prompt = f"Create a strategic hashtag list (15-20 hashtags) based on this content. Mix popular and niche hashtags for maximum reach:\n\n{content}"
                elif platform == "Instagram Comment Templates":
                    prompt = f"Create engagement comment templates for Instagram based on this content with a {tone} tone. Provide 3-5 different comment styles:\n\n{content}"

                # YouTube individual components
                elif platform == "YouTube Video Title":
                    prompt = f"Create an engaging and SEO-optimized YouTube video title based on this content with a {tone} tone. Make it click-worthy and searchable:\n\n{content}"
                elif platform == "YouTube Video Description":
                    prompt = f"Write a comprehensive YouTube video description based on this content with a {tone} tone. Include timestamps, links, and CTAs:\n\n{content}"
                elif platform == "YouTube Script Outline":
                    prompt = f"Create a detailed YouTube video script outline based on this content with a {tone} tone and {length} detail level. Include hook, main content sections, and CTA:\n\n{content}"
                elif platform == "YouTube Thumbnail Text":
                    prompt = f"Generate compelling thumbnail text suggestions for YouTube based on this content with a {tone} tone. Provide 3-5 short, attention-grabbing options:\n\n{content}"
                elif platform == "YouTube Pinned Comment":
                    prompt = f"Create an engaging pinned comment for YouTube based on this content with a {tone} tone. Encourage engagement and community building:\n\n{content}"
                elif platform == "YouTube Channel Description":
                    prompt = f"Write an optimized YouTube channel description update based on this content with a {tone} tone. Include value proposition and keywords:\n\n{content}"

                else:
                    # Standard single platform prompt
                    prompt = f"Repurpose the following content for a {platform} with a {tone} tone and {length} length:\n\n{content}"
                # Set appropriate token limits based on platform type
                if "Content Suite" in platform:
                    max_tokens = 2000 if length == "Detailed" else 1500 if length == "Standard" else 1000
                else:
                    max_tokens = 500 if length == "Detailed" else 200 if length == "Standard" else 100

                payload = {
                    "contents": [{
                        "parts": [{"text": prompt}]
                    }],
                    "generationConfig": {
                        "maxOutputTokens": max_tokens
                    }
                }
                logger.info(f"Gemini API request for {platform}: Headers (excluding API key): { {k: v for k, v in headers.items() if k != 'x-goog-api-key'} }, Payload: {payload}")
                response = requests.post(
                    endpoint,
                    headers=headers,
                    json=payload,
                    timeout=15
                )
                logger.info(f"Gemini API response for {platform}: Status {response.status_code}, Response: {response.text}")
                response_data = response.json()
                if response.status_code == 200 and "candidates" in response_data:
                    # Increment daily API usage on successful call
                    current_usage = rate_limiter.increment_daily_api_usage()
                    repurposed = response_data["candidates"][0]["content"]["parts"][0]["text"]
                    results.append({"platform": platform, "content": repurposed})
                    logger.info(f"Content repurposed successfully for {platform}. Daily usage: {current_usage}/50")
                elif response.status_code == 403:
                    error_msg = f"Error: Failed to repurpose for {platform}. Invalid or unauthorized Gemini API key. Please verify at https://aistudio.google.com/app/apikey."
                    results.append({"platform": platform, "content": error_msg})
                    logger.error(f"{error_msg} Response: {response_data}")
                elif response.status_code == 429:
                    error_msg = f"Error: Failed to repurpose for {platform}. Gemini API rate limit exceeded. Please check quota at https://console.cloud.google.com/."
                    results.append({"platform": platform, "content": error_msg})
                    logger.error(f"{error_msg} Response: {response_data}")
                elif response.status_code == 503:
                    error_msg = f"Error: Failed to repurpose for {platform}. Gemini API service unavailable. Try again later."
                    results.append({"platform": platform, "content": error_msg})
                    logger.error(f"{error_msg} Response: {response_data}")
                else:
                    error_msg = f"Error: Failed to repurpose for {platform}. Status: {response.status_code}, Response: {response_data}"
                    results.append({"platform": platform, "content": error_msg})
                    logger.error(error_msg)
            except requests.exceptions.ConnectionError as e:
                error_msg = f"Error: Failed to connect to Gemini API for {platform}: Connection error. Check network or API status."
                logger.error(error_msg)
                results.append({"platform": platform, "content": error_msg})
            except requests.exceptions.Timeout as e:
                error_msg = f"Error: Gemini API request for {platform} timed out after 15 seconds."
                logger.error(error_msg)
                results.append({"platform": platform, "content": error_msg})
            except requests.exceptions.RequestException as e:
                error_msg = f"Error: Gemini API request failed for {platform}: {str(e)}"
                logger.error(error_msg)
                results.append({"platform": platform, "content": error_msg})
            except Exception as e:
                error_msg = f"Error: Repurpose processing failed for {platform}: {str(e)}"
                logger.error(error_msg)
                results.append({"platform": platform, "content": error_msg})

        return jsonify({"results": results}), 200
    except Exception as e:
        logger.error(f"Repurpose endpoint error: {e}")
        return jsonify({"error": "Server error. Please try again later."}), 500

# Static file serving routes (put at the end to avoid conflicts)
@app.route('/')
def serve_frontend():
    """Serve the main frontend HTML file."""
    frontend_path = os.path.join(os.path.dirname(__file__), '..', 'frontend')
    return send_from_directory(frontend_path, 'index.html')

@app.route('/<path:filename>')
def serve_static_files(filename):
    """Serve static files (CSS, JS, images, etc.)."""
    frontend_path = os.path.join(os.path.dirname(__file__), '..', 'frontend')
    try:
        return send_from_directory(frontend_path, filename)
    except Exception:
        # If file not found in frontend, return 404
        return jsonify({"error": "File not found"}), 404

# Run server
if __name__ == "__main__":
    try:
        logger.info("Starting Flask server...")
        app.run(host="0.0.0.0", port=5000, debug=True)
    except Exception as e:
        logger.error(f"Failed to start Flask server: {e}")
        raise