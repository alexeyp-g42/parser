#!/bin/bash
set -e

# Check if first argument is provided
if [ -z "$1" ]; then
    echo "Error: You must provide a filename as the first argument."
    echo "Usage: $0 <filename>"
    exit 1
fi

docker run -it --rm -v ./data:/tmp \
    -e HOST_UID=$(id -u $USER) -e HOST_GID=$(id -g $USER) \
    normalize_contacts:latest python -m src.normalize_contacts /tmp/$1