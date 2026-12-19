"""Look up the rules for a product. A product that is not in the file gets an empty list."""

import json
import sys

payload = json.load(sys.stdin)
rules = json.loads(payload["assets"]["rules"])
json.dump({"rules": rules.get(payload["state"]["product"], [])}, sys.stdout)
