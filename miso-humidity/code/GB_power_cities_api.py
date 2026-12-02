import pandas as pd
import geopandas as gpd
import requests 
import matplotlib.pyplot as plt
import json
import time
# from gridstatusio import GridStatusClient
import sqlite3
import numpy as np
import OSMPythonTools

# Importing CONUS shapefile: 
counties = gpd.read_file('/data/beronio/shapefiles/cb_2023_us_county_500k.shp')

# Filtering for the continental US: (using 'STUSPS')

states_to_include = [
    'AL','AZ','AR','CA','CO','CT','DE','FL','GA','ID','DC',
    'IL','IN','IA','KS','KY','LA','ME','MD','MA','MI','MN','MS',
    'MO','MT','NE','NV','NH','NJ','NM','NY','NC','ND','OH','OK',
    'OR','PA','RI','SC','SD','TN','TX','UT','VT','VA','WA','WV',
    'WI','WY'
]

counties_conus = counties[counties['STUSPS'].isin(states_to_include)]
counties_conus = counties_conus.drop(["COUNTYNS", 'LSAD', 'ALAND', 'AWATER', 'GEOIDFQ'], axis=1)

def city_bounding_box(cityname):
    
    return cityname 

def get_nasa_power_data(minlat, minlon, maxlat, maxlon, start_date, end_date, temporal_level='daily', parameters='T2M', community='AG', format='JSON'):
    
    base_url = f"https://power.larc.nasa.gov/api/temporal/{temporal_level}/regional"
    
    params = {
        'parameters': parameters,
        'community': community,
        'longitude-min': minlon,
        'longitude-max': maxlon,
        'latitude-min': minlat,
        'latitude-max': maxlat,
        'start': start_date,
        'end': end_date,
        'format': format
    }
    
    response = requests.get(base_url, params=params)
    
    if response.status_code == 200:

        response = response.json()

        features = pd.DataFrame(response['features'])
        features_geo = gpd.GeoDataFrame(features, geometry=gpd.points_from_xy(features['geometry'].apply(lambda x: x['coordinates'][0]),
                                                                                features['geometry'].apply(lambda x: x['coordinates'][1])),
                                                                                crs="EPSG:4629")
        
        new_geos = None

        for point in range(len(features_geo['geometry'])):

            for key, value in features_geo['properties'][point]['parameter'][parameters].items():
                new_row = features_geo.iloc[point].copy()
                new_row['date'] = key
                new_row[parameters] = value
                new_row['geometry'] = features_geo['geometry'][point]
                if new_geos is None:
                    new_geos = pd.DataFrame([new_row])
                else:
                    new_geos = pd.concat([new_geos, pd.DataFrame([new_row])], ignore_index=True)
                    
        new_geos = new_geos.drop(columns=['type', 'properties'])
        new_geos['date'] = pd.to_datetime(new_geos['date'], format='%Y%m%d')
        new_geos['year'] = new_geos['date'].dt.year 
        new_geos['month'] = new_geos['date'].dt.month
        new_geos['day'] = new_geos['date'].dt.day
    
        new_geos = gpd.GeoDataFrame(new_geos, geometry='geometry', crs="EPSG:4629")
        # print(new_geos.head())
        return new_geos 
    
    else:
        response.raise_for_status()

import os 

def fetch_nasa_params(minlat, minlon, maxlat, maxlon, start_date, end_date, temporal_level, paramlist, outputpath, community='RE'):

    merged = None 
    if os.path.exists(outputpath):
        os.remove(outputpath)
    
    first_write = True
    for param in range(len(paramlist)):
        print(f"Fetching data for parameter: {paramlist[param]}")
        parameter = paramlist[param]
        data = get_nasa_power_data(minlat, minlon, maxlat, maxlon, start_date, end_date, temporal_level=temporal_level, parameters=parameter, community=community, format='JSON')
        data = data.dropna(subset=paramlist[param]) # Dropping missing values
        print('data head looks like:')
        print(data.head())

        if first_write:
            print(f'saving data to {outputpath}')
            data.to_file(outputpath, driver = 'gpkg')
            first_write = False
            merged = data.copy()

        else:
            layer = gpd.read_file(outputpath)
            merged = pd.merge(layer, data, on=['date', 'geometry', 'year','month','day'], how='outer')

            print('Printing the head')
            print(merged.head())
            merged.to_file(outputpath, driver = 'gpkg')
            
        sleepnumber = np.random.uniform(1, 15)  # Random sleep time between 1 and 3 seconds
        print(f"Sleeping for {sleepnumber:.2f} seconds to avoid overwhelming the API.")
        time.sleep(sleepnumber)  # Sleep for a random duration to avoid overwhelming the API
        
        if paramlist[param] == paramlist[-1]:
            print("All parameters have been fetched and saved to the GeoPackage.")
            print(merged.head())
            return  merged   

