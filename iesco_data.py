import pandas as pd
import os
import glob


def process_weather_data(input_file, stations_file, output_directory):
    # Read the station data with proper CSV handling
    try:
        # Read the stations file with proper quoting and escaping
        stations_df = pd.read_csv(stations_file, 
                                header=None, 
                                names=['Station', 'Code', 'Lat', 'Lon'],
                                quoting=1,  # QUOTE_ALL
                                escapechar='\\',
                                on_bad_lines='skip',
                                encoding='utf-8')  # Added encoding
        
        # Clean up the data
        stations_df['Station'] = stations_df['Station'].str.strip('"')  # Remove any extra quotes
        stations_df['Code'] = pd.to_numeric(stations_df['Code'], errors='coerce')
        stations_df['Lat'] = pd.to_numeric(stations_df['Lat'], errors='coerce')
        stations_df['Lon'] = pd.to_numeric(stations_df['Lon'], errors='coerce')
        
        # Drop any rows with missing station codes
        stations_df = stations_df.dropna(subset=['Code'])
        
    except Exception as e:
        print(f"Error reading stations file: {e}")
        return
    
    # Create a list to store the extracted data
    extracted_data = []
    
    try:
        # Read the decoded data file
        df = pd.read_csv(input_file)
        
        # Convert WMO to float for matching
        df['WMO'] = pd.to_numeric(df['WMO'], errors='coerce')
        
        # Filter for Pakistan stations
        for _, station in stations_df.iterrows():
            station_data = df[df['WMO'] == station['Code']]  # Changed from station_id to WMO
            
            if not station_data.empty:
                # Write timestamp as Excel-safe formula string
                excel_timestamp = f'="{str(os.path.basename(input_file).replace(".csv", ""))}"'
                data_row = {
                    'timestamp': excel_timestamp,
                    'station_name': station['Station'],
                    'station_code': station['Code'],
                    'Latitude': station['Latitude'] if 'Latitude' in station else station['Lat'],
                    'Longitude': station['Longitude'] if 'Longitude' in station else station['Lon'],
                    'temperature': station_data['air_temp'].values[0],
                    'temperature_units': station_data['air_temp_unit'].values[0] if 'air_temp_unit' in station_data.columns else None,
                    'min_temp': station_data['min_temp'].values[0] if 'min_temp' in station_data.columns else None,
                    'min_temp_unit': station_data['min_temp_unit'].values[0] if 'min_temp_unit' in station_data.columns else None,
                    'max_temp': station_data['max_temp'].values[0] if 'max_temp' in station_data.columns else None,
                    'max_temp_unit': station_data['max_temp_unit'].values[0] if 'max_temp_unit' in station_data.columns else None,
                    'pressure_sea_level': station_data['pressure_sea_level'].values[0] if 'pressure_sea_level' in station_data.columns else None,
                    'pressure_sea_level_unit': station_data['pressure_sea_level_unit'].values[0] if 'pressure_sea_level_unit' in station_data.columns else None,
                    'pressure_station_level': station_data['pressure_station_level'].values[0] if 'pressure_station_level' in station_data.columns else None,
                    'pressure_station_level_unit': station_data['pressure_station_level_unit'].values[0] if 'pressure_station_level_unit' in station_data.columns else None,
                    'wind_speed': station_data['wind_speed'].values[0],
                    'wind_speed_unit': station_data['wind_speed_unit'].values[0] if 'wind_speed_unit' in station_data.columns else None,
                    'wind_direction': station_data['wind_direction'].values[0],
                    'wind_direction_unit': station_data['wind_direction_unit'].values[0] if 'wind_direction_unit' in station_data.columns else None,
                    'cloud_cover': station_data['cloud_cover'].values[0],
                    'cloud_cover_unit': station_data['cloud_cover_unit'].values[0] if 'cloud_cover_unit' in station_data.columns else None,
                    'dew_point': station_data['dew_point'].values[0],
                    'dew_point_unit': station_data['dew_point_unit'].values[0] if 'dew_point_unit' in station_data.columns else None,
                    'precipitation3h': station_data['precipitation3H'].values[0] if 'precipitation3H' in station_data.columns else None,
                    'precipitation6h': station_data['precipitation6H'].values[0] if 'precipitation6H' in station_data.columns else None,
                    'precipitation9h': station_data['precipitation9H'].values[0] if 'precipitation9H' in station_data.columns else None,
                    'precipitation12h': station_data['precipitation12H'].values[0] if 'precipitation12H' in station_data.columns else None,
                    'precipitation15h': station_data['precipitation15H'].values[0] if 'precipitation15H' in station_data.columns else None,
                    'precipitation18h': station_data['precipitation18H'].values[0] if 'precipitation18H' in station_data.columns else None,
                    'precipitation24h': station_data['precipitation24H'].values[0] if 'precipitation24H' in station_data.columns else None,
                    'precipitation_unit': station_data['precipitation_unit'].values[0] if 'precipitation_unit' in station_data.columns else None,
                    'relative_humidity': station_data['relative_humidity'].values[0] if 'relative_humidity' in station_data.columns else None,
                }
                extracted_data.append(data_row)
        
        # Create a DataFrame from the extracted data
        result_df = pd.DataFrame(extracted_data)
        # Ensure timestamp column is string type
        if 'timestamp' in result_df.columns:
            result_df['timestamp'] = result_df['timestamp'].astype(str)
        timestamp = os.path.basename(input_file).replace('.csv', '')
        
        output_file = os.path.join(output_directory, f"{timestamp}.csv")
        result_df.to_csv(output_file, index=False)
        
        
    except Exception as e:
        print(f"Error processing weather data: {e}")

