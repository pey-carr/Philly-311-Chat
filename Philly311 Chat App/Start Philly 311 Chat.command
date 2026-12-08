#!/bin/zsh
cd -- "${0:A:h}" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Please install Python 3.10 or newer from python.org, then open this file again."
  read -r "reply?Press Return to close."
  exit 1
fi
echo "Opening Philly 311 Chat at http://localhost:3110"
echo "Keep this window open while you use the app. Press Control-C to stop."
if [[ -x .venv/bin/python ]]; then
  .venv/bin/python server.py --open-browser
else
  python3 server.py --open-browser
fi
read -r "reply?Press Return to close."
