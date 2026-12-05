
# InstaCaption AI

## Project Overview
InstaCaption AI is an AI-powered web application that generates creative Instagram captions and relevant hashtags based on user descriptions.

The application helps users create engaging social media content using different caption tones.

## Features
- User Registration and Login
- AI-Powered Caption Generation
- Multiple Caption Tones
- Automatic Hashtag Generation
- Copy Captions and Hashtags
- Caption History
- Delete Caption History
- User Dashboard
- User Profile
- Change Password
- Contact Us Page

## Technologies Used

### Frontend
- HTML
- CSS
- JavaScript
- Bootstrap (if used in the project)

### Backend
- Python
- Flask

### Database
- SQLite

### AI Integration
- Google Gemini API

## Project Structure

InstaCaptionAI/
│
├── app.py
├── database.py
├── auth_database.py
├── .env
├── .gitignore
│
├── templates/
│   ├── index.html
│   ├── about.html
│   ├── contact.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── history.html
│   ├── profile.html
│   └── change_password.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── script.js
│
└── venv/

## Installation

1. Clone or download the project.
2. Open the project folder in VS Code.
3. Create a virtual environment:

   python3 -m venv venv

4. Activate the environment:

   source venv/bin/activate

5. Install dependencies:

   pip install flask google-genai python-dotenv flask-login werkzeug

6. Create a `.env` file and configure:

   GEMINI_API_KEY=your_api_key
   FLASK_SECRET_KEY=your_secret_key
   GEMINI_MODEL=gemini-2.5-flash

7. Start the application:

   python3 app.py

8. Open in your browser:

   http://127.0.0.1:5000

## Database

The application uses SQLite to store:
- User account information
- Generated captions
- Hashtags
- Caption history

Passwords are stored as secure password hashes.

## Conclusion

InstaCaption AI demonstrates the integration of artificial intelligence with web development to simplify Instagram content creation.
