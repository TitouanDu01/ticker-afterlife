#!/usr/bin/env bash
# Run the Wayback backfills one after the other (never in parallel: archive.org rate-limits
# the IP). http.py gives up on a 429 instead of sleeping, so each pass skips what was
# rate-limited; wait 30 minutes and run another pass until a pass has no RateLimited skip.
cd "$(dirname "$0")/.."
for job in "scripts/backfill_change_pages.py" "scripts/backfill_nasdaq_com.py --part fetch"; do
  for pass in $(seq 1 40); do
    log="data/raw/wayback_queue.log"
    echo "== $(date -u +%FT%TZ) $job pass $pass" >> "$log"
    python -u $job > data/raw/wayback_pass.log 2>&1
    cat data/raw/wayback_pass.log >> "$log"
    if ! grep -q "RateLimited" data/raw/wayback_pass.log; then break; fi
    sleep 1800
  done
done
python -u scripts/backfill_nasdaq_com.py --part compile >> data/raw/wayback_queue.log 2>&1
echo "== queue done" >> data/raw/wayback_queue.log
