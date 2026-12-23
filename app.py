import os
import re
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY not found. Add it to your .env file.")

client = Groq(api_key=api_key)
MODEL = "openai/gpt-oss-20b"

app = Flask(__name__)

def hard_clean(text: str) -> str:
    """Guaranteed removal of slashes, dashes, hyphens, arrows, and markdown artifacts."""
    # Replace arrows with spaces
    text = re.sub(r"(->|<-|<->|=>|<=|→|←|↔|⇒|⇐)", " ", text)
    # Replace em-dashes, en-dashes, hyphens, and forward/back slashes with spaces
    text = re.sub(r"[—–\-/\\]", " ", text)
    # Strip common AI markdown artifacts (*, #, `, ~)
    text = re.sub(r"[*#`~]+", "", text)
    # Collapse extra spaces while keeping line breaks
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return text.strip()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/clean", methods=["POST"])
def clean():
    data = request.get_json() or {}
    raw_text = data.get("text", "").strip()
    if not raw_text:
        return jsonify({"error": "Please enter some text to clean."}), 400

    try:
        completion = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a text cleaner. Rewrite the user's text so it reads smoothly and naturally "
                        "while preserving its exact meaning. Remove all forward slashes (/), backslashes (\\), "
                        "hyphens (-), en-dashes (–), em-dashes (—), arrows (->, =>, →, ←, ↔), and markdown "
                        "formatting (**, *, #, `). "
                        "When a symbol connects ideas, replace it with the appropriate word or punctuation "
                        "instead of just deleting it—for example: replace '/' with 'and' or 'or' "
                        "(e.g., 'input/output' -> 'input and output'), replace arrows with 'into', 'to', "
                        "or 'leads to', replace numeric/date dashes with 'to' (e.g., '2025–2026' -> '2025 to 2026'), "
                        "replace em-dashes with commas or periods, and turn hyphenated compounds into smooth "
                        "spaces. Return only the cleaned text with no intro or explanation."
                    ),
                },
                {"role": "user", "content": raw_text},
            ],
        )
        ai_text = completion.choices[0].message.content or ""
        final_text = hard_clean(ai_text)
        return jsonify({"cleaned": final_text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)