"""Health check script for activia-trace."""
import json
import urllib.request


def main():
    try:
        resp = urllib.request.urlopen("http://localhost:8000/health")
        data = json.loads(resp.read())
        print(f"Status: {resp.status}")
        print(f"Response: {json.dumps(data, indent=2)}")
    except Exception as e:
        print("ERROR: No se puede conectar a http://localhost:8000/health")
        print("Asegurate de que la API este corriendo (start-dev.bat)")
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
