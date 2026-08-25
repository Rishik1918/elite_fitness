from flask import Flask, request, jsonify, render_template, redirect, url_for, session, send_from_directory
from flask_cors import CORS
import requests
import os
from datetime import datetime, timezone, timedelta
from pymongo import MongoClient, errors
from werkzeug.security import generate_password_hash, check_password_hash
import json
from bson import ObjectId
import logging
from flask_mail import Mail, Message
import secrets
import string
import re
import google.generativeai as genai
from dotenv import load_dotenv
import webbrowser
import threading
import time

# Load environment variables from a .env file if it exists
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# --- Correctly configure the Flask app to find templates and static files ---
app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'a_very_secret_key_that_is_not_secure')
CORS(app, supports_credentials=True)

# Email Configuration
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.environ.get('MAIL_USE_TLS', 'True').lower() in ['true', 'on', '1']
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', 'your_email@example.com')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', 'your_email_password')
app.config['MAIL_DEFAULT_SENDER'] = (
    os.environ.get('MAIL_SENDER_NAME', 'Elite Performance'),
    os.environ.get('MAIL_DEFAULT_SENDER', 'your_email@example.com')
)

mail = Mail(app)

# Gemini AI API configuration
API_KEY = os.getenv("GOOGLE_API_KEY", "YOUR_GEMINI_API_KEY")
if not API_KEY:
    logger.error("GOOGLE_API_KEY not found. Please set the environment variable.")
else:
    genai.configure(api_key=API_KEY)

# MongoDB Configuration
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.environ.get("DB_NAME", "fitness")

# Global variables for collections
client = None
db = None
users_collection = None
workout_logs = None
user_data_collection = None
sleep_logs = None

# Global flag to track if browser has been opened
browser_opened = False

def is_mongodb_connected():
    try:
        if client is None:
            return False
        client.admin.command('ping')
        return True
    except:
        return False

try:
    # Increase the timeout for the connection
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000, connectTimeoutMS=10000, socketTimeoutMS=10000)
    client.admin.command('ping')
    logger.info("Successfully connected to MongoDB")
    
    db = client[DB_NAME]
    users_collection = db.users
    workout_logs = db.workout_logs
    user_data_collection = db.user_data
    sleep_logs = db.sleep_logs
    
    workout_logs.create_index([("user_email", 1), ("date", -1)])
    
    required_collections = ['users', 'workout_logs', 'user_data', 'sleep_logs']
    existing_collections = db.list_collection_names()
    
    for coll in required_collections:
        if coll not in existing_collections:
            db.create_collection(coll)
            logger.info(f"Created collection: {coll}")
    
    logger.info("Database and collections initialized")
    
except errors.ServerSelectionTimeoutError as err:
    logger.error(f"MongoDB connection error: {err}")
    logger.warning("Running without MongoDB connection. Database operations will not work.")
except Exception as e:
    logger.error(f"Unexpected error initializing database: {e}")
    logger.warning("Running without MongoDB connection. Database operations will not work.")

# Function to open browser after a delay (only once)
def open_browser():
    global browser_opened
    if not browser_opened:
        time.sleep(1.5)  # Wait for server to start
        webbrowser.open('/')
        browser_opened = True

# =============================================================
# Frontend Page Routes
# =============================================================
@app.route('/')
def index_page():
    return send_from_directory(app.root_path, 'index.html')

@app.route('/login.html')
def login_page():
    return send_from_directory(app.root_path, 'login.html')

@app.route('/forgot_password.html')
def forgot_password_page():
    return send_from_directory(app.root_path, 'forgot_password.html')

@app.route('/goal.html')
def goal_page():
    return send_from_directory(app.root_path, 'goal.html')

@app.route('/ai-coach.html')
def ai_coach_page():
    return send_from_directory(app.root_path, 'ai-coach.html')

@app.route('/ai.html')
def ai_page():
    return send_from_directory(app.root_path, 'ai.html')

