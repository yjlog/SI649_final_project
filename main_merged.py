import pandas as pd
import networkx as nx
import ast
import random
import urllib.parse
import requests
import uvicorn
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from collections import Counter
from itertools import combinations
import numpy as np
from pathlib import Path

app = FastAPI()
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

random.seed(42)
np.random.seed(42)

TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
BASE_DIR = Path(__file__).resolve().parent

print("=" * 60)
print("  MERGED SERVER - Starting up...")
print("=" * 60)

# ===========================================================================
# PART 3: Actor-Movie Graph (original main.py)
# ===========================================================================
print("[P3/7] Loading actor-movie bipartite graph...")
G_p3 = nx.Graph()
try:
    df_p3 = pd.read_csv("data/tmdb_5000_credits.csv")
except FileNotFoundError:
    try:
        df_p3 = pd.read_csv("tmdb_5000_credits.csv")
    except FileNotFoundError:
        print("CRITICAL ERROR: tmdb_5000_credits.csv not found.")
        df_p3 = pd.DataFrame()

if not df_p3.empty:
    for _, row in df_p3.iterrows():
        movie_title = row.get("title")
        try:
            cast_list = ast.literal_eval(row["cast"]) if pd.notna(row.get("cast")) else []
        except (ValueError, SyntaxError):
            cast_list = []
        for cast_member in cast_list:
            actor_name = cast_member.get("name")
            if actor_name:
                G_p3.add_edge(actor_name, movie_title)

actor_lookup_p3 = {str(node).lower(): node for node in G_p3.nodes()}
print(f"  Bipartite graph: {G_p3.number_of_nodes()} nodes, {G_p3.number_of_edges()} edges")

# ===========================================================================
# PART 2: Network Theory Metrics (original network_server.py)
# ===========================================================================
print("[P2/7] Loading dataset for network metrics...")
df_nt = df_p3 if not df_p3.empty else pd.DataFrame()

movie_actors_nt = {}
actor_count_nt = Counter()
if not df_nt.empty:
    for _, row in df_nt.iterrows():
        title = str(row.get("title", "")).strip()
        if not title:
            continue
        try:
            cast = ast.literal_eval(row["cast"]) if pd.notna(row.get("cast")) else []
        except (ValueError, SyntaxError):
            cast = []
        actors = list({m["name"] for m in cast if isinstance(m, dict) and m.get("name")})
        if actors:
            movie_actors_nt[title] = actors
            for a in actors:
                actor_count_nt[a] += 1

TOTAL_ACTORS_NT = len(actor_count_nt)
TOTAL_MOVIES_NT = len(movie_actors_nt)
TOP_N_NT = 2000
top_actors_nt = {a for a, _ in actor_count_nt.most_common(TOP_N_NT)}
print(f"  Using top {TOP_N_NT} of {TOTAL_ACTORS_NT} actors")

print("[P2/7] Building actor-actor network...")
G_nt = nx.Graph()
G_nt.add_nodes_from(top_actors_nt)
edge_weights_nt = Counter()
for actors in movie_actors_nt.values():
    filtered = [a for a in actors if a in top_actors_nt]
    for a, b in combinations(sorted(filtered), 2):
        edge_weights_nt[(a, b)] += 1
for (a, b), w in edge_weights_nt.items():
    G_nt.add_edge(a, b, weight=w)
del edge_weights_nt
print(f"  {G_nt.number_of_nodes()} nodes, {G_nt.number_of_edges()} edges")

print("[P2/7] Computing network statistics...")
degrees_nt = dict(G_nt.degree())
degree_values_nt = np.array(list(degrees_nt.values()))
largest_cc_nt = max(nx.connected_components(G_nt), key=len)
G_largest_nt = G_nt.subgraph(largest_cc_nt)

print("  Sampling shortest paths...")
sample_nodes_nt = random.sample(list(largest_cc_nt), min(300, len(largest_cc_nt)))
path_lengths_nt = []
for i in range(len(sample_nodes_nt)):
    for j in range(i + 1, min(i + 15, len(sample_nodes_nt))):
        try:
            path_lengths_nt.append(
                nx.shortest_path_length(G_largest_nt, sample_nodes_nt[i], sample_nodes_nt[j])
            )
        except nx.NetworkXNoPath:
            pass
avg_path_nt = float(np.mean(path_lengths_nt)) if path_lengths_nt else 0.0

