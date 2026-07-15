import argparse
import json
import os

from flask import Flask, Response, request

from moderation import moderate_text


app = Flask(__name__)

TEXT_REQUIRED_RESPONSE = {"error": "text is required"}


def _json_response(payload, status_code):
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return Response(body, status=status_code, mimetype="application/json")


@app.after_request
def log_request(response):
    if request.path == "/moderate":
        body = response.get_data(as_text=True)
        client_ip = request.remote_addr or "unknown"
        print(
            f"[{request.method} {request.path}] {client_ip} -> {response.status_code} {body}",
            flush=True,
        )
    return response


@app.route("/moderate", methods=["POST"])
def moderate():
    try:
        data = request.get_json(force=True, silent=True)
        text = data.get("text") if isinstance(data, dict) else None

        if not isinstance(text, str) or not text.strip():
            return _json_response(TEXT_REQUIRED_RESPONSE, 400)

        # Test-only hook. It is disabled unless ENABLE_TEST_500=1 is set.
        if os.getenv("ENABLE_TEST_500") == "1" and text == "__error__":
            raise RuntimeError("forced test error")

        result = moderate_text(text)
        return _json_response(result, 200)
    except Exception as exc:
        return _json_response({"error": str(exc)}, 500)


def _default_port():
    try:
        return int(os.getenv("PORT", "8000"))
    except ValueError:
        return 8000


def parse_args():
    parser = argparse.ArgumentParser(description="Servidor de moderacion de contenido")
    parser.add_argument("--port", type=int, default=_default_port())
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    print(f"Servidor escuchando en 0.0.0.0:{args.port}", flush=True)
    app.run(host="0.0.0.0", port=args.port, use_reloader=False)
