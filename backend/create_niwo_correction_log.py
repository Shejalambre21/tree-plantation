
import pandas as pd
from pathlib import Path

records = [
    ["NIWO_002_2018.tif", 40, "MERGED", "Pending"],
    ["NIWO_002_2018.tif", 147, "MERGED", "Pending"],
    ["NIWO_002_2018.tif", 90, "SHADOW_LEAKAGE", "Pending"],
    ["NIWO_002_2018.tif", None, "MISSING_TREES", "Pending"],
    ["NIWO_002_2018.tif", None, "BORDER_CLIPPING", "Pending"],

    ["NIWO_014_2018.tif", 58, "MERGED", "Pending"],
    ["NIWO_014_2018.tif", 101, "MERGED", "Pending"],
    ["NIWO_014_2018.tif", 69, "SHADOW_LEAKAGE", "Pending"],
    ["NIWO_014_2018.tif", 133, "FRAGMENTED", "Pending"],
    ["NIWO_014_2018.tif", 132, "FRAGMENTED", "Pending"],
    ["NIWO_014_2018.tif", 134, "FRAGMENTED", "Pending"],
    ["NIWO_014_2018.tif", None, "MISSING_TREES", "Pending"],

    ["NIWO_001_2018.tif", 291, "MERGED", "Pending"],
    ["NIWO_001_2018.tif", 230, "MERGED", "Pending"],
    ["NIWO_001_2018.tif", None, "BORDER_CLIPPING", "Pending"],

    ["NIWO_017_2018.tif", 116, "MERGED", "Pending"],
    ["NIWO_017_2018.tif", 99, "MERGED", "Pending"],
    ["NIWO_017_2018.tif", None, "MISSING_TREES", "Pending"],

    ["NIWO_015_2018.tif", 48, "SHADOW_LEAKAGE", "Pending"],
    ["NIWO_015_2018.tif", 123, "FRAGMENTED", "Pending"],
    ["NIWO_015_2018.tif", 122, "FRAGMENTED", "Pending"],
    ["NIWO_015_2018.tif", 105, "FRAGMENTED", "Pending"],
    ["NIWO_015_2018.tif", None, "MISSING_TREES", "Pending"],
]

df = pd.DataFrame(
    records,
    columns=["image", "mask_id", "issue", "status"]
)

output = Path("results/niwo_correction_log.csv")
output.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(output, index=False)

print("Correction log created:", output)
print("\nTotal review entries:", len(df))
print(df.groupby("issue").size().to_string())
