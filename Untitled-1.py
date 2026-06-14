import math
import matplotlib.pyplot as plt
import numpy as np

msg = "88D4840D658B986D0B3BD25000000"
msg1 = "8D4840D658B986D0B3BD35000000"
charset = "#ABCDEFGHIJKLMNOPQRSTUVWXYZ#####_###############0123456789######"
binry1=bin(int(msg1,16))[2:].zfill(112)
data1  = binry1[32:88]

binry = bin(int(msg, 16))[2:].zfill(112)
df = int(binry[0:5], 2)
icao = binry[8:32]
icao_hex = format(int(icao, 2), "06X")
data = binry[32:88]
tc = int(data[0:5], 2)

print("DF:", df)
print("ICAO:", icao_hex)
print("TC:", tc)

if df == 17 and 1 <= tc <= 4:
    callsign_bits = data[8:56]
    char = ""
    for i in range(0, 48, 6):
        chunk = callsign_bits[i:i+6]
        idx = int(chunk, 2)
        char += charset[idx]
    print("Callsign:", char.replace("#", "").replace("_", "").strip())

elif df == 17 and tc == 19:
    ew_dir = int(data[13:14], 2)
    ew_vel = int(data[14:24], 2)
    ns_dir = int(data[24:25], 2)
    ns_vel = int(data[25:35], 2)

    ew = ew_vel if ew_dir == 0 else -ew_vel
    ns = ns_vel if ns_dir == 0 else -ns_vel

    speed = math.sqrt(ew**2 + ns**2)

    heading = math.atan2(ew, ns)
    heading = math.degrees(heading)
    heading = (heading + 360) % 360

    vrs = int(data[35:36], 2)
    vr = int(data[36:45], 2)
    vr = vr if vrs == 0 else -vr

    

    print("Speed:", round(speed), "knots")
    print("Heading:", round(heading, 1), "degrees")
    print("Vertical rate:", vr, "ft/min")

else:
    print("Not a supported message type, TC is", tc)



f = int(data[21:22], 2)
lat = int(data[22:39], 2)
lon = int(data[39:56], 2)

print("F:", f)
print("LAT:", lat)
print("LON:", lon)

f1 = int(data1[21:22], 2)
lat1 = int(data1[22:39], 2)
lon1 = int(data1[39:56], 2)

print("F:", f1)
print("LAT:", lat1)
print("LON:", lon1)



lat_even = 92095
lon_even = 88385
lat_odd  = 88385
lon_odd  = 93745

NZ = 15

dlat_even = 360 / (4 * NZ)
dlat_odd  = 360 / (4 * NZ - 1)

# Step 1 - latitude index
j = math.floor(59 * (lat_even / 131072) - 60 * (lat_odd / 131072) + 0.5)

# Step 2 - actual latitudes
lat_e = dlat_even * (j % 60 + lat_even / 131072)
lat_o = dlat_odd  * (j % 59 + lat_odd  / 131072)

# Step 3 - longitude zone
def NL(lat):
    if abs(lat) >= 87.0: return 1
    return math.floor(2 * math.pi / math.acos(1 - (1 - math.cos(math.pi / (2 * NZ))) / math.cos(math.pi * lat / 180) ** 2))

nl_e = NL(lat_e)
nl_o = NL(lat_o)

# Step 4 - longitude
m = math.floor(lon_even * (nl_e - 1) / 131072 - lon_odd * nl_e / 131072 + 0.5)

n_e = max(nl_e, 1)
n_o = max(nl_o - 1, 1)

dlon_even = 360 / n_e
dlon_odd  = 360 / n_o

lon_e = dlon_even * (m % n_e + lon_even / 131072)
lon_o = dlon_odd  * (m % n_o + lon_odd  / 131072)
if lon_e > 180: lon_e -= 360
if lon_o > 180: lon_o -= 360

print("Latitude even:", lat_e)
print("Latitude odd:", lat_o)
print("Longitude even:", lon_e)
print("Longitude odd:", lon_o)



# your existing decoding code...
# at the end you'll have lat_o, lon_o, lat_e, lon_e

# use most recent frame
lat = lat_o
lon = lon_o

# then plot
my_lat = 28
my_lon = 77



# relative position
dx = lon - my_lon
dy = lat - my_lat

fig, ax = plt.subplots(figsize=(8, 8))
ax.set_facecolor('black')
fig.patch.set_facecolor('black')

# radar circles
for r in [10, 20, 30, 40, 50]:
    circle = plt.Circle((0, 0), r, color='green', fill=False, linewidth=0.5, alpha=0.5)
    ax.add_patch(circle)

# crosshairs
ax.axhline(0, color='green', linewidth=0.5, alpha=0.5)
ax.axvline(0, color='green', linewidth=0.5, alpha=0.5)

# you at center
ax.plot(0, 0, 'gs', markersize=10)
ax.annotate('Me', (0, 0), color='green', textcoords="offset points", xytext=(8, 8))

# aircraft
ax.plot(dx, dy, 'r^', markersize=12)
ax.annotate(f'Aircraft\n({lat:.2f}°N, {lon:.2f}°E)', (dx, dy),
            color='red', textcoords="offset points", xytext=(8, 8))

# line from center to aircraft
ax.plot([0, dx], [0, dy], 'g--', linewidth=0.8, alpha=0.7)

ax.set_xlim(-50, 50)
ax.set_ylim(-50, 50)
ax.set_title('RADAR', color='green', fontsize=16)
ax.tick_params(colors='green')
for spine in ax.spines.values():
    spine.set_edgecolor('green')

plt.tight_layout()
plt.show()