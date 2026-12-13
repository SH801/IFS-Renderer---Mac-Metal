import argparse
import math
import random
from pathlib import Path


def generate_interval_radii(
    total_number: int = 10000,
    shuffle_seed: int = 42,
) -> list[float]:
    # Center of each interval [k/N, (k+1)/N): e.g. 0.05, 0.15, ..., 0.95 for N=10
    step = 1.0 / float(total_number)
    radii = [(k + 0.5) * step for k in range(total_number)]

    rng = random.Random(shuffle_seed)
    rng.shuffle(radii)
    return radii


def write_include_file(
    output_path: Path,
    total_number: int = 10000,
    shuffle_seed: int = 42,
) -> None:
    radii = generate_interval_radii(
        total_number=total_number,
        shuffle_seed=shuffle_seed,
    )

    # Bucket (norm_r, original_1_based_index) into TOTAL_NUMBER equal intervals on [0, 1)
    buckets: list[list[tuple[float, int]]] = [[] for _ in range(total_number)]
    for idx_1based, r_val in enumerate(radii, start=1):
        clamped_r = min(max(r_val, 0.0), 0.9999999)
        bin_idx = int(math.floor(clamped_r * total_number))
        buckets[bin_idx].append((r_val, idx_1based))

    offsets: list[int] = [0]
    flat_radii: list[float] = []
    flat_indices: list[int] = []

    for bin_entries in buckets:
        bin_entries.sort(key=lambda item: item[0])
        for r_val, orig_idx in bin_entries:
            flat_radii.append(r_val)
            flat_indices.append(orig_idx)
        offsets.append(len(flat_radii))

    radius_lookup_str = ", ".join(f"{val:.8f}f" for val in radii)
    offsets_str = ", ".join(str(off) for off in offsets)
    flat_radii_str = ", ".join(f"{val:.8f}f" for val in flat_radii)
    flat_indices_str = ", ".join(str(idx) for idx in flat_indices)

    content = f"""#ifndef ORBIT_INTERVAL_LUT_H
#define ORBIT_INTERVAL_LUT_H

#define ORBIT_TOTAL_NUMBER {total_number}
#define ORBIT_INTERVAL_COUNT {total_number}

constant float ORBIT_RADIUS_LOOKUP[ORBIT_TOTAL_NUMBER] = {{
    {radius_lookup_str}
}};

constant int ORBIT_INTERVAL_OFFSETS[ORBIT_INTERVAL_COUNT + 1] = {{
    {offsets_str}
}};

constant float ORBIT_INTERVAL_RADII[ORBIT_TOTAL_NUMBER] = {{
    {flat_radii_str}
}};

constant int ORBIT_INTERVAL_INDICES[ORBIT_TOTAL_NUMBER] = {{
    {flat_indices_str}
}};

#endif // ORBIT_INTERVAL_LUT_H
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate Metal interval-bucketed normalized [0, 1] orbit lookup arrays."
    )
    parser.add_argument("--total", type=int, default=10000, help="Number of orbits (default: 10000)")
    parser.add_argument("--seed", type=int, default=42, help="Shuffle seed for interval order (default: 42)")
    parser.add_argument("--out", type=Path, default=Path("./Includes/orbit_lut.h"), help="Output header path")
    args = parser.parse_args()

    write_include_file(
        output_path=args.out,
        total_number=max(1, args.total),
        shuffle_seed=args.seed,
    )


if __name__ == "__main__":
    main()