import os
from flask import Flask, request, jsonify, send_from_directory
from PIL import Image
from dotenv import load_dotenv
import google.generativeai as genai
from werkzeug.utils import secure_filename

# Load environment variables
load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise Exception("Google API key not found. Set it in your environment variables")

genai.configure(api_key=GOOGLE_API_KEY)

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_unique_filename(directory, filename):
    base, ext = os.path.splitext(filename)
    counter = 1
    while os.path.exists(os.path.join(directory, filename)):
        filename = f"{base}({counter}){ext}"
        counter += 1
    return filename

@app.route('/')
def home():
    return jsonify({"message": "Welcome to NutriSync Backend (Gemini-Only)!"})

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'image' not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    image = request.files['image']
    if image.filename == '':
        return jsonify({"error": "No selected file"}), 400
    if not allowed_file(image.filename):
        return jsonify({"error": "Invalid file format"}), 400

    try:
        filename = secure_filename(image.filename)
        filename = get_unique_filename(app.config['UPLOAD_FOLDER'], filename)
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image.save(image_path)

        image_data = [{
            "mime_type": "image/jpeg",
            "data": open(image_path, "rb").read()
        }]

        prompt = (
            "Identify the food in the image and give estimated nutritional info: "
            "Calories, Protein (g), Carbs (g), Fats (g), Fiber (g), and Sugars (g). "
            "Also add a short healthy dietary suggestion. Keep it simple."
        )

        model = genai.GenerativeModel("gemini-1.5-flash-latest")
        response = model.generate_content([image_data[0], prompt])

        return jsonify({
            "nutritional_info": response.text,
            "image_url": f"/uploads/{filename}"
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/uploads/<filename>')
def serve_uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/ping')
def ping():
    return jsonify({"message": "pong"})

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 5000)))
