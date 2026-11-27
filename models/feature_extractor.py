import pandas as pd

import numpy as np

from datetime import datetime

flows = {}

def create_flow_key(source_ip, destination_ip,
                    source_port, destination_port, protocol):

    endpoint1 = (
        source_ip,
        source_port
    )

    endpoint2 = (
        destination_ip,
        destination_port
    )

    if endpoint1 <= endpoint2:
        return (
            source_ip,
            source_port,
            destination_ip,
            destination_port,
            protocol
        )
    else:
        return (
            destination_ip,
            destination_port,
            source_ip,
            source_port,
            protocol
        )

packets = pd.read_csv("../captured_packets.csv")

for index, packet in packets.iterrows():

    source_ip = packet["Source IP"]
    destination_ip = packet["Destination IP"]
    source_port = packet["Source Port"]
    destination_port = packet["Destination Port"]
    protocol = packet["Protocol"]
    packet_length = packet["Packet Length"]
    tcp_window = packet["TCP Window Size"]
    tcp_header_length = packet["TCP Header Length"]
    tcp_payload_size = packet["TCP Payload Size"]
    ip_header_length = packet["IP Header Length"]

    tcp_flags = str(packet["TCP Flags"])

    packet_time = datetime.strptime(
        str(packet["Time"]),
        "%Y-%m-%d %H:%M:%S.%f"
    )
    
    flow_key = create_flow_key(
        source_ip,
        destination_ip,
        source_port,
        destination_port,
        protocol
    )

    ip_header_length = 20

    if protocol == "TCP":
        if not pd.isna(tcp_header_length):
            tcp_header_length = int(tcp_header_length)
        else:
            tcp_header_length = 20

        header_length = ip_header_length + tcp_header_length

    elif protocol == "UDP":
        header_length = ip_header_length + 8

    else:
        header_length = ip_header_length

    if flow_key not in flows:

        flows[flow_key] = {
            "source_ip": source_ip,
            "destination_ip": destination_ip,
            "source_port": source_port,
            "destination_port": destination_port,

            "packet_count": 1,
            "total_bytes": packet_length,

            "forward_packets": 0,
            "backward_packets": 0,

            "forward_bytes": 0,
            "backward_bytes": 0,

            "forward_header_length": 0,
            "backward_header_length": 0,

            "fin_flag_count": 0,
            "psh_flag_count": 0,
            "ack_flag_count": 0,

            "forward_tcp_windows": [],
            "backward_tcp_windows": [],
            "forward_segment_sizes": [],
            "forward_data_pkt_count": 0,

            "forward_lengths": [],
            "backward_lengths": [],

            "forward_times": [],
            "backward_times": [],

            "first_time": packet_time,
            "last_time": packet_time
        }

    else:

        flows[flow_key]["packet_count"] += 1
        flows[flow_key]["total_bytes"] += packet_length
        flows[flow_key]["last_time"] = packet_time

    
    if "F" in tcp_flags:
        flows[flow_key]["fin_flag_count"] += 1

    if "P" in tcp_flags:
        flows[flow_key]["psh_flag_count"] += 1

    if "A" in tcp_flags:
        flows[flow_key]["ack_flag_count"] += 1

    if (
        source_ip == flows[flow_key]["source_ip"]
        and source_port == flows[flow_key]["source_port"]
    ):

        flows[flow_key]["forward_packets"] += 1
        flows[flow_key]["forward_bytes"] += packet_length
        flows[flow_key]["forward_header_length"] += header_length

        flows[flow_key]["forward_lengths"].append(
            packet_length
        )

        flows[flow_key]["forward_times"].append(
            packet_time
        )
        flows[flow_key]["forward_tcp_windows"].append(
            tcp_window
        )
        flows[flow_key]["forward_segment_sizes"].append(
            header_length
        )
        if tcp_payload_size > 0:
            flows[flow_key]["forward_data_pkt_count"] += 1
    
    else:

        flows[flow_key]["backward_packets"] += 1
        flows[flow_key]["backward_bytes"] += packet_length
        flows[flow_key]["backward_header_length"] += header_length

        flows[flow_key]["backward_lengths"].append(
            packet_length
        )

        flows[flow_key]["backward_times"].append(
            packet_time
        )
        flows[flow_key]["backward_tcp_windows"].append(
            tcp_window
        )

feature_rows = []

