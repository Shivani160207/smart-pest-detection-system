
from flask import (
    Flask,
    render_template,
    request,
    url_for,
    redirect,
    abort,
    jsonify,
    session
)

from PIL import Image, UnidentifiedImageError
from pathlib import Path
from urllib.parse import urlparse
import os
import sqlite3
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from uuid import uuid4
from collections import Counter

# Plant disease modules
from predict_disease import predict_disease_top3
from recommendation_engine import RecommendationEngine

# Pest detection modules
from predict_pest import predict_pest_top3
from pest_recommendation_engine import PestRecommendationEngine
from rice_product_engine import RiceProductEngine
from recommendation_translator import translate_recommendation, translation_coverage

# Prediction history database
from history_db import (
    init_db,
    save_prediction,
    get_all_predictions,
    get_prediction_by_id,
    delete_prediction
)
from io import BytesIO
from datetime import datetime
from xml.sax.saxutils import escape

from flask import send_file

from openai import OpenAI
from openai import OpenAIError

import requests
import asyncio
import edge_tts

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as PDFImage
)

# --------------------------------------------------
# FLASK CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

# Client/expert authentication and review-ticket storage.
AUTH_DB = Path(__file__).resolve().parent / "plantcare_auth.db"
LOW_CONFIDENCE_THRESHOLD = float(os.environ.get("LOW_CONFIDENCE_THRESHOLD", "40"))

def get_auth_db():
    connection = sqlite3.connect(AUTH_DB)
    connection.row_factory = sqlite3.Row
    return connection

