"""A stand-in for an email service. It sends nothing."""

import json
import sys

reply = json.load(sys.stdin)["state"]["reply"]
json.dump({"outcome": f"sent: {reply}"}, sys.stdout)
