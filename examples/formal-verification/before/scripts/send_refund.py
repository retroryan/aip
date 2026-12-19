"""A stand-in for a payment service. It sends nothing."""

import json
import sys

product = json.load(sys.stdin)["state"]["product"]
json.dump({"outcome": f"refund sent for {product}"}, sys.stdout)
