from flask import Flask, request, render_template, jsonify
import json
import os
from werkzeug.utils import secure_filename
from your_resume_parser_module import parse_resume  # Import your parse_resume function

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max

# Ensure upload folder exists
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# Replace this with your actual Mistral API key or fetch securely
MISTRAL_API_KEY = "your_actual_mistral_api_key_here"


@app.route('/')
def index():
    # Render simple upload form
    return render_template('upload.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    if 'resume' not in request.files:
        return "No file part", 400
    file = request.files['resume']
    if file.filename == '':
        return "No selected file", 400
    if file and file.filename.lower().endswith('.pdf'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # Call your parse_resume function here
        parsed_data = parse_resume(filepath, MISTRAL_API_KEY)

        # Remove uploaded file after parsing if you want
        os.remove(filepath)

        # Render results page
        return render_template('result.html', parsed=json.dumps(parsed_data, indent=2))

    else:
        return "Invalid file type. Only PDFs are allowed.", 400


if __name__ == '__main__':
    app.run(debug=True)
