import requests
import matplotlib.pyplot as plt
import time
from collections import defaultdict

my_lat = 28
my_lon = 77

# store position history for each aircraft
# defaultdict gives empty list for new aircraft automatically
paths = defaultdict(list)

url = "https://opensky-network.org/api/states/all?lamin=20&lomin=68&lamax=32&lomax=80"

plt.ion()  # interactive mode — lets us update plot without closing it
fig, ax = plt.subplots(figsize=(8, 8))

while True:
    response = requests.get(url)
    data = response.json()

    ax.cla()  # clear previous frame
    ax.set_facecolor('black')
    fig.patch.set_facecolor('black')

    # range rings
    for r in [2, 4, 6, 8, 10]:
        circle = plt.Circle((0, 0), r, color='green', fill=False, linewidth=0.5, alpha=0.5)
        ax.add_patch(circle)

    ax.axhline(0, color='green', linewidth=0.5, alpha=0.5)
    ax.axvline(0, color='green', linewidth=0.5, alpha=0.5)
    ax.plot(0, 0, 'gs', markersize=10)
    ax.annotate('Me', (0, 0), color='green', textcoords="offset points", xytext=(8, 8))

    for aircraft in data['states']:
        lon = aircraft[5]
        lat = aircraft[6]
        callsign = aircraft[1].strip() if aircraft[1] else ''
        icao = aircraft[0]

        if lon is None or lat is None:
            continue

        dx = lon - my_lon
        dy = lat - my_lat

        # append current position to this aircraft's path
        paths[icao].append((dx, dy))

        # draw the path trail
        if len(paths[icao]) > 1:
            xs = [p[0] for p in paths[icao]]
            ys = [p[1] for p in paths[icao]]
            ax.plot(xs, ys, 'g-', linewidth=0.8, alpha=0.4)  # green trail

        # draw current position
        ax.plot(dx, dy, 'r^', markersize=8)
        ax.annotate(callsign, (dx, dy), color='red',
                    fontsize=6, textcoords="offset points", xytext=(4, 4))

    ax.set_xlim(-10, 10)
    ax.set_ylim(-10, 10)
    ax.set_title('LIVE RADAR', color='green', fontsize=16)
    ax.tick_params(colors='green')
    for spine in ax.spines.values():
        spine.set_edgecolor('green')

    plt.pause(0.1)   # small pause to render
    time.sleep(10)   # fetch new data every 10 seconds
