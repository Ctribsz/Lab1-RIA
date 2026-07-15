import argparse

import requests


TIMEOUT_SECONDS = 5


def _safe_json(response):
    try:
        payload = response.json()
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def _format_confidence(value):
    if value is None:
        return "N/A"

    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return str(value)


def parse_args():
    parser = argparse.ArgumentParser(description="Cliente de moderacion de contenido")
    parser.add_argument("-host", required=True, help="IP o hostname del provider")
    parser.add_argument("-port", required=True, type=int, help="Puerto del provider")
    parser.add_argument("-text", required=True, help="Texto a moderar")
    return parser.parse_args()


def main():
    args = parse_args()
    url = f"http://{args.host}:{args.port}/moderate"

    try:
        response = requests.post(
            url,
            headers={"Content-Type": "application/json"},
            json={"text": args.text},
            timeout=TIMEOUT_SECONDS,
        )
    except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
        print("Provider no disponible (timeout)")
        return
    except requests.exceptions.RequestException:
        print("Provider no disponible (timeout)")
        return

    payload = _safe_json(response)

    if response.status_code == 200:
        if payload is None:
            print("Error: respuesta invalida del provider")
            return

        verdict = str(payload.get("verdict", "unknown")).upper()
        confidence = _format_confidence(payload.get("confidence"))
        reason = payload.get("reason") or "(sin razon)"
        print(f"Verdict: {verdict} | Confidence: {confidence} | Reason: {reason}")
        return

    if response.status_code == 400:
        message = payload.get("error", "text is required") if payload else "text is required"
        print(f"Error: {message}")
        return

    if response.status_code == 500:
        message = payload.get("error", "error desconocido") if payload else "error desconocido"
        print(f"Error del servidor: {message}")
        return

    print(f"Error: respuesta inesperada del provider (HTTP {response.status_code})")


if __name__ == "__main__":
    main()
