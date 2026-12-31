set -eu
unset RECALL_MCP RECALL_REST
export RECALL_DB=$(mktemp)
python app.py &
pid=$!
trap 'kill "$pid"' EXIT
sleep 1
kill -0 "$pid"
node walkthrough.cjs
node smoke.cjs
