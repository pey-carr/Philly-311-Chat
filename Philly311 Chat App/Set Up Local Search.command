#!/bin/zsh
cd -- "${0:A:h}" || exit 1
set -e
export SSL_CERT_FILE=/etc/ssl/cert.pem
export REQUESTS_CA_BUNDLE=/etc/ssl/cert.pem
export PIP_CERT=/etc/ssl/cert.pem
if [[ ! -x .venv/bin/python ]]; then
  if [[ -x /Library/Frameworks/Python.framework/Versions/3.13/bin/python3.13 ]]; then
    /Library/Frameworks/Python.framework/Versions/3.13/bin/python3.13 -m venv .venv
  else
    python3 -m venv .venv
  fi
fi
.venv/bin/python -m pip install --only-binary=:all: -r requirements-local-search.txt
.venv/bin/python scripts/setup_local_search.py
echo "Setup finished. Open Start Philly 311 Chat.command to start the chatbot."
read -r "reply?Press Return to close."
