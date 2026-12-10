# Securing a real small-business network

A cyber networking course project by **Fahad Bin Zahid**. It assesses and redesigns the office network
of **Nordic Green Energy** (Switch Nordic Green AB, Stockholm, about 40 staff), as documented in a
public KTH Royal Institute of Technology thesis:

> M. Magnusson, *LAN and WLAN planning, deployment, and evaluation*, B.Sc. thesis, KTH, 2013,
> TRITA-ICT-EX-2013:27. [Open access on DiVA](https://www.diva-portal.org/smash/get/diva2:605737/FULLTEXT01.pdf)

**Website:** https://fahadjrdev.github.io/secure-network-topology/

**Report:** [PDF](downloads/Nordic-Green-Energy-Network-Security-Project.pdf) ·
[Word](downloads/Nordic-Green-Energy-Network-Security-Project.docx)

## What is in it

- The network reconstructed from the thesis, with every fact cited by page and every assumption labelled
- A security assessment: six weaknesses (W1 to W6) and three additional exposures
- A threat model of twelve threats, mapped to MITRE ATT&CK
- A secure redesign: six VLANs, a zone-based firewall with 4G failover, 802.1X Wi-Fi, an isolated guest network, Layer 2 hardening and voice QoS
- A phased, cost-aware implementation plan
- A reproducible single-failure graph analysis (Python, NetworkX)
- Cisco IOS lab configurations for Packet Tracer and the equivalent HP ProCurve commands
- A viva Q&A with quiz mode, and a cheat sheet

This is a desk study of a 2013 document. No system belonging to the company was contacted or tested,
and nothing here describes the company's network today.

## Layout

```
report/report.md        single source for the PDF, the DOCX and the website chapters
analysis/resilience.py  failure analysis; writes analysis/results.json and figures/fig-resilience.*
figures/                topology diagrams (SVG, with PNG copies for the documents)
tools/build_docs.py     report.md -> DOCX (pandoc) -> PDF (Microsoft Word)
tools/build_site.py     report.md -> the HTML pages
assets/                 site stylesheet and script (no dependencies)
downloads/              the built PDF and DOCX
*.html                  the website (GitHub Pages serves the repository root)
```

## Rebuild

```
pip install pypandoc_binary python-docx networkx matplotlib
python analysis/resilience.py
python tools/build_docs.py      # the PDF step needs Microsoft Word on Windows
python tools/build_site.py
```
