import os
import pandas as pd
glob_path = r"E:\Synop_work\data\IESCO_Data\20250607"
all_hours = set()
for file in os.listdir(glob_path):
    if file.endswith('.csv') and not file.lower().startswith('actual') and not file.lower().startswith('summary'):
        df = pd.read_csv(os.path.join(glob_path, file), dtype={'timestamp': str})
        for ts in df['timestamp']:
            if isinstance(ts, str):
                if ts.startswith('="') and ts.endswith('"'):
                    ts = ts[2:-1]
                ts = ts.lstrip("'")
                if len(ts) >= 10 and ts[8:10].isdigit():
                    all_hours.add(ts[8:10])
print("Unique hour values in timestamp column:", sorted(all_hours))