print("  Computing clustering (sampled)...")
clustering_sample_nt = random.sample(list(G_nt.nodes()), min(3000, G_nt.number_of_nodes()))
clustering_vals_nt = list(nx.clustering(G_nt, clustering_sample_nt).values())
avg_clustering_nt = float(np.mean(clustering_vals_nt))

overview_nt = {
    "total_actors": TOTAL_ACTORS_NT,
    "total_movies": TOTAL_MOVIES_NT,
    "sampled_actors": G_nt.number_of_nodes(),
    "total_connections": G_nt.number_of_edges(),
    "avg_degree": round(float(np.mean(degree_values_nt)), 2),
    "max_degree": int(np.max(degree_values_nt)),
    "median_degree": round(float(np.median(degree_values_nt)), 2),
    "avg_clustering": round(avg_clustering_nt, 4),
    "avg_shortest_path": round(avg_path_nt, 2),
    "connected_components": nx.number_connected_components(G_nt),
    "largest_component_pct": round(float(len(largest_cc_nt) / G_nt.number_of_nodes() * 100), 1),
    "density": round(float(nx.density(G_nt)), 6),
}

print("[P2/7] Computing degree distribution...")
full_degree_values_nt = list(actor_count_nt.values())
top_by_degree_nt = sorted(degrees_nt.items(), key=lambda x: x[1], reverse=True)

sorted_full_nt = np.sort(full_degree_values_nt)[::-1]
total_n_nt = len(sorted_full_nt)
ccdf_nt = np.arange(1, total_n_nt + 1) / total_n_nt

k_unique_nt, idx_unique_nt = np.unique(sorted_full_nt, return_index=True)
ccdf_unique_nt = ccdf_nt[idx_unique_nt]
ccdf_data_nt = [[int(k), float(c)] for k, c in zip(k_unique_nt, ccdf_unique_nt)]

degree_counts_nt = Counter(full_degree_values_nt)
raw_dist_nt = [[int(k), int(v)] for k, v in sorted(degree_counts_nt.items()) if v > 0]

log_bins_nt = []
min_k_nt = min(full_degree_values_nt)
max_k_nt = max(full_degree_values_nt)
lo_nt = max(min_k_nt, 1)
while lo_nt <= max_k_nt:
    hi_nt = int(lo_nt * 1.5) if lo_nt > 1 else 2
    if hi_nt <= lo_nt:
        hi_nt = lo_nt + 1
    log_bins_nt.append((lo_nt, hi_nt))
    lo_nt = hi_nt
if not log_bins_nt or log_bins_nt[-1][1] < max_k_nt:
    log_bins_nt.append((max_k_nt, max_k_nt + 1))

binned_dist_nt = []
for lo_b, hi_b in log_bins_nt:
    count = sum(v for k, v in degree_counts_nt.items() if lo_b <= k < hi_b)
    if count > 0:
        mid = (lo_b + hi_b) / 2
        binned_dist_nt.append([round(mid, 1), count])

power_law_exp_nt = None
power_law_fit_nt = None
tail_mask_nt = k_unique_nt >= np.percentile(sorted_full_nt, 90)
if tail_mask_nt.sum() > 2:
    log_k_nt = np.log(k_unique_nt[tail_mask_nt].astype(float))
    log_ccdf_nt = np.log(ccdf_unique_nt[tail_mask_nt].astype(float))
    coeffs_nt = np.polyfit(log_k_nt, log_ccdf_nt, 1)
    power_law_exp_nt = round(float(-coeffs_nt[0]), 2)
    power_law_fit_nt = {
        "slope": round(float(coeffs_nt[0]), 4),
        "intercept": round(float(coeffs_nt[1]), 4),
        "fit_x_min": float(k_unique_nt[tail_mask_nt].min()),
        "fit_x_max": float(k_unique_nt[tail_mask_nt].max()),
    }

degree_dist_data_nt = {
    "ccdf": ccdf_data_nt,
    "binned": binned_dist_nt,
    "top_actors": [[a, int(d)] for a, d in top_by_degree_nt[:20]],
    "power_law_exponent": power_law_exp_nt,
    "power_law_fit": power_law_fit_nt,
}

