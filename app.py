
import os
import re
import json
import csv
import io
import logging

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, flash, Response
)

from flask_login import (
    LoginManager, UserMixin, login_user,
    logout_user, login_required, current_user
)

from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from google import genai
from google.genai import types

from auth_database import (
    register_user,
    get_user_by_email,
    get_user_by_id,
    verify_password,
    change_user_password
)

from database import (
    save_caption,
    get_history,
    delete_history,
    get_dashboard_stats
)

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

logging.basicConfig(level=logging.INFO)

app = Flask(__name__)

app.config["SECRET_KEY"] = (
    os.getenv("FLASK_SECRET_KEY")
    or "development-secret-change-this-before-deployment"
)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)

client = genai.Client(api_key=API_KEY) if API_KEY else None

# --------------------------------------------------
# LOGIN CONFIGURATION
# --------------------------------------------------

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.session_protection = "strong"


class User(UserMixin):

    def __init__(self, user_data):
        self.id = str(user_data["id"])
        self.username = user_data["username"]
        self.email = user_data["email"]


@login_manager.user_loader
def load_user(user_id):

    try:
        user_data = get_user_by_id(int(user_id))

        if user_data:
            return User(user_data)

    except (ValueError, TypeError):
        pass

    return None


@login_manager.unauthorized_handler
def unauthorized():

    if request.path in (
        "/generate",
        "/generate-image",
        "/generate-image-caption"
    ) or request.path.startswith("/delete-history/"):

        return jsonify({
            "success": False,
            "message": "Please log in to continue."
        }), 401

    return redirect(url_for("login"))


# --------------------------------------------------
# CAPTION TONES
# --------------------------------------------------

AVAILABLE_TONES = [
    "Aesthetic",
    "Funny",
    "Professional",
    "Motivational",
    "Romantic",
    "Travel",
    "Fashion",
    "Lifestyle",
    "Inspirational",
    "Minimal"
]


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# --------------------------------------------------
# ABOUT
# --------------------------------------------------

@app.route("/about")
def about():
    return render_template("about.html")


# --------------------------------------------------
# CONTACT
# --------------------------------------------------

@app.route("/contact")
def contact():
    return render_template("contact.html")


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("register"))

        if len(username) > 50:
            flash("Username must be 50 characters or fewer.", "error")
            return redirect(url_for("register"))

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("register"))

        if len(password) < 8 or len(password) > 128:
            flash("Password must contain 8 to 128 characters.", "error")
            return redirect(url_for("register"))

        success = register_user(username, email, password)

        if success:

            user_data = get_user_by_email(email)

            login_user(User(user_data))

            flash("Account created successfully!", "success")

            return redirect(url_for("home"))

        flash("This email is already registered.", "error")

        return redirect(url_for("register"))

    return render_template("register.html")


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        user_data = get_user_by_email(email)

        if user_data and verify_password(user_data, password):

            login_user(User(user_data))

            flash("Login successful!", "success")

            return redirect(url_for("home"))

        flash("Incorrect email or password.", "error")

        return redirect(url_for("login"))

    return render_template("login.html")


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have been logged out.", "success")

    return redirect(url_for("login"))


# --------------------------------------------------
# GEMINI RESPONSE HELPER
# --------------------------------------------------

def generate_ai_response(prompt):

    if not client:
        raise RuntimeError(
            "Gemini API key is missing. Check your .env file."
        )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "response_mime_type": "application/json"
        }
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    return json.loads(response.text)


# --------------------------------------------------
# GENERATE CAPTIONS
# --------------------------------------------------

