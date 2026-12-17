import pandas as pd
from pathlib import Path

# Load original labelled dataset
source = Path("data/test/evaluation_labels.csv")
df = pd.read_csv(source)

# Check dataset
if len(df) != 200:
    raise ValueError(f"Expected 200 receipts, found {len(df)}")

if df["image_file"].duplicated().any():
    raise ValueError("Duplicate image filenames found")

# Check that all images exist
image_dir = Path("data/test/images")
missing = [
    name for name in df["image_file"]
    if not (image_dir / name).is_file()
]

if missing:
    raise FileNotFoundError(f"Missing images: {missing[:10]}")

# Reproducible random split
holdout = df.sample(n=60, random_state=42)
tuning = df.drop(holdout.index)

# Keep original row order
tuning = tuning.sort_index()
holdout = holdout.sort_index()

# Save separate datasets
output_dir = Path("data/splits")
output_dir.mkdir(parents=True, exist_ok=True)

tuning.to_csv(output_dir / "tuning_labels.csv", index=False)
holdout.to_csv(output_dir / "holdout_labels.csv", index=False)

# Verify no overlap
overlap = set(tuning["image_file"]) & set(holdout["image_file"])

if overlap:
    raise ValueError("Dataset overlap detected")

print("DATASET SPLIT SUCCESSFUL")
print("Original receipts:", len(df))
print("Tuning receipts:", len(tuning))
print("Holdout receipts:", len(holdout))
print("Overlapping receipts:", len(overlap))
print("Missing images:", len(missing))
print("Random seed: 42")
print("Files saved in:", output_dir)
