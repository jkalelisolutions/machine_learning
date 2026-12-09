from pypdf import PdfReader
from pypdf.errors import PdfReadError
from docx import Document
from io import BytesIO
from pathlib import Path
import os, openai, logging
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_file
from werkzeug.exceptions import BadRequest
from flask_cors import CORS
from werkzeug.utils import secure_filename
app = Flask(__name__)
CORS(app)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(Path(__file__).with_name("Document.log"), encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
load_dotenv(Path(__file__).with_name("day30.env"))
client = openai.OpenAI(api_key=os.getenv("OPENAI_API"))


def upload_file(upload):
    if upload is None or not upload.filename:
        raise ValueError("Choose a PDF file to continue.")
    if not upload.filename.lower().endswith(".pdf"):
        raise ValueError("Please upload a PDF file.")

    reader = PdfReader(upload.stream)
    if reader.is_encrypted:
        raise ValueError("This PDF is password-protected. Please upload an unlocked PDF.")

    text = "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if not text:
        raise ValueError("No selectable text was found in this PDF. Scanned PDFs need OCR.")
    return text


def response_text(response):
    if not response.choices:
        return ""
    return (response.choices[0].message.content or "").strip()


def research_topic(topic):
    """Given a topic, research it and return the background information."""
    prompt = """
          You are an assistant that takes on topics and gathers background information based on the topic.
          Research the topic that will be provided. """
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=512,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": topic},
        ],
    )
    text = response_text(response)
    if not text:
        raise ValueError("OpenAI returned an empty response during research.")
    return text


def summarize_topic(research):
    """Condense the topic researched."""
    prompt = """
         You are an assistant that takes on the researched topic and then condenses them into 5 main key points"""
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=512,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": research},
        ],
    )
    text = response_text(response)
    if not text:
        raise ValueError("OpenAI returned an empty response during key-point generation.")
    return text


def provide_summary(key_points):
    """Provide a final summary of the researched topic."""
    prompt = """
         You are an assistant that takes on the researched topic and provides a concise summary.
         Answer and provide a two paragraph explanation on the said topic. It should be professional and brief and straight to the point. Always focus on the said topic
         Answer any questions that may arise from the summary provided.
         The summary should be provided in a docx format """
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=512,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": key_points},
        ],
    )
    text = response_text(response)
    if not text:
        raise ValueError("OpenAI returned an empty response during final summarization.")
    return text


def openai_error_response(error):
    if isinstance(error, openai.RateLimitError):
        logging.warning("OpenAI rate limit reached: %s", error)
        return jsonify({"error": "The AI service is busy. Please try again shortly."}), 429
    if isinstance(error, openai.AuthenticationError):
        logging.error("OpenAI authentication failed: %s", error)
        return jsonify({"error": "The AI service rejected the API key. Check OPENAI_API if it is valid."}), 503
    if isinstance(error, openai.APIConnectionError):
        logging.error("OpenAI connection failed: %s", error)
        return jsonify({"error": "Could not connect to the AI service. Please try again."}), 502

    logging.error("OpenAI API request failed: %s", error)
    return jsonify({"error": "The AI service could not complete the request."}), 502


@app.route("/")
def index():
    return app.send_static_file("document.html")


@app.route("/api/output", methods=["POST"])
def run_pipeline():
    upload = request.files.get("file")
    try:
        document_text = upload_file(upload)
    except (PdfReadError, ValueError) as error:
        return jsonify({"error": str(error)}), 400

    try:
        logging.info("Starting research stage")
        research = research_topic(document_text)
        logging.info("Starting key-points stage")
        key_points = summarize_topic(research)
        logging.info("Starting final-summary stage")
        summary = provide_summary(key_points)
    except openai.APIError as error:
        return openai_error_response(error)
    except ValueError as error:
        return jsonify({"error": str(error)}), 502

    logging.info("Generated PDF summary for %s", secure_filename(upload.filename or "document.pdf"))
    return jsonify({
        "research": research,
        "key_points": key_points,
        "summary": summary,
    })


@app.route("/api/ask", methods=["POST"])
def ask_about_document():
    upload = request.files.get("file")
    question = (request.form.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Enter a question about the document."}), 400

    try:
        document_text = upload_file(upload)
    except (PdfReadError, ValueError) as error:
        return jsonify({"error": str(error)}), 400

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            max_tokens=1024,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Answer the user's question using the supplied document. "
                        "Be helpful and concise. If the document does not contain the answer, say so."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Document:\n{document_text}\n\nQuestion:\n{question}",
                },
            ],
        )
    except openai.APIError as error:
        return openai_error_response(error)

    answer = response_text(response)
    if not answer:
        return jsonify({"error": "The AI service returned an empty answer. Please try again."}), 502
    return jsonify({"answer": answer})


@app.route("/api/download", methods=["POST"])
def download_summary():
    if not request.is_json:
        return jsonify({"error": "Send the summary as JSON to create the download."}), 400
    try:
        data = request.get_json()
    except BadRequest:
        return jsonify({"error": "The download request contains invalid JSON."}), 400
    if not isinstance(data, dict):
        return jsonify({"error": "A summary is required to create the download."}), 400

    summary = data.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        return jsonify({"error": "A non-empty summary is required to create the download."}), 400

    source_name = secure_filename(str(data.get("filename") or "document.pdf"))
    output_name = f"{os.path.splitext(source_name)[0] or 'document'}-summary.docx"
    document = Document()
    document.add_heading("Document Summary", level=1)
    for paragraph in summary.splitlines():
        if paragraph.strip():
            document.add_paragraph(paragraph)

    output = BytesIO()
    document.save(output)
    output.seek(0)
    return send_file(
        output,
        as_attachment=True,
        download_name=output_name,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )

if __name__=="__main__":
    app.run(debug=True)
