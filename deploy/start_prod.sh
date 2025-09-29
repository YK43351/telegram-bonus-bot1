#!/bin/bash
# Build and start the bonus bot using docker-compose.

set -euo pipefail

# Use the .env file for environment variables
docker-compose --env-file .env up --build -d