@app.route("/generate", methods=["POST"])
@login_required
def generate_caption():

    try:

        data = request.get_json(silent=True) or {}

        if not isinstance(data, dict):
            return jsonify({
                "success": False,
                "message": "Invalid request."
            }), 400

        description = str(
            data.get("description", "")
        ).strip()

        tone = data.get("tone", "Aesthetic")

        try:
            count = int(data.get("count", 3))
        except (ValueError, TypeError):
            count = 3

        if not description:
            return jsonify({
                "success": False,
                "message": "Please enter a post description."
            }), 400

        if len(description) > 1000:
            return jsonify({
                "success": False,
                "message": "Description must be under 1000 characters."
            }), 400

        if tone not in AVAILABLE_TONES:
            tone = "Aesthetic"

        count = max(1, min(count, 5))

        prompt = f"""
You are InstaCaption AI.

Generate exactly {count} unique Instagram captions.

Post description: {description}

Required tone: {tone}

Requirements:
- Make captions creative and engaging.
- Use suitable emojis.
- Avoid repeating captions.
- Generate 10 to 15 relevant hashtags.
- Keep content suitable for a general audience.

Return valid JSON:

{{
    "captions": [
        "Caption 1",
        "Caption 2"
    ],
    "hashtags": [
        "#Instagram",
        "#Photography"
    ]
}}
"""

        result = generate_ai_response(prompt)

        captions = result.get("captions", [])
        hashtags = result.get("hashtags", [])

        if not isinstance(captions, list):
            raise ValueError("Invalid captions returned.")

        if not isinstance(hashtags, list):
            hashtags = []

        captions = [
            str(item).strip()
            for item in captions[:count]
            if str(item).strip()
        ]

        hashtags = [
            str(item).strip()
            for item in hashtags[:15]
            if str(item).strip()
        ]

        if not captions:
            raise ValueError("No captions were generated.")

        save_caption(
            current_user.id,
            description,
            tone,
            json.dumps(captions),
            json.dumps(hashtags)
        )

        return jsonify({
            "success": True,
            "description": description,
            "tone": tone,
            "captions": captions,
            "hashtags": hashtags
        })

    except json.JSONDecodeError:

        return jsonify({
            "success": False,
            "message": "Invalid AI response. Please try again."
        }), 500

    except Exception:

        app.logger.exception("Caption generation error")

        return jsonify({
            "success": False,
            "message": "AI generation failed. Check your API configuration and try again."
        }), 500


# --------------------------------------------------
# IMAGE TO CAPTION
# --------------------------------------------------

@app.route(
    "/generate-image",
    methods=["POST"]
)
@app.route(
    "/generate-image-caption",
    methods=["POST"]
)
@login_required
def generate_image_caption():

    try:

        if not client:
            return jsonify({
                "success": False,
                "message": "Gemini API key is missing."
            }), 500

        image_file = request.files.get("image")

        if not image_file or not image_file.filename:
            return jsonify({
                "success": False,
                "message": "Please select an image."
            }), 400

        filename = secure_filename(image_file.filename)

        allowed_extensions = {
            ".jpg", ".jpeg", ".png", ".webp"
        }

        extension = os.path.splitext(filename)[1].lower()

        if extension not in allowed_extensions:
            return jsonify({
                "success": False,
                "message": "Please upload a JPG, PNG or WEBP image."
            }), 400

        image_bytes = image_file.read()

        if not image_bytes:
            return jsonify({
                "success": False,
                "message": "The uploaded image is empty."
            }), 400

        if len(image_bytes) > 5 * 1024 * 1024:
            return jsonify({
                "success": False,
                "message": "Image must be smaller than 5 MB."
            }), 400

        mime_types = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/webp"
        }

        mime_type = mime_types[extension]

        tone = request.form.get("tone", "Aesthetic")

        if tone not in AVAILABLE_TONES:
            tone = "Aesthetic"

        prompt = f"""
Analyze this image and generate Instagram captions.

Tone: {tone}

Return exactly 3 creative captions and 10 to 15 relevant hashtags.

Return valid JSON:

{{
    "description": "Short description of the image",
    "captions": [
        "Caption 1",
        "Caption 2",
        "Caption 3"
    ],
    "hashtags": [
        "#Instagram",
        "#Photography"
    ]
}}
"""

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                prompt,
                types.Part.from_bytes(
                    data=image_bytes,
                    mime_type=mime_type
                )
            ],
            config={
                "response_mime_type": "application/json"
            }
        )

        if not response.text:
            raise ValueError("Empty image response from Gemini.")

        result = json.loads(response.text)

        description = str(
            result.get("description", "Uploaded image")
        ).strip()

        captions = result.get("captions", [])
        hashtags = result.get("hashtags", [])

        if not isinstance(captions, list):
            raise ValueError("Invalid captions returned.")

        if not isinstance(hashtags, list):
            hashtags = []

        captions = [
            str(item).strip()
            for item in captions[:3]
            if str(item).strip()
        ]

        hashtags = [
            str(item).strip()
            for item in hashtags[:15]
            if str(item).strip()
        ]

        if not captions:
            raise ValueError("No captions generated.")

        save_caption(
            current_user.id,
            description,
            tone,
            json.dumps(captions),
            json.dumps(hashtags)
        )

        return jsonify({
            "success": True,
            "description": description,
            "tone": tone,
            "captions": captions,
            "hashtags": hashtags
        })

    except json.JSONDecodeError:

        return jsonify({
            "success": False,
            "message": "Invalid AI response. Please try again."
        }), 500

    except Exception:

        app.logger.exception("Image caption error")

        return jsonify({
            "success": False,
            "message": "Image caption generation failed. Check your API configuration."
        }), 500


