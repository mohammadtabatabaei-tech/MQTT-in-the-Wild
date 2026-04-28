# The Pulse of MQTT in the Wild: Large-Scale Traffic Analysis

This repository contains the measurement framework and data analysis tools developed for a large-scale empirical study on the **Message Queue Telemetry Transport (MQTT)** protocol.

By scanning the IPv4 address space, this project identifies active brokers and analyzes billions of messages to understand real-world IoT communication patterns.

## 📊 Project Overview

While MQTT is the de facto standard for the Internet of Things, most research relies on controlled environments. This project captures the *natural* behavior of MQTT by analyzing:

- **Scale:** 14,386 active brokers identified across the global IPv4 space.
- **Volume:** 3.2 billion messages collected over a two-week observation period.
- **Scope:** Analysis of broker throughput, topic hierarchical structures, payload compositions, and Quality of Service, QoS, configurations.

## 🚀 Key Findings

- **The “Mice vs. Elephants” Pattern:** A small subset of brokers, known as Elephants, drive the majority of global traffic, while 80% of brokers, known as Mice, operate at extremely low throughput.
- **Protocol Efficiency:** 88% of messages utilize QoS 0, prioritizing low latency over delivery guarantees.
- **Payload Dominance:** Structured formats such as JSON and strings dominate the landscape, though industrial protocols like Sparkplug B introduce significant binary traffic through Protobuf.
- **Industrial Influence:** Approximately 40% of captured traffic belongs to the Sparkplug B industrial IoT standard.

## 🛠 Repository Structure

The project is divided into a measurement framework and a post-collection analysis suite.

| Folder/File | Description |
| --- | --- |
| `src/traffic_analysis.py` | Multi-threaded MQTT collector that connects to public brokers, such as HiveMQ and EMQX, to capture real-time traffic. |
| `src/analisys_pkl_file.py` | Data processing script that extracts and ranks the most frequent root and full topics from large pickle datasets. |
| `docs/MQTT_in_the_wild.pdf` | Full academic paper detailing the methodology and results. |
| `docs/MQTT_V6.pptx.pdf` | Project presentation with visual breakdowns of traffic distributions. |
| `data/` | Due to size constraints, raw 800 GB datasets are not included. Sample metadata structures are provided. |

## 💻 Technical Implementation

### 1. Traffic Monitoring

The collector uses a Python-based framework leveraging the Eclipse Paho MQTT library. It features:

- Parallel thread management, with one thread per broker.
- Dynamic payload classification, identifying Boolean, Numeric, JSON, String, or Binary payloads.
- Automatic JSON export of message metadata, including timestamps, QoS flags, and retain status.

### 2. Analytical Pipeline

The analysis script processes serialized `.pkl` files to:

- Extract hierarchical topic structures.
- Identify root topics to determine the dominant application domains, such as Home Assistant, Meraki, and Tasmota.
- Generate frequency tables for the top 50 most active topics.

## 🔧 Setup & Usage

### Prerequisites

- Python 3.8+
- `pandas`
- `paho-mqtt`
- `ast`

> **Note:** `ast` is part of the Python standard library and does not need to be installed separately.

### Installation

```bash
pip install pandas paho-mqtt
```

### Running the Collector

```bash
python src/traffic_analysis.py
```

The collector will run for a configured duration, defaulting to 60 minutes, and save results to:

```text
data/json/
```

## 📜 Ethical Considerations

This study follows the principles of the Menlo Report. All data was collected from publicly accessible brokers without bypassing authentication, and no private message content was stored or interpreted beyond format analysis.

## 🎓 Acknowledgements

Developed as part of a Master's research lab project at **Politecnico di Milano**.