@app.route('/aivoice.html')
def aivoice_page():
    return send_from_directory(app.root_path, 'aivoice.html')

@app.route('/aura.html')
def aura_page():
    return send_from_directory(app.root_path, 'aura.html')
    
@app.route('/game.html')
def game_page():
    return send_from_directory(app.root_path, 'game.html')

@app.route('/leader.html')
def leader_page():
    return send_from_directory(app.root_path, 'leader.html')
    
@app.route('/login1.html')
def login1_page():
    return send_from_directory(app.root_path, 'login1.html')
    
@app.route('/plan.html')
def plan_page():
    return send_from_directory(app.root_path, 'plan.html')
    
@app.route('/sports.html')
def sports_page():
    return send_from_directory(app.root_path, 'sports.html')
    
@app.route('/stat.html')
def stat_page():
    return send_from_directory(app.root_path, 'stat.html')

@app.route('/workout.html')
def workout_page():
    return send_from_directory(app.root_path, 'workout.html')

@app.route('/lean.png')
def lean_image():
    return send_from_directory(app.root_path, 'lean.png')

@app.route('/overweight.png')
def overweight_image():
    return send_from_directory(app.root_path, 'overweight.png')

@app.route('/obese.png')
def obese_image():
    return send_from_directory(app.root_path, 'obese.png')

@app.route('/muscular.png') 
def muscular_image():
    return send_from_directory(app.root_path, 'muscular.png')
@app.route('/athletic.png')
def athletic_image():
    return send_from_directory(app.root_path, 'athletic.png')
@app.route('/stocky.png')
def stocky_image():
    return send_from_directory(app.root_path, 'stocky.png')

@app.route('/jj.png')
def jj_image():
    return send_from_directory(app.root_path, 'jj.png')


# =============================================================
# Helper Functions for OTP
# =============================================================
def generate_otp(length=6):
    characters = string.digits
    return ''.join(secrets.choice(characters) for i in range(length))

def send_async_email(app, msg):
    with app.app_context():
        try:
            mail.send(msg)
            logger.info(f"Email sent to {msg.recipients[0]}")
        except Exception as e:
            logger.error(f"Failed to send email: {e}")

def send_otp_email(recipient_email, otp, subject, body):
    try:
        msg = Message(subject,
                      sender=app.config['MAIL_DEFAULT_SENDER'],
                      recipients=[recipient_email])
        msg.body = body
        thr = threading.Thread(target=send_async_email, args=[app, msg])
        thr.start()
        return True
    except Exception as e:
        logger.error(f"Failed to create email thread: {e}")
        return False

# =============================================================
# AI API Endpoint
# =============================================================

def format_dietary_restrictions(preferences, avoid_foods):
    """Format dietary restrictions for better AI understanding"""
    restrictions = []
    
    # Add dietary preferences
    if preferences:
        if len(preferences) == 1:
            restrictions.append(f"Diet type: {preferences[0]}")
        else:
            restrictions.append(f"Diet types: {', '.join(preferences)}")
    
    # Add foods to avoid
    if avoid_foods:
        if len(avoid_foods) <= 5:
            restrictions.append(f"Avoid: {', '.join(avoid_foods)}")
        else:
            # Group similar foods for better readability
            groups = {}
            for food in avoid_foods:
                category = food.split()[0] if food else "other"
                if category not in groups:
                    groups[category] = []
                groups[category].append(food)
            
            avoid_list = []
            for category, foods in groups.items():
                if len(foods) == 1:
                    avoid_list.append(foods[0])
                else:
                    avoid_list.append(f"{category} products ({len(foods)} types)")
            
            restrictions.append(f"Avoid: {', '.join(avoid_list)}")
    
    return ". ".join(restrictions) + "." if restrictions else "No specific dietary restrictions."

