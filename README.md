# Elite Fitness & Performance Assistant

Elite Fitness is an advanced, AI-powered web application designed to help users track their workouts, set fitness goals, and get real-time coaching. The app integrates Google's Gemini AI to offer interactive text and voice-based coaching, customize fitness plans, and guide users on their wellness journey.

---

## 🚀 Key Features

*   **AI Coach Chatbot**: Powered by Google Gemini to provide personalized fitness, diet, and training advice.
*   **AI Voice Coach**: Live voice interactions to guide you through workouts hands-free.
*   **Goal & Plan Generator**: Set custom weight, diet, and strength goals, and generate automated execution plans.
*   **Workout Tracker**: Log and monitor workouts, progress, and historical stats in real-time.
*   **Interactive Mini-Games & Gamification**: Stay motivated with fun interactive mini-games.
*   **Leaderboard**: Compare your consistency and performance with other users.
*   **OTP-Based Authentication**: Secure login and password recovery using Flask-Mail email verification.

---

## 🛠️ Tech Stack

*   **Backend**: Python, Flask, Flask-Mail, Flask-CORS
*   **Frontend**: HTML5, CSS3, JavaScript (Vanilla ES6), FontAwesome Icons, Web Speech API
*   **Database**: MongoDB (via PyMongo)
*   **AI Integration**: Google Gemini API (`google-generativeai`)

---

## 📋 Prerequisites

Before running the project, make sure you have:
1.  **Python 3.8+** installed on your system.
2.  **MongoDB** installed and running locally on port `27017` (or a remote MongoDB Atlas URI).
3.  A **Google Gemini API Key** (get one from [Google AI Studio](https://aistudio.google.com/)).
4.  **Gmail SMTP configuration** (if you want OTP emails to work, configure a Gmail App Password).

---

## ⚙️ Installation & Setup

1.  **Navigate to the project folder:**
    ```bash
    cd C:\Users\rishi\Desktop\Elite_Fitness\fitness_allfix
    ```

2.  **Install dependencies:**
    Create a virtual environment (optional but recommended) and run:
    ```bash
    pip install -r requirements.txt
    ```

3.  **Configure environment variables:**
    Create a `.env` file in the root of the `fitness_allfix` directory with the following keys:
    ```env
    # Gemini AI API Key
    GOOGLE_API_KEY=your_gemini_api_key_here

    # Google OAuth credentials (if using Google Login)
    GOOGLE_CLIENT_ID=your_google_client_id_here
    GOOGLE_CLIENT_SECRET=your_google_client_secret_here

    # SMTP Configuration (Flask-Mail OTP service)
    MAIL_USERNAME=your_gmail_address@gmail.com
    MAIL_PASSWORD=your_gmail_app_password
    MAIL_DEFAULT_SENDER=your_gmail_address@gmail.com

    # Database Configuration
    MONGO_URI=mongodb://localhost:27017/
    DB_NAME=fitness
    ```

---

## 🏃 Running the Application

Start the Flask server by running:
```bash
python app.py
```

*   The application will boot up and print logs to your terminal.
*   It will automatically open your web browser to `http://127.0.0.1:5000/`.
*   If the browser doesn't open automatically, navigate to `http://127.0.0.1:5000/` in your favorite web browser.

---

## 📂 Project Structure

```text
├── app.py                     # Main Flask Application server & API endpoints
├── auth.py                    # Blueprint handling Google & Facebook OAuth login
├── requirements.txt           # Python dependency file
├── .gitignore                 # Files and folders to exclude from git tracking
├── .env                       # Local secrets and configurations (ignored by git)
├── index.html                 # Landing Page & main user dashboard
├── login.html / login1.html   # Login/Signup forms with OTP integration
├── forgot_password.html       # Password reset wizard
├── ai-coach.html              # AI Text coach chat interface
├── aivoice.html               # AI Voice assistant audio-based interface
├── goal.html                  # Plan creation & fitness target definitions
├── workout.html               # Daily logger for exercises & stats
├── sports.html                # Sports-specific training recommendations
├── game.html                  # Gamified workout page
└── leader.html                # Leaderboard & global stats
```
