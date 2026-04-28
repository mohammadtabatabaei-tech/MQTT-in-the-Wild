import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import json
import glob
import os
import ast

# ==========================================
# CONFIGURATION
# ==========================================
INPUT_DIR = "data/json"
OUTPUT_DIR = "data/analysis_results"
os.makedirs(OUTPUT_DIR, exist_ok=True)

sns.set_theme(style="whitegrid")
plt.rcParams.update({'font.size': 12})

# ==========================================
# 1. DATA LOADING & PREPROCESSING
# ==========================================
def load_and_prep_data(input_dir):
    all_files = glob.glob(os.path.join(input_dir, "*.json"))
    df_list = []
    
    print(f"Loading {len(all_files)} JSON files...")
    for filename in all_files:
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if data:
                temp_df = pd.DataFrame(data)
                df_list.append(temp_df)
        except Exception as e:
            print(f"Skipping {filename}: {e}")
            
    if not df_list:
        return pd.DataFrame()

    df = pd.concat(df_list, ignore_index=True)
    
    
    # 1. Topic Features 
    # "Topic Size" = number of levels (slashes + 1)
    df['topic_levels'] = df['topic'].apply(lambda x: len(x.split('/')))
    # "Topic Length" = number of bytes
    df['topic_len_bytes'] = df['topic'].apply(len)
    # "Root Topic" = first part of the topic
    df['root_topic'] = df['topic'].apply(lambda x: x.split('/')[0])

    # 2. Payload Classification 
    def classify_payload(row):
        # This avoids errors caused by the 200-char truncation.
        incoming_type = str(row.get('payload_type', '')).lower()
        
        if incoming_type in ['json', 'numeric', 'bool']:
            return incoming_type.capitalize() 
            
        if incoming_type == 'binary':
            return 'Binary/Unknown'
        
        text = str(row.get('payload_text', '')).strip()
        if not text:
            return 'Empty'
            
        if text.lower() in ['true', 'false', '0', '1', 'on', 'off']:
            return 'Bool'
            
        return 'String'

    print("Classifying payloads...")
    df['refined_type'] = df.apply(classify_payload, axis=1)
    # 3. Payload/Topic Ratio 
    # Avoid division by zero
    df['payload_topic_ratio'] = df['payload_length'] / df['topic_len_bytes'].replace(0, 1)

    return df

# ==========================================
# 2. PLOTTING FUNCTIONS 
# ==========================================

def plot_cdf(data, column, xlabel, filename, log_x=True):
    """
    Generates a CDF plot 
    """
    if data[column].empty:
        return

    plt.figure(figsize=(7, 5))
    
    # Calculate CDF
    sorted_data = np.sort(data[column])
    yvals = np.arange(len(sorted_data)) / float(len(sorted_data) - 1)
    
    plt.plot(sorted_data, yvals, linewidth=2, color='tab:blue', label='Total Traffic')
    
    if log_x:
        plt.xscale('log')
        
    plt.xlabel(xlabel)
    plt.ylabel('CDF (Probability)')
    plt.title(f'CDF of {xlabel}')
    plt.grid(True, which="both", ls="-", alpha=0.5)
    plt.legend()
    
    save_path = os.path.join(OUTPUT_DIR, filename)
    plt.savefig(save_path)
    print(f"Saved: {save_path}")
    plt.close()

def plot_bar_distribution(series, title, xlabel, filename, top_n=None):
    """Generates Bar charts """
    plt.figure(figsize=(8, 5))
    
    counts = series.value_counts(normalize=True) * 100
    if top_n:
        counts = counts.head(top_n)
        
    sns.barplot(x=counts.index, y=counts.values, palette='viridis')
    
    plt.title(title)
    plt.ylabel('Percentage of Messages (%)')
    plt.xlabel(xlabel)
    plt.xticks(rotation=45)
    
    save_path = os.path.join(OUTPUT_DIR, filename)
    plt.savefig(save_path, bbox_inches='tight')
    print(f"Saved: {save_path}")
    plt.close()

# ==========================================
# 3. EXECUTION
# ==========================================

if __name__ == "__main__":
    print("Starting 'MQTT in the Wild' Replication Analysis")
    
    df = load_and_prep_data(INPUT_DIR)
    
    if df.empty:
        print("No data found. Run traffic_analisys.py first.")
        exit()

    print(f"\nAnalyze {len(df)} total messages across {df['broker'].nunique()} brokers.")

    # BROKER ACTIVITY
    # raffic Volume CDF
    # We aggregate bytes per broker first
    broker_traffic = df.groupby('broker')['payload_length'].sum()
    plot_cdf(pd.DataFrame({'bytes': broker_traffic}), 'bytes', 
             'Traffic Volume per Broker (Bytes)', 'fig3_traffic_volume_cdf.png')

    # TOPIC ANALYSIS
    # Top Root Topics
    # Exclude 'meraki' if it dominates, as per paper 
    plot_bar_distribution(df['root_topic'], 
                          'Top 15 Root Topics (Frequency)', 
                          'Root Topic', 
                          'fig7_top_roots.png', top_n=15)

    # Figure 8a: Topic Length CDF
    plot_cdf(df, 'topic_len_bytes', 'Topic Length (bytes)', 'fig8a_topic_length_cdf.png')

    # Figure 8b: Topic Size (Levels) CDF
    plot_cdf(df, 'topic_levels', 'Topic Size (number of levels)', 'fig8b_topic_size_cdf.png')

    # MESSAGE ANALYSIS
    # Figure 9: Payload Type Distribution
    plot_bar_distribution(df['refined_type'], 
                          'Payload Type Distribution', 
                          'Payload Type', 
                          'fig9_payload_types.png')

    # Figure 10a: Payload Length CDF
    plot_cdf(df, 'payload_length', 'Payload Length (Bytes)', 'fig10a_payload_length_cdf.png')

    # Figure 10b: Payload/Topic Ratio CDF
    plot_cdf(df, 'payload_topic_ratio', 'Payload/Topic Ratio', 'fig10b_ratio_cdf.png')

    # QoS and Retain Stats (Text Output)
    print("\n QoS Levels")
    qos_dist = df['qos'].value_counts(normalize=True) * 100
    print(qos_dist)
    
    print("\n Retain Flag")
    retain_dist = df['retain'].value_counts(normalize=True) * 100
    print(retain_dist)

    print("\n Analysis Complete.")