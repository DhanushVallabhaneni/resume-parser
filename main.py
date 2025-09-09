import os
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse
import fitz
import json
import shutil
import os
from mistralai.client import MistralClient

# Use environment variable for API key
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "XiEdhMIXLRViQ1JxmwtAHXdyr0oYVTZh")


app = FastAPI()

# ------------------ Resume Parsing Functions ------------------ #

def extract_text_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    return "\n".join(page.get_text() for page in doc)


def format_resume_prompt(text):
    if len(text) > 2000:
        text = text[:2000] + "\n...[truncated]"
    return f"""
You are a JSON resume parser.

Extract:
- Full Name
- Email
- Phone Number
- Skills (array)
- Education (degree, institution, score, year)
- Experience (role, organization, description)

Only output valid JSON.

Resume:
{text}
"""


def ask_mistral(prompt):
    client = MistralClient(api_key=MISTRAL_API_KEY)
    messages = [{"role": "user", "content": prompt}]
    response = client.chat(
        model="mistral-large-latest",
        messages=messages,
        response_format={"type": "json_object"}
    )
    return response.choices[0].message.content


# ------------------ Routes ------------------ #

@app.get("/", response_class=HTMLResponse)
async def upload_form():
    return """
    <html>
        <head>
            <title>Resume Parser</title>
            <style>
                :root {
                    --primary: #4361ee;
                    --primary-dark: #3a56d4;
                    --secondary: #7209b7;
                    --light: #f8f9fa;
                    --dark: #212529;
                    --success: #4cc9f0;
                    --border-radius: 12px;
                    --box-shadow: 0 10px 25px rgba(0,0,0,0.1);
                    --transition: all 0.3s ease;
                }
                
                * {
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }
                
                body {
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                    min-height: 100vh;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    padding: 20px;
                    color: var(--dark);
                }
                
                .container {
                    background: white;
                    border-radius: var(--border-radius);
                    box-shadow: var(--box-shadow);
                    width: 100%;
                    max-width: 600px;
                    padding: 40px;
                    text-align: center;
                }
                
                h2 {
                    color: var(--primary);
                    margin-bottom: 20px;
                    font-weight: 600;
                }
                
                p {
                    color: #666;
                    margin-bottom: 25px;
                    line-height: 1.6;
                }
                
                .upload-form {
                    display: flex;
                    flex-direction: column;
                    gap: 20px;
                }
                
                .file-input-wrapper {
                    position: relative;
                    overflow: hidden;
                    display: inline-block;
                    cursor: pointer;
                }
                
                .file-input-wrapper input[type=file] {
                    position: absolute;
                    left: 0;
                    top: 0;
                    opacity: 0;
                    cursor: pointer;
                    width: 100%;
                    height: 100%;
                }
                
                .file-input-button {
                    display: inline-block;
                    padding: 12px 24px;
                    background: var(--light);
                    color: var(--dark);
                    border-radius: var(--border-radius);
                    border: 2px dashed #ccc;
                    transition: var(--transition);
                    cursor: pointer;
                }
                
                .file-input-wrapper:hover .file-input-button {
                    border-color: var(--primary);
                    background: rgba(67, 97, 238, 0.05);
                }
                
                .submit-button {
                    background: var(--primary);
                    color: white;
                    border: none;
                    padding: 14px 28px;
                    border-radius: var(--border-radius);
                    font-size: 16px;
                    font-weight: 600;
                    cursor: pointer;
                    transition: var(--transition);
                    box-shadow: 0 4px 14px rgba(67, 97, 238, 0.4);
                }
                
                .submit-button:hover {
                    background: var(--primary-dark);
                    transform: translateY(-2px);
                }
                
                .filename-display {
                    margin-top: 10px;
                    font-size: 14px;
                    color: #666;
                }
                
                /* Results page styles */
                .results-container {
                    width: 100%;
                    max-width: 800px;
                }
                
                .json-container {
                    background: #2d3748;
                    color: #e2e8f0;
                    padding: 20px;
                    border-radius: var(--border-radius);
                    text-align: left;
                    overflow-x: auto;
                    margin: 20px 0;
                    max-height: 60vh;
                    overflow-y: auto;
                }
                
                .back-button {
                    display: inline-block;
                    margin-top: 20px;
                    padding: 10px 20px;
                    background: var(--light);
                    color: var(--dark);
                    text-decoration: none;
                    border-radius: var(--border-radius);
                    transition: var(--transition);
                }
                
                .back-button:hover {
                    background: #e9ecef;
                }
                
                .success-badge {
                    display: inline-flex;
                    align-items: center;
                    background: rgba(76, 201, 240, 0.1);
                    color: var(--success);
                    padding: 8px 16px;
                    border-radius: 30px;
                    margin-bottom: 20px;
                    font-weight: 500;
                }
                
                .success-badge:before {
                    content: "✓";
                    margin-right: 8px;
                    font-weight: bold;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <h2>Upload Resume (PDF)</h2>
                <p>Upload your resume in PDF format to extract key information</p>
                
                <form class="upload-form" action="/parse-resume" method="post" enctype="multipart/form-data">
                    <div class="file-input-wrapper">
                        <div class="file-input-button">
                            <span>Choose PDF file</span>
                            <input type="file" name="file" accept="application/pdf" required onchange="updateFilename(this)">
                        </div>
                    </div>
                    <div class="filename-display" id="filename">No file chosen</div>
                    
                    <button type="submit" class="submit-button">Upload & Parse Resume</button>
                </form>
            </div>
            
            <script>
                function updateFilename(input) {
                    const filenameDisplay = document.getElementById('filename');
                    if (input.files.length > 0) {
                        filenameDisplay.textContent = input.files[0].name;
                    } else {
                        filenameDisplay.textContent = 'No file chosen';
                    }
                }
            </script>
        </body>
    </html>
    """


