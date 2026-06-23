import subprocess
import sys
import time
import os

RETRY_START = 5
RETRY_MAX   = 60

def main():
    retry_delay = RETRY_START
    attempt     = 0

    while True:
        attempt += 1
        print(f"\n{'='*50}")
        print(f"🔄 Starting SMASH BOT (attempt #{attempt})...")
        print(f"{'='*50}\n", flush=True)

        start = time.time()
        result = subprocess.run(
            [sys.executable, "-u", "main.py"],
            env=os.environ.copy()
        )
        uptime = time.time() - start

        if result.returncode == 0:
            print("\n✅ Bot exited cleanly — not restarting.", flush=True)
            break

        print(f"\n⚠️  Bot crashed (exit code {result.returncode}, uptime {uptime:.0f}s).", flush=True)

        # If it ran for more than 30s reset backoff — it was "healthy"
        if uptime > 30:
            retry_delay = RETRY_START

        print(f"⏳ Restarting in {retry_delay}s...\n", flush=True)
        time.sleep(retry_delay)
        retry_delay = min(retry_delay * 2, RETRY_MAX)

if __name__ == "__main__":
    main()
