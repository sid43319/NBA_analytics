from pathlib import Path
import pandas as pd

DATA_PATH = Path("data/raw/player_stats_traditionnal_rs.csv")

def main():
    print("Looking for file at:", DATA_PATH.resolve())

    if not DATA_PATH.exists():
        print("FILE NOT FOUND")
        return

    df = pd.read_csv(DATA_PATH)

    print("Loaded file")
    print("Shape:", df.shape)
    print("Columns:", df.columns.tolist())
    print(df.head())

if __name__ == "__main__":
    main()