print("[P2/7] Computing centrality (top 200 subgraph)...")
degree_centrality_nt = {a: d / (G_nt.number_of_nodes() - 1) for a, d in degrees_nt.items()}
top_200_nt = [a for a, _ in top_by_degree_nt[:200]]
G_sub_nt = G_nt.subgraph(top_200_nt).copy()
if not nx.is_connected(G_sub_nt):
    sub_cc_nt = max(nx.connected_components(G_sub_nt), key=len)
    G_sub_nt = G_sub_nt.subgraph(sub_cc_nt).copy()

betweenness_nt = nx.betweenness_centrality(G_sub_nt, k=min(100, G_sub_nt.number_of_nodes()), normalized=True, seed=42)
closeness_nt = nx.closeness_centrality(G_sub_nt)

centrality_data_nt = {
    "degree": [[a, round(float(degree_centrality_nt.get(a, 0)), 6)] for a, d in top_by_degree_nt[:15]],
    "betweenness": [[a, round(float(d), 6)] for a, d in sorted(betweenness_nt.items(), key=lambda x: x[1], reverse=True)[:15]],
    "closeness": [[a, round(float(d), 6)] for a, d in sorted(closeness_nt.items(), key=lambda x: x[1], reverse=True)[:15]],
}

print("[P2/7] Extracting visualization subgraph...")
viz_actors_nt = [a for a, _ in top_by_degree_nt[:70]]
G_viz_nt = G_nt.subgraph(viz_actors_nt).copy()
viz_nodes_nt = []
for actor in G_viz_nt.nodes():
    viz_nodes_nt.append({
        "id": actor,
        "degree": degrees_nt.get(actor, 0),
        "degree_cent": round(float(degree_centrality_nt.get(actor, 0)), 6),
        "betweenness": round(float(betweenness_nt.get(actor, 0)), 6),
        "closeness": round(float(closeness_nt.get(actor, 0)), 6),
    })
viz_links_nt = []
for a, b, data in G_viz_nt.edges(data=True):
    viz_links_nt.append({"source": a, "target": b, "weight": data.get("weight", 1)})
subgraph_data_nt = {"nodes": viz_nodes_nt, "links": viz_links_nt}

print("[P2/7] Generating comparison networks...")
n_cmp_nt = 25
G_reg_nt = nx.watts_strogatz_graph(n_cmp_nt, 4, 0, seed=42)
G_sw_nt = nx.watts_strogatz_graph(n_cmp_nt, 4, 0.15, seed=42)
G_rnd_nt = nx.erdos_renyi_graph(n_cmp_nt, 4.0 / (n_cmp_nt - 1), seed=42)
attempts_nt = 0
while not nx.is_connected(G_rnd_nt) and attempts_nt < 50:
    G_rnd_nt = nx.erdos_renyi_graph(n_cmp_nt, 4.0 / (n_cmp_nt - 1), seed=random.randint(0, 10000))
    attempts_nt += 1


def net_to_data_nt(G_net, layout="circular", seed=42):
    if layout == "circular":
        pos = nx.circular_layout(G_net)
    else:
        pos = nx.spring_layout(G_net, seed=seed, k=1.5 / np.sqrt(len(G_net)))
    return {
        "nodes": [{"id": str(i), "x": round(float(p[0]), 4), "y": round(float(p[1]), 4)} for i, p in pos.items()],
        "links": [{"source": int(u), "target": int(v)} for u, v in G_net.edges()],
        "clustering": round(float(nx.average_clustering(G_net)), 4),
        "avg_path": round(float(nx.average_shortest_path_length(G_net)), 2) if nx.is_connected(G_net) else None,
    }


pos_reg_nt = nx.circular_layout(G_reg_nt)
regular_net_nt = {
    "nodes": [{"id": str(i), "x": round(float(p[0]), 4), "y": round(float(p[1]), 4)} for i, p in pos_reg_nt.items()],
    "links": [{"source": int(u), "target": int(v)} for u, v in G_reg_nt.edges()],
    "clustering": round(float(nx.average_clustering(G_reg_nt)), 4),
    "avg_path": round(float(nx.average_shortest_path_length(G_reg_nt)), 2),
}

small_world_data_nt = {
    "our_network": {"clustering": overview_nt["avg_clustering"], "avg_path": overview_nt["avg_shortest_path"]},
    "regular": regular_net_nt,
    "smallworld": net_to_data_nt(G_sw_nt, "spring", 42),
    "random": net_to_data_nt(G_rnd_nt, "spring", 42),
}