for flow_key, value in flows.items():

    duration = (
        value["last_time"] - value["first_time"]
    ).total_seconds() * 1000000

    duration_seconds = duration / 1000000

    if duration_seconds > 0:

        fwd_packets_per_second = (
            value["forward_packets"] / duration_seconds
        )

        bwd_packets_per_second = (
            value["backward_packets"] / duration_seconds
        )

    else:

        fwd_packets_per_second = 0
        bwd_packets_per_second = 0

    if duration_seconds > 0:

        flow_bytes_per_second = (
        value["total_bytes"] / duration_seconds
        )

        flow_packets_per_second = (
        value["packet_count"] / duration_seconds
        )

    else:

        flow_bytes_per_second = 0
        flow_packets_per_second = 0

    if duration_seconds > 0:
        packets_per_second = value["packet_count"] / duration_seconds
        bytes_per_second = value["total_bytes"] / duration_seconds
    else:
        packets_per_second = 0
        bytes_per_second = 0

    average_packet_length = (
        value["total_bytes"] / value["packet_count"]
    )

    forward_lengths = value["forward_lengths"]
    backward_lengths = value["backward_lengths"]

    fwd_max = max(forward_lengths)
    fwd_min = min(forward_lengths)
    fwd_mean = sum(forward_lengths) / len(forward_lengths)

    if len(forward_lengths) > 1:
        fwd_std = pd.Series(forward_lengths).std()
    else:
        fwd_std = 0

    if backward_lengths:
        bwd_max = max(backward_lengths)
        bwd_min = min(backward_lengths)
        bwd_mean = sum(backward_lengths) / len(backward_lengths)

        if len(backward_lengths) > 1:
            bwd_std = pd.Series(backward_lengths).std()
        else:
            bwd_std = 0

    else:
        bwd_max = 0
        bwd_min = 0
        bwd_mean = 0
        bwd_std = 0

    all_times = sorted(
        value["forward_times"]
        + value["backward_times"]
    )

    iat_values = []

    for i in range(1, len(all_times)):

        iat = (
            all_times[i] - all_times[i - 1]
        ).total_seconds() * 1000000

        iat_values.append(iat)

    if iat_values:

        flow_iat_mean = sum(iat_values) / len(iat_values)

        flow_iat_max = max(iat_values)
        flow_iat_min = min(iat_values)

        if len(iat_values) > 1:
            flow_iat_std = pd.Series(iat_values).std()
        else:
            flow_iat_std = 0

    else:

        flow_iat_mean = 0
        flow_iat_std = 0
        flow_iat_max = 0
        flow_iat_min = 0

    forward_times = sorted(value["forward_times"])

    fwd_iat_values = []

    for i in range(1, len(forward_times)):

        iat = (
            forward_times[i] - forward_times[i - 1]
        ).total_seconds() * 1000000

        fwd_iat_values.append(iat)

    if fwd_iat_values:

        fwd_iat_total = sum(fwd_iat_values)
        fwd_iat_mean = fwd_iat_total / len(fwd_iat_values)
        fwd_iat_max = max(fwd_iat_values)
        fwd_iat_min = min(fwd_iat_values)

        if len(fwd_iat_values) > 1:
            fwd_iat_std = pd.Series(fwd_iat_values).std()
        else:
            fwd_iat_std = 0

    else:

        fwd_iat_total = 0
        fwd_iat_mean = 0
        fwd_iat_std = 0
        fwd_iat_max = 0
        fwd_iat_min = 0

    backward_times = sorted(value["backward_times"])

    bwd_iat_values = []

    for i in range(1, len(backward_times)):

        iat = (
            backward_times[i] - backward_times[i - 1]
        ).total_seconds() * 1000000

        bwd_iat_values.append(iat)

    if bwd_iat_values:

        bwd_iat_total = sum(bwd_iat_values)
        bwd_iat_mean = bwd_iat_total / len(bwd_iat_values)
        bwd_iat_max = max(bwd_iat_values)
        bwd_iat_min = min(bwd_iat_values)

        if len(bwd_iat_values) > 1:
            bwd_iat_std = pd.Series(bwd_iat_values).std()
        else:
            bwd_iat_std = 0

    else:

        bwd_iat_total = 0
        bwd_iat_mean = 0
        bwd_iat_std = 0
        bwd_iat_max = 0
        bwd_iat_min = 0

    all_packet_lengths = (
        value["forward_lengths"]
        + value["backward_lengths"]
    )

    packet_min = min(all_packet_lengths)
    packet_max = max(all_packet_lengths)
    packet_mean = (
        sum(all_packet_lengths) / len(all_packet_lengths)
    )

    if len(all_packet_lengths) > 1:
        packet_std = pd.Series(all_packet_lengths).std()
        packet_variance = pd.Series(all_packet_lengths).var()
    else:
        packet_std = 0
        packet_variance = 0

    all_times = sorted(
        value["forward_times"] + value["backward_times"]
    )

    active_durations = []
    idle_durations = []

    activity_timeout = 5

    if len(all_times) > 1:

        active_start = all_times[0]
        active_end = all_times[0]

        for i in range(1, len(all_times)):

            gap = (
                all_times[i] - all_times[i - 1]
            ).total_seconds()

            if gap > activity_timeout:

                active_duration = (
                    active_end - active_start
                ).total_seconds()

                if active_duration > 0:
                    active_durations.append(
                        active_duration * 1_000_000
                    )

                idle_durations.append(
                    gap * 1_000_000
                )

                active_start = all_times[i]

            active_end = all_times[i]

        final_active_duration = (
            active_end - active_start
        ).total_seconds()

        if final_active_duration > 0:
            active_durations.append(
                final_active_duration * 1_000_000
            )

    active_mean = (
        sum(active_durations) / len(active_durations)
        if active_durations else 0
    )

    active_max = max(active_durations) if active_durations else 0
    active_min = min(active_durations) if active_durations else 0

    idle_mean = (
        sum(idle_durations) / len(idle_durations)
        if idle_durations else 0
    )

    idle_max = max(idle_durations) if idle_durations else 0
    idle_min = min(idle_durations) if idle_durations else 0

    feature_rows.append({
        "Destination Port": value["destination_port"],
        "Flow Duration": duration_seconds * 1_000_000,

        "Total Fwd Packets": value["forward_packets"],
        "Total Length of Fwd Packets": value["forward_bytes"],

        "Fwd Packet Length Max": fwd_max,
        "Fwd Packet Length Min": fwd_min,
        "Fwd Packet Length Mean": fwd_mean,
        "Fwd Packet Length Std": fwd_std,

        "Bwd Packet Length Max": bwd_max,
        "Bwd Packet Length Min": bwd_min,
        "Bwd Packet Length Mean": bwd_mean,
        "Bwd Packet Length Std": bwd_std,

        "Flow Bytes/s": flow_bytes_per_second,
        "Flow Packets/s": flow_packets_per_second,
        "Flow IAT Mean": flow_iat_mean,
        "Flow IAT Std": flow_iat_std,
        "Flow IAT Max": flow_iat_max,
        "Flow IAT Min": flow_iat_min,

        "Fwd IAT Total": fwd_iat_total,
        "Fwd IAT Mean": fwd_iat_mean,
        "Fwd IAT Std": fwd_iat_std,
        "Fwd IAT Max": fwd_iat_max,
        "Fwd IAT Min": fwd_iat_min,

        "Bwd IAT Total": bwd_iat_total,
        "Bwd IAT Mean": bwd_iat_mean,
        "Bwd IAT Std": bwd_iat_std,
        "Bwd IAT Max": bwd_iat_max,
        "Bwd IAT Min": bwd_iat_min,

        "Fwd Header Length": value["forward_header_length"],
        "Bwd Header Length": value["backward_header_length"],

        "Fwd Packets/s": fwd_packets_per_second,
        "Bwd Packets/s": bwd_packets_per_second,

        "Min Packet Length": packet_min,
        "Max Packet Length": packet_max,
        "Packet Length Mean": packet_mean,
        "Packet Length Std": packet_std,
        "Packet Length Variance": packet_variance,

        "FIN Flag Count": value["fin_flag_count"],
        "PSH Flag Count": value["psh_flag_count"],
        "ACK Flag Count": value["ack_flag_count"],
        "Average Packet Size": average_packet_length,

        "Subflow Fwd Bytes": value["forward_bytes"],

        "Init_Win_bytes_forward": (
            next(
                (x for x in value["forward_tcp_windows"]
                if pd.notna(x)),
                -1
            )
        ),

        "Init_Win_bytes_backward": (
            next(
                (x for x in value["backward_tcp_windows"]
                if pd.notna(x)),
                -1
            )
        ),

        "act_data_pkt_fwd": value["forward_data_pkt_count"],

        "min_seg_size_forward": (
            min(value["forward_segment_sizes"])
            if value["forward_segment_sizes"] else -1
        ),

        "Active Mean": active_mean,
        "Active Max": active_max,
        "Active Min": active_min,
        "Idle Mean": idle_mean,
        "Idle Max": idle_max,
        "Idle Min": idle_min
    })
    
features = pd.DataFrame(feature_rows)

print("\nInfinite Values:")
print(
    np.isinf(
        features.select_dtypes(include="number")
    ).sum()
)

print("\nFeature Dataset:")
print(features.head())

print("\nFeature Shape:")
print(features.shape)

print("\nFeature Columns:")
print(features.columns)

features.to_csv("../data/flow_extractor.csv",index=False)

print("\nFeature dataset saved successfully!")

print("\nFeature data types:")
print(features.dtypes)

print("\nMissing Values:")
print(features.isnull().sum())