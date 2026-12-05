import argparse
import csv
import math
from pathlib import Path

SAMPLE_RATE = 64_000
FREQUENCY = 1_000
SAMPLES = 1024
DEFAULT_OUTPUT = Path(__file__).resolve().parents[2] / "backend" / "seed_data"


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate repeatable AmpScope AI CSV samples.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--include-single", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    names = ["normal", "saturation_clip", "cutoff_clip", "crossover"]
    if args.include_single:
        names.append("single_channel")

    for scenario in names:
        single = scenario == "single_channel"
        with (args.output / f"{scenario}.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["time_s", "ch1_v"] if single else ["time_s", "ch1_v", "ch2_v"])
            for index in range(SAMPLES):
                time = index / SAMPLE_RATE
                source = math.sin(math.tau * FREQUENCY * time)
                output = 2 * source
                if scenario == "saturation_clip":
                    output = min(output, 1.15)
                elif scenario == "cutoff_clip":
                    output = max(output, -1.15)
                elif scenario == "crossover":
                    output = math.copysign(max(0.0, abs(output) - 0.35), output)
                row = [f"{time:.9f}", f"{source:.9f}"]
                if not single:
                    row.append(f"{output:.9f}")
                writer.writerow(row)


if __name__ == "__main__":
    main()
