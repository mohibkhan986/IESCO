from download_synop import download_file
from decoding import process_synop_files
from datetime import datetime, timedelta, timezone
import time, os
from iesco_data import process_weather_data, combine_daily_observations_for_date
# from send_email import send_email_with_attachment, EMAIL_RECEIVERS
import paramiko

# === CONFIGURABLE SUMMARY/UPLOAD TIME (UTC) ===
HOUR_TO_RUN = 23   # Set to desired hour (0-23, UTC)
MINUTE_TO_RUN = 30 # Set to desired minute (0-59, UTC)
# ==============================================

def upload_to_sftp(local_file, remote_dir, remote_filename):
    host = "sftp.smgs.iesco.com.pk"
    port = 22
    username = "oi_sftp_user"
    password = "Oi_sftp#92Lx!mTp7"

    try:
        transport = paramiko.Transport((host, port))
        transport.connect(username=username, password=password)
        sftp = paramiko.SFTPClient.from_transport(transport)
        try:
            sftp.chdir(remote_dir)
        except IOError:
            sftp.mkdir(remote_dir)
            sftp.chdir(remote_dir)
        sftp.put(local_file, remote_filename)
        sftp.close()
        transport.close()
        print(f"✅ Uploaded {local_file} to SFTP {remote_dir}/{remote_filename}")
    except Exception as e:
        print(f"❌ SFTP upload failed: {e}")

def main():
    now = datetime.now(timezone.utc)
    hour = now.hour
    minute = now.minute
    date_str = now.strftime("%Y%m%d")
    BASE_DIR = os.path.join(r"E:\Synop_work", "data")
    iesco_directory = os.path.join(BASE_DIR, "IESCO_Data", date_str)
    ddmmyy = now.strftime("%d%m%Y")
    summary_file_path = os.path.join(iesco_directory, f"Actual_{ddmmyy}.csv")
    flag_file = os.path.join(iesco_directory, f"summary_uploaded_{date_str}.flag")

    # Only run summary/upload if at the exact configured time, and not already done today
    if hour == HOUR_TO_RUN and minute == MINUTE_TO_RUN:
        if not os.path.exists(flag_file):
            print(f"[DEBUG] Running summary generation for folder: {iesco_directory}")
            combine_daily_observations_for_date(iesco_directory)
            print(f"[DEBUG] Summary generation complete. Checking for file: {summary_file_path}")
            if os.path.exists(summary_file_path):
                print(f"[DEBUG] Summary file exists. Proceeding to upload.")
                remote_dir = "upload/meteorological-data"
                remote_filename = f"Actual_{ddmmyy}.csv"
                upload_to_sftp(summary_file_path, remote_dir, remote_filename)
                print(f"[DEBUG] Upload attempted for {summary_file_path}")
                # Mark as done for today
                with open(flag_file, 'w') as f:
                    f.write('uploaded')
            else:
                print(f"[ERROR] Summary file was not created: {summary_file_path}")
            print(f"[DEBUG] main() complete for {date_str}")
        else:
            print(f"[DEBUG] Summary/upload already done for {date_str}. Skipping.")
    else:
        print(f"[DEBUG] Not time to run summary/upload. Now: {hour:02d}:{minute:02d} UTC. Waiting for {HOUR_TO_RUN:02d}:{MINUTE_TO_RUN:02d} UTC.")

    # Loop through all 3-hour intervals from 00 up to current hour
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
    station_codes_file = os.path.join(static_dir, "WMO_stations_data.csv")
    synop_directory = os.path.join(BASE_DIR, "Synop")
    decoded_directory = os.path.join(BASE_DIR, "Decoded_Data")
    stations_file = os.path.join(static_dir, "Copy_of_St_PMD(1).csv")

    for h in range(0, hour + 1, 3):
        timestamp = now.replace(hour=h, minute=0, second=0, microsecond=0).strftime("%Y%m%d%H")
        decoded_file_path = os.path.join(decoded_directory, f"{timestamp}.csv")
        iesco_file_path = os.path.join(iesco_directory, f"{timestamp}.csv")

        if os.path.exists(decoded_file_path) and os.path.exists(iesco_file_path):
            print(f"Data for {timestamp} is already processed. Skipping...")
            continue

        print(f"Running download_synop for {timestamp}...")
        download_success = download_file(timestamp, base_dir=BASE_DIR)

        if download_success:
            print(f"Decoding {timestamp}...")
            process_synop_files(station_codes_file, synop_directory, decoded_directory, timestamp)
            print("Decoding complete.")

            try:
                os.makedirs(iesco_directory, exist_ok=True)
            except Exception as e:
                print(f"❌ Failed to create IESCO directory: {iesco_directory}")
                print(f"Error: {e}")
                continue

            time.sleep(2)  # Short sleep to ensure files are written
            process_weather_data(decoded_file_path, stations_file, iesco_directory)
            print(f"Data for {timestamp} processed successfully.")
        else:
            print(f"Data for {timestamp} not available yet. Skipping...")