def combine_daily_observations(day_folder, output_file):
    """
    Combine all 3-hourly CSVs in the given day's folder into a single summary CSV in the required format.
    The output will be grouped as:
    - For each station:
        - For each variable:
            - All hours (periods) for that variable
    """
    csv_files = [f for f in glob.glob(os.path.join(day_folder, '*.csv')) if os.path.basename(f) != os.path.basename(output_file)]
    all_data = []
    variable_map = {
        'temperature': 'Temperature',
        'pressure_station_level': 'Pressure',
        'wind_speed': 'WindSpeed',
        'wind_direction': 'WindDirection',
        'cloud_cover': 'CloudCover',
        'dew_point': 'DewPoint',
        'precipitation3h': 'Precipitation',
        'min_temp': 'MinTemperature',
        'max_temp': 'MaxTemperature',
    }
    # Read all data into a single DataFrame
    for file in sorted(csv_files):
        df = pd.read_csv(file)
        all_data.append(df)
    if not all_data:
        return
    df_all = pd.concat(all_data, ignore_index=True)
    # Get all unique stations
    stations = df_all['station_code'].unique()
    output_rows = []
    for station in stations:
        station_df = df_all[df_all['station_code'] == station]
        # For each variable, collect all hours for that station
        for var, var_label in variable_map.items():
            # Handle precipitation column name differences
            col = var
            if var.startswith('precipitation'): 
                if var.replace('h', 'H') in station_df.columns:
                    col = var.replace('h', 'H')
            if col not in station_df.columns:
                continue
            for _, row in station_df.iterrows():
                value = row[col] if col in row else None
                if pd.notnull(value):
                    output_rows.append({
                        'assetId': int(row['station_code']),
                        'signal type': var_label,
                        'date': pd.to_datetime(row['timestamp'], errors='coerce').strftime('%d/%m/%Y') if 'timestamp' in row else '',
                        'period': int(str(row['timestamp'])[-2:]) if 'timestamp' in row and str(row['timestamp'])[-2:].isdigit() else '',
                        'attribute1': value,
                        'attribute1_Quality': 1
                    })
                else:
                    # If missing, output row with attribute1 as -999
                    output_rows.append({
                        'assetId': int(row['station_code']),
                        'signal type': var_label,
                        'date': pd.to_datetime(row['timestamp'], errors='coerce').strftime('%d/%m/%Y') if 'timestamp' in row else '',
                        'period': int(str(row['timestamp'])[-2:]) if 'timestamp' in row and str(row['timestamp'])[-2:].isdigit() else '',
                        'attribute1': -999,
                        'attribute1_Quality': 1
                    })
    summary_df = pd.DataFrame(output_rows)
    summary_df.to_csv(output_file, index=False)