# ===========================================================================
# PART 1: Small-World Experiment (original part1/backend/main.py)
# ===========================================================================
print("[P1/7] Building small-world experiment graph...")
N_NODES_SW = 40
K_NEIGHBORS_SW = 4
REWIRE_PROB_SW = 0.18
G_sw_exp = nx.watts_strogatz_graph(n=N_NODES_SW, k=K_NEIGHBORS_SW, p=REWIRE_PROB_SW, seed=42)
pos_sw = nx.spring_layout(G_sw_exp, seed=42, k=0.55, iterations=100)

source_sw = None
target_sw = None
path_sw = None
candidate_pairs_sw = []
nodes_sw = list(G_sw_exp.nodes())
for i in range(len(nodes_sw)):
    for j in range(i + 1, len(nodes_sw)):
        try:
            p_sw = nx.shortest_path(G_sw_exp, nodes_sw[i], nodes_sw[j])
            dist_sw = len(p_sw) - 1
            if 4 <= dist_sw <= 6:
                candidate_pairs_sw.append((nodes_sw[i], nodes_sw[j], p_sw))
        except nx.NetworkXNoPath:
            continue

if candidate_pairs_sw:
    source_sw, target_sw, path_sw = random.choice(candidate_pairs_sw)
else:
    best_pair_sw = None
    best_dist_sw = -1
    for i in range(len(nodes_sw)):
        lengths_sw = nx.single_source_shortest_path_length(G_sw_exp, nodes_sw[i])
        for j, dist_sw in lengths_sw.items():
            if dist_sw > best_dist_sw:
                best_dist_sw = dist_sw
                best_pair_sw = (nodes_sw[i], j, nx.shortest_path(G_sw_exp, nodes_sw[i], j))
    source_sw, target_sw, path_sw = best_pair_sw

role_names_sw = ["Midwest Resident", "Neighbor", "Coworker", "College Friend", "Business Contact", "Boston Contact", "Target Stockbroker"]
special_labels_sw = {}
for idx_sw, node_sw in enumerate(path_sw):
    if idx_sw < len(role_names_sw):
        special_labels_sw[node_sw] = role_names_sw[idx_sw]
    else:
        special_labels_sw[node_sw] = f"Person {node_sw}"


def node_label_sw(n):
    return special_labels_sw.get(n, f"Person {n}")


nodes_data_sw = []
for n in G_sw_exp.nodes():
    nodes_data_sw.append({
        "id": str(n), "label": node_label_sw(n),
        "x": float(pos_sw[n][0]), "y": float(pos_sw[n][1]),
        "is_source": n == source_sw, "is_target": n == target_sw, "is_path": n in path_sw,
    })

links_data_sw = []
path_edges_sw = set()
for i in range(len(path_sw) - 1):
    a_sw, b_sw = path_sw[i], path_sw[i + 1]
    path_edges_sw.add(tuple(sorted((a_sw, b_sw))))
for u_sw, v_sw in G_sw_exp.edges():
    links_data_sw.append({"source": str(u_sw), "target": str(v_sw), "is_path": tuple(sorted((u_sw, v_sw))) in path_edges_sw})

stages_sw = [
    {"step": 0, "title": "A Large Social Network", "description": "Each dot is a person, and each line is a social tie. At first, the network feels large and disconnected."},
    {"step": 1, "title": "Choose a Source and a Target", "description": "Milgram's experiment started with one person trying to reach a distant target through people they personally knew."},
    {"step": 2, "title": "Pass the Message Through Acquaintances", "description": "The message travels one step at a time, moving through a chain of acquaintances."},
    {"step": 3, "title": "A Surprisingly Short Path", "description": f"In this example, the source reaches the target in {len(path_sw) - 1} social steps."},
]

graph_data_sw = {
    "meta": {
        "n_nodes": G_sw_exp.number_of_nodes(), "n_edges": G_sw_exp.number_of_edges(),
        "source": str(source_sw), "target": str(target_sw),
        "path": [str(n) for n in path_sw], "path_length": len(path_sw) - 1,
    },
    "nodes": nodes_data_sw, "links": links_data_sw, "stages": stages_sw,
}

print("=" * 60)
print("  Merged server ready -> http://localhost:8000")
print("=" * 60)


# ===========================================================================
# PART 3 ENDPOINTS
# ===========================================================================
def build_missing_entity_response(missing_names):
    names_text = ", ".join(missing_names)
    return {
        "status": "easter_egg", "kind": "missing_entity", "missing_names": missing_names,
        "message": f"Archive scan failed for {names_text}. Try another query.",
        "headline": "ARCHIVE NULL",
    }


