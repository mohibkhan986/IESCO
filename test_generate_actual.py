from iesco_data import combine_daily_observations_for_date
import sys

if __name__ == "__main__":
    # Change this path to the folder you want to test
    date_folder = r"E:\Synop_work\data\IESCO_Data\20251015"
    combine_daily_observations_for_date(date_folder)
    print("Test complete.")
