"""Export the exact contract served by FastAPI."""

import json
from pathlib import Path

from .main import app

root = Path(__file__).resolve().parents[2] / "document"


def write():
    schema = app.openapi()
    (root / "openapi.json").write_text(
        json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )
    lines = [
        "# Endpoint index",
        "",
        "See [the integration guide](api.md) for roles and examples and [OpenAPI](openapi.json) for field constraints, bodies, headers and error responses.",
        "",
        "## API servers",
        "",
        *[f"- `{server['url']}` — {server['description']}" for server in schema["servers"]],
        "",
        "Use each route below as written. See the [complete hostname and DNS list](domains.md).",
        "",
        "## Routes",
        "",
        "| HTTP | Route | Input | Success | Session |",
        "|---|---|---|---|---|",
    ]

    def name(schema):
        if "$ref" in schema:
            return schema["$ref"].split("/")[-1]
        if "anyOf" in schema:
            return " or ".join(name(i) for i in schema["anyOf"])
        if "items" in schema:
            return name(schema["items"]) + "[]"
        return schema.get("type", "–")

    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            body = (
                operation.get("requestBody", {})
                .get("content", {})
                .get("application/json", {})
                .get("schema", {})
            )
            code, result = next(
                (k, v) for k, v in operation["responses"].items() if k.startswith("2")
            )
            output = next(iter(result.get("content", {}).values()), {}).get("schema", {})
            inputs = [name(body)] if body else []
            inputs.extend(p["name"] for p in operation.get("parameters", []) if p["in"] != "path")
            lines.append(
                f"| {method.upper()} | `{path}` | {', '.join(inputs) or '–'} | {code} {name(output)} | {'Staff' if operation.get('security') else 'Public'} |"
            )
    (root / "endpoints.md").write_text("\n".join(lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    write()