def build_connection_lost_response(start_actor, end_actor):
    return {
        "status": "easter_egg", "kind": "connection_lost",
        "start_actor": start_actor, "end_actor": end_actor,
        "message": f"Signal lost: no traceable path between {start_actor} and {end_actor}.",
        "headline": "CONNECTION LOST",
    }


def get_actor_image_p3(actor_name):
    safe_name = urllib.parse.quote(actor_name)
    fallback = f"https://ui-avatars.com/api/?name={safe_name}&background=feca57&color=000&size=150"
    if not TMDB_API_KEY:
        return fallback
    try:
        resp = requests.get(f"https://api.themoviedb.org/3/search/person?api_key={TMDB_API_KEY}&query={safe_name}", timeout=5)
        data = resp.json()
        if data.get("results"):
            pp = data["results"][0].get("profile_path")
            if pp:
                return f"https://image.tmdb.org/t/p/w200{pp}"
    except Exception:
        pass
    return fallback


def get_movie_backdrop_p3(movie_title):
    safe_title = urllib.parse.quote(movie_title)
    fallback = "https://images.unsplash.com/photo-1485846234645-a62644f84728?q=80&w=2000&auto=format&fit=crop"
    if not TMDB_API_KEY:
        return fallback
    try:
        resp = requests.get(f"https://api.themoviedb.org/3/search/movie?api_key={TMDB_API_KEY}&query={safe_title}", timeout=5)
        data = resp.json()
        if data.get("results"):
            bp = data["results"][0].get("backdrop_path")
            pp = data["results"][0].get("poster_path")
            if bp:
                return f"https://image.tmdb.org/t/p/w1280{bp}"
            elif pp:
                return f"https://image.tmdb.org/t/p/w1280{pp}"
    except Exception:
        pass
    return fallback


def find_path_p3(start, end):
    start_lower = str(start).lower().strip()
    end_lower = str(end).lower().strip()
    if start_lower not in actor_lookup_p3:
        raise ValueError(f"Actor '{start}' not found.")
    if end_lower not in actor_lookup_p3:
        raise ValueError(f"Actor '{end}' not found.")
    start_node = actor_lookup_p3[start_lower]
    end_node = actor_lookup_p3[end_lower]
    try:
        return nx.shortest_path(G_p3, source=start_node, target=end_node)
    except nx.NetworkXNoPath:
        return None


@app.get("/api/scan")
def scan_path_endpoint(start_actor: str, end_actor: str = "Elon Musk"):
    try:
        missing = []
        if str(start_actor).lower().strip() not in actor_lookup_p3:
            missing.append(start_actor)
        if str(end_actor).lower().strip() not in actor_lookup_p3:
            missing.append(end_actor)
        if missing:
            return build_missing_entity_response(missing)
        raw = find_path_p3(start_actor, end_actor)
        if not raw:
            return build_connection_lost_response(start_actor, end_actor)
        path_details = []
        for i, item in enumerate(raw):
            if i % 2 == 0:
                path_details.append({"type": "actor", "name": item, "image_url": get_actor_image_p3(item)})
            else:
                path_details.append({"type": "movie", "title": item, "backdrop_url": get_movie_backdrop_p3(item)})
        return {"status": "success", "steps_count": len(raw) // 2, "path_details": path_details}
    except ValueError as ve:
        return {"status": "error", "message": str(ve)}
    except Exception as e:
        return {"status": "error", "message": f"Server Error: {str(e)}"}


# ===========================================================================
# PART 2 ENDPOINTS
# ===========================================================================
@app.get("/api/network/overview")
def get_overview():
    return overview_nt


@app.get("/api/network/degree_dist")
def get_degree_dist():
    return degree_dist_data_nt


@app.get("/api/network/centrality")
def get_centrality():
    return centrality_data_nt


@app.get("/api/network/subgraph")
def get_subgraph():
    return subgraph_data_nt


@app.get("/api/network/small_world")
def get_small_world():
    return small_world_data_nt


# ===========================================================================
# PART 1 ENDPOINTS
# ===========================================================================
@app.get("/api/small-world-experiment")
def get_small_world_experiment():
    return graph_data_sw


@app.get("/")
def serve_home():
    return FileResponse(BASE_DIR / "index.html")


app.mount("/", StaticFiles(directory=BASE_DIR, html=True), name="static")


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