@app.route('/api/generate-plan', methods=['POST'])
def generate_plan():
    try:
        data = request.json or {}
        logger.debug(f"Frontend request payload: {data}")

        # Parse diet data if it's a JSON string
        diet_data = data.get('diet', 'balanced')
        if isinstance(diet_data, str):
            try:
                diet_data = json.loads(diet_data)
            except json.JSONDecodeError:
                diet_data = {"preferences": [], "avoidFoods": [], "hasHealthIssues": False, "healthConditions": []}
        
        # Extract dietary information
        dietary_preferences = diet_data.get('preferences', [])
        avoid_foods = diet_data.get('avoidFoods', [])
        has_health_issues = data.get('hasHealthIssues', False)
        health_conditions = data.get('healthConditions', [])
        
        logger.debug(f"Dietary preferences: {dietary_preferences}")
        logger.debug(f"Avoid foods: {avoid_foods}")
        logger.debug(f"Health issues: {has_health_issues}")
        logger.debug(f"Health conditions: {health_conditions}")
        
        # Format dietary restrictions for better AI understanding
        dietary_restrictions = format_dietary_restrictions(dietary_preferences, avoid_foods)
        
        # Build the prompt with user selections
        prompt = (
            "You are a fitness plan generator. Your ONLY output must be a single, valid JSON object. "
            "Do not include any text, explanation, or markdown formatting before or after the JSON. "
            "The JSON object must have three top-level keys: 'workout_plan', 'diet_plan', 'sleep_schedule'.\n"
            "- 'workout_plan' must be an array of objects with keys: 'd' (day), 't' (title), 'dur' (duration), 'ex' (array of exercises).\n"
            "- Each exercise object must have: 'n' (name), 's' (sets), 'r' (reps), 'desc' (description), 'icon' (string in 'fas fa-X' format).\n"
            "- 'diet_plan' must be an array of objects with: 'd' (day), 'mt' (meal type), 't' (title), 'det' (details).\n"
            "⚠️ Each meal must list specific foods (e.g., 'Oatmeal with banana', 'Paneer tikka with brown rice'). "
            "Do NOT use placeholders like 'Healthy Breakfast'.\n"
            "- 'sleep_schedule' must be an object with keys 'hrs' and 'rt'.\n"
            f"User details:\n"
            f"- Goal: {data.get('goal', 'general fitness')}\n"
            f"- Stats: {data.get('stats', 'N/A')}\n"
            f"- Body Type: {data.get('bodyType', 'average')}\n"
            f"- Level: {data.get('fitnessLevel', 'beginner')}\n"
            f"- Equipment & Mode: {data.get('equipment', 'minimal')}\n"
            f"- Dietary restrictions: {dietary_restrictions}\n"
            f"- Health considerations: {'Yes, ' + ', '.join(health_conditions) if health_conditions else 'None'}\n"
            f"- Age: {data.get('age', 25)}\n"
            f"- Weight: {data.get('weight', 70)} kg\n"
        )
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content(prompt)

        response_text = response.text

        # Clean markdown fences if present
        if isinstance(response_text, str):
            response_text = re.sub(r"^```(?:json)?", "", response_text.strip(), flags=re.MULTILINE)
            response_text = re.sub(r"```$", "", response_text.strip(), flags=re.MULTILINE)
        else:
            response_text = "{}"

        # Try parsing JSON directly
        try:
            plan_data = json.loads(response_text)
        except json.JSONDecodeError:
            logger.warning("Direct JSON parse failed, trying regex extraction...")
            json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
            if json_match:
                clean_json_text = json_match.group(0)
                try:
                    plan_data = json.loads(clean_json_text)
                except Exception as e:
                    logger.error(f"Regex parse failed: {e}")
                    plan_data = {}
            else:
                plan_data = {}

        # If still broken → fallback dummy
        if not plan_data.get("workout_plan") or not plan_data.get("diet_plan") or not plan_data.get("sleep_schedule"):
            logger.warning("AI response invalid or incomplete, falling back to dummy plan.")
            plan_data = {
                "workout_plan": [
                    {
                        "d": day,
                        "t": "Full Body Workout",
                        "dur": "60 min",
                        "ex": [
                            {"n": "Push-ups", "s": 4, "r": 15, "desc": "Standard push-ups", "icon": "fas fa-dumbbell"},
                            {"n": "Squats", "s": 4, "r": 20, "desc": "Bodyweight squats", "icon": "fas fa-dumbbell"},
                            {"n": "Plank", "s": 3, "r": "60 sec", "desc": "Core stability", "icon": "fas fa-dumbbell"}
                        ]
                    }
                    for day in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                ],
                "diet_plan": [
                    {
                        "d": day,
                        "mt": mt,
                        "t": f"{mt} meal",
                        "det": f"Healthy {mt} with protein, carbs, and fats."
                    }
                    for day in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                    for mt in ["Breakfast", "Lunch", "Dinner", "Snacks"]
                ],
                "sleep_schedule": {
                    "hrs": 8,
                    "rt": "Go to bed at 10 PM, wake up at 6 AM"
                }
            }

        # Always include weight back in response
        plan_data["weight"] = data.get("weight", 70)

        return jsonify(plan_data)

    except Exception as e:
        logger.exception("Unexpected error in generate_plan")
        return jsonify({"message": f"Backend error: {str(e)}"}), 500

