# Smart Disk Scheduler

## Run on Ubuntu
    sudo apt update && sudo apt install -y python3 python3-venv python3-pip unzip
    unzip smart_disk_scheduler.zip
    cd smart_disk_scheduler
    bash run.sh
Open http://localhost:8501. Stop with Ctrl+C.
Tests: `source .venv/bin/activate && python -m pytest`

## How it works
- LOOK serves the nearest request ahead, then reverses.
- C-LOOK serves ahead, then jumps to the farthest request behind (jump is counted).
- Adaptive: at the end of each sweep, replays the last N arrived requests with both
  algorithms and uses the one with the lower score. It never looks at future requests.
- Score = (1-w) * seek/max_seek + w * std/max_std (lower is better).
- Wait = service time - arrival time, in cylinder-movement units.

## Limitations
- Seek time only (no rotational latency or transfer time).
- The next target is chosen after each service, not while the head is moving.
- When all requests arrive together, LOOK is never worse than C-LOOK.
- Meant for HDDs; SSDs have no moving head.