def combine_daily_observations_for_date(date_folder):
    """
    Combine all 8 hourly CSVs in the given date's folder into a single summary CSV in the required format.
    The summary will be saved as 'summary.csv' in the same folder.
    """
    import glob
    import os
    import pandas as pd
    variable_map = {
        'temperature': 'Temperature',
        'pressure_station_level': 'Pressure',
        'wind_speed': 'WindSpeed',
        'wind_direction': 'WindDirection',
        'cloud_cover': 'CloudCover',
        'dew_point': 'DewPoint',
        'precipitation3h': 'Precipitation',
        'relative_humidity': 'Humidity',
        'min_temp': 'MinTemperature',
        'max_temp': 'MaxTemperature',
    }
    csv_files = [f for f in glob.glob(os.path.join(date_folder, '*.csv')) if os.path.basename(f).lower() != 'summary.csv']
    all_data = []
    for file in sorted(csv_files):
        try:
            df = pd.read_csv(file, dtype={'timestamp': str})
            if df.empty or len(df.columns) == 0:
                continue
            all_data.append(df)
        except pd.errors.EmptyDataError:
            continue
    if not all_data:
        print('No data found in the folder.')
        return
    df_all = pd.concat(all_data, ignore_index=True)
    stations = df_all['station_code'].unique()
    output_rows = []
    # Map file hours to required periods
    hour_to_period = {'00': 1, '03': 4, '06': 7, '09': 10, '12': 13, '15': 16, '18': 19, '21': 22}
    required_hours = list(hour_to_period.keys())
    # For each variable, then for each station, then for each required hour
    for var, var_label in variable_map.items():
        for station in stations:
            station_df = df_all[df_all['station_code'] == station]
            col = var
            if var.startswith('precipitation'):
                if var.replace('h', 'H') in station_df.columns:
                    col = var.replace('h', 'H')
            if col not in station_df.columns:
                continue
            # For each required hour
            for hour_str in required_hours:
                # Find row with timestamp hour == hour_str
                found = False
                for _, row in station_df.iterrows():
                    ts = str(row['timestamp'])
                    if ts.startswith('="') and ts.endswith('"'):
                        ts = ts[2:-1]
                    ts = ts.lstrip("'")
                    # Extract hour from timestamp (format: YYYYMMDDHH)
                    hour = None
                    if len(ts) >= 10 and ts[8:10].isdigit():
                        hour = ts[8:10]
                    if hour == hour_str and col in row and pd.notnull(row[col]):
                        date_str = ts[:8]
                        date_fmt = ''
                        dt = pd.to_datetime(date_str, format='%Y%m%d', errors='coerce')
                        if pd.notnull(dt):
                            date_fmt = dt.strftime('%d/%m/%Y')
                        output_rows.append({
                            'assetId': int(row['station_code']),
                            'signal type': var_label,
                            'date': date_fmt,
                            'period': hour_to_period[hour_str],
                            'attribute1': row[col],
                            'attribute1_Quality': 1
                        })
                        found = True
                        break
                # If not found, add row with attribute1 = -999
                if not found:
                    # Try to get a row for timestamp info
                    # Use first row for station if available
                    if not station_df.empty:
                        row = station_df.iloc[0]
                        ts = str(row['timestamp'])
                        if ts.startswith('="') and ts.endswith('"'):
                            ts = ts[2:-1]
                        ts = ts.lstrip("'")
                        date_str = ts[:8]
                        date_fmt = ''
                        dt = pd.to_datetime(date_str, format='%Y%m%d', errors='coerce')
                        if pd.notnull(dt):
                            date_fmt = dt.strftime('%d/%m/%Y')
                        output_rows.append({
                            'assetId': int(row['station_code']),
                            'signal type': var_label,
                            'date': date_fmt,
                            'period': hour_to_period[hour_str],
                            'attribute1': -999,
                            'attribute1_Quality': 1
                        })
    summary_df = pd.DataFrame(output_rows)
    # Output file name: Actual_<ddmmyyyy>.csv using folder name
    folder_basename = os.path.basename(date_folder)
    # Expect folder name in format YYYYMMDD
    if len(folder_basename) == 8 and folder_basename.isdigit():
        day = folder_basename[6:8]
        month = folder_basename[4:6]
        year = folder_basename[0:4]
        actual_name = f"Actual_{day}{month}{year}.csv"
    else:
        actual_name = "Actual_summary.csv"
    summary_path = os.path.join(date_folder, actual_name)
    summary_df.to_csv(summary_path, index=False)
    print(f'Summary sheet created: {summary_path}')

# Example usage:

# process_weather_data(input_file, stations_file, output_file)