def schedule_task():
    while True:
        now = datetime.now(timezone.utc)
        print(f"Current time: {now}")

        # Run the main task
        main()

        # Calculate the time until the next half hour (either :00 or :30)
        minute = now.minute
        if minute < 30:
            next_half = now.replace(minute=30, second=0, microsecond=0)
        else:
            next_half = (now + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        time_until_next_half = (next_half - now).total_seconds()

        print(f"Sleeping for {int(time_until_next_half / 60)} minutes until next half hour.")
        time.sleep(time_until_next_half)

def run_previous_day():
    """Download, process and upload summary for the previous UTC day.

    Steps:
    - For each 3-hour timestamp (00,03,...,21) of the previous day: download and decode if missing
    - Process decoded files into IESCO CSVs
    - Combine daily observations into the summary file and upload it via SFTP
    """
    now = datetime.now(timezone.utc)
    prev = now - timedelta(days=1)
    date_str = prev.strftime("%Y%m%d")
    ddmmyy = prev.strftime("%d%m%Y")

    BASE_DIR = os.path.join(r"E:\Synop_work", "data")
    iesco_directory = os.path.join(BASE_DIR, "IESCO_Data", date_str)
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
    station_codes_file = os.path.join(static_dir, "WMO_stations_data.csv")
    synop_directory = os.path.join(BASE_DIR, "Synop")
    decoded_directory = os.path.join(BASE_DIR, "Decoded_Data")
    stations_file = os.path.join(static_dir, "Copy_of_St_PMD(1).csv")

    os.makedirs(iesco_directory, exist_ok=True)

    hours = [0,3,6,9,12,15,18,21]
    for h in hours:
        timestamp = f"{date_str}{h:02d}"
        decoded_file_path = os.path.join(decoded_directory, f"{timestamp}.csv")
        iesco_file_path = os.path.join(iesco_directory, f"{timestamp}.csv")

        if os.path.exists(decoded_file_path) and os.path.exists(iesco_file_path):
            print(f"Data for {timestamp} is already processed. Skipping...")
            continue

        print(f"Downloading synop for {timestamp}...")
        download_success = download_file(timestamp, base_dir=BASE_DIR)

        if download_success:
            print(f"Decoding {timestamp}...")
            process_synop_files(station_codes_file, synop_directory, decoded_directory, timestamp)
            print("Decoding complete.")

            try:
                os.makedirs(iesco_directory, exist_ok=True)
            except Exception as e:
                print(f"❌ Failed to create IESCO directory: {iesco_directory}")
                print(f"Error: {e}")
                continue

            time.sleep(1)
            if os.path.exists(decoded_file_path):
                process_weather_data(decoded_file_path, stations_file, iesco_directory)
                print(f"Data for {timestamp} processed successfully.")
            else:
                print(f"Decoded file missing after decoding step: {decoded_file_path}")
        else:
            print(f"Data for {timestamp} not available. Skipping...")

    # After processing all timestamps, create and upload the summary
    combine_daily_observations_for_date(iesco_directory)
    summary_file_path = os.path.join(iesco_directory, f"Actual_{ddmmyy}.csv")
    if os.path.exists(summary_file_path):
        remote_dir = "upload/meteorological-data"
        remote_filename = os.path.basename(summary_file_path)
        upload_to_sftp(summary_file_path, remote_dir, remote_filename)
    else:
        print(f"❌ Summary file was not created: {summary_file_path}")


if __name__ == "__main__":
    run_previous_day()

def combine_daily_observations_for_date(date_folder):
    variable_map = {
        'temperature': 'Temperature',
        'pressure_station_level': 'Pressure',
        'wind_speed': 'WindSpeed',
        'wind_direction': 'WindDirection',
        'cloud_cover': 'CloudCover',
        'dew_point': 'Dewpoint',
        'precipitation3h': 'Precipitation',
        'relative_humidity': 'Humidity',
        'min_temp': 'MinTemperature',
        'max_temp': 'MaxTemperature',
    }
    period_hour_map = {
        0: 1,
        3: 4,
        6: 7,
        9: 10,
        12: 13,
        15: 16,
        18: 19,
        21: 22
    }
    period_order = [1, 4, 7, 10, 13, 16, 19, 22]
    import glob
    import pandas as pd
    import os
    csv_files = [f for f in glob.glob(os.path.join(date_folder, '*.csv')) if os.path.basename(f).lower() != 'actual_.csv']
    all_data = []
    for file in sorted(csv_files):
        df = pd.read_csv(file, dtype={'timestamp': str})
        all_data.append(df)
    if not all_data:
        print('No data found in the folder.')
        return
    df_all = pd.concat(all_data, ignore_index=True)
    stations = df_all['station_code'].unique()
    output_rows = []
    for var, var_label in variable_map.items():
        col = var
        if var.startswith('precipitation'):
            if var.replace('h', 'H') in df_all.columns:
                col = var.replace('h', 'H')
        if col not in df_all.columns:
            continue
        for station in stations:
            station_df = df_all[df_all['station_code'] == station]
            # Special handling for min/max temp
            if var == 'min_temp':
                # Only include at period 4 (from hour 3)
                period = 4
                hour = 3
                if col in station_df.columns:
                    found = False
                    for _, r in station_df.iterrows():
                        ts = str(r['timestamp'])
                        orig_ts = ts
                        if ts.startswith('="') and ts.endswith('"'):
                            ts = ts[2:-1]
                        ts = ts.lstrip("'").replace('"','').replace('=','')
                        if len(ts) >= 10:
                            try:
                                row_hour = int(ts[8:10])
                            except Exception:
                                print(f"[DEBUG] Could not parse hour from timestamp: {orig_ts}")
                                continue
                            print(f"[DEBUG] Checking min_temp: station={r['station_code']} ts={orig_ts} parsed={ts} hour={row_hour} value={r.get(col)}")
                            if row_hour == hour and pd.notnull(r.get(col)):
                                date_str = ts[:8]
                                date_fmt = ''
                                dt = pd.to_datetime(date_str, format='%Y%m%d', errors='coerce')
                                if pd.notnull(dt):
                                    date_fmt = dt.strftime('%d/%m/%Y')
                                print(f"Adding Minimum Temperature for station {r['station_code']} at period 4: {r[col]}")
                                output_rows.append({
                                    'assetId': int(r['station_code']),
                                    'signal type': var_label,
                                    'date': date_fmt,
                                    'period': period,
                                    'attribute1': r[col],
                                    'attribute1_Quality': 1
                                })
                                found = True
                                break
                    if not found:
                        print(f"[DEBUG] No min_temp found for station {station} at hour 3")
                continue
            if var == 'max_temp':
                # Only include at period 13 (from hour 12)
                period = 13
                hour = 12
                if col in station_df.columns:
                    found = False
                    for _, r in station_df.iterrows():
                        ts = str(r['timestamp'])
                        orig_ts = ts
                        if ts.startswith('="') and ts.endswith('"'):
                            ts = ts[2:-1]
                        ts = ts.lstrip("'").replace('"','').replace('=','')
                        if len(ts) >= 10:
                            try:
                                row_hour = int(ts[8:10])
                            except Exception:
                                print(f"[DEBUG] Could not parse hour from timestamp: {orig_ts}")
                                continue
                            print(f"[DEBUG] Checking max_temp: station={r['station_code']} ts={orig_ts} parsed={ts} hour={row_hour} value={r.get(col)}")
                            if row_hour == hour and pd.notnull(r.get(col)):
                                date_str = ts[:8]
                                date_fmt = ''
                                dt = pd.to_datetime(date_str, format='%Y%m%d', errors='coerce')
                                if pd.notnull(dt):
                                    date_fmt = dt.strftime('%d/%m/%Y')
                                print(f"Adding Maximum Temperature for station {r['station_code']} at period 13: {r[col]}")
                                output_rows.append({
                                    'assetId': int(r['station_code']),
                                    'signal type': var_label,
                                    'date': date_fmt,
                                    'period': period,
                                    'attribute1': r[col],
                                    'attribute1_Quality': 1
                                })
                                found = True
                                break
                    if not found:
                        print(f"[DEBUG] No max_temp found for station {station} at hour 12")
                continue
            # For all other variables, process as before
            for period in period_order:
                hour = [h for h, p in period_hour_map.items() if p == period]
                if not hour:
                    continue
                hour = hour[0]
                found = False
                for _, row in station_df.iterrows():
                    ts = str(row['timestamp'])
                    if ts.startswith('="') and ts.endswith('"'):
                        ts = ts[2:-1]
                    ts = ts.lstrip("'")
                    if len(ts) >= 10:
                        try:
                            row_hour = int(ts[8:10])
                        except Exception:
                            continue
                        if row_hour == hour and pd.notnull(row.get(col)):
                            date_str = ts[:8]
                            date_fmt = ''
                            dt = pd.to_datetime(date_str, format='%Y%m%d', errors='coerce')
                            if pd.notnull(dt):
                                date_fmt = dt.strftime('%d/%m/%Y')
                            output_rows.append({
                                'assetId': int(row['station_code']),
                                'signal type': var_label,
                                'date': date_fmt,
                                'period': period,
                                'attribute1': row[col],
                                'attribute1_Quality': 1
                            })
                            found = True
                            break
    summary_df = pd.DataFrame(output_rows)
    summary_path = os.path.join(date_folder, f'Actual_{os.path.basename(date_folder)}.csv')
    summary_df.to_csv(summary_path, index=False)
    print(f'Summary sheet created (overwritten): {summary_path}')