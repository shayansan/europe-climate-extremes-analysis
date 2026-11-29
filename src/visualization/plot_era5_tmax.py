# August 2020 temperature graphs
# Run from the main project folder.

import csv
import os
import numpy as np
import matplotlib.pyplot as plt

# CSV from the data processing work (PR #35)
file_name = 'data/processed/tmax_2020_08_candidate_v2.csv'
output_folder = 'results/figures/august_2020'

with open(file_name, encoding='utf-8-sig', newline='') as file:
    data = list(csv.DictReader(file))

# Make sure we have the full month in the right order
expected_dates = [f'2020-08-{i:02d}' for i in range(1, 32)]
dates = [row['date'] for row in data]
if dates != expected_dates:
    raise ValueError('The CSV must have all 31 August 2020 dates in order.')

days = np.arange(1, 32)
mean_tmax = np.array([float(row['weighted_mean_tmax_c']) for row in data])
max_tmax = np.array([float(row['maximum_tmax_c']) for row in data])
valid_cells = np.array([int(row['valid_cells']) for row in data])

if not np.isfinite(mean_tmax).all() or not np.isfinite(max_tmax).all():
    raise ValueError('Some temperature values are missing or invalid.')

os.makedirs(output_folder, exist_ok=True)

# 1. Average of daily maximum temperatures across selected grid cells
plt.figure(figsize=(8, 4))
plt.plot(days, mean_tmax, marker='o')
plt.title('Weighted mean of daily Tmax - August 2020')
plt.xlabel('Day of August')
plt.ylabel('Temperature (°C)')
plt.grid(True)
plt.tight_layout()
plt.savefig(output_folder + '/01_weighted_tmax.png')
plt.close()

# 2. Highest temperature among the selected grid cells each day
plt.figure(figsize=(8, 4))
plt.plot(days, max_tmax, marker='o')
plt.title('Highest grid-cell Tmax - August 2020')
plt.xlabel('Day of August')
plt.ylabel('Temperature (°C)')
plt.grid(True)
plt.tight_layout()
plt.savefig(output_folder + '/02_highest_tmax.png')
plt.close()

# 3. Compare the regional weighted mean and the highest grid-cell Tmax
plt.figure(figsize=(8, 4))
plt.plot(days, mean_tmax, label='Weighted mean Tmax')
plt.plot(days, max_tmax, label='Highest grid-cell Tmax')
plt.title('Daily Tmax comparison')
plt.xlabel('Day of August')
plt.ylabel('Temperature (°C)')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.savefig(output_folder + '/03_comparison.png')
plt.close()

# 4. Seven-day moving average of the regional weighted Tmax
moving_mean = []
for i in range(6, len(mean_tmax)):
    moving_mean.append(np.mean(mean_tmax[i-6:i+1]))

plt.figure(figsize=(8, 4))
plt.plot(days[6:], moving_mean, marker='o')
plt.title('7-day moving average of weighted Tmax')
plt.xlabel('Day of August')
plt.ylabel('Temperature (°C)')
plt.grid(True)
plt.tight_layout()
plt.savefig(output_folder + '/04_seven_day_average.png')
plt.close()

# 5. Histogram of daily weighted mean Tmax values
plt.figure(figsize=(8, 4))
plt.hist(mean_tmax, bins=8, edgecolor='black')
plt.title('Distribution of daily weighted Tmax')
plt.xlabel('Weighted Tmax (°C)')
plt.ylabel('Number of days')
plt.tight_layout()
plt.savefig(output_folder + '/05_histogram.png')
plt.close()

# 6. Check how many grid cells have data each day
plt.figure(figsize=(8, 4))
plt.plot(days, valid_cells, marker='o')
plt.title('Valid grid cells per day - August 2020')
plt.xlabel('Day of August')
plt.ylabel('Number of cells')
plt.grid(True)
plt.tight_layout()
plt.savefig(output_folder + '/06_grid_cells.png')
plt.close()

print('Finished! Six figures saved in', output_folder)
print('Remember: the candidate_v2 geographic mask is provisional.')