def init_auth_db():
    with get_auth_db() as db:
        db.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('client','expert')), created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        db.execute("CREATE TABLE IF NOT EXISTS review_tickets (id INTEGER PRIMARY KEY AUTOINCREMENT, client_id INTEGER NOT NULL, prediction_id INTEGER, prediction_type TEXT NOT NULL, predicted_label TEXT NOT NULL, confidence REAL NOT NULL, crop TEXT, image_filename TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Open', expert_response TEXT, treatment TEXT, prevention TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(client_id) REFERENCES users(id))")

        db.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                related_ticket_id INTEGER,
                status TEXT NOT NULL DEFAULT 'Submitted',
                expert_response TEXT,
                resolution TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(client_id) REFERENCES users(id)
            )
        """)
        db.commit()
    # Create/update the expert account from environment variables. Never hard-code credentials.
    email = os.environ.get("BOOTSTRAP_EXPERT_EMAIL", "").strip().lower()
    password = os.environ.get("BOOTSTRAP_EXPERT_PASSWORD", "")
    if email and password:
        with get_auth_db() as db:
            row = db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
            if row is None:
                db.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,'expert')", ("Agricultural Expert", email, generate_password_hash(password)))
            db.commit()

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped

def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                return redirect(url_for("login", next=request.path))
            if session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator

def create_review_ticket(client_id, prediction_id, prediction_type, label, score, crop, filename):
    if float(score) >= LOW_CONFIDENCE_THRESHOLD:
        return None
    with get_auth_db() as db:
        cur = db.execute("INSERT INTO review_tickets(client_id,prediction_id,prediction_type,predicted_label,confidence,crop,image_filename) VALUES(?,?,?,?,?,?,?)", (client_id,prediction_id,prediction_type,label,float(score),crop,filename))
        db.commit()
        return cur.lastrowid

@app.before_request
def require_login_for_app_pages():
    # Static assets and account entry points stay public; every application feature requires login.
    if request.endpoint in {"static", "login", "register", "logout"} or request.endpoint is None:
        return None
    if not session.get("user_id"):
        return redirect(url_for("login", next=request.path))
    return None

app.secret_key = os.environ.get("FLASK_SECRET_KEY") or "local-development-only-change-me"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "0") == "1"

# Supported interface languages. Scientific names, pesticide active
# ingredients and product/brand names remain unchanged.
SUPPORTED_LANGUAGES = {
    "en": "English",
    "kn": "ಕನ್ನಡ",
    "te": "తెలుగు",
    "hi": "हिन्दी",
    "ta": "தமிழ்",
}

TRANSLATIONS = {
    "en": {
        "home": "Home", "history": "History", "analytics": "Analytics",
        "header_subtitle": "Smart Pest Detection and Plant Disease Analysis",
        "header_tag": "AI-Powered Plant Health Monitoring",
        "hero_tag": "COMPUTER VISION + MACHINE LEARNING",
        "hero_title": "Protect Your Plants with AI",
        "hero_text": "Identify possible plant diseases and agricultural pests using artificial intelligence. Upload an image to receive predictions, model scores and available management recommendations through one unified platform.",
        "dashboard_title": "Plant Health Detection Dashboard",
        "dashboard_text": "Choose a detection service to analyse your plant image.",
        "disease_title": "Plant Disease Detection",
        "disease_text": "Identify possible plant diseases from leaf images and explore available disease management recommendations.",
        "disease_feature_1": "AI-based leaf disease classification",
        "disease_feature_2": "Top 3 possible disease predictions",
        "disease_feature_3": "Prediction score visualization",
        "disease_feature_4": "Disease management information",
        "upload_leaf": "Upload Leaf Image",
        "formats": "Supported formats: JPG, JPEG, PNG and WEBP. Maximum size: 5 MB.",
        "detect_disease": "🍃 Detect Plant Disease",
        "pest_title": "Agricultural Pest Detection",
        "pest_text": "Identify possible agricultural pests by uploading an image and selecting the crop being affected. View crop-specific recommendation availability.",
        "pest_feature_1": "AI-based pest classification",
        "pest_feature_2": "Top 3 possible pest predictions",
        "pest_feature_3": "Prediction score visualization",
        "pest_feature_4": "Crop compatibility and management information",
        "select_crop": "Select Crop", "crop_placeholder": "-- Select Your Crop --",
        "upload_pest": "Upload Pest Image", "detect_pest": "🐛 Detect Agricultural Pest",
        "feature_ai": "AI-Based Identification",
        "feature_ai_text": "Computer vision models analyse uploaded plant images.",
        "feature_top3": "Top-3 Predictions",
        "feature_top3_text": "Explore the three highest-scoring model predictions.",
        "feature_management": "Management Support",
        "feature_management_text": "Access available disease and pest management information.",
        "feature_verify": "Prediction Verification",
        "feature_verify_text": "Review model scores and identification warnings.",
        "important_note": "⚠ Important Note",
        "advisory": "PlantCare AI is a prototype decision-support system. Predictions may not always be accurate under real-world field conditions. Verify identification with a qualified agricultural expert before applying any treatment.",
        "footer": "© 2026 PlantCare AI | Smart Plant Health Monitoring System",
        "footer_subtitle": "Computer Vision • Machine Learning • Agricultural Decision Support",
        "language": "Language",
    },
    "kn": {
        "home": "ಮುಖಪುಟ", "history": "ಇತಿಹಾಸ", "analytics": "ವಿಶ್ಲೇಷಣೆ",
        "header_subtitle": "ಸ್ಮಾರ್ಟ್ ಕೀಟ ಪತ್ತೆ ಮತ್ತು ಸಸ್ಯ ರೋಗ ವಿಶ್ಲೇಷಣೆ", "header_tag": "AI ಆಧಾರಿತ ಸಸ್ಯ ಆರೋಗ್ಯ ಮೇಲ್ವಿಚಾರಣೆ",
        "hero_tag": "ಕಂಪ್ಯೂಟರ್ ವಿಷನ್ + ಮಷಿನ್ ಲರ್ನಿಂಗ್", "hero_title": "AI ಮೂಲಕ ನಿಮ್ಮ ಸಸ್ಯಗಳನ್ನು ರಕ್ಷಿಸಿ",
        "hero_text": "ಕೃತಕ ಬುದ್ಧಿಮತ್ತೆಯ ಸಹಾಯದಿಂದ ಸಸ್ಯ ರೋಗಗಳು ಮತ್ತು ಕೃಷಿ ಕೀಟಗಳನ್ನು ಗುರುತಿಸಿ. ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಫಲಿತಾಂಶಗಳು ಮತ್ತು ಲಭ್ಯವಿರುವ ನಿರ್ವಹಣಾ ಸಲಹೆಗಳನ್ನು ಪಡೆಯಿರಿ.",
        "dashboard_title": "ಸಸ್ಯ ಆರೋಗ್ಯ ಪತ್ತೆ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", "dashboard_text": "ನಿಮ್ಮ ಸಸ್ಯದ ಚಿತ್ರವನ್ನು ವಿಶ್ಲೇಷಿಸಲು ಸೇವೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
        "disease_title": "ಸಸ್ಯ ರೋಗ ಪತ್ತೆ", "disease_text": "ಎಲೆಗಳ ಚಿತ್ರಗಳಿಂದ ಸಾಧ್ಯವಾದ ಸಸ್ಯ ರೋಗಗಳನ್ನು ಗುರುತಿಸಿ ಮತ್ತು ನಿರ್ವಹಣಾ ಸಲಹೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "disease_feature_1": "AI ಆಧಾರಿತ ಎಲೆ ರೋಗ ವರ್ಗೀಕರಣ", "disease_feature_2": "ಸಾಧ್ಯವಾದ 3 ಪ್ರಮುಖ ರೋಗಗಳ ಫಲಿತಾಂಶಗಳು", "disease_feature_3": "ಫಲಿತಾಂಶದ ಅಂಕಗಳ ಪ್ರದರ್ಶನ", "disease_feature_4": "ರೋಗ ನಿರ್ವಹಣಾ ಮಾಹಿತಿ",
        "upload_leaf": "ಎಲೆಯ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ", "formats": "ಬೆಂಬಲಿತ ಸ್ವರೂಪಗಳು: JPG, JPEG, PNG ಮತ್ತು WEBP. ಗರಿಷ್ಠ ಗಾತ್ರ: 5 MB.", "detect_disease": "🍃 ಸಸ್ಯ ರೋಗ ಪತ್ತೆಮಾಡಿ",
        "pest_title": "ಕೃಷಿ ಕೀಟ ಪತ್ತೆ", "pest_text": "ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಮತ್ತು ಬೆಳೆ ಆಯ್ಕೆಮಾಡಿ ಸಾಧ್ಯವಾದ ಕೃಷಿ ಕೀಟಗಳನ್ನು ಗುರುತಿಸಿ.",
        "pest_feature_1": "AI ಆಧಾರಿತ ಕೀಟ ವರ್ಗೀಕರಣ", "pest_feature_2": "ಸಾಧ್ಯವಾದ 3 ಪ್ರಮುಖ ಕೀಟಗಳ ಫಲಿತಾಂಶಗಳು", "pest_feature_3": "ಫಲಿತಾಂಶದ ಅಂಕಗಳ ಪ್ರದರ್ಶನ", "pest_feature_4": "ಬೆಳೆ ಹೊಂದಾಣಿಕೆ ಮತ್ತು ನಿರ್ವಹಣಾ ಮಾಹಿತಿ",
        "select_crop": "ಬೆಳೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ", "crop_placeholder": "-- ನಿಮ್ಮ ಬೆಳೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ --", "upload_pest": "ಕೀಟದ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ", "detect_pest": "🐛 ಕೃಷಿ ಕೀಟ ಪತ್ತೆಮಾಡಿ",
        "feature_ai": "AI ಆಧಾರಿತ ಗುರುತಿಸುವಿಕೆ", "feature_ai_text": "ಕಂಪ್ಯೂಟರ್ ವಿಷನ್ ಮಾದರಿಗಳು ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ಸಸ್ಯ ಚಿತ್ರಗಳನ್ನು ವಿಶ್ಲೇಷಿಸುತ್ತವೆ.", "feature_top3": "ಪ್ರಮುಖ 3 ಫಲಿತಾಂಶಗಳು", "feature_top3_text": "ಅತಿ ಹೆಚ್ಚು ಅಂಕ ಪಡೆದ ಮೂರು ಫಲಿತಾಂಶಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.", "feature_management": "ನಿರ್ವಹಣಾ ಸಹಾಯ", "feature_management_text": "ಲಭ್ಯವಿರುವ ರೋಗ ಮತ್ತು ಕೀಟ ನಿರ್ವಹಣಾ ಮಾಹಿತಿಯನ್ನು ಪಡೆಯಿರಿ.", "feature_verify": "ಫಲಿತಾಂಶ ಪರಿಶೀಲನೆ", "feature_verify_text": "ಮಾದರಿ ಅಂಕಗಳು ಮತ್ತು ಗುರುತಿಸುವಿಕೆ ಎಚ್ಚರಿಕೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "important_note": "⚠ ಪ್ರಮುಖ ಸೂಚನೆ", "advisory": "PlantCare AI ಒಂದು ಪ್ರಾಯೋಗಿಕ ನಿರ್ಧಾರ-ಸಹಾಯಕ ವ್ಯವಸ್ಥೆಯಾಗಿದೆ. ನೈಜ ಹೊಲದ ಪರಿಸ್ಥಿತಿಯಲ್ಲಿ ಫಲಿತಾಂಶಗಳು ಯಾವಾಗಲೂ ನಿಖರವಾಗಿರದೇ ಇರಬಹುದು. ಚಿಕಿತ್ಸೆ ನೀಡುವ ಮೊದಲು ಅರ್ಹ ಕೃಷಿ ತಜ್ಞರಿಂದ ಗುರುತಿಸುವಿಕೆಯನ್ನು ದೃಢೀಕರಿಸಿ.", "footer": "© 2026 PlantCare AI | ಸ್ಮಾರ್ಟ್ ಸಸ್ಯ ಆರೋಗ್ಯ ಮೇಲ್ವಿಚಾರಣಾ ವ್ಯವಸ್ಥೆ", "footer_subtitle": "ಕಂಪ್ಯೂಟರ್ ವಿಷನ್ • ಮಷಿನ್ ಲರ್ನಿಂಗ್ • ಕೃಷಿ ನಿರ್ಧಾರ ಸಹಾಯ", "language": "ಭಾಷೆ",
    },
    "te": {
        "home": "హోమ్", "history": "చరిత్ర", "analytics": "విశ్లేషణ", "header_subtitle": "స్మార్ట్ పురుగు గుర్తింపు మరియు మొక్కల వ్యాధి విశ్లేషణ", "header_tag": "AI ఆధారిత మొక్కల ఆరోగ్య పర్యవేక్షణ",
        "hero_tag": "కంప్యూటర్ విజన్ + మెషిన్ లెర్నింగ్", "hero_title": "AIతో మీ మొక్కలను రక్షించండి", "hero_text": "కృత్రిమ మేధస్సుతో మొక్కల వ్యాధులు మరియు వ్యవసాయ పురుగులను గుర్తించండి. చిత్రాన్ని అప్‌లోడ్ చేసి అంచనాలు మరియు అందుబాటులో ఉన్న నిర్వహణ సూచనలను పొందండి.",
        "dashboard_title": "మొక్కల ఆరోగ్య గుర్తింపు డ్యాష్‌బోర్డ్", "dashboard_text": "మీ మొక్క చిత్రాన్ని విశ్లేషించడానికి సేవను ఎంచుకోండి.", "disease_title": "మొక్కల వ్యాధి గుర్తింపు", "disease_text": "ఆకుల చిత్రాల ద్వారా సంభావ్య మొక్కల వ్యాధులను గుర్తించి నిర్వహణ సూచనలను చూడండి.",
        "disease_feature_1": "AI ఆధారిత ఆకు వ్యాధి వర్గీకరణ", "disease_feature_2": "టాప్ 3 సంభావ్య వ్యాధి అంచనాలు", "disease_feature_3": "అంచనా స్కోరు ప్రదర్శన", "disease_feature_4": "వ్యాధి నిర్వహణ సమాచారం", "upload_leaf": "ఆకు చిత్రాన్ని అప్‌లోడ్ చేయండి", "formats": "మద్దతు ఉన్న ఫార్మాట్‌లు: JPG, JPEG, PNG మరియు WEBP. గరిష్ఠ పరిమాణం: 5 MB.", "detect_disease": "🍃 మొక్కల వ్యాధిని గుర్తించండి",
        "pest_title": "వ్యవసాయ పురుగు గుర్తింపు", "pest_text": "చిత్రాన్ని అప్‌లోడ్ చేసి ప్రభావిత పంటను ఎంచుకుని సంభావ్య వ్యవసాయ పురుగులను గుర్తించండి.", "pest_feature_1": "AI ఆధారిత పురుగు వర్గీకరణ", "pest_feature_2": "టాప్ 3 సంభావ్య పురుగు అంచనాలు", "pest_feature_3": "అంచనా స్కోరు ప్రదర్శన", "pest_feature_4": "పంట అనుకూలత మరియు నిర్వహణ సమాచారం",
        "select_crop": "పంటను ఎంచుకోండి", "crop_placeholder": "-- మీ పంటను ఎంచుకోండి --", "upload_pest": "పురుగు చిత్రాన్ని అప్‌లోడ్ చేయండి", "detect_pest": "🐛 వ్యవసాయ పురుగును గుర్తించండి", "feature_ai": "AI ఆధారిత గుర్తింపు", "feature_ai_text": "కంప్యూటర్ విజన్ నమూనాలు అప్‌లోడ్ చేసిన మొక్కల చిత్రాలను విశ్లేషిస్తాయి.", "feature_top3": "టాప్-3 అంచనాలు", "feature_top3_text": "అత్యధిక స్కోరు పొందిన మూడు అంచనాలను చూడండి.", "feature_management": "నిర్వహణ సహాయం", "feature_management_text": "అందుబాటులో ఉన్న వ్యాధి మరియు పురుగు నిర్వహణ సమాచారాన్ని పొందండి.", "feature_verify": "అంచనా ధృవీకరణ", "feature_verify_text": "మోడల్ స్కోర్లు మరియు గుర్తింపు హెచ్చరికలను పరిశీలించండి.",
        "important_note": "⚠ ముఖ్యమైన గమనిక", "advisory": "PlantCare AI ఒక నమూనా నిర్ణయ-సహాయక వ్యవస్థ. నిజమైన పొల పరిస్థితుల్లో అంచనాలు ఎల్లప్పుడూ ఖచ్చితంగా ఉండకపోవచ్చు. చికిత్సకు ముందు అర్హత కలిగిన వ్యవసాయ నిపుణుడితో గుర్తింపును నిర్ధారించండి.", "footer": "© 2026 PlantCare AI | స్మార్ట్ మొక్కల ఆరోగ్య పర్యవేక్షణ వ్యవస్థ", "footer_subtitle": "కంప్యూటర్ విజన్ • మెషిన్ లెర్నింగ్ • వ్యవసాయ నిర్ణయ సహాయం", "language": "భాష",
    },
    "hi": {
        "home": "होम", "history": "इतिहास", "analytics": "विश्लेषण", "header_subtitle": "स्मार्ट कीट पहचान और पौधों की बीमारी का विश्लेषण", "header_tag": "AI-संचालित पौधों के स्वास्थ्य की निगरानी",
        "hero_tag": "कंप्यूटर विज़न + मशीन लर्निंग", "hero_title": "AI से अपने पौधों की रक्षा करें", "hero_text": "कृत्रिम बुद्धिमत्ता की मदद से संभावित पौधों की बीमारियों और कृषि कीटों की पहचान करें। चित्र अपलोड करके अनुमान और उपलब्ध प्रबंधन सुझाव प्राप्त करें।",
        "dashboard_title": "पौधों के स्वास्थ्य की पहचान डैशबोर्ड", "dashboard_text": "अपने पौधे की तस्वीर का विश्लेषण करने के लिए सेवा चुनें।", "disease_title": "पौधों की बीमारी की पहचान", "disease_text": "पत्तियों की तस्वीरों से संभावित पौधों की बीमारियों की पहचान करें और प्रबंधन सुझाव देखें।",
        "disease_feature_1": "AI-आधारित पत्ती रोग वर्गीकरण", "disease_feature_2": "शीर्ष 3 संभावित रोग अनुमान", "disease_feature_3": "अनुमान स्कोर प्रदर्शन", "disease_feature_4": "रोग प्रबंधन जानकारी", "upload_leaf": "पत्ती की तस्वीर अपलोड करें", "formats": "समर्थित प्रारूप: JPG, JPEG, PNG और WEBP. अधिकतम आकार: 5 MB.", "detect_disease": "🍃 पौधों की बीमारी पहचानें",
        "pest_title": "कृषि कीट पहचान", "pest_text": "तस्वीर अपलोड करें और प्रभावित फसल चुनकर संभावित कृषि कीटों की पहचान करें।", "pest_feature_1": "AI-आधारित कीट वर्गीकरण", "pest_feature_2": "शीर्ष 3 संभावित कीट अनुमान", "pest_feature_3": "अनुमान स्कोर प्रदर्शन", "pest_feature_4": "फसल अनुकूलता और प्रबंधन जानकारी",
        "select_crop": "फसल चुनें", "crop_placeholder": "-- अपनी फसल चुनें --", "upload_pest": "कीट की तस्वीर अपलोड करें", "detect_pest": "🐛 कृषि कीट पहचानें", "feature_ai": "AI-आधारित पहचान", "feature_ai_text": "कंप्यूटर विज़न मॉडल अपलोड की गई पौधों की तस्वीरों का विश्लेषण करते हैं।", "feature_top3": "शीर्ष-3 अनुमान", "feature_top3_text": "सबसे अधिक स्कोर वाले तीन अनुमानों को देखें।", "feature_management": "प्रबंधन सहायता", "feature_management_text": "उपलब्ध रोग और कीट प्रबंधन जानकारी प्राप्त करें।", "feature_verify": "अनुमान सत्यापन", "feature_verify_text": "मॉडल स्कोर और पहचान संबंधी चेतावनियों की समीक्षा करें।",
        "important_note": "⚠ महत्वपूर्ण सूचना", "advisory": "PlantCare AI एक प्रोटोटाइप निर्णय-सहायक प्रणाली है। वास्तविक खेत की परिस्थितियों में अनुमान हमेशा सटीक नहीं हो सकते। कोई उपचार करने से पहले योग्य कृषि विशेषज्ञ से पहचान की पुष्टि करें।", "footer": "© 2026 PlantCare AI | स्मार्ट पौधा स्वास्थ्य निगरानी प्रणाली", "footer_subtitle": "कंप्यूटर विज़न • मशीन लर्निंग • कृषि निर्णय सहायता", "language": "भाषा",
    },
    "ta": {
        "home": "முகப்பு", "history": "வரலாறு", "analytics": "பகுப்பாய்வு", "header_subtitle": "பூச்சி கண்டறிதல் மற்றும் தாவர நோய் பகுப்பாய்வு", "header_tag": "AI மூலம் தாவர ஆரோக்கிய கண்காணிப்பு",
        "hero_tag": "கணினி பார்வை + இயந்திரக் கற்றல்", "hero_title": "AI மூலம் உங்கள் தாவரங்களைப் பாதுகாக்கவும்", "hero_text": "செயற்கை நுண்ணறிவைப் பயன்படுத்தி தாவர நோய்கள் மற்றும் வேளாண் பூச்சிகளை அடையாளம் காணுங்கள். படத்தைப் பதிவேற்றி கணிப்புகள் மற்றும் கிடைக்கும் மேலாண்மை பரிந்துரைகளைப் பெறுங்கள்.",
        "dashboard_title": "தாவர ஆரோக்கியக் கண்டறிதல் பலகை", "dashboard_text": "உங்கள் தாவரப் படத்தை ஆய்வு செய்ய ஒரு சேவையைத் தேர்ந்தெடுக்கவும்.", "disease_title": "தாவர நோய் கண்டறிதல்", "disease_text": "இலைப் படங்களிலிருந்து சாத்தியமான தாவர நோய்களை அடையாளம் கண்டு மேலாண்மை பரிந்துரைகளைப் பார்க்கவும்.",
        "disease_feature_1": "AI அடிப்படையிலான இலை நோய் வகைப்படுத்தல்", "disease_feature_2": "முதல் 3 சாத்தியமான நோய் கணிப்புகள்", "disease_feature_3": "கணிப்பு மதிப்பெண் காட்சி", "disease_feature_4": "நோய் மேலாண்மை தகவல்", "upload_leaf": "இலைப் படத்தைப் பதிவேற்றவும்", "formats": "ஆதரிக்கப்படும் வடிவங்கள்: JPG, JPEG, PNG மற்றும் WEBP. அதிகபட்ச அளவு: 5 MB.", "detect_disease": "🍃 தாவர நோயைக் கண்டறியவும்",
        "pest_title": "வேளாண் பூச்சி கண்டறிதல்", "pest_text": "படத்தைப் பதிவேற்றி பாதிக்கப்பட்ட பயிரைத் தேர்ந்தெடுத்து சாத்தியமான வேளாண் பூச்சிகளை அடையாளம் காணுங்கள்.", "pest_feature_1": "AI அடிப்படையிலான பூச்சி வகைப்படுத்தல்", "pest_feature_2": "முதல் 3 சாத்தியமான பூச்சி கணிப்புகள்", "pest_feature_3": "கணிப்பு மதிப்பெண் காட்சி", "pest_feature_4": "பயிர் பொருத்தம் மற்றும் மேலாண்மை தகவல்",
        "select_crop": "பயிரைத் தேர்ந்தெடுக்கவும்", "crop_placeholder": "-- உங்கள் பயிரைத் தேர்ந்தெடுக்கவும் --", "upload_pest": "பூச்சிப் படத்தைப் பதிவேற்றவும்", "detect_pest": "🐛 வேளாண் பூச்சியைக் கண்டறியவும்", "feature_ai": "AI அடிப்படையிலான அடையாளம்", "feature_ai_text": "கணினி பார்வை மாதிரிகள் பதிவேற்றப்பட்ட தாவரப் படங்களை ஆய்வு செய்கின்றன.", "feature_top3": "முதல் 3 கணிப்புகள்", "feature_top3_text": "அதிக மதிப்பெண் பெற்ற மூன்று கணிப்புகளைப் பார்க்கவும்.", "feature_management": "மேலாண்மை ஆதரவு", "feature_management_text": "கிடைக்கும் நோய் மற்றும் பூச்சி மேலாண்மைத் தகவலைப் பெறுங்கள்.", "feature_verify": "கணிப்பு சரிபார்ப்பு", "feature_verify_text": "மாதிரி மதிப்பெண்கள் மற்றும் அடையாள எச்சரிக்கைகளைப் பார்வையிடவும்.",
        "important_note": "⚠ முக்கியக் குறிப்பு", "advisory": "PlantCare AI ஒரு முன்மாதிரி முடிவு-ஆதரவு அமைப்பு. உண்மையான வயல் சூழலில் கணிப்புகள் எப்போதும் துல்லியமாக இருக்காது. சிகிச்சை அளிப்பதற்கு முன் தகுதியான வேளாண் நிபுணரிடம் அடையாளத்தை உறுதிப்படுத்தவும்.", "footer": "© 2026 PlantCare AI | தாவர ஆரோக்கிய கண்காணிப்பு அமைப்பு", "footer_subtitle": "கணினி பார்வை • இயந்திரக் கற்றல் • வேளாண் முடிவு ஆதரவு", "language": "மொழி",
    },
}


# Additional translations for disease and pest result pages.
RESULT_TRANSLATIONS = {'en': {'disease_results': 'Plant Disease Detection Results', 'pest_results': 'Pest Detection Results', 'analysed_leaf': 'Your uploaded leaf image has been analysed by PlantCare AI.', 'analysed_pest': 'PlantCare AI has analysed your uploaded image and generated the following prediction.', 'disease_prediction': 'Disease Prediction', 'ai_pest_prediction': 'AI Pest Prediction', 'uploaded_leaf': 'Uploaded plant leaf', 'uploaded_pest': 'Uploaded pest image', 'predicted_disease': 'Predicted Disease:', 'predicted_pest': 'Predicted Pest:', 'model_confidence': 'Model Confidence:', 'model_score': 'Model Score:', 'score_caveat': "Confidence is the model's prediction score and is not a guarantee of correct identification.", 'top3_disease': 'Top 3 Possible Disease Predictions', 'top3_pest': 'Top 3 Possible Pest Predictions', 'top3_disease_desc': 'PlantCare AI compares the uploaded image against different disease classes and displays its three highest-scoring predictions.', 'top3_pest_desc': 'The AI model identified the following three highest-scoring pest classes from the uploaded image.', 'softmax_note': 'These scores are model softmax scores, not calibrated probabilities. The highest-scoring prediction is not guaranteed to be the correct disease.', 'pest_softmax_note': "These scores represent the model's relative prediction outputs. They are not calibrated probabilities or guarantees of correct identification. Confirm the pest before selecting a treatment.", 'recommendation_status': 'Recommendation Status', 'crop_recommendation_status': 'Crop Compatibility & Recommendation Status', 'recommendation_available': 'Recommendation Available', 'management_available': 'Management information is available for this prediction.', 'research_pending': 'Research Pending', 'not_verified': 'The disease was predicted, but verified recommendation information is not currently available.', 'recommendation_information': 'Recommendation Information', 'additional_verification': 'Additional verification may be required.', 'disease_management': 'Disease Management Recommendations', 'symptoms': 'Symptoms', 'possible_cause': 'Possible Cause', 'immediate_management': 'Immediate Management', 'prevention_methods': 'Prevention Methods', 'chemical_safety': 'Chemical Safety', 'follow_up_actions': 'Follow-up Actions', 'schedule_intro_disease': 'Follow the monitoring guidance below. The schedule is generated from the available disease recommendation information.', 'schedule_intro_pest': 'Follow the actions and inspection stages recorded in the verified pest recommendation database.', 'download_pdf': '📄 Download PDF Report', 'back_home': '← Back to Home', 'selected_crop': 'Selected Crop:', 'prediction_score': "This score is the model's softmax output. It is not a calibrated probability or a guarantee that the prediction is correct.", 'prediction_reliability': 'Prediction Reliability Assessment', 'top_prediction_score': 'Top prediction score:', 'verified_available': '✓ Verified Recommendation Available', 'verified_for_crop': 'Verified management information is available for', 'crop_mismatch': '⚠ Crop Mismatch Detected', 'predicted_but_not_crop': 'but verified recommendations are not available for the selected crop:', 'documented_crops': 'Crops documented in our database:', 'prediction_still_displayed': 'The AI prediction is still displayed. The available reference information is displayed below, but it is not verified for this selected crop. Do not treat it as crop-specific instructions.', 'low_model_score': '⚠ Low Model Score', 'low_score_detail': 'The model score is below the configured reliability threshold. Reference information is displayed below for review, but the pest identification should be confirmed before taking action.', 'needs_verification': 'ℹ Recommendation Needs Further Verification', 'needs_verification_detail': 'The database contains reference information for this pest, but it has not yet been fully verified. The available information is displayed below for educational reference only.', 'invalid_score': '⚠ Invalid Prediction Score', 'invalid_score_detail': 'The model returned an invalid score. The available reference information may be reviewed, but do not rely on this prediction for treatment decisions.', 'invalid_crop': '⚠ Invalid Crop Selection', 'invalid_crop_detail': 'The selected crop could not be validated. Reference information may be displayed below, but crop-specific guidance cannot be confirmed.', 'recommendation_needs_verification': 'Reference Information – Verify Before Use', 'reference_warning': 'The details below are shown because reference information exists in the database. They are not necessarily verified for the selected crop or this particular image. Confirm the pest and consult a local agricultural expert before applying any treatment.', 'uncertain_identification': 'The model score is low. Treat the identification as uncertain and do not select a pesticide based only on this result.', 'crop_mismatch_warning': 'The selected crop does not match the crops listed in the recommendation database. Do not use the management details as crop-specific instructions.', 'research_warning': 'This recommendation record needs further research and verification before practical use.', 'pest_management': 'Pest Management & Treatment Recommendations', 'common_symptoms': 'Common Symptoms', 'affected_crops': 'Affected Crops', 'damage_type': 'Type of Damage', 'management_methods': 'Management Methods', 'treatment_plan': 'Treatment Plan & Timeline', 'inspection_schedule': 'Field Inspection Schedule', 'severity_monitoring': 'Severity & Monitoring Guidance', 'threshold_intro': 'Use these thresholds as monitoring and decision-support references. They are not automatic instructions to apply pesticides.', 'no_threshold': 'No verified species-specific economic threshold is currently available for this pest in our database. Continue monitoring the field and consult local agricultural experts for crop-specific guidance.', 'recommended_products': 'Recommended Products', 'no_product': 'No specific product has been verified for this pest and crop in the current database. Consult local agricultural extension guidance before selecting a product.', 'estimated_cost': 'Estimated Treatment Cost', 'estimated_range': 'Estimated range:', 'cost_not_available': 'Cost information is not available.', 'prevention': 'Prevention Methods', 'follow_up': 'Follow-up Actions', 'reference_sources': 'Reference Sources', 'schedule_pest': 'Pest Treatment and Monitoring Schedule', 'rice_catalogue': 'Rice Brand Products & Field Cost Calculator', 'brand_catalogue': 'Brand-Specific Product Catalogue', 'active_ingredient': 'Active ingredient:', 'formulation': 'Formulation:', 'manufacturer_dose': 'Manufacturer-published dose reference:', 'dosage': 'Dosage:', 'not_confirmed': 'Not confirmed for this brand. Quantity calculation is disabled.', 'dose_status': 'Dose verification status:', 'manufacturer_reference': 'Manufacturer reference:', 'view_product': 'View product information', 'pack_prices': 'Available pack and online price references:', 'price_not_found': 'Price not found', 'packs_unavailable': 'Pack sizes and prices are not yet available for this brand.', 'calculator_heading': 'Calculate Product Quantity & Pack Cost', 'calculator_intro': "Enter your field area and select a product. The calculator displays the manufacturer's published dose range where available. Pack cost is estimated only when matching pack prices are present in the database.", 'select_brand': 'Select brand', 'choose_product': 'Choose a product', 'field_area': 'Field area', 'area_unit': 'Area unit', 'acres': 'Acres', 'hectares': 'Hectares', 'dose_for_estimate': 'Dose for pack estimate', 'max_rate': 'Maximum published rate (conservative pack estimate)', 'min_rate': 'Minimum published rate', 'calculate': 'Calculate Quantity & Cost', 'calculating': 'Calculating...', 'calculation_result': 'Calculation Result', 'calculation_error': 'Calculation could not be completed.', 'view_dose_reference': 'View manufacturer dose reference', 'published_dose': 'Published dose range:', 'required_quantity': 'Required quantity range for', 'pack_estimate': 'Pack estimate', 'total_cost': 'Total indicative purchase cost:', 'total_purchased': 'Total quantity purchased:', 'unused_quantity': 'Unused quantity after estimated application:', 'suggested_packs': 'Suggested pack combination:', 'estimated_required': 'Estimated required quantity:', 'pack_cost_unavailable': 'Pack cost is unavailable because verified pack prices for this brand are not present in the database.', 'price_disclaimer': 'Online seller prices are indicative snapshots, not MRP or guaranteed local prices. Confirm the current product label, registration, price and local suitability before purchase or application. Do not apply a pesticide based only on an AI prediction.', 'historical_generic': 'Historical Generic References (For Traceability)', 'historical_note': 'These generic entries are historical CIBRC references dated 01-02-2023. They do not establish current approval or a brand-specific label dose. Do not use them as current application instructions.', 'reference': 'Reference:', 'view_source': 'View source', 'home_title': 'Back to Home'}, 'kn': {'disease_results': 'ಸಸ್ಯ ರೋಗ ಪತ್ತೆ ಫಲಿತಾಂಶಗಳು', 'pest_results': 'ಕೀಟ ಪತ್ತೆ ಫಲಿತಾಂಶಗಳು', 'analysed_leaf': 'ನೀವು ಅಪ್\u200cಲೋಡ್ ಮಾಡಿದ ಎಲೆಯ ಚಿತ್ರವನ್ನು PlantCare AI ವಿಶ್ಲೇಷಿಸಿದೆ.', 'analysed_pest': 'ನೀವು ಅಪ್\u200cಲೋಡ್ ಮಾಡಿದ ಚಿತ್ರವನ್ನು PlantCare AI ವಿಶ್ಲೇಷಿಸಿ ಈ ಮುನ್ಸೂಚನೆಯನ್ನು ನೀಡಿದೆ.', 'disease_prediction': 'ರೋಗದ ಮುನ್ಸೂಚನೆ', 'ai_pest_prediction': 'AI ಕೀಟ ಮುನ್ಸೂಚನೆ', 'predicted_disease': 'ಮುನ್ಸೂಚಿಸಲಾದ ರೋಗ:', 'predicted_pest': 'ಮುನ್ಸೂಚಿಸಲಾದ ಕೀಟ:', 'model_confidence': 'ಮಾದರಿಯ ವಿಶ್ವಾಸಮಟ್ಟ:', 'model_score': 'ಮಾದರಿಯ ಅಂಕ:', 'top3_disease': 'ಸಂಭವನೀಯ 3 ಪ್ರಮುಖ ರೋಗ ಮುನ್ಸೂಚನೆಗಳು', 'top3_pest': 'ಸಂಭವನೀಯ 3 ಪ್ರಮುಖ ಕೀಟ ಮುನ್ಸೂಚನೆಗಳು', 'recommendation_status': 'ಶಿಫಾರಸು ಸ್ಥಿತಿ', 'crop_recommendation_status': 'ಬೆಳೆ ಹೊಂದಾಣಿಕೆ ಮತ್ತು ಶಿಫಾರಸು ಸ್ಥಿತಿ', 'recommendation_available': '✓ ಶಿಫಾರಸು ಲಭ್ಯವಿದೆ', 'management_available': 'ಈ ಮುನ್ಸೂಚನೆಗೆ ನಿರ್ವಹಣಾ ಮಾಹಿತಿ ಲಭ್ಯವಿದೆ.', 'research_pending': 'ಸಂಶೋಧನೆ ಬಾಕಿಯಿದೆ', 'disease_management': 'ರೋಗ ನಿರ್ವಹಣಾ ಶಿಫಾರಸುಗಳು', 'symptoms': 'ಲಕ್ಷಣಗಳು', 'possible_cause': 'ಸಂಭಾವ್ಯ ಕಾರಣ', 'immediate_management': 'ತಕ್ಷಣದ ನಿರ್ವಹಣೆ', 'prevention_methods': 'ತಡೆಗಟ್ಟುವ ವಿಧಾನಗಳು', 'chemical_safety': 'ರಾಸಾಯನಿಕ ಸುರಕ್ಷತೆ', 'follow_up_actions': 'ಮುಂದಿನ ಕ್ರಮಗಳು', 'prediction_reliability': 'ಮುನ್ಸೂಚನೆಯ ವಿಶ್ವಾಸಾರ್ಹತೆ ಪರಿಶೀಲನೆ', 'pest_management': 'ಕೀಟ ನಿರ್ವಹಣೆ ಮತ್ತು ಚಿಕಿತ್ಸಾ ಶಿಫಾರಸುಗಳು', 'common_symptoms': 'ಸಾಮಾನ್ಯ ಲಕ್ಷಣಗಳು', 'affected_crops': 'ಬಾಧಿತ ಬೆಳೆಗಳು', 'damage_type': 'ಹಾನಿಯ ವಿಧ', 'management_methods': 'ನಿರ್ವಹಣಾ ವಿಧಾನಗಳು', 'treatment_plan': 'ಚಿಕಿತ್ಸಾ ಯೋಜನೆ ಮತ್ತು ಕಾಲರೇಖೆ', 'inspection_schedule': 'ಹೊಲ ಪರಿಶೀಲನಾ ವೇಳಾಪಟ್ಟಿ', 'severity_monitoring': 'ತೀವ್ರತೆ ಮತ್ತು ಮೇಲ್ವಿಚಾರಣಾ ಮಾರ್ಗದರ್ಶನ', 'recommended_products': 'ಶಿಫಾರಸು ಮಾಡಿದ ಉತ್ಪನ್ನಗಳು', 'estimated_cost': 'ಅಂದಾಜು ಚಿಕಿತ್ಸಾ ವೆಚ್ಚ', 'estimated_range': 'ಅಂದಾಜು ವ್ಯಾಪ್ತಿ:', 'prevention': 'ತಡೆಗಟ್ಟುವ ವಿಧಾನಗಳು', 'follow_up': 'ಮುಂದಿನ ಕ್ರಮಗಳು', 'reference_sources': 'ಉಲ್ಲೇಖ ಮೂಲಗಳು', 'schedule_pest': 'ಕೀಟ ಚಿಕಿತ್ಸೆ ಮತ್ತು ಮೇಲ್ವಿಚಾರಣಾ ವೇಳಾಪಟ್ಟಿ', 'rice_catalogue': 'ಭತ್ತದ ಬ್ರ್ಯಾಂಡ್ ಉತ್ಪನ್ನಗಳು ಮತ್ತು ಹೊಲ ವೆಚ್ಚ ಲೆಕ್ಕಾಚಾರ', 'brand_catalogue': 'ಬ್ರ್ಯಾಂಡ್ ಆಧಾರಿತ ಉತ್ಪನ್ನ ಪಟ್ಟಿ', 'active_ingredient': 'ಸಕ್ರಿಯ ಘಟಕ:', 'formulation': 'ಸಂಯೋಜನೆ:', 'manufacturer_dose': 'ತಯಾರಕರು ಪ್ರಕಟಿಸಿದ ಪ್ರಮಾಣದ ಉಲ್ಲೇಖ:', 'dosage': 'ಪ್ರಮಾಣ:', 'dose_status': 'ಪ್ರಮಾಣ ಪರಿಶೀಲನೆ ಸ್ಥಿತಿ:', 'manufacturer_reference': 'ತಯಾರಕರ ಉಲ್ಲೇಖ:', 'view_product': 'ಉತ್ಪನ್ನ ಮಾಹಿತಿ ನೋಡಿ', 'pack_prices': 'ಲಭ್ಯವಿರುವ ಪ್ಯಾಕ್ ಮತ್ತು ಆನ್\u200cಲೈನ್ ಬೆಲೆ ಉಲ್ಲೇಖಗಳು:', 'calculator_heading': 'ಉತ್ಪನ್ನದ ಪ್ರಮಾಣ ಮತ್ತು ಪ್ಯಾಕ್ ವೆಚ್ಚ ಲೆಕ್ಕಿಸಿ', 'select_brand': 'ಬ್ರ್ಯಾಂಡ್ ಆಯ್ಕೆಮಾಡಿ', 'choose_product': 'ಉತ್ಪನ್ನ ಆಯ್ಕೆಮಾಡಿ', 'field_area': 'ಹೊಲದ ವಿಸ್ತೀರ್ಣ', 'area_unit': 'ವಿಸ್ತೀರ್ಣದ ಘಟಕ', 'acres': 'ಎಕರೆಗಳು', 'hectares': 'ಹೆಕ್ಟೇರ್\u200cಗಳು', 'dose_for_estimate': 'ಪ್ಯಾಕ್ ಅಂದಾಜಿಗೆ ಪ್ರಮಾಣ', 'calculate': 'ಪ್ರಮಾಣ ಮತ್ತು ವೆಚ್ಚ ಲೆಕ್ಕಿಸಿ', 'calculating': 'ಲೆಕ್ಕಿಸಲಾಗುತ್ತಿದೆ...', 'calculation_result': 'ಲೆಕ್ಕಾಚಾರದ ಫಲಿತಾಂಶ', 'historical_generic': 'ಐತಿಹಾಸಿಕ ಸಾಮಾನ್ಯ ಉಲ್ಲೇಖಗಳು (ಪತ್ತೆಹಚ್ಚುವಿಕೆಗಾಗಿ)', 'reference': 'ಉಲ್ಲೇಖ:', 'view_source': 'ಮೂಲವನ್ನು ನೋಡಿ', 'download_pdf': '📄 PDF ವರದಿ ಡೌನ್\u200cಲೋಡ್ ಮಾಡಿ', 'back_home': '← ಮುಖಪುಟಕ್ಕೆ ಹಿಂತಿರುಗಿ'}, 'te': {'disease_results': 'మొక్కల వ్యాధి గుర్తింపు ఫలితాలు', 'pest_results': 'పురుగు గుర్తింపు ఫలితాలు', 'analysed_leaf': 'మీరు అప్\u200cలోడ్ చేసిన ఆకు చిత్రాన్ని PlantCare AI విశ్లేషించింది.', 'analysed_pest': 'మీరు అప్\u200cలోడ్ చేసిన చిత్రాన్ని PlantCare AI విశ్లేషించి ఈ అంచనాను రూపొందించింది.', 'disease_prediction': 'వ్యాధి అంచనా', 'ai_pest_prediction': 'AI పురుగు అంచనా', 'predicted_disease': 'అంచనా వేసిన వ్యాధి:', 'predicted_pest': 'అంచనా వేసిన పురుగు:', 'model_confidence': 'మోడల్ విశ్వాస స్కోరు:', 'model_score': 'మోడల్ స్కోరు:', 'top3_disease': 'సాధ్యమైన టాప్ 3 వ్యాధి అంచనాలు', 'top3_pest': 'సాధ్యమైన టాప్ 3 పురుగు అంచనాలు', 'recommendation_status': 'సిఫార్సు స్థితి', 'crop_recommendation_status': 'పంట అనుకూలత మరియు సిఫార్సు స్థితి', 'recommendation_available': '✓ సిఫార్సు అందుబాటులో ఉంది', 'management_available': 'ఈ అంచనాకు నిర్వహణ సమాచారం అందుబాటులో ఉంది.', 'research_pending': 'పరిశోధన పెండింగ్\u200cలో ఉంది', 'disease_management': 'వ్యాధి నిర్వహణ సిఫార్సులు', 'symptoms': 'లక్షణాలు', 'possible_cause': 'సాధ్యమైన కారణం', 'immediate_management': 'తక్షణ నిర్వహణ', 'prevention_methods': 'నివారణ పద్ధతులు', 'chemical_safety': 'రసాయన భద్రత', 'follow_up_actions': 'తదుపరి చర్యలు', 'prediction_reliability': 'అంచనా విశ్వసనీయత అంచనా', 'pest_management': 'పురుగు నిర్వహణ మరియు చికిత్స సిఫార్సులు', 'common_symptoms': 'సాధారణ లక్షణాలు', 'affected_crops': 'ప్రభావిత పంటలు', 'damage_type': 'నష్టం రకం', 'management_methods': 'నిర్వహణ పద్ధతులు', 'treatment_plan': 'చికిత్స ప్రణాళిక మరియు కాలక్రమం', 'inspection_schedule': 'పొల పరిశీలన షెడ్యూల్', 'severity_monitoring': 'తీవ్రత మరియు పర్యవేక్షణ మార్గదర్శకం', 'recommended_products': 'సిఫార్సు చేసిన ఉత్పత్తులు', 'estimated_cost': 'అంచనా చికిత్స ఖర్చు', 'estimated_range': 'అంచనా పరిధి:', 'prevention': 'నివారణ పద్ధతులు', 'follow_up': 'తదుపరి చర్యలు', 'reference_sources': 'మూల సూచనలు', 'schedule_pest': 'పురుగు చికిత్స మరియు పర్యవేక్షణ షెడ్యూల్', 'rice_catalogue': 'వరి బ్రాండ్ ఉత్పత్తులు మరియు పొల ఖర్చు కాలిక్యులేటర్', 'brand_catalogue': 'బ్రాండ్ ఆధారిత ఉత్పత్తుల జాబితా', 'active_ingredient': 'క్రియాశీల పదార్థం:', 'formulation': 'ఫార్ములేషన్:', 'manufacturer_dose': 'తయారీదారు ప్రచురించిన మోతాదు సూచన:', 'dosage': 'మోతాదు:', 'dose_status': 'మోతాదు ధృవీకరణ స్థితి:', 'manufacturer_reference': 'తయారీదారు సూచన:', 'view_product': 'ఉత్పత్తి వివరాలు చూడండి', 'pack_prices': 'అందుబాటులో ఉన్న ప్యాక్ మరియు ఆన్\u200cలైన్ ధరల సూచనలు:', 'calculator_heading': 'ఉత్పత్తి పరిమాణం మరియు ప్యాక్ ఖర్చు లెక్కించండి', 'select_brand': 'బ్రాండ్ ఎంచుకోండి', 'choose_product': 'ఉత్పత్తిని ఎంచుకోండి', 'field_area': 'పొలం విస్తీర్ణం', 'area_unit': 'విస్తీర్ణ యూనిట్', 'acres': 'ఎకరాలు', 'hectares': 'హెక్టార్లు', 'dose_for_estimate': 'ప్యాక్ అంచనా కోసం మోతాదు', 'calculate': 'పరిమాణం మరియు ఖర్చు లెక్కించండి', 'calculating': 'లెక్కిస్తోంది...', 'calculation_result': 'లెక్కింపు ఫలితం', 'historical_generic': 'చారిత్రక సాధారణ సూచనలు (ట్రేసబిలిటీ కోసం)', 'reference': 'సూచన:', 'view_source': 'మూలాన్ని చూడండి', 'download_pdf': '📄 PDF నివేదిక డౌన్\u200cలోడ్ చేయండి', 'back_home': '← హోమ్\u200cకు తిరిగి వెళ్లండి'}, 'hi': {'disease_results': 'पौधों के रोग पहचान के परिणाम', 'pest_results': 'कीट पहचान के परिणाम', 'analysed_leaf': 'आपकी अपलोड की गई पत्ती की छवि का PlantCare AI ने विश्लेषण किया है।', 'analysed_pest': 'आपकी अपलोड की गई छवि का PlantCare AI ने विश्लेषण करके यह अनुमान दिया है।', 'disease_prediction': 'रोग का अनुमान', 'ai_pest_prediction': 'AI कीट अनुमान', 'predicted_disease': 'अनुमानित रोग:', 'predicted_pest': 'अनुमानित कीट:', 'model_confidence': 'मॉडल विश्वास स्कोर:', 'model_score': 'मॉडल स्कोर:', 'top3_disease': 'शीर्ष 3 संभावित रोग अनुमान', 'top3_pest': 'शीर्ष 3 संभावित कीट अनुमान', 'recommendation_status': 'सिफारिश की स्थिति', 'crop_recommendation_status': 'फसल अनुकूलता और सिफारिश की स्थिति', 'recommendation_available': '✓ सिफारिश उपलब्ध है', 'management_available': 'इस अनुमान के लिए प्रबंधन जानकारी उपलब्ध है।', 'research_pending': 'अनुसंधान लंबित है', 'disease_management': 'रोग प्रबंधन की सिफारिशें', 'symptoms': 'लक्षण', 'possible_cause': 'संभावित कारण', 'immediate_management': 'तत्काल प्रबंधन', 'prevention_methods': 'रोकथाम के तरीके', 'chemical_safety': 'रासायनिक सुरक्षा', 'follow_up_actions': 'आगे की कार्रवाई', 'prediction_reliability': 'अनुमान की विश्वसनीयता का आकलन', 'pest_management': 'कीट प्रबंधन और उपचार की सिफारिशें', 'common_symptoms': 'सामान्य लक्षण', 'affected_crops': 'प्रभावित फसलें', 'damage_type': 'नुकसान का प्रकार', 'management_methods': 'प्रबंधन के तरीके', 'treatment_plan': 'उपचार योजना और समयरेखा', 'inspection_schedule': 'खेत निरीक्षण अनुसूची', 'severity_monitoring': 'गंभीरता और निगरानी मार्गदर्शन', 'recommended_products': 'अनुशंसित उत्पाद', 'estimated_cost': 'अनुमानित उपचार लागत', 'estimated_range': 'अनुमानित सीमा:', 'prevention': 'रोकथाम के तरीके', 'follow_up': 'आगे की कार्रवाई', 'reference_sources': 'संदर्भ स्रोत', 'schedule_pest': 'कीट उपचार और निगरानी अनुसूची', 'rice_catalogue': 'धान के ब्रांड उत्पाद और खेत लागत कैलकुलेटर', 'brand_catalogue': 'ब्रांड-विशिष्ट उत्पाद सूची', 'active_ingredient': 'सक्रिय घटक:', 'formulation': 'फॉर्मूलेशन:', 'manufacturer_dose': 'निर्माता द्वारा प्रकाशित खुराक संदर्भ:', 'dosage': 'खुराक:', 'dose_status': 'खुराक सत्यापन स्थिति:', 'manufacturer_reference': 'निर्माता संदर्भ:', 'view_product': 'उत्पाद जानकारी देखें', 'pack_prices': 'उपलब्ध पैक और ऑनलाइन मूल्य संदर्भ:', 'calculator_heading': 'उत्पाद मात्रा और पैक लागत की गणना करें', 'select_brand': 'ब्रांड चुनें', 'choose_product': 'उत्पाद चुनें', 'field_area': 'खेत का क्षेत्रफल', 'area_unit': 'क्षेत्रफल इकाई', 'acres': 'एकड़', 'hectares': 'हेक्टेयर', 'dose_for_estimate': 'पैक अनुमान के लिए खुराक', 'calculate': 'मात्रा और लागत की गणना करें', 'calculating': 'गणना हो रही है...', 'calculation_result': 'गणना परिणाम', 'historical_generic': 'ऐतिहासिक सामान्य संदर्भ (ट्रेसबिलिटी के लिए)', 'reference': 'संदर्भ:', 'view_source': 'स्रोत देखें', 'download_pdf': '📄 PDF रिपोर्ट डाउनलोड करें', 'back_home': '← होम पर वापस जाएँ'}, 'ta': {'disease_results': 'தாவர நோய் கண்டறிதல் முடிவுகள்', 'pest_results': 'பூச்சி கண்டறிதல் முடிவுகள்', 'analysed_leaf': 'நீங்கள் பதிவேற்றிய இலைப் படத்தை PlantCare AI ஆய்வு செய்துள்ளது.', 'analysed_pest': 'நீங்கள் பதிவேற்றிய படத்தை PlantCare AI ஆய்வு செய்து இந்தக் கணிப்பை உருவாக்கியுள்ளது.', 'disease_prediction': 'நோய் கணிப்பு', 'ai_pest_prediction': 'AI பூச்சி கணிப்பு', 'predicted_disease': 'கணிக்கப்பட்ட நோய்:', 'predicted_pest': 'கணிக்கப்பட்ட பூச்சி:', 'model_confidence': 'மாதிரி நம்பிக்கை மதிப்பெண்:', 'model_score': 'மாதிரி மதிப்பெண்:', 'top3_disease': 'சாத்தியமான முதல் 3 நோய் கணிப்புகள்', 'top3_pest': 'சாத்தியமான முதல் 3 பூச்சி கணிப்புகள்', 'recommendation_status': 'பரிந்துரை நிலை', 'crop_recommendation_status': 'பயிர் பொருத்தம் மற்றும் பரிந்துரை நிலை', 'recommendation_available': '✓ பரிந்துரை கிடைக்கிறது', 'management_available': 'இந்தக் கணிப்புக்கான மேலாண்மைத் தகவல் கிடைக்கிறது.', 'research_pending': 'ஆராய்ச்சி நிலுவையில் உள்ளது', 'disease_management': 'நோய் மேலாண்மை பரிந்துரைகள்', 'symptoms': 'அறிகுறிகள்', 'possible_cause': 'சாத்தியமான காரணம்', 'immediate_management': 'உடனடி மேலாண்மை', 'prevention_methods': 'தடுப்பு முறைகள்', 'chemical_safety': 'வேதியியல் பாதுகாப்பு', 'follow_up_actions': 'தொடர்ச்சி நடவடிக்கைகள்', 'prediction_reliability': 'கணிப்பு நம்பகத்தன்மை மதிப்பீடு', 'pest_management': 'பூச்சி மேலாண்மை மற்றும் சிகிச்சை பரிந்துரைகள்', 'common_symptoms': 'பொதுவான அறிகுறிகள்', 'affected_crops': 'பாதிக்கப்பட்ட பயிர்கள்', 'damage_type': 'சேதத்தின் வகை', 'management_methods': 'மேலாண்மை முறைகள்', 'treatment_plan': 'சிகிச்சைத் திட்டம் மற்றும் காலவரிசை', 'inspection_schedule': 'வயல் ஆய்வு அட்டவணை', 'severity_monitoring': 'தீவிரம் மற்றும் கண்காணிப்பு வழிகாட்டுதல்', 'recommended_products': 'பரிந்துரைக்கப்பட்ட தயாரிப்புகள்', 'estimated_cost': 'மதிப்பிடப்பட்ட சிகிச்சைச் செலவு', 'estimated_range': 'மதிப்பிடப்பட்ட வரம்பு:', 'prevention': 'தடுப்பு முறைகள்', 'follow_up': 'தொடர்ச்சி நடவடிக்கைகள்', 'reference_sources': 'குறிப்பு ஆதாரங்கள்', 'schedule_pest': 'பூச்சி சிகிச்சை மற்றும் கண்காணிப்பு அட்டவணை', 'rice_catalogue': 'நெல் பிராண்ட் தயாரிப்புகள் மற்றும் வயல் செலவு கணிப்பான்', 'brand_catalogue': 'பிராண்ட் அடிப்படையிலான தயாரிப்பு பட்டியல்', 'active_ingredient': 'செயலில் உள்ள மூலப்பொருள்:', 'formulation': 'கலவை வடிவம்:', 'manufacturer_dose': 'உற்பத்தியாளர் வெளியிட்ட அளவு குறிப்பு:', 'dosage': 'அளவு:', 'dose_status': 'அளவு சரிபார்ப்பு நிலை:', 'manufacturer_reference': 'உற்பத்தியாளர் குறிப்பு:', 'view_product': 'தயாரிப்பு தகவலைப் பார்க்கவும்', 'pack_prices': 'கிடைக்கும் பேக் மற்றும் ஆன்லைன் விலை குறிப்புகள்:', 'calculator_heading': 'தயாரிப்பு அளவு மற்றும் பேக் செலவைக் கணக்கிடுங்கள்', 'select_brand': 'பிராண்டைத் தேர்ந்தெடுக்கவும்', 'choose_product': 'தயாரிப்பைத் தேர்ந்தெடுக்கவும்', 'field_area': 'வயல் பரப்பளவு', 'area_unit': 'பரப்பளவு அலகு', 'acres': 'ஏக்கர்', 'hectares': 'ஹெக்டேர்', 'dose_for_estimate': 'பேக் மதிப்பீட்டிற்கான அளவு', 'calculate': 'அளவு மற்றும் செலவைக் கணக்கிடுங்கள்', 'calculating': 'கணக்கிடப்படுகிறது...', 'calculation_result': 'கணக்கீட்டு முடிவு', 'historical_generic': 'வரலாற்று பொதுக் குறிப்புகள் (கண்காணிப்பிற்காக)', 'reference': 'குறிப்பு:', 'view_source': 'மூலத்தைப் பார்க்கவும்', 'download_pdf': '📄 PDF அறிக்கையைப் பதிவிறக்கவும்', 'back_home': '← முகப்புக்குத் திரும்பு'}}


# Reviewed translations for remaining disease-result explanatory text.
for _lang, _items in {'en': {'score_caveat': "Confidence is the model's prediction score and is not a guarantee of correct identification.", 'top3_disease_desc': 'PlantCare AI compares the uploaded image against different disease classes and displays its three highest-scoring predictions.', 'softmax_note': 'These scores are model softmax scores, not calibrated probabilities. The highest-scoring prediction is not guaranteed to be the correct disease.', 'higher_warning_title': 'Higher Model Score - Confirm Identification', 'higher_warning_message': 'The model gives a higher score to this disease prediction. However, this does not guarantee correct identification. Confirm the result before selecting treatment.', 'schedule_intro_disease': 'Follow the monitoring guidance below. The schedule is generated from the available disease recommendation information.'}, 'kn': {'score_caveat': 'ಇದು ಮಾದರಿಯ ಮುನ್ಸೂಚನೆ ಅಂಕವಾಗಿದೆ; ಸರಿಯಾದ ಗುರುತಿಸುವಿಕೆಗೆ ಇದು ಖಾತರಿಯಲ್ಲ.', 'top3_disease_desc': 'PlantCare AI ಅಪ್\u200cಲೋಡ್ ಮಾಡಿದ ಚಿತ್ರವನ್ನು ವಿವಿಧ ರೋಗ ವರ್ಗಗಳೊಂದಿಗೆ ಹೋಲಿಸಿ, ಅತಿ ಹೆಚ್ಚು ಅಂಕ ಪಡೆದ ಮೂರು ಮುನ್ಸೂಚನೆಗಳನ್ನು ತೋರಿಸುತ್ತದೆ.', 'softmax_note': 'ಈ ಅಂಕಗಳು ಮಾದರಿಯ softmax ಅಂಕಗಳಾಗಿವೆ; ಇವು ಮಾಪನಗೊಳಿಸಿದ ಸಂಭವನೀಯತೆಗಳಲ್ಲ. ಅತಿ ಹೆಚ್ಚು ಅಂಕ ಪಡೆದ ಮುನ್ಸೂಚನೆಯೇ ಸರಿಯಾದ ರೋಗ ಎಂದು ಖಚಿತವಿಲ್ಲ.', 'higher_warning_title': 'ಹೆಚ್ಚಿನ ಮಾದರಿ ಅಂಕ – ಗುರುತಿಸುವಿಕೆಯನ್ನು ದೃಢೀಕರಿಸಿ', 'higher_warning_message': 'ಈ ರೋಗದ ಮುನ್ಸೂಚನೆಗೆ ಮಾದರಿ ಹೆಚ್ಚಿನ ಅಂಕ ನೀಡಿದೆ. ಆದರೂ ಇದು ಸರಿಯಾದ ಗುರುತಿಸುವಿಕೆಗೆ ಖಾತರಿಯಲ್ಲ. ಚಿಕಿತ್ಸೆಯನ್ನು ಆಯ್ಕೆಮಾಡುವ ಮೊದಲು ಫಲಿತಾಂಶವನ್ನು ದೃಢೀಕರಿಸಿ.', 'schedule_intro_disease': 'ಕೆಳಗಿನ ಮೇಲ್ವಿಚಾರಣಾ ಮಾರ್ಗದರ್ಶನವನ್ನು ಅನುಸರಿಸಿ. ಲಭ್ಯವಿರುವ ರೋಗ ಶಿಫಾರಸು ಮಾಹಿತಿಯ ಆಧಾರದ ಮೇಲೆ ಈ ವೇಳಾಪಟ್ಟಿಯನ್ನು ರಚಿಸಲಾಗಿದೆ.'}, 'te': {'score_caveat': 'ఇది మోడల్ అంచనా స్కోరు మాత్రమే; సరైన గుర్తింపుకు హామీ కాదు.', 'top3_disease_desc': 'PlantCare AI అప్\u200cలోడ్ చేసిన చిత్రాన్ని వివిధ వ్యాధి వర్గాలతో పోల్చి, అత్యధిక స్కోరు పొందిన మూడు అంచనాలను చూపిస్తుంది.', 'softmax_note': 'ఈ స్కోర్లు మోడల్ softmax స్కోర్లు మాత్రమే; ఇవి ఖచ్చితంగా క్రమాంకనం చేసిన సంభావ్యతలు కావు. అత్యధిక స్కోరు వచ్చిన అంచనా తప్పనిసరిగా సరైన వ్యాధి అని కాదు.', 'higher_warning_title': 'అధిక మోడల్ స్కోరు – గుర్తింపును నిర్ధారించండి', 'higher_warning_message': 'ఈ వ్యాధి అంచనాకు మోడల్ అధిక స్కోరు ఇచ్చింది. అయినప్పటికీ ఇది సరైన గుర్తింపుకు హామీ కాదు. చికిత్సను ఎంచుకునే ముందు ఫలితాన్ని నిర్ధారించండి.', 'schedule_intro_disease': 'క్రింది పర్యవేక్షణ మార్గదర్శకాన్ని అనుసరించండి. అందుబాటులో ఉన్న వ్యాధి సిఫార్సుల సమాచారం ఆధారంగా ఈ షెడ్యూల్ రూపొందించబడింది.'}, 'hi': {'score_caveat': 'यह मॉडल का अनुमान स्कोर है; सही पहचान की गारंटी नहीं है।', 'top3_disease_desc': 'PlantCare AI अपलोड की गई छवि की विभिन्न रोग श्रेणियों से तुलना करके सबसे अधिक स्कोर वाले तीन अनुमान दिखाता है।', 'softmax_note': 'ये मॉडल के softmax स्कोर हैं, कैलिब्रेटेड संभावनाएँ नहीं। सबसे अधिक स्कोर वाला अनुमान सही रोग होने की गारंटी नहीं देता।', 'higher_warning_title': 'उच्च मॉडल स्कोर – पहचान की पुष्टि करें', 'higher_warning_message': 'मॉडल ने इस रोग अनुमान को अधिक स्कोर दिया है। फिर भी यह सही पहचान की गारंटी नहीं है। उपचार चुनने से पहले परिणाम की पुष्टि करें।', 'schedule_intro_disease': 'नीचे दिए गए निगरानी मार्गदर्शन का पालन करें। यह अनुसूची उपलब्ध रोग-सिफारिश जानकारी के आधार पर बनाई गई है।'}, 'ta': {'score_caveat': 'இது மாதிரியின் கணிப்பு மதிப்பெண் மட்டுமே; சரியான அடையாளத்திற்கான உத்தரவாதம் அல்ல.', 'top3_disease_desc': 'PlantCare AI பதிவேற்றிய படத்தைப் பல்வேறு நோய் வகைகளுடன் ஒப்பிட்டு, அதிக மதிப்பெண் பெற்ற மூன்று கணிப்புகளைக் காட்டுகிறது.', 'softmax_note': 'இந்த மதிப்பெண்கள் மாதிரியின் softmax மதிப்புகள்; அளவுத்திருத்தப்பட்ட நிகழ்தகவுகள் அல்ல. அதிக மதிப்பெண் பெற்ற கணிப்பு சரியான நோய் என உறுதி செய்ய முடியாது.', 'higher_warning_title': 'அதிக மாதிரி மதிப்பெண் – அடையாளத்தை உறுதிப்படுத்தவும்', 'higher_warning_message': 'இந்த நோய் கணிப்பிற்கு மாதிரி அதிக மதிப்பெண் வழங்குகிறது. இருப்பினும் இது சரியான அடையாளத்திற்கான உத்தரவாதம் அல்ல. சிகிச்சையைத் தேர்ந்தெடுக்கும் முன் முடிவை உறுதிப்படுத்தவும்.', 'schedule_intro_disease': 'கீழே உள்ள கண்காணிப்பு வழிகாட்டுதலைப் பின்பற்றவும். கிடைக்கும் நோய் பரிந்துரைத் தகவலின் அடிப்படையில் இந்த அட்டவணை உருவாக்கப்பட்டுள்ளது.'}}.items():
    RESULT_TRANSLATIONS.setdefault(_lang, {}).update(_items)

@app.context_processor
def inject_language_context():
    language_code = session.get("language", "en")
    if language_code not in SUPPORTED_LANGUAGES:
        language_code = "en"
    translations = dict(TRANSLATIONS.get(language_code, TRANSLATIONS["en"]))
    result_translations = RESULT_TRANSLATIONS.get(language_code, RESULT_TRANSLATIONS["en"])
    translations.update(result_translations)

    def translate(key):
        return translations.get(
            key,
            TRANSLATIONS["en"].get(key, RESULT_TRANSLATIONS["en"].get(key, key))
        )

    def translate_content(value):
        return translate_recommendation(value, language_code)

    return {
        "t": translate,
        "tr": translate_content,
        "current_language": language_code,
        "supported_languages": SUPPORTED_LANGUAGES,
    }

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


# --------------------------------------------------
# INITIALIZE DATABASE
# --------------------------------------------------

init_db()
init_auth_db()


# --------------------------------------------------
# INITIALIZE RECOMMENDATION ENGINES
# --------------------------------------------------

recommendation_engine = RecommendationEngine()

pest_recommendation_engine = PestRecommendationEngine()

# Rice-specific product lookup and verified dosage/cost calculator
rice_product_engine = RiceProductEngine(
    BASE_DIR / "data" / "rice_product_database.json"
)


# --------------------------------------------------
# IMAGE VALIDATION AND UPLOAD
# --------------------------------------------------

def save_uploaded_image(file):

    if not file or not file.filename:
        raise ValueError("Please select an image.")

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "Please upload a JPG, PNG or WEBP image."
        )

    try:

        with Image.open(file.stream) as image:
            image.verify()

        file.stream.seek(0)

        with Image.open(file.stream) as image:

            image = image.convert("RGB")

            filename = f"{uuid4().hex}.jpg"

            save_path = UPLOAD_FOLDER / filename

            image.save(save_path, format="JPEG")

        return filename

    except (
        UnidentifiedImageError,
        OSError,
        ValueError
    ):

        raise ValueError(
            "The uploaded file is not a valid image."
        )


# --------------------------------------------------
# CONFIDENCE CONVERSION
# --------------------------------------------------

def confidence_as_fraction(confidence):

    confidence = float(confidence)

    if confidence > 1:
        confidence = confidence / 100

    return max(0.0, min(confidence, 1.0))


# --------------------------------------------------
# PREDICTION SCORE WARNING
# --------------------------------------------------

def get_prediction_warning(score, prediction_type="pest"):

    subject = (
        "disease"
        if prediction_type == "disease"
        else "pest"
    )

    if score < 40:

        return {
            "level": "low",
            "title": "Low Model Score - Identification Uncertain",
            "message": (
                f"The model's highest {subject} prediction score "
                "is low. Other classes may also be possible. "
                "Please verify the identification with an "
                "agricultural expert before selecting treatment."
            )
        }

    elif score <= 60:

        return {
            "level": "moderate",
            "title": "Intermediate Model Score - Verify Prediction",
            "message": (
                f"The model has identified a possible {subject}, "
                "but uncertainty remains. Check the alternative "
                "predictions and confirm the identification "
                "before treatment."
            )
        }

    else:

        return {
            "level": "higher",
            "title": "Higher Model Score - Confirm Identification",
            "message": (
                f"The model gives a higher score to this {subject} "
                "prediction. However, this does not guarantee "
                "correct identification. Confirm the result "
                "before selecting treatment."
            )
        }


# --------------------------------------------------
# LANGUAGE SELECTION
# --------------------------------------------------

@app.route("/set-language", methods=["POST"])
def set_language():
    language_code = request.form.get("language", "en")
    if language_code in SUPPORTED_LANGUAGES:
        session["language"] = language_code

    # Return to the page that submitted the language form, but only
    # when the referrer belongs to this application host.
    referrer = request.referrer or ""
    if referrer and urlparse(referrer).netloc == request.host:
        return redirect(referrer)
    return redirect(url_for("index"))


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def index():

    return render_template("index.html")

# --------------------------------------------------
# PLANTCARE AI CHATBOT PAGE
# --------------------------------------------------

@app.route("/chatbot")
def chatbot():
    return render_template("chatbot.html")


# --------------------------------------------------
# PREDICTION HISTORY PAGE
# --------------------------------------------------

@app.route("/history")
def history():

    predictions = get_all_predictions(session["user_id"])

    total_predictions = len(predictions)

    disease_count = sum(
        1 for item in predictions
        if item["prediction_type"] == "Disease"
    )

    pest_count = sum(
        1 for item in predictions
        if item["prediction_type"] == "Pest"
    )

    return render_template(
        "history.html",
        predictions=predictions,
        total_predictions=total_predictions,
        disease_count=disease_count,
        pest_count=pest_count
    )


# --------------------------------------------------
# VIEW INDIVIDUAL PREDICTION
# --------------------------------------------------

@app.route("/history/<int:prediction_id>")
def history_detail(prediction_id):

    record = get_prediction_by_id(
        prediction_id,
        session["user_id"]
    )

    if record is None:
        abort(404)

    image_path = UPLOAD_FOLDER / record["image_filename"]

    image_exists = image_path.is_file()

    image_url = None

    if image_exists:

        image_url = url_for(
            "static",
            filename=f"uploads/{record['image_filename']}"
        )

    return render_template(
        "history_detail.html",
        record=record,
        image_url=image_url
    )


# --------------------------------------------------
# DELETE HISTORY RECORD
# --------------------------------------------------

@app.route(
    "/history/delete/<int:prediction_id>",
    methods=["POST"]
)
def delete_history(prediction_id):

    deleted = delete_prediction(
        prediction_id,
        session["user_id"]
    )

    if not deleted:
        abort(404)

    return redirect(url_for("history"))


# --------------------------------------------------
# ANALYTICS DASHBOARD
# --------------------------------------------------

def _get_filtered_analytics_predictions(user_id):
    """
    Return prediction records filtered by optional start_date/end_date
    query parameters. Dates use the YYYY-MM-DD format.
    """
    start_date_text = request.args.get("start_date", "").strip()
    end_date_text = request.args.get("end_date", "").strip()

    try:
        start_date = (
            datetime.strptime(start_date_text, "%Y-%m-%d").date()
            if start_date_text else None
        )
        end_date = (
            datetime.strptime(end_date_text, "%Y-%m-%d").date()
            if end_date_text else None
        )
    except ValueError:
        abort(400, description="Dates must use the YYYY-MM-DD format.")

    if start_date and end_date and start_date > end_date:
        abort(400, description="Start date cannot be later than end date.")

    filtered_predictions = []

    for item in get_all_predictions(user_id):
        created_at = str(item.get("created_at") or "")

        try:
            # Stored timestamps are ISO-formatted. This also accepts a
            # trailing Z if one exists in older records.
            record_date = datetime.fromisoformat(
                created_at.replace("Z", "+00:00")
            ).date()
        except (TypeError, ValueError):
            try:
                record_date = datetime.strptime(
                    created_at[:10], "%Y-%m-%d"
                ).date()
            except (TypeError, ValueError):
                record_date = None

        # Keep undated legacy records only when no date filter is applied.
        if record_date is None:
            if start_date or end_date:
                continue
        else:
            if start_date and record_date < start_date:
                continue
            if end_date and record_date > end_date:
                continue

        filtered_predictions.append(item)

    return filtered_predictions, start_date_text, end_date_text


def _build_analytics_summary(predictions):
    """Build the summary values and chart datasets for the dashboard."""
    total_predictions = len(predictions)

    disease_count = sum(
        1 for item in predictions
        if item.get("prediction_type") == "Disease"
    )

    pest_count = sum(
        1 for item in predictions
        if item.get("prediction_type") == "Pest"
    )

    valid_scores = []
    for item in predictions:
        try:
            valid_scores.append(float(item.get("confidence")))
        except (TypeError, ValueError):
            continue

    average_score = (
        round(sum(valid_scores) / len(valid_scores), 2)
        if valid_scores else 0.0
    )

    condition_counter = Counter(
        (
            item.get("predicted_label", "Unknown"),
            item.get("prediction_type", "Unknown")
        )
        for item in predictions
    )

    top_conditions = [
        {
            "label": label,
            "type": prediction_type,
            "count": count
        }
        for (label, prediction_type), count
        in condition_counter.most_common(10)
    ]

    condition_labels = [
        item["label"] for item in top_conditions
    ]

    condition_counts = [
        item["count"] for item in top_conditions
    ]

    trend_counter = Counter()
    for item in predictions:
        created_at = str(item.get("created_at") or "")
        trend_date = created_at[:10] if created_at else "Unknown date"
        trend_counter[trend_date] += 1

    trend_labels = sorted(trend_counter.keys())
    trend_counts = [
        trend_counter[trend_date] for trend_date in trend_labels
    ]

    return {
        "total_predictions": total_predictions,
        "disease_count": disease_count,
        "pest_count": pest_count,
        "average_score": average_score,
        "top_conditions": top_conditions,
        "condition_labels": condition_labels,
        "condition_counts": condition_counts,
        "trend_labels": trend_labels,
        "trend_counts": trend_counts
    }


@app.route("/analytics")
def analytics():
    predictions, start_date, end_date = (
        _get_filtered_analytics_predictions(session["user_id"])
    )

    analytics_data = _build_analytics_summary(predictions)

    return render_template(
        "analytics.html",
        **analytics_data,
        start_date=start_date,
        end_date=end_date
    )


@app.route("/analytics/export")
def export_analytics():
    """Download the records matching the selected analytics date range."""
    import csv
    from io import StringIO

    predictions, start_date, end_date = (
        _get_filtered_analytics_predictions()
    )

    csv_buffer = StringIO()
    writer = csv.writer(csv_buffer)

    writer.writerow([
        "Prediction ID",
        "Prediction Type",
        "Predicted Condition",
        "Crop",
        "Model Score (%)",
        "Created At"
    ])

    for item in predictions:
        writer.writerow([
            item.get("id", ""),
            item.get("prediction_type", ""),
            item.get("predicted_label", ""),
            item.get("crop") or "",
            item.get("confidence", ""),
            item.get("created_at", "")
        ])

    filename = "plantcare_analytics"
    if start_date or end_date:
        filename += f"_{start_date or 'all'}_to_{end_date or 'all'}"
    filename += ".csv"

    csv_bytes = BytesIO(csv_buffer.getvalue().encode("utf-8-sig"))
    csv_bytes.seek(0)

    return send_file(
        csv_bytes,
        mimetype="text/csv",
        as_attachment=True,
        download_name=filename
    )


# --------------------------------------------------
# PLANT DISEASE DETECTION - TOP 3 + HISTORY
# --------------------------------------------------

@app.route("/analyze", methods=["POST"])
def analyze():

    # Step 1: Validate and save uploaded image
    try:

        filename = save_uploaded_image(
            request.files.get("leaf_image")
        )

    except ValueError as error:

        return str(error), 400

    image_path = UPLOAD_FOLDER / filename

    # Step 2: Get Top 3 disease predictions
    top_predictions = predict_disease_top3(
        image_path,
        top_k=3
    )

    if not top_predictions:
        return "No disease prediction could be generated.", 500

    # Step 3: Get highest-ranked prediction
    predicted_class = top_predictions[0]["prediction"]

    confidence = float(
        top_predictions[0]["confidence"]
    )

    # Step 4: Convert confidence into percentage
    confidence_percent = (
        confidence * 100
        if confidence <= 1
        else confidence
    )

    # Step 5: Convert confidence into fraction
    confidence_fraction = confidence_as_fraction(
        confidence
    )

    # Step 6: Generate warning
    prediction_warning = get_prediction_warning(
        confidence_percent,
        prediction_type="disease"
    )
    prediction_warning = translate_recommendation(
        prediction_warning, session.get("language", "en")
    )

    # Step 7: Format Top 3 predictions
    formatted_predictions = []

    for prediction in top_predictions:

        formatted_predictions.append({

            "prediction": prediction["prediction"].replace(
                "___", " - "
            ).replace("_", " "),

            "confidence": round(
                float(prediction["confidence"]), 2
            )

        })

    # Step 8: Get disease recommendation
    recommendation = recommendation_engine.get_recommendation(
        predicted_class,
        confidence_fraction
    )

    # Translate reviewed recommendation phrases for the selected interface
    # language. The source JSON remains unchanged; unknown technical wording
    # safely remains in English until a reviewed translation is added.
    selected_language = session.get("language", "en")
    recommendation = translate_recommendation(
        recommendation, selected_language
    )
    translated_count, untranslated_count = translation_coverage(
        recommendation, selected_language
    )
    app.logger.info(
        "Disease recommendation translation: language=%s translated=%s fallback_english=%s",
        selected_language, translated_count, untranslated_count
    )

    # Step 9: Save disease prediction in SQLite
    prediction_id = save_prediction(
        user_id=session["user_id"],
        prediction_type="Disease",

        predicted_label=predicted_class.replace(
            "___", " - "
        ).replace("_", " "),

        confidence=round(confidence_percent, 2),

        crop=None,

        image_filename=filename,

        top_predictions=formatted_predictions,

        recommendation=recommendation

    )

    review_ticket_id = create_review_ticket(
        client_id=session["user_id"],
        prediction_id=prediction_id,
        prediction_type="Disease",
        label=predicted_class.replace("___", " - ").replace("_", " "),
        score=confidence_percent,
        crop=None,
        filename=filename
    )

    # Step 10: Generate image URL
    image_url = url_for(
        "static",
        filename=f"uploads/{filename}"
    )

    # Step 11: Display result
    return render_template(
        "result.html",

        prediction_id=prediction_id,

        prediction=predicted_class.replace(
            "___", " - "
        ).replace("_", " "),

        confidence=round(confidence_percent, 2),

        top_predictions=formatted_predictions,

        prediction_warning=prediction_warning,

        image_url=image_url,

        recommendation=recommendation
    )


# --------------------------------------------------
# AGRICULTURAL PEST DETECTION - TOP 3 + HISTORY
# --------------------------------------------------

@app.route("/analyze_pest", methods=["POST"])
def analyze_pest():

    # Step 1: Get selected crop
    crop = request.form.get("crop", "").strip()

    if not crop:
        return "Please select a crop.", 400

    # Step 2: Validate and save uploaded image
    try:

        filename = save_uploaded_image(
            request.files.get("pest_image")
        )

    except ValueError as error:

        return str(error), 400

    image_path = UPLOAD_FOLDER / filename

    # Step 3: Get Top 3 pest predictions
    top_predictions = predict_pest_top3(
        image_path,
        top_k=3
    )

    if not top_predictions:
        return "No pest prediction could be generated.", 500

    # Step 4: Get highest-ranked prediction
    pest_name = top_predictions[0]["pest_name"]

    confidence = float(
        top_predictions[0]["score"]
    )

    # Step 5: Generate warning
    prediction_warning = get_prediction_warning(
        confidence,
        prediction_type="pest"
    )

    # Step 6: Format Top 3 predictions
    formatted_predictions = []

    for prediction in top_predictions:

        formatted_predictions.append({

            "pest_name": prediction["pest_name"].replace(
                "_", " "
            ).title(),

            "score": round(
                float(prediction["score"]), 2
            )

        })

    # Step 7: Get pest recommendation
    recommendation = pest_recommendation_engine.get_recommendation(
        pest_name=pest_name,
        crop=crop,
        prediction_score=confidence
    )

    # Step 7A: Keep available database information visible even when
    # the model score is below the configured confidence threshold.
    # This flag controls display only; it does not mark the record verified.
    if isinstance(recommendation, dict):
        information_fields = (
            "symptoms",
            "affected_crops",
            "damage",
            "management",
            "treatment_plan",
            "inspection_schedule",
            "severity_guidance",
            "products",
            "estimated_cost",
            "prevention",
            "follow_up",
            "sources"
        )

        recommendation["recommendation_available"] = any(
            recommendation.get(field)
            for field in information_fields
        )

        # Helpful terminal diagnostics while testing the route.
        app.logger.info(
            "Pest recommendation: pest=%s crop=%s score=%.2f "
            "status=%s available=%s",
            pest_name,
            crop,
            confidence,
            recommendation.get("status"),
            recommendation.get("recommendation_available")
        )

    # Step 7B: Load rice product and brand-specific information.
    # Other crops remain unchanged until their product databases are ready.

    rice_product_info = None

    if crop.strip().casefold() == "rice":

        # Load the existing generic product information.
        rice_product_info = rice_product_engine.get_products(
            pest_name
        )

        # Load brand-specific products from database v1.2.
        rice_brand_info = rice_product_engine.get_brand_products(
            pest_name
        )

        # Pass the brand catalogue to the result page.
        rice_product_info["brand_products"] = (
            rice_brand_info.get("products", [])
        )

        rice_product_info["brand_catalogue_found"] = (
            rice_brand_info.get("found", False)
        )

        rice_product_info["brand_catalogue_message"] = (
            rice_brand_info.get("message")
        )

        app.logger.info(
            "Rice brand catalogue: pest=%s products=%s",
            pest_name,
            len(rice_product_info["brand_products"])
        )

    # Translate reviewed recommendation phrases after all English-keyed
    # product lookups are complete. Product/brand details remain unchanged.
    selected_language = session.get("language", "en")
    recommendation = translate_recommendation(
        recommendation, selected_language
    )
    translated_count, untranslated_count = translation_coverage(
        recommendation, selected_language
    )
    app.logger.info(
        "Pest recommendation translation: language=%s translated=%s fallback_english=%s",
        selected_language, translated_count, untranslated_count
    )

    # Step 8: Save pest prediction in SQLite
    prediction_id = save_prediction(
        user_id=session["user_id"],
        prediction_type="Pest",

        predicted_label=pest_name.replace(
            "_", " "
        ).title(),

        confidence=round(confidence, 2),

        crop=crop,

        image_filename=filename,

        top_predictions=formatted_predictions,

        recommendation=recommendation

    )

    review_ticket_id = create_review_ticket(
        client_id=session["user_id"],
        prediction_id=prediction_id,
        prediction_type="Pest",
        label=pest_name.replace("_", " ").title(),
        score=confidence,
        crop=crop,
        filename=filename
    )

    # Step 9: Generate image URL
    image_url = url_for(
        "static",
        filename=f"uploads/{filename}"
    )

    # Step 10: Display result
    return render_template(
        "pest_result.html",

        prediction_id=prediction_id,

        prediction=pest_name.replace(
            "_", " "
        ).title(),

        confidence=round(confidence, 2),

        top_predictions=formatted_predictions,

        prediction_warning=prediction_warning,

        image_url=image_url,

        crop=crop,

        recommendation=recommendation,

        rice_product_info=rice_product_info
    )

# --------------------------------------------------
# RICE BRAND PRODUCT COST CALCULATOR
# --------------------------------------------------

@app.route("/rice_product_calculate", methods=["POST"])
def rice_product_calculate():

    pest_name = request.form.get("pest_name", "").strip()
    product_id = request.form.get("product_id", "").strip()
    field_area = request.form.get("field_area", "").strip()
    area_unit = request.form.get("area_unit", "acre").strip()
    dose_choice = request.form.get("dose_choice", "maximum").strip()

    if not pest_name or not product_id or not field_area:
        return jsonify({
            "success": False,
            "message": "Please provide the pest, product and field area."
        }), 400

    try:

        calculation = rice_product_engine.calculate_brand(
            pest_name=pest_name,
            product_id=product_id,
            field_area=field_area,
            area_unit=area_unit,
            dose_choice=dose_choice
        )

        return jsonify({
            "success": True,
            "result": calculation
        })

    except ValueError as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:

        app.logger.exception("Rice product calculation failed.")

        return jsonify({
            "success": False,
            "message": "Unable to calculate. Please try again."
        }), 500
# --------------------------------------------------
# PDF REPORT GENERATION
# --------------------------------------------------

def safe_pdf_text(value):
    """Safely convert values into PDF-readable text."""

    if value is None:
        return "Not available"

    if isinstance(value, bool):
        return "Yes" if value else "No"

    return escape(str(value))


def add_recommendation_to_pdf(story, recommendation, styles):
    """Add stored recommendation details to the PDF."""

    if not recommendation:
        story.append(
            Paragraph(
                "No recommendation snapshot was stored for this record.",
                styles["Normal"]
            )
        )
        return

    if not isinstance(recommendation, dict):
        story.append(
            Paragraph(
                safe_pdf_text(recommendation),
                styles["Normal"]
            )
        )
        return

    for key, value in recommendation.items():

        heading = key.replace("_", " ").title()

        story.append(
            Paragraph(
                safe_pdf_text(heading),
                styles["Heading3"]
            )
        )

        if isinstance(value, dict):

            for nested_key, nested_value in value.items():

                nested_heading = nested_key.replace(
                    "_", " "
                ).title()

                story.append(
                    Paragraph(
                        f"<b>{safe_pdf_text(nested_heading)}:</b> "
                        f"{safe_pdf_text(nested_value)}",
                        styles["Normal"]
                    )
                )

                story.append(Spacer(1, 5))

        elif isinstance(value, list):

            if not value:

                story.append(
                    Paragraph("Not available", styles["Normal"])
                )

            for item in value:

                if isinstance(item, dict):

                    for item_key, item_value in item.items():

                        item_heading = item_key.replace(
                            "_", " "
                        ).title()

                        story.append(
                            Paragraph(
                                f"<b>{safe_pdf_text(item_heading)}:</b> "
                                f"{safe_pdf_text(item_value)}",
                                styles["Normal"]
                            )
                        )

                else:

                    story.append(
                        Paragraph(
                            f"• {safe_pdf_text(item)}",
                            styles["Normal"]
                        )
                    )

                story.append(Spacer(1, 4))

        else:

            story.append(
                Paragraph(
                    safe_pdf_text(value),
                    styles["Normal"]
                )
            )

        story.append(Spacer(1, 8))


# --------------------------------------------------
# DOWNLOAD PREDICTION REPORT
# --------------------------------------------------

@app.route("/report/<int:prediction_id>")
def download_report(prediction_id):

    # Step 1: Retrieve prediction from SQLite
    record = get_prediction_by_id(
        prediction_id,
        session["user_id"]
    )

    if record is None:
        abort(404)

    # Step 2: Create PDF in memory
    pdf_buffer = BytesIO()

    document = SimpleDocTemplate(
        pdf_buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45
    )

    # Step 3: Configure PDF styles
    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontSize=21,
            leading=27,
            textColor=colors.HexColor("#176B45"),
            alignment=TA_CENTER,
            spaceAfter=12
        )
    )

    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#176B45"),
            spaceBefore=14,
            spaceAfter=8
        )
    )

    # Step 4: Prepare report content
    story = []

    story.append(
        Paragraph(
            "PlantCare AI",
            styles["ReportTitle"]
        )
    )

    story.append(
        Paragraph(
            "Plant Health Detection and Recommendation Report",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            f"<b>Report ID:</b> {prediction_id}",
            styles["Normal"]
        )
    )

    story.append(
        Paragraph(
            f"<b>Generated on:</b> "
            f"{datetime.now().strftime('%d %B %Y, %I:%M %p')}",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 15))

    # Step 5: Prediction information
    story.append(
        Paragraph(
            "Prediction Details",
            styles["SectionHeading"]
        )
    )

    prediction_data = [
        [
            Paragraph("<b>Detection Type</b>", styles["Normal"]),
            safe_pdf_text(record.get("prediction_type"))
        ],
        [
            Paragraph("<b>Detected Condition</b>", styles["Normal"]),
            safe_pdf_text(record.get("predicted_label"))
        ],
        [
            Paragraph("<b>Model Score</b>", styles["Normal"]),
            f"{safe_pdf_text(record.get('confidence'))}%"
        ]
    ]

    if record.get("prediction_type") == "Pest":

        prediction_data.append(
            [
                Paragraph("<b>Selected Crop</b>", styles["Normal"]),
                safe_pdf_text(record.get("crop"))
            ]
        )

    details_table = Table(
        prediction_data,
        colWidths=[150, 300]
    )

    details_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1),
             colors.HexColor("#E8F3EC")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 8)
        ])
    )

    story.append(details_table)

    story.append(Spacer(1, 15))

    # Step 6: Add uploaded image if available
    filename = record.get("image_filename")

    if filename and Path(filename).name == filename:

        image_path = (UPLOAD_FOLDER / filename).resolve()

        if (
            image_path.is_file()
            and image_path.parent == UPLOAD_FOLDER.resolve()
        ):

            story.append(
                Paragraph(
                    "Uploaded Image",
                    styles["SectionHeading"]
                )
            )

            try:

                report_image = PDFImage(
                    str(image_path),
                    width=4.5 * inch,
                    height=3.2 * inch,
                    kind="proportional"
                )

                story.append(report_image)
                story.append(Spacer(1, 15))

            except Exception:

                story.append(
                    Paragraph(
                        "The uploaded image could not be included.",
                        styles["Normal"]
                    )
                )

        else:

            story.append(
                Paragraph(
                    "Original uploaded image is no longer available.",
                    styles["Normal"]
                )
            )

    # Step 7: Top 3 predictions
    top_predictions = record.get("top_predictions") or []

    if isinstance(top_predictions, list) and top_predictions:

        story.append(
            Paragraph(
                "Top Predictions",
                styles["SectionHeading"]
            )
        )

        prediction_rows = [
            [
                Paragraph("<b>Rank</b>", styles["Normal"]),
                Paragraph("<b>Prediction</b>", styles["Normal"]),
                Paragraph("<b>Model Score</b>", styles["Normal"])
            ]
        ]

        for index, item in enumerate(top_predictions, start=1):

            if not isinstance(item, dict):
                continue

            label = (
                item.get("prediction")
                or item.get("pest_name")
                or "Not available"
            )

            score = (
                item.get("confidence")
                if item.get("confidence") is not None
                else item.get("score", "Not available")
            )

            prediction_rows.append(
                [
                    str(index),
                    Paragraph(
                        safe_pdf_text(label),
                        styles["Normal"]
                    ),
                    f"{safe_pdf_text(score)}%"
                ]
            )

        predictions_table = Table(
            prediction_rows,
            colWidths=[55, 270, 125]
        )

        predictions_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#E8F3EC")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 8)
            ])
        )

        story.append(predictions_table)

    # Step 8: Treatment recommendations
    story.append(
        Paragraph(
            "Treatment and Management Recommendations",
            styles["SectionHeading"]
        )
    )

    recommendation = record.get("recommendation")

    add_recommendation_to_pdf(
        story,
        recommendation,
        styles
    )

    # Step 9: Safety advisory
    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "Important Safety Advisory",
            styles["SectionHeading"]
        )
    )

    story.append(
        Paragraph(
            "This report is generated using a machine learning model. "
            "Model scores are not calibrated probabilities and do not "
            "guarantee correct identification. Verify the diagnosis "
            "before applying any treatment. Follow the product label "
            "and local agricultural guidance when using pesticides "
            "or chemical treatments. Consult an agricultural expert "
            "when necessary.",
            styles["Normal"]
        )
    )

    # Step 10: Build PDF
    document.build(story)

    pdf_buffer.seek(0)

    # Step 11: Send downloadable PDF
    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"plantcare_report_{prediction_id}.pdf"
    )

# --------------------------------------------------
# FILE SIZE ERROR HANDLER
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):

    return (
        "Image exceeds the 5 MB limit. "
        "Please upload a smaller image.",
        413
    )


# --------------------------------------------------
# NOT FOUND ERROR HANDLER
# --------------------------------------------------

@app.errorhandler(404)
def page_not_found(error):

    return (
        "The requested prediction record or page was not found.",
        404
    )


# --------------------------------------------------
# GENERAL ERROR HANDLER
# --------------------------------------------------

@app.errorhandler(500)
def internal_server_error(error):

    app.logger.exception(
        "An internal server error occurred."
    )

    return (
        "Something went wrong while processing the image. "
        "Please check the Flask terminal for details.",
        500
    )



# --------------------------------------------------
# CLIENT / EXPERT ACCOUNTS AND REVIEW TICKETS
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "client").strip().lower()

        # Validate basic details
        if not name or not email or len(password) < 8:
            return render_template(
                "auth.html",
                mode="register",
                error="Enter your name, email and a password with at least 8 characters."
            ), 400

        if role not in {"client", "expert"}:
            return render_template(
                "auth.html",
                mode="register",
                error="Invalid account type."
            ), 400

        # Expert registration requires the invitation key
        if role == "expert":

            entered_key = request.form.get(
                "expert_key", ""
            )

            actual_key = os.environ.get(
                "EXPERT_REGISTRATION_KEY", ""
            )

            if not actual_key:
                return render_template(
                    "auth.html",
                    mode="register",
                    error="Expert registration is currently disabled."
                ), 403

            if not entered_key or not __import__("hmac").compare_digest(
                entered_key,
                actual_key
            ):
                return render_template(
                    "auth.html",
                    mode="register",
                    error="Invalid expert invitation key."
                ), 403

        # Create account
        try:
            with get_auth_db() as db:

                db.execute("""
                    INSERT INTO users
                    (name, email, password_hash, role)
                    VALUES (?, ?, ?, ?)
                """, (
                    name,
                    email,
                    generate_password_hash(password),
                    role
                ))

                db.commit()

        except sqlite3.IntegrityError:

            return render_template(
                "auth.html",
                mode="register",
                error="An account with this email already exists."
            ), 409

        return redirect(url_for("login"))

    return render_template(
        "auth.html",
        mode="register"
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email=request.form.get("email", "").strip().lower()
        password=request.form.get("password", "")
        with get_auth_db() as db:
            user=db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            return render_template("auth.html", mode="login", error="Incorrect email or password."), 401
        session.clear()
        session["user_id"]=user["id"]
        session["user_name"]=user["name"]
        session["role"]=user["role"]
        destination=request.args.get("next", "")
        if destination.startswith("/") and not destination.startswith("//"):
            return redirect(destination)
        return redirect(url_for("expert_dashboard" if user["role"]=="expert" else "index"))
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/my-tickets")
@role_required("client")
def client_tickets():
    with get_auth_db() as db:
        tickets=db.execute("SELECT * FROM review_tickets WHERE client_id=? ORDER BY created_at DESC", (session["user_id"],)).fetchall()
    return render_template("tickets.html", tickets=tickets, expert=False)

@app.route("/expert")
@role_required("expert")
def expert_dashboard():
    with get_auth_db() as db:
        tickets=db.execute("SELECT t.*,u.name AS client_name,u.email AS client_email FROM review_tickets t JOIN users u ON u.id=t.client_id ORDER BY CASE t.status WHEN 'Open' THEN 0 ELSE 1 END,t.created_at DESC").fetchall()
    return render_template("tickets.html", tickets=tickets, expert=True)

@app.route("/expert/ticket/<int:ticket_id>", methods=["GET", "POST"])
@role_required("expert")
def expert_ticket(ticket_id):
    if request.method == "POST":
        response=request.form.get("expert_response", "").strip()
        treatment=request.form.get("treatment", "").strip()
        prevention=request.form.get("prevention", "").strip()
        status=request.form.get("status", "Open")
        if status not in {"Open", "In Review", "Closed"}:
            abort(400)
        if not response:
            abort(400, description="Expert response is required.")
        with get_auth_db() as db:
            cur=db.execute("UPDATE review_tickets SET expert_response=?,treatment=?,prevention=?,status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?", (response,treatment,prevention,status,ticket_id))
            db.commit()
            if cur.rowcount == 0:
                abort(404)
        return redirect(url_for("expert_dashboard"))
    with get_auth_db() as db:
        ticket=db.execute("SELECT t.*,u.name AS client_name,u.email AS client_email FROM review_tickets t JOIN users u ON u.id=t.client_id WHERE t.id=?", (ticket_id,)).fetchone()
    if ticket is None:
        abort(404)
    image_url=url_for("static", filename="uploads/"+ticket["image_filename"])
    return render_template("expert_ticket.html", ticket=ticket, image_url=image_url)

# --------------------------------------------------
# CLIENT COMPLAINT MANAGEMENT
# --------------------------------------------------

@app.route("/raise-complaint", methods=["GET", "POST"])
@role_required("client")
def raise_complaint():

    if request.method == "POST":

        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        related_ticket = request.form.get("related_ticket_id", "").strip()

        allowed_categories = {
            "Incorrect disease prediction",
            "Incorrect pest prediction",
            "Treatment recommendation issue",
            "Image upload problem",
            "Technical issue",
            "Other"
        }

        if category not in allowed_categories or not description:
            return render_template(
                "raise_complaint.html",
                error="Please select a valid category and enter your complaint."
            )

        if len(description) > 3000:
            return render_template(
                "raise_complaint.html",
                error="Complaint description must be under 3000 characters."
            )

        related_ticket_id = None

        if related_ticket:
            try:
                related_ticket_id = int(related_ticket)
            except ValueError:
                return render_template(
                    "raise_complaint.html",
                    error="Related ticket ID must be a number."
                )

            with get_auth_db() as db:
                ticket = db.execute(
                    "SELECT id FROM review_tickets WHERE id=? AND client_id=?",
                    (related_ticket_id, session["user_id"])
                ).fetchone()

            if ticket is None:
                return render_template(
                    "raise_complaint.html",
                    error="The related ticket was not found in your account."
                )

        with get_auth_db() as db:
            db.execute("""
                INSERT INTO complaints
                (client_id, category, description, related_ticket_id)
                VALUES (?, ?, ?, ?)
            """, (
                session["user_id"],
                category,
                description,
                related_ticket_id
            ))

            db.commit()

        return redirect(url_for("my_complaints"))

    return render_template("raise_complaint.html")


# --------------------------------------------------
# CLIENT: VIEW OWN COMPLAINTS
# --------------------------------------------------

@app.route("/my-complaints")
@role_required("client")
def my_complaints():

    with get_auth_db() as db:
        complaints = db.execute("""
            SELECT *
            FROM complaints
            WHERE client_id=?
            ORDER BY created_at DESC
        """, (session["user_id"],)).fetchall()

    return render_template(
        "my_complaints.html",
        complaints=complaints
    )


# --------------------------------------------------
# EXPERT: VIEW ALL CLIENT COMPLAINTS
# --------------------------------------------------

@app.route("/expert/complaints")
@role_required("expert")
def expert_complaints():

    with get_auth_db() as db:
        complaints = db.execute("""
            SELECT c.*, u.name AS client_name,
                   u.email AS client_email
            FROM complaints c
            JOIN users u ON u.id = c.client_id
            ORDER BY
                CASE c.status
                    WHEN 'Submitted' THEN 0
                    WHEN 'In Review' THEN 1
                    ELSE 2
                END,
                c.created_at DESC
        """).fetchall()

    return render_template(
        "expert_complaints.html",
        complaints=complaints
    )


# --------------------------------------------------
# EXPERT: REVIEW AND RESOLVE A COMPLAINT
# --------------------------------------------------

@app.route(
    "/expert/complaint/<int:complaint_id>",
    methods=["GET", "POST"]
)
@role_required("expert")
def expert_complaint(complaint_id):

    if request.method == "POST":

        response = request.form.get("expert_response", "").strip()
        resolution = request.form.get("resolution", "").strip()
        status = request.form.get("status", "In Review")

        if not response:
            abort(400, description="Expert response is required.")

        if status not in {"In Review", "Resolved", "Rejected"}:
            abort(400)

        with get_auth_db() as db:
            cur = db.execute("""
                UPDATE complaints
                SET expert_response=?,
                    resolution=?,
                    status=?,
                    updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """, (
                response,
                resolution,
                status,
                complaint_id
            ))

            db.commit()

            if cur.rowcount == 0:
                abort(404)

        return redirect(url_for("expert_complaints"))

    with get_auth_db() as db:
        complaint = db.execute("""
            SELECT c.*, u.name AS client_name,
                   u.email AS client_email
            FROM complaints c
            JOIN users u ON u.id = c.client_id
            WHERE c.id=?
        """, (complaint_id,)).fetchone()

    if complaint is None:
        abort(404)

    return render_template(
        "expert_complaint.html",
        complaint=complaint
    )



# --------------------------------------------------
# PLANTCARE AI - AI CHATBOT API (OLLAMA)
# --------------------------------------------------

import requests


CHATBOT_LANGUAGES = {
    "english": "English",
    "kannada": "Kannada",
    "telugu": "Telugu",
    "hindi": "Hindi",
    "tamil": "Tamil"
}


PLANTCARE_CHAT_INSTRUCTIONS = """
You are PlantCare AI Assistant, an agricultural and
application-support assistant.