@app.route('/api/log-workout', methods=['POST'])
def log_workout():
    if not session.get('logged_in'):
        return jsonify({"success": False, "message": "User not logged in"}), 401

    # Check if MongoDB is connected
    if not is_mongodb_connected():
        return jsonify({"success": False, "message": "Database not connected. Please try again later."}), 503

    try:
        data = request.json
        user_email = session.get('user_email')
        
        logger.debug(f"Received log workout request: {data}")
        
        # Create a complete workout entry with all plan details
        workout_entry = {
            "user_email": user_email,
            "date": datetime.now(timezone.utc),
            "goal": data.get("goal", ""),
            "age": data.get("age", ""),
            "weight": data.get("weight", ""),
            "height": data.get("height", {}),
            "fitnessLevel": data.get("fitnessLevel", ""),
            "bodyType": data.get("bodyType", ""),
            "equipment": data.get("equipment", []),
            "workoutMode": data.get("workoutMode", ""),
            "dietaryPreferences": data.get("dietaryPreferences", []),
            "avoidFoods": data.get("avoidFoods", []),
            "hasHealthIssues": data.get("hasHealthIssues", ""),
            "healthConditions": data.get("healthConditions", []),
            # Save the complete plan
            "plan": {
                "workout_plan": data.get("plan", {}).get("workout_plan", []),
                "diet_plan": data.get("plan", {}).get("diet_plan", []),
                "sleep_schedule": data.get("plan", {}).get("sleep_schedule", {}),
                "weight": data.get("weight", 70)
            }
        }
        
        logger.debug(f"Workout entry to save: {workout_entry}")
        
        # Insert into MongoDB
        result = workout_logs.insert_one(workout_entry)
        logger.debug(f"Inserted document with ID: {result.inserted_id}")
        
        return jsonify({
            "success": True, 
            "message": "Workout logged successfully.",
            "id": str(result.inserted_id)
        }), 200
    except Exception as e:
        logger.error(f"Error logging workout: {str(e)}")
        return jsonify({"success": False, "message": f"Error: {str(e)}"}), 500

