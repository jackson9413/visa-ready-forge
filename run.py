#!/usr/bin/env python3
"""Run the visa-ready-forge web app."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from visa_ready.app import app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5003"))
    print("visa-ready-forge running at http://127.0.0.1:%d" % port)
    app.run(host="127.0.0.1", port=port, debug=False)
