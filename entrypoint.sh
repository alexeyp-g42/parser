#!/bin/bash
set -e

HOST_UID=${HOST_UID:-999}
HOST_GID=${HOST_GID:-999}

exec gosu "$HOST_GID":"$HOST_UID" "$@"