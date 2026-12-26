"""Print the API schema, from which the frontend generates its types."""

import json

from twiggy.main import app

print(json.dumps(app.openapi()))
