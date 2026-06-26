import math
import matplotlib.pyplot as plt
from scapy.all import rdpcap, UDP, TCP

# --- ADS-B CPR Constants ---
NZ = 15
DLAT_EVEN = 360 / (4 * NZ)
DLAT_ODD = 360 / (4 * NZ - 1)
CHARSET = "#ABCDEFGHIJKLMNOPQRSTUVWXYZ#####_###############0123456789######"

# --- CONFIGURATION ---
MY_LAT = 28.4
MY_LON = 77.2
RADAR_RANGE = 1.0  # Adjust based on how far away your captured planes are

class AircraftState:
    """Manages the tracked state of a unique aircraft address."""
    def __init__(self, icao):
        self.icao = icao
        self.callsign = "UNKNOWN"
        self.speed = None
        self.heading = None
        
        self.lat_even = None
        self.lon_even = None
        self.lat_odd = None
        self.lon_odd = None
        
        self.lat = None
        self.lon = None

    def calculate_position(self):
        if self.lat_even is None or self.lat_odd is None:
            return

        j = math.floor(59 * (self.lat_even / 131072) - 60 * (self.lat_odd / 131072) + 0.5)
        lat_e = DLAT_EVEN * (j % 60 + self.lat_even / 131072)
        lat_o = DLAT_ODD * (j % 59 + self.lat_odd / 131072)

        if lat_e >= 270: lat_e -= 360
        if lat_o >= 270: lat_o -= 360

        def NL(lat_val):
            if abs(lat_val) >= 87.0: return 1
            denom = math.cos(math.pi * lat_val / 180) ** 2
            if denom == 0: return 1
            cos_arg = (1 - math.cos(math.pi / (2 * NZ))) / denom
            acos_input = 1 - cos_arg
            if acos_input < -1.0: acos_input = -1.0
            if acos_input > 1.0: acos_input = 1.0
            return math.floor(2 * math.pi / math.acos(acos_input))

        nl_e = NL(lat_e)
        nl_o = NL(lat_o)

        m = math.floor(self.lon_even * (nl_e - 1) / 131072 - self.lon_odd * nl_e / 131072 + 0.5)
        n_o = max(nl_o, 1)
        dlon_odd = 360 / n_o
        
        lon_o = dlon_odd * (m % n_o + self.lon_odd / 131072)
        if lon_o > 180: lon_o -= 360

        self.lat = lat_o
        self.lon = lon_o


def process_message(hex_msg, fleet):
    hex_msg = hex_msg.strip()
    if len(hex_msg) != 28: return

    try:
        bin_msg = bin(int(hex_msg, 16))[2:].zfill(112)
    except ValueError: return

    df = int(bin_msg[0:5], 2)
    if df != 17: return  # Filter for standard DF=17 ADS-B

    icao = format(int(bin_msg[8:32], 2), "06X")
    data = bin_msg[32:88]  # Explicit clean 56-bit data slice
    tc = int(data[0:5], 2)

    if icao not in fleet:
        fleet[icao] = AircraftState(icao)
    ac = fleet[icao]

    # Type 1-4: Aircraft Identity
    if 1 <= tc <= 4:
        callsign_bits = data[8:56]
        callsign_str = ""
        for i in range(0, 48, 6):
            idx = int(callsign_bits[i:i+6], 2)
            callsign_str += CHARSET[idx]
        ac.callsign = callsign_str.replace("#", "").replace("_", "").strip()

    # Type 19: Airborne Velocity
    elif tc == 19:
        ew_dir = int(data[13:14], 2)
        ew_vel = int(data[14:24], 2)
        ns_dir = int(data[24:25], 2)
        ns_vel = int(data[25:35], 2)
        ew = ew_vel if ew_dir == 0 else -ew_vel
        ns = ns_vel if ns_dir == 0 else -ns_vel
        ac.speed = math.sqrt(ew**2 + ns**2)
        ac.heading = (math.degrees(math.atan2(ew, ns)) + 360) % 360

    # Type 9-18: Airborne Position (CPR)
    elif 9 <= tc <= 18:
        f_flag = int(data[21:22], 2)
        lat_bits = int(data[22:39], 2)
        lon_bits = int(data[39:56], 2)

        if f_flag == 0:
            ac.lat_even = lat_bits
            ac.lon_even = lon_bits
        else:
            ac.lat_odd = lat_bits
            ac.lon_odd = lon_bits

        ac.calculate_position()


