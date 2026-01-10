#!/bin/bash
# Run SlimView in Docker for local development/testing
set -e
cd "$(dirname "$0")"

# Generate dev data if missing
if [ ! -f "dev/digikam4.db" ]; then
    echo "Dev data not found, generating..."

    # Create venv if needed (for Pillow)
    if [ ! -d "venv" ]; then
        python3 -m venv venv
    fi
    ./venv/bin/pip install -q pillow
    ./venv/bin/python scripts/generate_dev_data.py

    # Create tokens file
    mkdir -p dev
    echo '{"tokens": {"dev-token-12345": {"name": "Developer", "created": "2024-01-01"}}}' > dev/tokens.json
fi

docker compose up --build "$@"
