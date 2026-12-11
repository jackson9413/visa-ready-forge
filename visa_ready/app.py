"""Flask app for visa-ready-forge."""

import os

from flask import Flask, jsonify, request, send_from_directory

from .engine import PROFILE_LABELS, PROFILES, analyse
from .exports import to_csv, to_ics, to_json, to_markdown
from .samples import _samples, sample_by_id
from .storage import delete_run, get_run, list_runs, save_run, update_run

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "static")

app = Flask(__name__, static_folder=None)


def _payload():
    data = request.get_json(silent=True) or {}
    brief = data.get("brief") or ""
    profile = data.get("profile") or "general"
    if profile not in PROFILES:
        profile = "general"
    return brief, profile


@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(STATIC_DIR, filename)


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    brief, profile = _payload()
    if not brief.strip():
        return jsonify({"error": "A brief is required."}), 400
    result = analyse(brief, profile=profile)
    return jsonify(result)


@app.route("/api/samples", methods=["GET"])
def api_samples():
    return jsonify({"samples": [{
        "id": s["id"],
        "title": s["title"],
        "summary": s["summary"],
        "profile": s["profile"],
    } for s in _samples()]})


@app.route("/api/samples/<sample_id>", methods=["GET"])
def api_sample(sample_id):
    sample = sample_by_id(sample_id)
    if not sample:
        return jsonify({"error": "No such sample."}), 404
    return jsonify(sample)


@app.route("/api/profiles", methods=["GET"])
def api_profiles():
    return jsonify({"profiles": [{"id": k, "label": v, "weights": PROFILES[k]}
                                 for k, v in PROFILE_LABELS.items()]})


@app.route("/api/export/<fmt>", methods=["POST"])
def api_export(fmt):
    brief, profile = _payload()
    if not brief.strip():
        return jsonify({"error": "A brief is required."}), 400
    result = analyse(brief, profile=profile)
    if fmt == "json":
        body = to_json(result)
        mimetype = "application/json"
    elif fmt == "markdown":
        body = to_markdown(result)
        mimetype = "text/markdown"
    elif fmt == "csv":
        body = to_csv(result)
        mimetype = "text/csv"
    elif fmt == "ics":
        body = to_ics(result)
        mimetype = "text/calendar"
    else:
        return jsonify({"error": "Unknown export format."}), 404
    return app.response_class(body, mimetype=mimetype)


@app.route("/api/runs", methods=["GET"])
def api_runs():
    return jsonify({"runs": list_runs()})


@app.route("/api/runs", methods=["POST"])
def api_save_run():
    brief, profile = _payload()
    if not brief.strip():
        return jsonify({"error": "A brief is required."}), 400
    result = analyse(brief, profile=profile)
    data = request.get_json(silent=True) or {}
    run_id = save_run(result, brief, title=data.get("title"),
                      destination=data.get("destination"),
                      rating=data.get("rating"), notes=data.get("notes"),
                      profile=profile)
    return jsonify({"id": run_id, "saved": True})


@app.route("/api/runs/<int:run_id>", methods=["GET"])
def api_get_run(run_id):
    run = get_run(run_id)
    if not run:
        return jsonify({"error": "No such run."}), 404
    return jsonify(run)


@app.route("/api/runs/<int:run_id>", methods=["PATCH"])
def api_update_run(run_id):
    data = request.get_json(silent=True) or {}
    rating = data.get("rating")
    if rating is not None:
        try:
            rating = int(rating)
        except (TypeError, ValueError):
            rating = None
    run = update_run(run_id, rating=rating, notes=data.get("notes"))
    if not run:
        return jsonify({"error": "No such run."}), 404
    return jsonify(run)


@app.route("/api/runs/<int:run_id>", methods=["DELETE"])
def api_delete_run(run_id):
    delete_run(run_id)
    return jsonify({"deleted": True})


@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({"status": "ok"})


def main():
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5003")),
            debug=False)


if __name__ == "__main__":
    main()
