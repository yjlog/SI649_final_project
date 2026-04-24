from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import networkx as nx
import random

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

random.seed(42)

# -----------------------------------------------------------------------------
# Build a small-world network for the Milgram experiment intro scene
# -----------------------------------------------------------------------------
N_NODES = 40
K_NEIGHBORS = 4
REWIRE_PROB = 0.18

G = nx.watts_strogatz_graph(
    n=N_NODES,
    k=K_NEIGHBORS,
    p=REWIRE_PROB,
    seed=42
)

# Use spring layout for a more organic social-network appearance
pos = nx.spring_layout(G, seed=42, k=0.55, iterations=100)

# Try to find a source-target pair with a path length close to 6
source = None
target = None
path = None

candidate_pairs = []
nodes = list(G.nodes())

for i in range(len(nodes)):
    for j in range(i + 1, len(nodes)):
        try:
            p = nx.shortest_path(G, nodes[i], nodes[j])
            dist = len(p) - 1
            if 4 <= dist <= 6:
                candidate_pairs.append((nodes[i], nodes[j], p))
        except nx.NetworkXNoPath:
            continue

if candidate_pairs:
    source, target, path = random.choice(candidate_pairs)
else:
    # fallback: choose farthest reachable pair
    best_pair = None
    best_dist = -1
    for i in range(len(nodes)):
        lengths = nx.single_source_shortest_path_length(G, nodes[i])
        for j, dist in lengths.items():
            if dist > best_dist:
                best_dist = dist
                best_pair = (nodes[i], j, nx.shortest_path(G, nodes[i], j))
    source, target, path = best_pair

# Optional human-readable labels for key path nodes
role_names = [
    "Midwest Resident",
    "Neighbor",
    "Coworker",
    "College Friend",
    "Business Contact",
    "Boston Contact",
    "Target Stockbroker"
]

special_labels = {}
for idx, node in enumerate(path):
    if idx < len(role_names):
        special_labels[node] = role_names[idx]
    else:
        special_labels[node] = f"Person {node}"

# Generic labels for all others
def node_label(n: int) -> str:
    return special_labels.get(n, f"Person {n}")

nodes_data = []
for n in G.nodes():
    nodes_data.append({
        "id": str(n),
        "label": node_label(n),
        "x": float(pos[n][0]),
        "y": float(pos[n][1]),
        "is_source": n == source,
        "is_target": n == target,
        "is_path": n in path
    })

links_data = []
path_edges = set()
for i in range(len(path) - 1):
    a, b = path[i], path[i + 1]
    path_edges.add(tuple(sorted((a, b))))

for u, v in G.edges():
    links_data.append({
        "source": str(u),
        "target": str(v),
        "is_path": tuple(sorted((u, v))) in path_edges
    })

stages = [
    {
        "step": 0,
        "title": "A Large Social Network",
        "description": "Each dot is a person, and each line is a social tie. At first, the network feels large and disconnected."
    },
    {
        "step": 1,
        "title": "Choose a Source and a Target",
        "description": "Milgram's experiment started with one person trying to reach a distant target through people they personally knew."
    },
    {
        "step": 2,
        "title": "Pass the Message Through Acquaintances",
        "description": "The message travels one step at a time, moving through a chain of acquaintances."
    },
    {
        "step": 3,
        "title": "A Surprisingly Short Path",
        "description": f"In this example, the source reaches the target in {len(path) - 1} social steps."
    }
]

graph_data = {
    "meta": {
        "n_nodes": G.number_of_nodes(),
        "n_edges": G.number_of_edges(),
        "source": str(source),
        "target": str(target),
        "path": [str(n) for n in path],
        "path_length": len(path) - 1
    },
    "nodes": nodes_data,
    "links": links_data,
    "stages": stages
}

@app.get("/api/small-world-experiment")
def get_small_world_experiment():
    return graph_data

@app.get("/")
def root():
    return {"message": "Small World Experiment API is running"}