"""Single-point-of-failure analysis for the Nordic Green Energy office network.

Source of the as-documented network: M. Magnusson, "LAN and WLAN planning,
deployment, and evaluation", B.Sc. thesis, KTH, 2013 (TRITA-ICT-EX-2013:27).

The thesis names the devices but not the cabling between them, and gives only
the headcount (about 40). Wiring and the split of users below are this
project's assumptions and are marked ASSUMED in the report.

Three designs are compared:
  as_documented   the office as described after the December 2012 move
  proposed        the secure redesign, one firewall (budget option)
  proposed_ha     the same with a second firewall in an HA pair

Every infrastructure device is failed in turn and the script counts the
employees who can still reach the remote servers. The company's applications
run on remote servers reached over the Internet, so reaching the Internet is
the test.

Run:  python analysis/resilience.py
Needs: networkx, matplotlib
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"

USERS = {
    "Customer support (wired)": 12,
    "Finance & IT (wired)": 8,
    "Wireless staff, west": 10,
    "Wireless staff, east": 10,
}
TARGET = "Remote servers"


def common(g):
    g.add_edge("Internet", TARGET)
    g.add_edge("Internet", "ISP")
    g.add_edge("Internet", "4G")
    g.add_edge("CS-SW", "Customer support (wired)")
    g.add_edge("Wireless staff, west", "AP1")
    g.add_edge("Wireless staff, west", "AP2")
    g.add_edge("Wireless staff, east", "AP3")
    g.add_edge("Wireless staff, east", "AP4")


def as_documented():
    g = nx.Graph()
    common(g)
    g.add_edges_from([
        ("ISP", "GW"), ("4G", "GW"),
        ("GW", "SW-48"),
        ("SW-48", "SW-24"),
        ("SW-48", "CS-SW"),
        ("SW-48", "AP1"), ("SW-48", "AP2"),
        ("SW-24", "AP3"), ("SW-24", "AP4"),
        ("SW-24", "Finance & IT (wired)"),
    ])
    return g


def proposed(ha=False):
    g = nx.Graph()
    common(g)
    fws = ["FW1", "FW2"] if ha else ["FW1"]
    for fw in fws:
        g.add_edges_from([("ISP", fw), ("4G", fw), (fw, "SW-48"), (fw, "SW-24")])
    if ha:
        g.add_edge("FW1", "FW2")
    g.add_edges_from([
        ("SW-48", "SW-24"),
        ("CS-SW", "SW-48"), ("CS-SW", "SW-24"),
        ("SW-48", "AP1"), ("SW-24", "AP2"),
        ("SW-48", "AP3"), ("SW-24", "AP4"),
        ("SW-48", "Finance & IT (wired)"),
    ])
    return g


ENDPOINTS = set(USERS) | {"Internet", TARGET}


def served(g):
    return sum(n for grp, n in USERS.items() if grp in g and nx.has_path(g, grp, TARGET))


def summarise(name, g):
    total = sum(USERS.values())
    devices = sorted(n for n in g.nodes if n not in ENDPOINTS)
    infra = g.subgraph([n for n in g.nodes if n not in USERS and n != TARGET])
    spof = []
    rows = []
    for dev in devices:
        h = g.copy()
        h.remove_node(dev)
        s = served(h)
        rows.append({"device": dev, "users_served": s, "percent": round(100 * s / total, 1)})
        if s < total:
            spof.append({"device": dev, "users_cut_off": total - s})
    worst = min(rows, key=lambda r: r["users_served"])
    return {
        "design": name,
        "devices": len(devices),
        "links": g.number_of_edges(),
        "total_users": total,
        "articulation_points": sorted(n for n in nx.articulation_points(infra) if n not in ENDPOINTS),
        "devices_whose_failure_cuts_users": spof,
        "failures": rows,
        "worst_case": worst,
        "mean_percent_after_single_failure": round(sum(r["percent"] for r in rows) / len(rows), 1),
    }


def chart(results):
    order = ["ISP", "4G", "GW/FW1", "SW-48", "SW-24", "CS-SW", "AP1", "AP3"]
    colours = {"as_documented": "#c2410c", "proposed": "#3730a3", "proposed_ha": "#0f766e"}
    labels = {
        "as_documented": "As documented (2013)",
        "proposed": "Proposed, one firewall",
        "proposed_ha": "Proposed, firewall HA pair",
    }
    fig, ax = plt.subplots(figsize=(9.5, 4.4), dpi=160)
    w = 0.27
    for k, (key, res) in enumerate(results.items()):
        pct = {r["device"]: r["percent"] for r in res["failures"]}
        pct["GW/FW1"] = pct.get("GW", pct.get("FW1"))
        xs = [i + (k - 1) * w for i in range(len(order))]
        vals = [pct[d] for d in order]
        ax.bar(xs, vals, w, label=labels[key], color=colours[key])
        for x, v in zip(xs, vals):
            ax.text(x, v + 1.5, f"{v:g}", ha="center", va="bottom", fontsize=6.5, color="#334155")
    ax.set_xticks(range(len(order)), order)
    ax.set_ylabel("Employees still reaching the servers (%)")
    ax.set_ylim(0, 112)
    ax.set_title("Effect of a single device failure")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "fig-resilience.png")
    fig.savefig(FIG / "fig-resilience.svg")


def main():
    FIG.mkdir(exist_ok=True)
    results = {
        "as_documented": summarise("as_documented", as_documented()),
        "proposed": summarise("proposed", proposed()),
        "proposed_ha": summarise("proposed_ha", proposed(ha=True)),
    }
    chart(results)
    (ROOT / "analysis" / "results.json").write_text(json.dumps(results, indent=2))
    for r in results.values():
        print(f"\n== {r['design']} == devices {r['devices']}, links {r['links']}")
        print("articulation points:", r["articulation_points"])
        print("failures that cut users:", r["devices_whose_failure_cuts_users"])
        print("worst:", r["worst_case"], " mean %:", r["mean_percent_after_single_failure"])


if __name__ == "__main__":
    main()
