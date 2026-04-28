import pandas as pd
import ast
from collections import Counter
from datetime import datetime

# =========================
# timestamp and file paths
# =========================

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
root_output_path = f"data/txt/top_50_roots_{timestamp}.txt"
topic_output_path = f"data/txt/top_50_topics_{timestamp}.txt"
file_paths = [
    "data/pkl/topicdf_2.pkl",
    "data/pkl/topicdf_3.pkl",
    "data/pkl/topicdf_6.pkl"
]

N = 50  # number of top items to save
# =========================
# Support functions
# =========================

def root_topic_counts(topic_dict):
    roots = []
    if not isinstance(topic_dict, dict):
        return {}
    #roots = [k.split('/')[0] for k in topic_dict.keys()]
    for k in topic_dict.keys():
        if k.split('/')[0]=='': # empty root managed as special case
            second_part=k.split('/')[1] if len(k.split('/'))>1 else ''
            roots.append(second_part)
        else:
            roots.append(k.split('/')[0])
    return dict(Counter(roots))

def extract_all_topics(df):
    all_topics = []
    for d in df["topic_dict"]:
        if isinstance(d, dict):
            all_topics.extend(list(d.keys()))
    return all_topics

# =========================
# 1. DataFrame loading
# =========================

dfs = []

for path in file_paths:
    df_temp = pd.read_pickle(path, compression="gzip")
    df_temp['topic_dict'] = df_temp['topic_list'].apply(ast.literal_eval)
    df_temp['root_topic_counts'] = df_temp['topic_dict'].apply(root_topic_counts)
    dfs.append(df_temp)

df = pd.concat(dfs, ignore_index=True)
df['topic_dict'] = df['topic_list'].apply(ast.literal_eval)
df['root_topic_counts'] = df['topic_dict'].apply(root_topic_counts)

# =========================
# 2. Extract and count all topics and roots
# =========================

all_topics = extract_all_topics(df)

# frequency of all topics
topic_freq = Counter(all_topics)
topic_freq_df = pd.DataFrame(topic_freq.items(), columns=["topic", "count"])
topic_freq_df = topic_freq_df.sort_values(by="count", ascending=False).reset_index(drop=True)

# Frequency of all roots
all_roots = []
for t in all_topics:
        if t.split('/')[0]=='': # empty root managed as special case
            second_part=t.split('/')[1] if len(t.split('/'))>1 else ''
            all_roots.append(f"/{second_part}")
        else:
            all_roots.append(t.split('/')[0])
root_freq = Counter(all_roots)
root_freq_df = pd.DataFrame(root_freq.items(), columns=["root", "count"])
root_freq_df = root_freq_df.sort_values(by="count", ascending=False).reset_index(drop=True)

# =========================
# 3. SAVE FILES TOP 50
# =========================

# Save Top 50 roots
with open(root_output_path, "w", encoding="utf-8") as f:
    for i, row in root_freq_df.head(N).iterrows():
        f.write(f"{row['root']}: {row['count']}\n")

# Save Top 50 topics
with open(topic_output_path, "w", encoding="utf-8") as f:
    for i, row in topic_freq_df.head(N).iterrows():
        f.write(f"{row['topic']}: {row['count']}\n")

# =========================
# 4. Analysis of top 50 roots sub-topics composition
# =========================

print("\nTOP 50 ROOT COMPOSITION:")
top50_roots = root_freq_df.head(N)["root"].tolist()

for root in top50_roots:
    # find all topics starting with this root
    related_topics = [t for t in all_topics if t.startswith(root + '/')]
    sub_freq = Counter(related_topics)
    sub_df = pd.DataFrame(sub_freq.items(), columns=["topic", "count"]).sort_values(by="count", ascending=False)
    
    print(f"\n--- ROOT: {root} ---")
    print(f"Totale topic secondari: {len(sub_df)}")
    for i, row in sub_df.head(5).iterrows():
        print(f"  {row['topic']}   (count={row['count']})")


# =========================
# 5. END
# =========================
print("\nFiles saved:")
print(f" - Top 50 roots: {root_output_path}")
print(f" - Top 50 topics: {topic_output_path}")
