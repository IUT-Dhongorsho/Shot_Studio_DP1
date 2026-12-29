"""Print the OpenAPI schema. The client's types are generated from it."""

import json

from app.main import app

print(json.dumps(app.openapi(), indent=2))