# --------------------------------------------------
# HISTORY
# --------------------------------------------------

@app.route("/history")
@login_required
def history():

    records = get_history(current_user.id)

    history_data = []

    for record in records:

        try:
            captions = json.loads(record["captions"])
        except (ValueError, TypeError):
            captions = []

        try:
            hashtags = json.loads(record["hashtags"])
        except (ValueError, TypeError):
            hashtags = []

        history_data.append({
            "id": record["id"],
            "description": record["description"],
            "tone": record["tone"],
            "captions": captions,
            "hashtags": hashtags,
            "created_at": record["created_at"]
        })

    return render_template(
        "history.html",
        records=history_data
    )


# --------------------------------------------------
# DELETE HISTORY
# --------------------------------------------------

@app.route(
    "/delete-history/<int:history_id>",
    methods=["POST"]
)
@login_required
def remove_history(history_id):

    deleted = delete_history(
        history_id,
        current_user.id
    )

    if not deleted:
        return jsonify({
            "success": False,
            "message": "History record not found."
        }), 404

    return jsonify({
        "success": True,
        "message": "History deleted successfully."
    })


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    stats = get_dashboard_stats(current_user.id)

    return render_template(
        "dashboard.html",
        stats=stats
    )


# --------------------------------------------------
# PROFILE
# --------------------------------------------------

@app.route("/profile")
@login_required
def profile():

    user_data = get_user_by_id(int(current_user.id))

    stats = get_dashboard_stats(current_user.id)

    return render_template(
        "profile.html",
        user=user_data,
        stats=stats
    )


# --------------------------------------------------
# CHANGE PASSWORD
# --------------------------------------------------

@app.route(
    "/change-password",
    methods=["GET", "POST"]
)
@login_required
def change_password():

    if request.method == "POST":

        current_password = request.form.get(
            "current_password", ""
        )

        new_password = request.form.get(
            "new_password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not current_password or not new_password or not confirm_password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("change_password"))

        if len(new_password) < 8 or len(new_password) > 128:
            flash("New password must contain 8 to 128 characters.", "error")
            return redirect(url_for("change_password"))

        if new_password != confirm_password:
            flash("New passwords do not match.", "error")
            return redirect(url_for("change_password"))

        if current_password == new_password:
            flash("Choose a different password.", "error")
            return redirect(url_for("change_password"))

        success = change_user_password(
            int(current_user.id),
            current_password,
            new_password
        )

        if success:
            flash("Password changed successfully!", "success")
            return redirect(url_for("profile"))

        flash("Your current password is incorrect.", "error")

        return redirect(url_for("change_password"))

    return render_template("change_password.html")


# --------------------------------------------------
# EXPORT HISTORY TO CSV
# --------------------------------------------------

@app.route("/export-csv")
@login_required
def export_csv():

    records = get_history(current_user.id)

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([
        "ID",
        "Description",
        "Tone",
        "Captions",
        "Hashtags",
        "Created At"
    ])

    for record in records:

        writer.writerow([
            record["id"],
            record["description"],
            record["tone"],
            record["captions"],
            record["hashtags"],
            record["created_at"]
        ])

    response = Response(
        output.getvalue(),
        mimetype="text/csv"
    )

    response.headers["Content-Disposition"] = (
        "attachment; filename=instacaption_history.csv"
    )

    return response


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
