from flask import Flask, request, jsonify
from faster_whisper import WhisperModel
import tempfile
import os
import threading

app = Flask(__name__)

model = None
model_loading = True

def load_model():
    global model, model_loading
    try:
        model = WhisperModel("medium", device="cuda", compute_type="float16")
        print("✅ Using GPU")
    except Exception:
        model = WhisperModel("medium", device="cpu", compute_type="int8")
        print("⚠️ Using CPU")
    model_loading = False
    print("✅ Model ready")

threading.Thread(target=load_model, daemon=True).start()

# ---------------------------------------
# 1. EXISTING ENDPOINT (binary upload)
# ---------------------------------------
@app.route("/transcribe", methods=["POST"])
def transcribe():
    if model_loading:
        return jsonify({"error": "Model is still loading, please retry shortly"}), 503
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")

    try:
        file.save(tmp.name)

        segments, _ = model.transcribe(
            tmp.name,
            word_timestamps=True  # 🔥 important
        )

        result = []
        for segment in segments:
            result.append({
                "start": segment.start,
                "end": segment.end,
                "text": segment.text,
                "words": [
                    {
                        "word": w.word,
                        "start": w.start,
                        "end": w.end
                    } for w in segment.words
                ]
            })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        os.unlink(tmp.name)

    return jsonify(result)

# ---------------------------------------
# 2. NEW ENDPOINT (path-based)
# ---------------------------------------
@app.route("/transcribe-path", methods=["POST"])
def transcribe_path():
    if model_loading:
        return jsonify({"error": "Model is still loading, please retry shortly"}), 503
    data = request.json

    if not data or "path" not in data:
        return jsonify({"error": "No path provided"}), 400

    filepath = data["path"]

    if not os.path.exists(filepath):
        return jsonify({"error": "File not found"}), 404

    try:
        segments, _ = model.transcribe(
            filepath,
            word_timestamps=True  # 🔥 critical for highlighting
        )

        result = []
        for segment in segments:
            result.append({
                "start": segment.start,
                "end": segment.end,
                "text": segment.text,
                "words": [
                    {
                        "word": w.word,
                        "start": w.start,
                        "end": w.end
                    } for w in segment.words
                ]
            })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify(result)

# ---------------------------------------
# 3. HEALTH CHECK (optional but useful)
# ---------------------------------------
@app.route("/", methods=["GET"])
def home():
    if model_loading:
        return jsonify({"status": "loading"}), 503
    return jsonify({"status": "ready"})

# ---------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
