#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

if [[ ! -e .env ]]; then
    (umask 077; set -o noclobber; cat .env.example > .env)
    echo "Created .env from the example. Edit your local settings there."
fi

echo "Starting the route planner. First start downloads and imports the regional snapshot."
echo "Follow import progress with: docker compose logs -f overpass"
docker compose up --build --detach --wait