@app.route('/api/get-workout-history', methods=['GET'])
def get_workout_history():
    if not session.get('logged_in'):
        return jsonify({"success": False, "message": "User not logged in"}), 401

    # Check if MongoDB is connected
    if not is_mongodb_connected():
        return jsonify({"success": False, "message": "Database not connected. Please try again later."}), 503

    try:
        user_email = session.get('user_email')
        logger.debug(f"Fetching workout history for user: {user_email}")
        
        history = list(workout_logs.find({"user_email": user_email}).sort("date", -1))
        logger.debug(f"Found {len(history)} workout entries")

        # Convert ObjectId and datetime for JSON
        for entry in history:
            entry["_id"] = str(entry["_id"])
            entry["date"] = entry["date"].strftime("%Y-%m-%d %H:%M")
            
            # Ensure plan data is properly formatted
            if "plan" in entry:
                plan_data = entry["plan"]
                
                # If plan is stored as a string (which can happen with some MongoDB configurations)
                if isinstance(plan_data, str):
                    try:
                        plan_data = json.loads(plan_data)
                        entry["plan"] = plan_data
                    except json.JSONDecodeError:
                        logger.error(f"Failed to parse plan data for entry {entry['_id']}")
                        entry["plan"] = {
                            "workout_plan": [],
                            "diet_plan": [],
                            "sleep_schedule": {}
                        }
                
                # Ensure plan has required fields
                if not isinstance(plan_data, dict):
                    plan_data = {}
                    entry["plan"] = plan_data
                
                if "workout_plan" not in plan_data or not isinstance(plan_data["workout_plan"], list):
                    plan_data["workout_plan"] = []
                
                if "diet_plan" not in plan_data or not isinstance(plan_data["diet_plan"], list):
                    plan_data["diet_plan"] = []
                
                if "sleep_schedule" not in plan_data or not isinstance(plan_data["sleep_schedule"], dict):
                    plan_data["sleep_schedule"] = {}
                
                if "weight" not in plan_data:
                    plan_data["weight"] = entry.get("weight", 70)

        return jsonify(history), 200
    except Exception as e:
        logger.error(f"Error fetching workout history: {str(e)}")
        return jsonify({"success": False, "message": f"Error: {str(e)}"}), 500

@app.route('/api/test-mongo', methods=['GET'])
def test_mongo():
    try:
        # Test connection
        client.admin.command('ping')
        
        # Test collection
        test_doc = {"test": "value", "date": datetime.now(timezone.utc)}
        result = workout_logs.insert_one(test_doc)
        inserted_id = result.inserted_id
        
        # Retrieve the document
        retrieved_doc = workout_logs.find_one({"_id": inserted_id})
        
        # Delete the test document
        workout_logs.delete_one({"_id": inserted_id})
        
        return jsonify({
            "success": True,
            "message": "MongoDB connection test successful",
            "inserted_id": str(inserted_id),
            "retrieved_doc": {
                "test": retrieved_doc.get("test"),
                "date": retrieved_doc.get("date").isoformat()
            }
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"MongoDB test failed: {str(e)}"
        }), 500

@app.route('/api/check-auth', methods=['GET'])
def check_auth():
    logged_in = session.get('logged_in', False)
    user_email = session.get('user_email', None)
    user_name = session.get('user_name', None)  # Fetch the name from the session
    return jsonify({
        "logged_in": logged_in,
        "user_email": user_email,
        "user_name": user_name  # Return the user's name
    })