# Plotting output grid:

def plot_output(geodf):

    midwest = counties_conus[(counties_conus['STUSPS'].isin(['IL','IN', 'IA',
                                                             'MO', 'KY', 'MI',
                                                             'MN', 'WI', 'AR', 'TN']))]

    fig, ax = plt.subplots(figsize=(10, 10))
    midwest.plot(ax=ax, color='lightgrey', edgecolor='black')
    geodf.plot(ax=ax, color='red', markersize=20)

    ax.set_title('Test POWER Data Request')
    ax.set_axis_off()
    plt.tight_layout()
    plt.savefig('test_map.png', dpi=300)



if __name__ == "__main__":

    # Box around Minneapolis, Madison, Milwaukee, Chicago 
    minlat = 36.23
    minlon = -95.12
    maxlat = 45.82
    maxlon = -85.94

    # Next box (Southern window):
    minlat2 = 28.50
    minlon2 = -95.12
    maxlat2 = 36.23
    maxlon2 = -85.94

    # Michigan & Indiana Box: 
    minlat3 = 39.0723
    minlon3 = -85.94
    maxlat3 = 45.82
    maxlon3 = -82.02

    # Upper Minnesota and Wisconsin:
    minlat4 = 45.82
    minlon4 = -95.12
    maxlat4 = 48.97
    maxlon4 = -85.94

# Full Year of 2025 Data: 

    # start_date = '20250101'
    # end_date = '20251231'

# Summer 2025 subset: 
    start_date = "20250601"
    end_date = "20250831"

    outputpath = '/data/beronio/POWER/daily_test_vars_mn_wi_il.gpkg'
    outputpath2 = '/data/beronio/POWER/dailyallvars_mn_wi_il_summer2025.gpkg'
    outputpath3 = '/data/beronio/POWER/dailyallvars_ar_ms_al_summer2025.gpkg'
    outputpath4 = '/data/beronio/POWER/dailyallvars_mi_in_oh_summer2025.gpkg'
    outputpath5 = '/data/beronio/POWER/dailyallvars_upperwi_mn.gpkg'

    temporal_level = 'Daily'

    # Solar radiation parameters: 
    param1 = "ALLSKY_SFC_LW_DWN" # All sky surface longwave downward irradiance (W/m^2)
    param2 = "ALLSKY_SFC_SW_DWN" # All sky surface shortwave downward irradiance (W/m^2)
    param3 = "ALLSKY_SFC_UV_INDEX" # All sky surface UV index
    param4 = "CLRSKY_SFC_SW_DWN" # All Sky clear sky surface shortwave downward irradiance (W/m^2)
    param5 = "ALLSKY_SFC_SW_DNI" # All sky surface direct normal irradiance (W/m^2)
    param6 = "ALLSKY_SFC_SW_DIFF" # All sky surface diffuse horizontal irradiance (W/m^2)
    param7 = "ALLSKY_KT" # All sky clearness index 
    param8 = "TOA_SW_DWN" # Top of atmosphere shortwave downward irradiance (W/m^2)
    param9 = "ALLSKY_SRF_ALB" # All sky surface albedo (unitless)
    param10 = "CLOUD_AMT" # Cloud amount (unitless)

    # Other Meteorological Parameters: 
    param11 = "T2M" # Near surface air temperature (2m above ground) (Celsius)
    param12 = "T2M_MAX" # Maximum near surface air temperature (2m above ground) (Celsius)
    param13 = "T2M_MIN" # Minimum near surface air temperature (2m above ground) (Celsius)
    param17 = "PS" # Surface pressure (Pa)
    param18 = "WS2M" # Near surface wind speed (2m above ground) (m/s)
    param19 = "WS10M" # Near surface wind speed (10m above ground) (m/s)
    param20 = "RH2M" # Near surface relative humidity (2m above ground) (%)
    param21 = "PRECTOTCORR" # Total precipitation (mm/day)
    param22 = "WD2M" # Wind Direction 2m 
    param23 = "WD10M" # Wind Direction 10m
    param24 = "HDD18_3" # Heating Degree Days (18.3°C)
    param25 = "CDD18_3" # Cooling Degree Days (18.3°C)

    paramlist = [param1, param2, param3, param4, param5, param6, param7, param8, param9, param10,
             param11, param12, param13, param17, param18, param19,
             param20, param21, param22, param23, param24, param25]

    # paramlist1 = [param24, param25]

    community = 'RE'

    starttime = time.time()
    geodf = fetch_nasa_params(minlat4, minlon4, maxlat4, maxlon4, start_date, end_date, 'daily', paramlist, outputpath5, community='RE')
    endtime = time.time()
    duration = endtime - starttime
    minutes = duration / 60
    
    print(f'Processing took: {duration} seconds.')
    print(f'{minutes} minutes')
    plot_output(geodf=geodf)



