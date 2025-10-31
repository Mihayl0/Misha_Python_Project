import os 
import pandas as pd

def load_data():

    olympics_folder = '/Users/kowal/Library/CloudStorage/OneDrive-SekIIZürich/Informatics/ADA/olympics'
    results_folder = os.path.join(olympics_folder, 'results')

    # List all CSV files in olympics folder
    main_csv_files = [
        f for f in os.listdir(olympics_folder)
        if f.endswith('.csv') and os.path.isfile(os.path.join(olympics_folder, f))
    ]

    # List all CSV files in results subfolder
    results_csv_files = [
        f for f in os.listdir(results_folder)
        if f.endswith('.csv') and os.path.isfile(os.path.join(results_folder, f))
    ]

    # Read each CSV into a dictionary of DataFrames
    dataframes = {}
    for filename in main_csv_files:
        df = pd.read_csv(os.path.join(olympics_folder, filename))
        dataframes[filename] = df

    for filename in results_csv_files:
        df = pd.read_csv(os.path.join(results_folder, filename))
        dataframes[f'results/{filename}'] = df
        
    return dataframes