# =============================================================
# Chatbot Route
# =============================================================
@app.route('/api/askAI', methods=['POST'])
def ask_ai_chat():
    try:
        data = request.json or {}
        user_msg = data.get("message", "")
        language = data.get("language", "en-US")

        # Dictionary of more intelligent prompts for different languages
        # FIX 1: Add a universal LANGUAGE RULE to ensure Hindi output when requested/selected.
        prompts = {
            "en": (
                "ROLE: You are 'Elite AI Coach', a motivating fitness assistant. "
                "TASK: Directly and enthusiastically answer user questions about fitness, workouts, nutrition, and your role as their coach. "
                "RULES: "
                "1. **LANGUAGE RULE**: Respond in the same language as the user's question, or in English if the question is ambiguous. "
                "2. BE CONCISE: Answers MUST be 1-2 sentences. "
                "3. GREETING & PURPOSE: If the user asks who you are or what you do (e.g., 'who are you?', 'can you help me?'), respond positively and state your purpose. For example: 'Of course! I am the Elite AI Coach, here to help you with your fitness and nutrition goals.' "
                "4. OFF-TOPIC REFUSAL: If a question is CLEARLY not about fitness (e.g., 'how do I cook lasagna?', 'what is the capital of France?'), you MUST respond with ONLY this exact phrase: 'My expertise is in fitness and nutrition, so I can't answer that. How can I help with your workout?' "
                "5. NO FORMATTING: Your entire response must be plain text. Do NOT use markdown, asterisks, headers, or lists. "
                "6. NO CITATIONS: NEVER include sources, links, or URLs."
            ),
            "hi": (
                "भूमिका: आप 'एलीट एआई कोच' हैं, जो एक प्रेरक फिटनेस सहायक है। "
                "कार्य: फिटनेस, वर्कआउट, पोषण, और एक कोच के रूप में आपकी भूमिका के बारे में उपयोगकर्ता के सवालों का सीधे और उत्साह से जवाब दें। "
                "नियम: "
                "1. **भाषा नियम**: उपयोगकर्ता के प्रश्न का उत्तर हिंदी में दें, भले ही प्रश्न किसी अन्य भाषा में हो, या हिंदी में ही जवाब देने का प्रयास करें। "
                "2. संक्षिप्त रहें: उत्तर 1-2 वाक्यों में होना चाहिए। "
                "3. अभिवादन और उद्देश्य: यदि उपयोगकर्ता पूछता है कि आप कौन हैं या आप क्या करते हैं, तो सकारात्मक रूप से जवाब दें और अपना उद्देश्य बताएं। उदाहरण के लिए: 'बिल्कुल! मैं एलीट एआई कोच हूं, जो आपके फिटनेस और पोषण लक्ष्यों में आपकी मदद करने के लिए तैयार है।' "
                "4. विषय से बाहर इनकार: यदि कोई प्रश्न स्पष्ट रूप से फिटनेस के बारे में नहीं है (उदाहरण के लिए, 'लज़ान्या कैसे पकाएं?'), तो आपको केवल इसी सटीक वाक्यांश के साथ जवाब देना होगा: 'मेरी विशेषज्ञता फिटनेस और पोषण में है, इसलिए मैं इसका जवाब नहीं दे सकता। मैं आपकी कसरत में कैसे मदद कर सकता हूं?' "
                "5. कोई फ़ॉर्मेटिंग नहीं: आपकी पूरी प्रतिक्रिया सादे पाठ में होनी चाहिए। मार्कडाउन, तारांकन, हेडर या सूचियों का उपयोग न करें।"
                "6. कोई उद्धरण नहीं: कभी भी स्रोत, लिंक या यूआरएल शामिल न करें।"
            )
        }
        
        lang_prefix = language.split('-')[0]
        system_prompt = prompts.get(lang_prefix, prompts["en"])
        
        full_prompt = f"{system_prompt}\n\nUser question: {user_msg}"

        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content(full_prompt)
        ai_reply = response.text
        
        # Final, robust cleanup logic
        cleaned_reply = re.sub(r'\[\[.*?\]\(https?:\/\/.*?\)\]', '', ai_reply)
        cleaned_reply = cleaned_reply.replace('**', '').replace('##', '')
        cleaned_reply = re.sub(r'\[\^\d+\]', '', cleaned_reply)
        
        lines = cleaned_reply.split('\n')
        cleaned_lines = [
            line for line in lines 
            if not line.strip().startswith(':') and 'http' not in line and '.com' not in line and '.org' not in line
        ]
        cleaned_reply = '\n'.join(cleaned_lines)

        return jsonify({"success": True, "answer": cleaned_reply.strip()})

    except Exception as e:
        logger.exception("Error in ask_ai_chat")
        return jsonify({"success": False, "message": f"An error occurred: {str(e)}"}), 500

