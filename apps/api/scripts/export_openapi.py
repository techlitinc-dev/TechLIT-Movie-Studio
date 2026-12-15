from pathlib import Path

from fastapi.testclient import TestClient

from techlit_api.main import app


def main() -> None:
    response = TestClient(app).get("/openapi.json")
    response.raise_for_status()
    output = Path(__file__).resolve().parents[3] / "packages/contracts/openapi.json"
    output.write_text(response.text + "\n", encoding="utf-8")
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