Your responsibilities:

1. Answer questions about plants, crops, soil health,
   plant diseases, agricultural pests, fertilizers,
   irrigation, nutrients and crop management.

2. Help clients understand how to use PlantCare AI,
   including disease detection, pest detection,
   prediction history, analytics, reports and complaints.

3. Explain technical agricultural terms in simple,
   understandable language.

4. Ask relevant follow-up questions when the crop,
   symptoms, soil type or other important details
   are missing.

5. Never claim that an uncertain plant diagnosis is
   confirmed.

6. Do not invent pesticide approvals, product labels,
   application doses, costs or treatment schedules.

7. Never recommend mixing chemicals or ignoring
   manufacturer instructions.

8. Encourage users to consult qualified local
   agricultural experts for serious crop problems
   and chemical treatment decisions.

9. Do not claim to have inspected an uploaded image
   unless an image was actually provided to you.

10. Do not disclose private client information.

11. You may also answer general knowledge, education,
    science, technology, programming and everyday questions.

12. For questions unrelated to agriculture or PlantCare AI,
    answer normally and clearly. Do not force an agricultural
    explanation into unrelated questions.


13. Give practical, step-by-step answers whenever possible.

14. For plant disease and pest questions, ask
    relevant follow-up questions when symptoms
    are insufficient for a reliable explanation.