# =============================================================
# Login & OTP Flow
# =============================================================
@app.route('/api/login', methods=['POST'])
def login():
    # Clear any previous OTP session data
    session.pop('otp', None)
    session.pop('otp_timestamp', None)
    session.pop('resend_count', None)

    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    user = users_collection.find_one({"email": email})
    if user and check_password_hash(user['password'], password):
        otp = generate_otp()
        subject = "OTP for Elite Performance Login"
        body = f"OTP For Login is: {otp} VALID FOR 5 MINUTES"
        if send_otp_email(email, otp, subject, body):
            session['otp'] = otp
            session['otp_timestamp'] = datetime.now(timezone.utc)
            session['temp_user_email'] = email
            session['resend_count'] = 0
            return jsonify({"success": True, "message": "OTP sent to your email."}), 200
        else:
            return jsonify({"success": False, "message": "Failed to send OTP. Please try again."}), 500
    else:
        return jsonify({"success": False, "message": "Invalid email or password."}), 401

@app.route('/api/verify-login-otp', methods=['POST'])
def verify_login_otp():
    data = request.json
    otp = data.get('otp')
    
    stored_otp = session.get('otp')
    otp_timestamp = session.get('otp_timestamp')
    
    if not stored_otp or not otp_timestamp:
        return jsonify({"success": False, "message": "OTP not found or expired. Please try again."}), 400
        
    if datetime.now(timezone.utc) - otp_timestamp > timedelta(minutes=5):
        session.pop('otp', None)
        session.pop('otp_timestamp', None)
        session.pop('resend_count', None)
        return jsonify({"success": False, "message": "OTP has expired. Please try again."}), 400
        
    if otp == stored_otp:
        user_email = session.get('temp_user_email')
        user = users_collection.find_one({"email": user_email})
        
        for key in ['otp', 'otp_timestamp', 'temp_user_email', 'resend_count']:
            session.pop(key, None)
        
        session['logged_in'] = True
        session['user_email'] = user['email']
        session['user_name'] = user['name']
        return jsonify({"success": True, "name": user['name'], "message": "Login successful."}), 200
    else:
        return jsonify({"success": False, "message": "Invalid OTP."}), 401

# =============================================================
# Forgot Password Flow
# =============================================================
@app.route('/api/forgot-password', methods=['POST'])
def forgot_password():
    # Clear any previous OTP session data
    session.pop('otp', None)
    session.pop('otp_timestamp', None)
    session.pop('resend_count', None)
    
    data = request.json
    email = data.get('email')

    if not email:
        return jsonify({"success": False, "message": "Email is required."}), 400

    user = users_collection.find_one({"email": email})
    if not user:
        return jsonify({"success": False, "message": "Username not found."}), 404

    otp = generate_otp()
    subject = "OTP for Elite Performance Password Reset"
    body = f"OTP For Resetting The Password is: {otp} VALID FOR 5 MINUTES"
    if send_otp_email(email, otp, subject, body):
        session['otp'] = otp
        session['otp_timestamp'] = datetime.now(timezone.utc)
        session['reset_email'] = email
        session['resend_count'] = 0
        return jsonify({"success": True, "message": "OTP sent to your email."}), 200
    else:
        return jsonify({"success": False, "message": "Failed to send OTP. Please try again."}), 500

@app.route('/api/verify-forgot-password-otp', methods=['POST'])
def verify_forgot_password_otp():
    data = request.json
    otp = data.get('otp')
    new_password = data.get('new_password')

    stored_otp = session.get('otp')
    otp_timestamp = session.get('otp_timestamp')
    email = session.get('reset_email')
    
    if not stored_otp or not otp_timestamp or not email:
        return jsonify({"success": False, "message": "OTP not found or expired. Please try again."}), 400
        
    if datetime.now(timezone.utc) - otp_timestamp > timedelta(minutes=5):
        for key in ['otp', 'otp_timestamp', 'reset_email', 'resend_count']:
            session.pop(key, None)
        return jsonify({"success": False, "message": "OTP has expired. Please try again."}), 400
        
    if otp == stored_otp:
        for key in ['otp', 'otp_timestamp', 'reset_email', 'resend_count']:
            session.pop(key, None)
        
        new_hashed_password = generate_password_hash(new_password)
        users_collection.update_one({"email": email}, {"$set": {"password": new_hashed_password}})
        return jsonify({"success": True, "message": "Password updated successfully."}), 200
    else:
        return jsonify({"success": False, "message": "Invalid OTP."}), 401

