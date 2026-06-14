import matplotlib.pyplot as plt
import numpy as np

my_lat = 28
my_lon = 77

lat = lat_o
lon = lon_o

# how far the aircraft is from us in degrees
dx = lon - my_lon  # east/west difference
dy = lat - my_lat  # north/south difference

# create the plot and set background to black
fig, ax = plt.subplots(figsize=(8, 8))
ax.set_facecolor('black')        # plot area black
fig.patch.set_facecolor('black') # outer area black

# draw range rings (like a real radar)
# each circle represents 10 degrees of distance from center
for r in [10, 20, 30, 40, 50]:
    circle = plt.Circle((0, 0), r,        # centered at origin (us)
                        color='green',
                        fill=False,        # just the outline, not filled
                        linewidth=0.5,
                        alpha=0.5)         # semi transparent
    ax.add_patch(circle)

# draw the + crosshair lines through center
ax.axhline(0, color='green', linewidth=0.5, alpha=0.5)  # horizontal line
ax.axvline(0, color='green', linewidth=0.5, alpha=0.5)  # vertical line

# plot our location as a green square at center (0,0)
ax.plot(0, 0, 'gs', markersize=10)
ax.annotate('Me', (0, 0), color='green',
            textcoords="offset points", xytext=(8, 8))  # label offset so it doesnt overlap

# plot aircraft as red triangle at its relative position
ax.plot(dx, dy, 'r^', markersize=12)
ax.annotate(f'Aircraft\n({lat:.2f}°N, {lon:.2f}°E)', (dx, dy),
            color='red',
            textcoords="offset points", xytext=(8, 8))

# draw dashed line from us to aircraft showing direction
ax.plot([0, dx], [0, dy], 'g--', linewidth=0.8, alpha=0.7)

# set the radar view limits — 50 degrees in each direction
ax.set_xlim(-50, 50)
ax.set_ylim(-50, 50)

# style the title and axis ticks green to match radar look
ax.set_title('RADAR', color='green', fontsize=16)
ax.tick_params(colors='green')

# make the border green too
for spine in ax.spines.values():
    spine.set_edgecolor('green')

plt.tight_layout()
plt.show()