def clean_payload_to_hex(raw_bytes):
    """
    Parses raw network bytes into clean 28-character hex strings.
    Handles network formats like AVR raw (e.g., b'*8D4840D6...\n') 
    or basic raw binary strings.
    """
    try:
        # If it's standard AVR raw format ASCII text, it starts with '*' and ends with ';' or '\n'
        decoded_text = raw_bytes.decode('utf-8', errors='ignore').strip()
        if decoded_text.startswith('*'):
            clean_hex = decoded_text.replace('*', '').replace(';', '')
            return clean_hex[:28]
        
        # If it's direct raw binary payload bytes, convert directly to hex string
        return raw_bytes.hex().upper()[:28]
    except Exception:
        return ""


if __name__ == "__main__":
    pcap_filename = "adsb_traffic.pcap"  # Replace with your actual pcap file path
    
    try:
        print(f"[+] Loading and reading packets from {pcap_filename}...")
        packets = rdpcap(pcap_filename)
    except FileNotFoundError:
        print(f"[-] Error: Could not find '{pcap_filename}'. Make sure it's in this folder!")
        exit()

    tracked_fleet = {}
    
    plt.ion()  # Turn on dynamic interactive mode
    fig, ax = plt.subplots(figsize=(8, 8))
    
    packet_count = 0
    for pkt in packets:
        # Check if the packet contains raw payload data over UDP or TCP
        if pkt.haslayer(UDP) or pkt.haslayer(TCP):
            payload_bytes = bytes(pkt[UDP].payload if pkt.haslayer(UDP) else pkt[TCP].payload)
            if not payload_bytes: continue
            
            # Extract clean hex string from network layer data bytes
            hex_message = clean_payload_to_hex(payload_bytes)
            if len(hex_message) != 28: continue
            
            packet_count += 1
            process_message(hex_message, tracked_fleet)
            
            # Draw live radar display updates every few frames
            if packet_count % 2 == 0:
                ax.clear()
                ax.set_facecolor('black')
                fig.patch.set_facecolor('black')
                
                # Radar grids
                for r in [0.2, 0.4, 0.6, 0.8, 1.0]:
                    circle = plt.Circle((0, 0), r, color='green', fill=False, linewidth=0.5, alpha=0.4)
                    ax.add_patch(circle)
                ax.axhline(0, color='green', linewidth=0.5, alpha=0.4)
                ax.axvline(0, color='green', linewidth=0.5, alpha=0.4)
                ax.plot(0, 0, 'gs', markersize=9)  # Base receiver location
                
                # Plot active aircraft states
                for icao, ac in tracked_fleet.items():
                    if ac.lat is not None and ac.lon is not None:
                        dx = ac.lon - MY_LON
                        dy = ac.lat - MY_LAT
                        
                        ax.plot(dx, dy, 'r^', markersize=11)
                        label_text = f"ICAO: {ac.icao}\nCS: {ac.callsign}\nLat: {ac.lat:.3f}°\nLon: {ac.lon:.3f}°"
                        if ac.speed:
                            label_text += f"\nSpd: {round(ac.speed)}kts | Hdg: {round(ac.heading)}°"
                            
                        ax.annotate(label_text, (dx, dy), color='red', fontsize=8,
                                    textcoords="offset points", xytext=(8, 5))
                        ax.plot([0, dx], [0, dy], 'g--', linewidth=0.5, alpha=0.3)

                ax.set_xlim(-RADAR_RANGE, RADAR_RANGE)
                ax.set_ylim(-RADAR_RANGE, RADAR_RANGE)
                ax.set_title(f"PCAP ADS-B DECODER — PACKET COUNT: {packet_count}", color='green', fontsize=12)
                ax.tick_params(colors='green')
                for spine in ax.spines.values(): spine.set_edgecolor('green')
                
                plt.draw()
                plt.pause(0.05)  # Quick pause for smooth playback speeds

    print(f"[+] Complete. Finished parsing {packet_count} operational radio packets.")
    plt.ioff()
    plt.show()