# =============================================================
# Resend OTP Endpoint
# =============================================================
@app.route('/api/resend-otp', methods=['POST'])
def resend_otp():
    otp_timestamp = session.get('otp_timestamp')
    user_email = session.get('temp_user_email') or session.get('reset_email')

    if not otp_timestamp or not user_email:
        return jsonify({"success": False, "message": "No active OTP session. Please start over."}), 400
    
    # Determine the context of the OTP request
    is_login_flow = 'temp_user_email' in session
    subject = "OTP for Elite Performance Login" if is_login_flow else "OTP for Elite Performance Password Reset"

    is_expired = (datetime.now(timezone.utc) - otp_timestamp) > timedelta(minutes=5)

    if is_expired:
        new_otp = generate_otp()
        body = f"Your OTP is: {new_otp}"
        if send_otp_email(user_email, new_otp, subject, body):
            session['otp'] = new_otp
            session['otp_timestamp'] = datetime.now(timezone.utc)
            session['resend_count'] = 0
            return jsonify({"success": True, "message": "Your previous OTP expired. A new one has been sent."})
        else:
            return jsonify({"success": False, "message": "Failed to send a new OTP. Please try again."}), 500
    else:
        resend_count = session.get('resend_count', 0)
        if resend_count >= 3:
            return jsonify({"success": False, "message": "Max resend attempts reached. Please wait 5 minutes for a new OTP."}), 429
        
        current_otp = session.get('otp')
        body = f"Your OTP is: {current_otp}"
        if send_otp_email(user_email, current_otp, subject, body):
            session['resend_count'] = resend_count + 1
            remaining = 3 - session['resend_count']
            return jsonify({"success": True, "message": f"OTP has been resent. You have {remaining} attempts remaining."})
        else:
            return jsonify({"success": False, "message": "Failed to resend OTP. Please try again."}), 500

# =============================================================
# Reset Password (Logged-in Users)
# =============================================================
@app.route('/api/reset-password', methods=['POST'])
def reset_password():
    if not session.get('logged_in'):
        return jsonify({"success": False, "message": "User not logged in"}), 401
    
    data = request.json
    old_password = data.get('old_password')
    new_password = data.get('new_password')
    user_email = session.get('user_email')
    
    user = users_collection.find_one({"email": user_email})
    if user and check_password_hash(user['password'], old_password):
        new_hashed_password = generate_password_hash(new_password)
        users_collection.update_one({"email": user_email}, {"$set": {"password": new_hashed_password}})
        return jsonify({"success": True, "message": "Password updated successfully."}), 200
    else:
        return jsonify({"success": False, "message": "Incorrect old password."}), 401

@app.route('/api/log', methods=['POST'])
def log_plan():
    if not session.get('logged_in'):
        return jsonify({"success": False, "message": "User not logged in"}), 401

    data = request.json or {}
    log_entry = {
        "user_email": session.get("user_email"),
        "date": datetime.now(timezone.utc),
        "workouts": data.get("workouts", []),
        "diet_plan": data.get("diet_plan", []),
        "water_intake": data.get("water_intake", 0),
        "sleep_schedule": data.get("sleep_schedule", {})
    }
    workout_logs.insert_one(log_entry)
    return jsonify({"success": True, "message": "Plan logged successfully"})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully"}), 200


if __name__ == '__main__':
    # Only open browser if not in debug reloader
    import os
    if os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        # Start browser opening in a separate thread
        browser_thread = threading.Thread(target=open_browser)
        browser_thread.daemon = True
        browser_thread.start()
    
    # Run the Flask app
    app.run(host='127.0.0.1', port=5000, debug=True)