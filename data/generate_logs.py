import random
from datetime import datetime, timedelta
import argparse
import json
from pathlib import Path

TESTS = ["skyrace_benchmark", "forest_flyby", "city_stress"]
BUILDS = ["2026.12.1", "2026.12.2", "2026.12.3", "2026.12.4"]
DRIVERS = ["5.60.12", "5.61.02", "5.61.09"]
GPUS = {"GX-3000": 6, "GX-5000": 12, "GX-7000": 24}   # name -> memory in GB

BAD_DRIVER = "5.61.09"      # pattern: shader timeouts happen here
BROKEN_BUILD = "2026.12.4"  # pattern: missing assets happen here


def make_run_meta(run_id, rng) -> dict:
    '''
    Function to pick the test, driver and GPU for one run
    '''
    return {"run_id": run_id,
            "test": rng.choice(TESTS),
            "build": rng.choice(BUILDS),
            "driver": rng.choice(DRIVERS),
            "gpu": rng.choice(list(GPUS))} # return one key

def fill_template(template, rng) -> str:
    '''
    Replace { } in a message with random realistic values 
    '''
    return template.format(
        ms=rng.randint(1000, 9000),
        hex=f"0x{rng.randrange(16**4):04x}", #0x7f3a
        mb=rng.choice([256, 512, 1024, 2048]),
        fps=round(rng.uniform(25, 60), 1), #41.7
        path=f"assets/level{rng.randint(1,9)}/tex_{rng.randint(100, 999)}.dds",
        n=rng.randint(1,9)) #level

FAILURE_TYPES = {
    "gpu_oom": {
        "level": "ERROR", "component": "memory",
        "templates": ["Out of video memory: failed to allocate {mb} MB",
                      "GPU allocation of {mb} MB failed (OOM)"],
    },
    "shader_timeout": {
        "level": "ERROR", "component": "shader",
        "templates": ["Shader compile timeout after {ms} ms (pipeline {hex})",
                      "Pipeline {hex} compilation exceeded {ms} ms limit"],
    },

    "driver_crash": {
        "level": "ERROR", "component": "driver",
        "templates": ["Device removed: driver stopped responding",
                      "GPU driver crash detected (code {hex})"]
    },

    "missing_asset": {
            "level": "ERROR", "component": "asset",
            "templates": ["Asset not found: {path}",
                          "Failed to open {path}"]
    },

    "harness_hang": {
            "level": "ERROR", "component": "harness",
            "templates": ["Test harness timed out after {ms} ms without response",
                          "No heartbeat from game process for {ms} ms"]
    },

    "fps_regression": {
                "level": "ERROR", "component": "harness",
                "templates": ["Benchmark result {fps} fps is below baseline 60.0 fps"]
        }
}

NORMAL_MESSAGES = [
    ("INFO", "loader", "Loading level {n}"),
    ("INFO", "loader", "Loaded {mb} textures in {ms} ms"),
    ("INFO", "render", "Frame batch done, avg {fps} fps"),
    ("INFO", "audio", "Audio device initialised"),
    ("WARN", "render", "Frame time spike: {fps} ms"),
]

def failure_probability(failure_id, meta)-> float:
    '''
    Probiblitiy that this failure happen in this run
    '''
    if failure_id == "gpu_oom":
        if GPUS[meta["gpu"]] <=6:
            return 0.6
        return 0.05
    if failure_id == "shader_timeout":
        if meta["driver"] == BAD_DRIVER:
            return 0.4
        return 0.08
    if failure_id == "missing_asset":
        if meta["build"] == BROKEN_BUILD:
            return 0.5
        return 0.06
    return 0.03

def choose_failures(meta, rng) -> list[str]:
    '''
    Probility of every failure type -> return ones that happen 
    '''
    chosen =[]
    for failure_id in FAILURE_TYPES:
        if rng.random() < failure_probability(failure_id, meta):
            chosen.append(failure_id)
    return chosen[:3]

def format_line(ts, level, component, message) -> str:
    return f"{ts.isoformat(timespec='milliseconds')} {level:<5} [{component}] {message}"

def generate_run(run_id, rng) -> tuple[list[str], list[str]]:
    '''
    Build all lines of one log file, plus the list of failures injected
    '''
    meta = make_run_meta(run_id,rng)
    failures = choose_failures(meta, rng)

    header = "# " + " ".join(f"{key}={value}" for key, value in meta.items())
    lines = [header]

    n_lines = rng.randint(50, 200)
    positions = rng.sample(range(n_lines), len(failures))
    failure_at = dict(zip(positions, failures))

    ts = datetime(2026, 12, 10, 14, 0) + timedelta(minutes=rng.randint(0, 7 * 24 * 60))
    for i in range(n_lines):
        ts += timedelta(milliseconds=rng.randint(50, 3000))
        if i in failure_at:
            info = FAILURE_TYPES[failure_at[i]]
            template = rng.choice(info["templates"])
            lines.append(format_line(ts, info["level"], info["component"], fill_template (template, rng)))
        else:
            level, component, template = rng.choices(NORMAL_MESSAGES, weights=[5, 5, 5, 1, 1])[0]
            lines.append(format_line(ts, level, component, fill_template(template,rng)))
    return lines, failures

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic test_run logs")
    parser.add_argument("--out", type=Path, default=Path("data/sample_logs"))
    parser.add_argument("--runs", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)

    ground_truth = {}

    for i in range(1, args.runs + 1):
        run_id = f"run_{i:04d}"
        lines, failures = generate_run(run_id, rng)
        (args.out / f"{run_id}.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
        ground_truth[run_id] = failures 

    with open(args.out / "ground_truth.json", "w", encoding="utf-8") as f:
        json.dump(ground_truth, f, indent=2)
    print(F"Wrote {args.runs} runs to {args.out}")

if __name__ == "__main__":
    main()





    