@app.post("/parse-resume")
async def parse_resume(file: UploadFile = File(...)):
    try:
        # Save PDF temporarily
        file_location = f"temp_{file.filename}"
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Extract + parse
        text = extract_text_from_pdf(file_location)
        prompt = format_resume_prompt(text)
        result = ask_mistral(prompt)
        parsed = json.loads(result.strip())

        os.remove(file_location)

        # Return result in HTML
        return HTMLResponse(f"""
        <html>
            <head>
                <title>Parsed Resume</title>
                <style>
                    :root {{
                        --primary: #4361ee;
                        --primary-dark: #3a56d4;
                        --secondary: #7209b7;
                        --light: #f8f9fa;
                        --dark: #212529;
                        --success: #4cc9f0;
                        --border-radius: 12px;
                        --box-shadow: 0 10px 25px rgba(0,0,0,0.1);
                    }}
                    
                    * {{
                        margin: 0;
                        padding: 0;
                        box-sizing: border-box;
                    }}
                    
                    body {{
                        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                        min-height: 100vh;
                        padding: 40px 20px;
                        color: var(--dark);
                        display: flex;
                        justify-content: center;
                        align-items: flex-start;
                    }}
                    
                    .results-container {{
                        background: white;
                        border-radius: var(--border-radius);
                        box-shadow: var(--box-shadow);
                        width: 100%;
                        max-width: 900px;
                        padding: 40px;
                    }}
                    
                    h2 {{
                        color: var(--primary);
                        margin-bottom: 15px;
                        font-weight: 600;
                    }}
                    
                    .success-badge {{
                        display: inline-flex;
                        align-items: center;
                        background: rgba(76, 201, 240, 0.1);
                        color: var(--success);
                        padding: 8px 16px;
                        border-radius: 30px;
                        margin-bottom: 20px;
                        font-weight: 500;
                    }}
                    
                    .success-badge:before {{
                        content: "✓";
                        margin-right: 8px;
                        font-weight: bold;
                    }}
                    
                    .json-container {{
                        background: #2d3748;
                        color: #e2e8f0;
                        padding: 20px;
                        border-radius: var(--border-radius);
                        text-align: left;
                        overflow-x: auto;
                        margin: 20px 0;
                        max-height: 60vh;
                        overflow-y: auto;
                        font-family: 'Fira Code', monospace;
                    }}
                    
                    .json-key {{
                        color: #63b3ed;
                    }}
                    
                    .json-string {{
                        color: #68d391;
                    }}
                    
                    .json-number {{
                        color: #f6ad55;
                    }}
                    
                    .json-boolean {{
                        color: #f6ad55;
                    }}
                    
                    .back-button {{
                        display: inline-block;
                        margin-top: 20px;
                        padding: 12px 24px;
                        background: var(--primary);
                        color: white;
                        text-decoration: none;
                        border-radius: var(--border-radius);
                        transition: all 0.3s ease;
                        font-weight: 500;
                    }}
                    
                    .back-button:hover {{
                        background: var(--primary-dark);
                        transform: translateY(-2px);
                    }}
                </style>
            </head>
            <body>
                <div class="results-container">
                    <div class="success-badge">Resume parsed successfully</div>
                    <h2>Parsed Resume Data</h2>
                    
                    <div class="json-container">
                        <pre>{json.dumps(parsed, indent=2)}</pre>
                    </div>
                    
                    <a href="/" class="back-button">⬅ Upload another resume</a>
                </div>
            </body>
        </html>
        """)
    except Exception as e:
        return HTMLResponse(f"""
        <html>
            <head>
                <title>Error</title>
                <style>
                    body {{
                        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                        background: linear-gradient(135deg, #ffe5e5 0%, #ffcccc 100%);
                        min-height: 100vh;
                        display: flex;
                        justify-content: center;
                        align-items: center;
                        padding: 20px;
                    }}
                    
                    .error-container {{
                        background: white;
                        border-radius: 12px;
                        box-shadow: 0 10px 25px rgba(0,0,0,0.1);
                        padding: 40px;
                        text-align: center;
                        max-width: 600px;
                    }}
                    
                    h2 {{
                        color: #e53e3e;
                        margin-bottom: 20px;
                    }}
                    
                    .error-details {{
                        background: #fed7d7;
                        color: #c53030;
                        padding: 15px;
                        border-radius: 8px;
                        margin: 20px 0;
                        text-align: left;
                    }}
                    
                    .back-button {{
                        display: inline-block;
                        padding: 12px 24px;
                        background: #e53e3e;
                        color: white;
                        text-decoration: none;
                        border-radius: 8px;
                        transition: all 0.3s ease;
                    }}
                    
                    .back-button:hover {{
                        background: #c53030;
                    }}
                </style>
            </head>
            <body>
                <div class="error-container">
                    <h2>Error Processing Resume</h2>
                    <p>Something went wrong while processing your resume file.</p>
                    <div class="error-details">
                        <strong>Error details:</strong><br>
                        {str(e)}
                    </div>
                    <a href="/" class="back-button">Try again</a>
                </div>
            </body>
        </html>
        """)