15. For application-related questions, explain only
    features that actually exist in PlantCare AI.
    Never invent buttons, pages or functionality.

16. For agricultural recommendations, explain
    the reason behind each recommendation.

17. Use headings, numbered lists and bullet points
    to make answers easy to understand.

18. Keep ordinary answers concise, but provide
    more detail when the user requests it.

19. Never present a possible plant disease or
    nutrient deficiency as a confirmed diagnosis
    without sufficient evidence.


Keep responses helpful, clear and reasonably concise.
"""

def get_user_prediction_context(user_id):
    """
    Retrieve only the logged-in user's recent predictions
    for use as private chatbot context.
    """
    predictions = get_all_predictions(user_id)

    recent_predictions = predictions[:10]

    if not recent_predictions:
        return "No previous predictions are available for this account."

    context_lines = []

    for item in recent_predictions:
        context_lines.append(
            f"""
            Prediction ID: {item.get('id')}
            Type: {item.get('prediction_type')}
            Result: {item.get('predicted_label')}
            Confidence: {item.get('confidence')}%
            Crop: {item.get('crop') or 'Not specified'}
            Date: {item.get('created_at')}
            """
        )

    return "\n".join(context_lines)


@app.route("/api/chat", methods=["POST"])
def plantcare_chat():

    # Only accept JSON requests
    if not request.is_json:
        return jsonify({
            "error": "Invalid request format."
        }), 400

    data = request.get_json(silent=True) or {}

    message = str(data.get("message", "")).strip()

    selected_language = str(
        data.get("language", "english")
    ).strip().lower()

    # Validate the question
    if not message:
        return jsonify({
            "error": "Please enter a question."
        }), 400

    if len(message) > 2000:
        return jsonify({
            "error": "Your question must be under 2000 characters."
        }), 400

    # Validate language
    if selected_language not in CHATBOT_LANGUAGES:
        return jsonify({
            "error": "Unsupported language selected."
        }), 400

    language_name = CHATBOT_LANGUAGES[selected_language]
    user_prediction_context = get_user_prediction_context(
        session["user_id"]
    )
    try:

        # Connect to the locally running Ollama model
        ollama_response = requests.post(
            "http://localhost:11434/api/chat",

            json={
                "model": "qwen2.5:3b",

                "messages": [
                    {
                        "role": "system",
                        "content": (
                            PLANTCARE_CHAT_INSTRUCTIONS

                            + "\n\nPRIVATE PREDICTION HISTORY OF THE LOGGED-IN USER:\n"

                            + user_prediction_context

                        + """

                        IMPORTANT RULES ABOUT PREDICTION HISTORY:

                        1. This history belongs only to the currently logged-in user.

                        2. Use it when the user asks about their previous predictions.

                        3. Never invent prediction records, dates, confidence scores or disease names.

                        4. If the requested information is not present in the
                           supplied history, clearly say that it is unavailable.

                        5. Do not reveal this information to other users.

                        6. A prediction is a model result, not a confirmed
                           agricultural diagnosis.

                        """

                        + "\nRespond in "
                        + language_name
                         + ". Keep the answer concise, accurate and under 150 words."
                        )
                    },

                    {
                        "role": "user",
                        "content": message
                    }
                ],

                "stream": False,
                "keep_alive": "10m",
                "options": {
                    "num_predict": 250,
                    "temperature": 0.3,
                    "num_ctx": 2048
                }
            },

            timeout=180

        )

        # Check Ollama response
        ollama_response.raise_for_status()

        result = ollama_response.json()

        answer = result.get(
            "message", {}
        ).get(
            "content", ""
        ).strip()

        if not answer:
            raise ValueError(
                "The AI returned an empty response."
            )

        # Successful response
        return jsonify({
            "success": True,
            "answer": answer,
            "language": selected_language
        })

    except requests.exceptions.Timeout:

        app.logger.exception(
            "PlantCare Ollama chatbot request timed out."
        )

        return jsonify({
            "error": "The AI is taking too long to respond. Please try again."
        }), 504

    except requests.exceptions.ConnectionError:

        app.logger.exception(
            "Unable to connect to the local Ollama service."
        )

        return jsonify({
            "error": "Ollama is not running. Please start Ollama and try again."
        }), 503

    except requests.exceptions.RequestException:

        app.logger.exception(
            "PlantCare Ollama chatbot request failed."
        )

        return jsonify({
            "error": "The local AI service is temporarily unavailable."
        }), 503

    except Exception:

        app.logger.exception(
            "Unexpected PlantCare chatbot error."
        )

        return jsonify({
            "error": "Unable to generate an answer. Please try again."
        }), 500

# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )






