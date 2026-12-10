"""Build the explanation website from report/report.md.

  python tools/build_site.py

Chapter pages are rendered from the same Markdown as the DOCX and PDF, so the
site and the documents cannot drift apart. The start page, the Q&A and the
cheat sheet are written here by hand.
"""

import html
import json
import re
from pathlib import Path

import pypandoc

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "report" / "report.md"
RESULTS = json.loads((ROOT / "analysis" / "results.json").read_text())

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Nordic Green Energy network project</title>
<meta name="description" content="{desc}">
<script>/* applied before first paint so the layout never jumps */
try{{var d=document.documentElement,s=localStorage,t=s.getItem("nge.theme");
if(t==="dark"||t==="light")d.setAttribute("data-theme",t);
if(s.getItem("nge.nav")==="collapsed")d.setAttribute("data-nav","collapsed");}}catch(e){{}}</script>
<link rel="stylesheet" href="assets/style.css">
</head>
<body data-page="{page}">
<a class="skip" href="#main">Skip to content</a>

<div class="topbar">
  <button class="btn btn-icon" type="button" data-menu aria-expanded="false" aria-label="Open navigation">☰</button>
  <span class="topbar-title">{title}</span>
  <button class="btn" type="button" data-theme-toggle></button>
</div>

<div class="shell">
  <aside class="sidebar"></aside>

  <main class="main" id="main">
    <div class="col">
"""

FOOT = """
      <div class="src-strip">
        <span class="lbl">Real data from</span>
        <a class="chip-src thesis" href="https://www.diva-portal.org/smash/get/diva2:605737/FULLTEXT01.pdf">📄 Magnusson thesis, KTH 2013 (PDF)</a>
        <a class="chip-src uni" href="https://www.kth.se/en">🏛 KTH Royal Institute of Technology</a>
        <span class="break"></span>
        <span class="lbl">Get the project</span>
        <a class="chip-src pdf" href="downloads/Nordic-Green-Energy-Network-Security-Project.pdf">⬇ PDF</a>
        <a class="chip-src docx" href="downloads/Nordic-Green-Energy-Network-Security-Project.docx">⬇ Word (.docx)</a>
        <a class="chip-src gh" href="https://github.com/FahadJrdev/secure-network-topology">GitHub repository</a>
        <span class="disclaimer">The diagrams, analysis and redesign are this project's own work. This is a desk study of a
        2013 document; it says nothing about the company's network today.</span>
      </div>
      <nav data-pagenav></nav>
    </div>
  </main>
</div>
<script src="assets/app.js"></script>
</body>
</html>
"""

DOWNLOADS = """
<div class="dl">
  <a class="dl-card pdf" href="downloads/Nordic-Green-Energy-Network-Security-Project.pdf">
    <span class="ico">PDF</span><span class="k">Download the PDF</span><span class="v">Full report, 22 pages</span></a>
  <a class="dl-card docx" href="downloads/Nordic-Green-Energy-Network-Security-Project.docx">
    <span class="ico">DOCX</span><span class="k">Download the Word file</span><span class="v">Editable report</span></a>
  <a class="dl-card gh" href="https://github.com/FahadJrdev/secure-network-topology">
    <span class="ico">GitHub</span><span class="k">View on GitHub</span><span class="v">Source, diagrams, Python analysis</span></a>
</div>
"""

SOURCES = """
      <div class="sources">
        <div class="src-card thesis">
          <span class="k">Where the real data comes from</span>
          <span class="t">LAN and WLAN planning, deployment, and evaluation</span>
          <span class="d">Bachelor's thesis by Maria Magnusson, written with Switch Nordic Green AB
          (Nordic Green Energy). KTH, February 2013, TRITA-ICT-EX-2013:27. Open access in the DiVA archive.</span>
          <a class="go" href="https://www.diva-portal.org/smash/get/diva2:605737/FULLTEXT01.pdf">Read the thesis (PDF) →</a>
        </div>
        <div class="src-card uni">
          <span class="k">University</span>
          <span class="t">KTH Royal Institute of Technology</span>
          <span class="d">Stockholm, Sweden. The thesis was examined by Prof. Gerald Q. Maguire Jr. at the School of
          Information and Communication Technology, now part of the School of Electrical Engineering and Computer Science.</span>
          <a class="go" href="https://www.kth.se/en">Visit kth.se →</a>
        </div>
      </div>
"""

CHAPTERS = {
    "Background: how companies build their networks": ("background", "02 · The company", "How companies build networks", """
        <p>Every office network has two pictures. The <strong>physical</strong> one is the cables: which
        socket goes to which switch. The <strong>logical</strong> one is who can talk to whom. Almost all
        security lives in the second picture. Two laptops plugged into the same switch can be completely
        cut off from each other, or completely open to each other, depending only on configuration.</p>
        <p>Big companies such as Meta, Google and LinkedIn publish how their data centres are wired, and
        those designs are impressive, but they solve problems a 40-person office does not have. The useful
        lesson that scales down is simple: <strong>never let one box be the only way through</strong>.</p>"""),
    "The company and its network as documented": ("company", "03 · The company", "Nordic Green Energy, as documented", """
        <p>Nordic Green Energy was an electricity retailer in Stockholm with about 40 staff. Its customer
        service team took calls over a softphone on their PCs, and everyone's work ran on servers somewhere
        else, reached over the Internet. In December 2012 the company moved office, and a KTH student wrote
        up the network as part of her bachelor's thesis.</p>
        <p>That thesis is the only source for this page. Everything stated as fact carries the thesis page
        number. Where the thesis does not say something, such as which switch each access point is plugged
        into, the page says <strong>ASSUMED</strong>. The drawing below is a reconstruction, not a copy.</p>"""),
    "Security assessment": ("assessment", "04 · Security", "Security assessment", """
        <p>The network worked, and that is exactly why its problems were invisible. Six things stand out.
        The whole office relied on one gateway. Everyone, including visitors, was on one flat network. Staff
        Wi-Fi used an encryption scheme that had already been retired. The guest Wi-Fi had no password at
        all. Customer calls had no priority over downloads. And Wi-Fi passwords were shared by everyone and
        changed twice a year.</p>
        <p>Each weakness below is tied to a line in the thesis, then explained in terms of what an attacker
        or an outage would actually do. One finding is about the thesis itself: it describes WPA2 wrongly,
        and noticing that is part of the job.</p>"""),
    "Threat model": ("threats", "05 · Security", "Threat model and ATT&CK", """
        <p>A threat model asks three questions: what is worth protecting, who might attack it, and how. For
        this company the most valuable thing was not a database, it was <strong>being able to answer the
        phone</strong> during opening hours, plus the finance PCs and staff passwords.</p>
        <p>Each threat is mapped to a technique in MITRE ATT&amp;CK, the public catalogue of how real
        attackers operate. That turns a vague "the Wi-Fi is insecure" into a specific, checkable statement
        such as "an attacker can poison ARP caches (T1557.002) because the network is flat".</p>"""),
    "Secure redesign": ("redesign", "06 · The redesign", "Secure redesign", """
        <p>The redesign keeps the company's own switches, cables and, at first, its access points. What
        changes is the logic on top. Devices are split into six groups (staff, finance, printers, guests,
        conference-room equipment and management), and a firewall decides which groups may talk to each other.
        People log in to Wi-Fi with their own account instead of a shared password. Guests get Internet and
        nothing else.</p>
        <p>Two details matter most. Staff Wi-Fi stays one network across all four access points, so a call
        does not drop when someone walks between rooms, which the thesis asked for. And customer-support
        calls are marked as voice and served first everywhere along the path.</p>"""),
    "Implementation plan": ("plan", "07 · The redesign", "Implementation plan", """
        <p>In 2013 the company cancelled a Wi-Fi upgrade because it cost about as much as rewiring the office.
        A good security plan has to survive that kind of decision. So the work is split into phases, and
        the first phase costs nothing: it is only configuration changes on equipment the company already had.</p>
        <p>Most of the risk disappears in phases 0 and 1. Phases 2 and 3 buy resilience and speed, and can wait
        for the budget.</p>"""),
    "Evaluation": ("evaluation", "09 · Results", "Resilience evaluation", """
        <p>To compare the old and new designs fairly, both are turned into a graph: boxes are devices and
        lines are cables. A short Python program breaks one device at a time and counts how many of the
        40 employees can still reach the servers they work on.</p>
        <p>In the network as documented, two different devices could each cut off the entire office. In the
        redesign only the firewall can, and with a second firewall no single failure does. On average, after
        one random failure, 72.5 % of staff stay connected in the old network and 85 % (or 95.5 % with two
        firewalls) in the new one.</p>"""),
    "Conclusion": ("conclusion", "10 · Results", "Conclusion and references", """
        <p>The short version: a network that worked fine every day was one cable, one box or one leaked
        password away from a bad day. Most of the fix was configuration, not money.</p>
        <p>The four lessons at the end of this page are the ones worth saying out loud in a viva: security
        is mostly logical topology, availability is part of security, sources must be read critically, and
        a design has to fit the budget to protect anything.</p>"""),
}

LAB = ("lab", "08 · The redesign", "Lab and device configurations", """
        <p>Appendix A rebuilds the redesign in Cisco Packet Tracer, which most networking courses use: a
        router plays the firewall and a Catalyst switch plays each HP switch. Appendix B shows the same
        protections written for the company's real HP ProCurve switches, with a table that maps one
        vendor's command to the other.</p>
        <p>Read the configurations with the threat model open. Every block exists to stop a specific threat:
        DHCP snooping stops T4, ARP inspection stops T3, BPDU guard and shut ports stop T6, SSH-only
        management stops T10.</p>""")


def plain(label, body):
    return f"""
      <section class="plain">
        <p class="plain-label">{label}</p>{body}
      </section>
"""


def md_to_html(md):
    out = pypandoc.convert_text(md, "html5", format="markdown", extra_args=["--wrap=none"])
    out = re.sub(r"<table\b([^>]*)>", r'<div class="tw"><table\1>', out)
    out = re.sub(r"</table>", "</table></div>", out)
    out = re.sub(r"<figure>", '<figure class="fig">', out)
    out = re.sub(r'src="\.\./figures/([\w-]+)\.png"', r'src="figures/\1.svg"', out)
    out = re.sub(r"<figcaption>(<p>)?Figure (\d+)\. ", r'<figcaption>\1<span class="fig-n">Figure \2</span>', out)
    pages = {"1": "index.html", "2": "background.html", "3": "company.html", "4": "assessment.html",
             "5": "threats.html", "6": "redesign.html", "7": "plan.html", "8": "evaluation.html",
             "9": "conclusion.html"}
    out = re.sub(r"Chapter (\d)\b", lambda m: f'<a href="{pages[m.group(1)]}">Chapter {m.group(1)}</a>', out)
    out = re.sub(r"Appendix ([AB])\b(?![^<]*</h)", r'<a href="lab.html">Appendix \1</a>', out)
    return out


def split_chapters(md):
    body = re.sub(r"\A---\n.*?\n---\n", "", md, flags=re.S)
    parts = re.split(r"^# (.+)$", body, flags=re.M)
    chapters = []
    for i in range(1, len(parts), 2):
        title = re.sub(r"\s*\{-\}\s*$", "", parts[i]).strip()
        chapters.append((title, parts[i + 1]))
    return chapters


NEW_TAB = re.compile(r'<a ((?:(?!target=)[^>])*?href="(?:https?://|downloads/)[^"]+"(?:(?!target=)[^>])*)>')


def write(name, title, desc, inner):
    inner = NEW_TAB.sub(r'<a \1 target="_blank" rel="noopener">', inner)
    page = name.replace(".html", "")
    foot = NEW_TAB.sub(r'<a \1 target="_blank" rel="noopener">', FOOT)
    (ROOT / name).write_text(HEAD.format(title=html.escape(title), desc=html.escape(desc), page=page) + inner + foot, encoding="utf-8")


def chapter_page(slug, eyebrow, title, blurb, md):
    inner = f"""
      <p class="eyebrow">{eyebrow}</p>
      <h1>{title}</h1>
{plain("In plain words", blurb)}
{SOURCES if slug == "company" else ""}
      <div class="chapter">
{md_to_html(md)}
      </div>
"""
    write(f"{slug}.html", title, f"{title}: Nordic Green Energy network security project.", inner)


def abstract(md):
    m = re.search(r"abstract: \|\n((?:  .*\n|\n)+?)---", md)
    paras = [p.strip() for p in m.group(1).split("\n\n") if p.strip()]
    return "".join(f"<p>{pypandoc.convert_text(' '.join(l.strip() for l in p.splitlines()), 'html5', format='markdown')[3:-5]}</p>" for p in paras)


def index_page(intro_md):
    r = RESULTS
    inner = f"""
      <p class="eyebrow">00 · Orientation</p>
      <h1>A real company's network, assessed and redesigned.</h1>
      <p class="lede">
        This project takes the office network of <strong>Nordic Green Energy</strong>, a Stockholm
        electricity retailer with about 40 staff, as documented in a public
        <strong>KTH Royal Institute of Technology</strong> thesis from 2013. It finds what was weak, models
        how it could be attacked, designs a secure replacement, and measures the difference.
      </p>
{SOURCES}{DOWNLOADS}
      <figure class="fig">
        <img src="figures/fig-proposed.svg" alt="Proposed secure topology of the Nordic Green Energy office">
        <figcaption><span class="fig-n">The redesign</span>Firewall with automatic 4G failover, two core
        switches joined by LACP, six VLANs, per-user Wi-Fi login and an isolated guest network. The network
        as documented is on the <a href="company.html">company page</a>.</figcaption>
      </figure>
{plain("In plain words: what this project did", '''
        <p>Picture a 40-person office. Customer-service staff take calls on their computers, everyone's
        software runs on servers in another building, and there is Wi-Fi for staff and visitors. It all
        works. A student documented exactly this network for her degree in 2013, and the university
        published it.</p>
        <p>This project reads that document the way a security consultant reads a new client's network.
        It redraws the network, then asks what could go wrong. A visitor on the open guest Wi-Fi could see
        staff computers. A former employee still knew the Wi-Fi password. A single box failing would stop
        every phone call. The Wi-Fi encryption had been retired as unsafe.</p>
        <p>Then it designs a fix that the company could actually afford: mostly configuration changes on the
        equipment it already owned, with paid upgrades in later phases. Finally, a short Python program
        breaks each device in turn, in both the old and new networks, and counts how many people stay
        online. That turns "more resilient" into numbers.</p>
        <p class="aside">Every page opens with a section like this one. Read those first, in order, and you
        have the whole project in about fifteen minutes. The details are underneath.</p>''')}
      <div class="grid grid-3">
        <div class="card stat"><span class="k">Company</span><span class="v">Switch Nordic Green AB, ~40 staff</span></div>
        <div class="card stat"><span class="k">Source</span><span class="v">Magnusson, KTH, 2013</span></div>
        <div class="card stat"><span class="k">Weaknesses found</span><span class="v">6 (W1–W6) + 3 exposures</span></div>
        <div class="card stat"><span class="k">Threats mapped</span><span class="v">12, to MITRE ATT&amp;CK</span></div>
        <div class="card stat"><span class="k">Staff connected after one failure</span><span class="v">{r['as_documented']['mean_percent_after_single_failure']} % → {r['proposed']['mean_percent_after_single_failure']} % (→ {r['proposed_ha']['mean_percent_after_single_failure']} % with HA)</span></div>
        <div class="card stat"><span class="k">Whole-office single points of failure</span><span class="v">2 → 1 → 0</span></div>
      </div>


      <h2>The project in one paragraph</h2>
      <div class="chapter">{abstract(SRC.read_text(encoding="utf-8"))}</div>

      <h2>How to read this site</h2>
      <ol>
        <li><a href="background.html">02</a> and <a href="company.html">03</a>: how companies build networks, and the real network being studied.</li>
        <li><a href="assessment.html">04</a> and <a href="threats.html">05</a>: what is wrong with it and how it could be attacked.</li>
        <li><a href="redesign.html">06</a> to <a href="lab.html">08</a>: the secure redesign, the rollout plan and the device configurations.</li>
        <li><a href="evaluation.html">09</a> and <a href="conclusion.html">10</a>: the measured results and the conclusions.</li>
        <li><a href="qa.html">11</a> and <a href="cheatsheet.html">12</a>: practice questions for the presentation or viva, and a one-page summary.</li>
      </ol>

      <h2>Introduction</h2>
      <div class="chapter">{md_to_html(re.sub(r"^## ", "### ", intro_md, flags=re.M))}</div>
"""
    write("index.html", "Start here", "A cyber networking course project: security assessment and redesign of a real company network documented in a KTH thesis.", inner)


def report_page(chapters):
    rows = "".join(
        f'<tr><td>{i}</td><td><a href="{CHAPTERS[t][0] if t in CHAPTERS else "index"}.html">{html.escape(t)}</a></td></tr>'
        for i, (t, _) in enumerate(chapters[:9], start=1)
    )
    inner = f"""
      <p class="eyebrow">01 · Orientation</p>
      <h1>The report and downloads</h1>
      <p class="lede">The full report is available as PDF and Word. Its chapters are also the pages of this
      site, rendered from the same source file, so what you read here is word for word what you submit.</p>
      {DOWNLOADS}
      <h2>Sources</h2>
{SOURCES}
{plain("In plain words: how the report is organised", '''
        <p>The report follows the order a security assessment follows in practice: understand the
        environment, find the weaknesses, model the threats, design the fix, plan the rollout, then prove the
        fix helps. Two appendices hold the device configurations for the lab and for the real switches.</p>
        <p>Throughout, two kinds of statement are kept apart. Facts about the company come from the thesis
        and carry its page number. Anything the thesis does not say is marked <strong>ASSUMED</strong>, with
        the reason. That separation is what makes the work defensible.</p>''')}
      <h2>Chapters</h2>
      <div class="tw"><table><thead><tr><th>#</th><th>Chapter</th></tr></thead><tbody>{rows}
        <tr><td>A, B</td><td><a href="lab.html">Appendices: lab and production configurations</a></td></tr>
      </tbody></table></div>

      <h2>Reproduce everything</h2>
      <pre><code>git clone https://github.com/FahadJrdev/secure-network-topology
cd secure-network-topology
pip install pypandoc_binary python-docx networkx matplotlib
python analysis/resilience.py      # failure analysis and Figure 3
python tools/build_docs.py         # DOCX and PDF (PDF needs Microsoft Word)
python tools/build_site.py         # this website</code></pre>
"""
    write("report.html", "The report and downloads", "Download the report as PDF or Word, and see how it is organised.", inner)


QA = [
    ("Opening questions", [
        ("Tell me about your project.",
         "I took a real company network documented in a public KTH thesis, the Stockholm office of Nordic Green Energy in 2013, assessed its security, mapped the threats to MITRE ATT&CK, and designed a phased secure redesign whose resilience I measured with a graph analysis.",
         "<p>Then stop and let them steer. If they want more: six weaknesses, twelve threats, six VLANs, and the headline number, the share of staff still connected after any single failure going from 72.5 % to 85 %, or 95.5 % with a second firewall.</p>",
         ["opening", "summary"]),
        ("Why a real company instead of an invented one?",
         "Because real security work starts from a network someone else built, under constraints you did not choose, and an invented company lets you pick convenient facts.",
         "<p>The thesis gave me real constraints: 40 staff, a customer-service team on softphones, a limited budget that had already killed one Wi-Fi upgrade, and equipment I could not wish away. The design has to fit those.</p>",
         ["opening", "motivation"]),
        ("Is it ethical to analyse a real company's network?",
         "Yes, in this form: the source is a thesis the university published openly, it describes the network as it was in 2013, and I never contacted, scanned or tested anything belonging to the company.",
         "<p>I also state clearly that it is a desk study of a historical document and says nothing about the company's network today. I redrew the diagrams instead of copying the thesis's figures. Testing a live network would need the owner's written permission.</p>",
         ["ethics"]),
        ("How do you know the facts about the network are correct?",
         "Every fact carries the thesis page number, and anything the thesis does not state is labelled ASSUMED with the reason.",
         "<p>The biggest assumptions are the exact wiring between devices and the split of the 40 staff between wired and wireless. I say which conclusions depend on them and which do not. The gateway being a single point of failure does not depend on any assumption.</p>",
         ["method", "honesty"]),
    ]),
    ("Topology", [
        ("What was the topology of the original network?",
         "Physically an extended star: devices to switches, switches to a gateway. Logically one flat network: a single subnet and broadcast domain shared by staff, finance, printers and guests.",
         "<p>The point I make is that the physical picture was fine. The weakness was in the logical topology, where nothing separated one group of devices from another.</p>",
         ["topology", "core"]),
        ("Why a collapsed core instead of the three-layer hierarchical model?",
         "Because the office has about 40 people and two switches. Merging core and distribution into one pair of switches gives the same separation of roles without paying for a layer nobody needs.",
         "<p>Cisco's campus guidance describes access, distribution and core, and also the collapsed-core form for small sites. Three physical layers make sense when there are many buildings or wiring closets.</p>",
         ["topology", "design"]),
        ("Why did losing the 48-port switch cut off everybody in the old network?",
         "Because in the reconstructed layout the gateway connects to the 48-port switch and the 24-port switch hangs off it, so every path to the Internet passes through SW-48.",
         "<p>This depends on my wiring assumption, and I say so. If both switches had connected straight to the gateway, losing SW-48 would only cut off its own users. A daisy chain is the most common way two switches end up wired in a small IT room, which is why I modelled it.</p>",
         ["topology", "analysis"]),
    ]),
    ("Security", [
        ("What exactly is wrong with WPA/TKIP?",
         "TKIP was a stop-gap from 2003 that was deprecated in IEEE 802.11-2012, has known attacks that allow packet decryption and injection (Beck and Tews, 2009), and prevents the faster 802.11n rates.",
         "<p>On top of the cipher, the network used a shared pre-shared key. Any WPA or WPA2 network with a shared key can be attacked offline from one captured handshake, and nobody can be removed without changing the key for everyone.</p>",
         ["wifi", "high-frequency"]),
        ("The thesis says WPA2 uses a longer key. Is that right?",
         "No. WPA and WPA2 derive the same 256-bit key from the passphrase; the real difference is the cipher, AES-CCMP in WPA2 instead of TKIP built on RC4.",
         "<p>The thesis also says WPA2 removes the problem of short passphrases. It does not: a short WPA2 passphrase is just as open to an offline dictionary attack. I mention this to show I checked the source against the standards instead of copying it.</p>",
         ["wifi", "critical-reading"]),
        ("Why not use MAC address filtering, as the company suggested?",
         "Because MAC addresses travel unencrypted in every frame, so an attacker can copy an allowed address in seconds. Filtering only adds work for the administrators.",
         "<p>I use 802.1X for anything that can do it, and MAC Authentication Bypass only for printers and projectors, which land in restricted VLANs where a spoofed address gains little.</p>",
         ["wifi", "access-control"]),
        ("Why is an open guest Wi-Fi a problem if guests only browse the web?",
         "Three reasons: nothing is encrypted over the air, guests were on the same flat network as staff, and guest traffic shared the same four 2.4 GHz access points as staff calls.",
         "<p>In the redesign guests are in VLAN 40 with a firewall rule that allows only the Internet, client isolation on the access points, a bandwidth limit, and time-limited voucher codes.</p>",
         ["wifi", "segmentation"]),
        ("How does your design stop ARP poisoning?",
         "Dynamic ARP inspection (called ARP protection on ProCurve) checks every ARP reply against the DHCP snooping table and drops replies that claim an address the sender was never given.",
         "<p>Segmentation also limits the damage: even if one VLAN were poisoned, the attacker would only see that VLAN, not finance or management.</p>",
         ["layer2", "core"]),
        ("What is VLAN hopping and how do you prevent it?",
         "It is getting traffic into a VLAN you are not in, either by pretending to be a switch to negotiate a trunk, or by double-tagging frames through the native VLAN.",
         "<p>Prevention: trunk negotiation is turned off (<code>switchport nonegotiate</code>), access ports are forced to access mode, trunks carry an explicit allowed-VLAN list, and the native VLAN is 999, which no device uses.</p>",
         ["layer2"]),
        ("You added VLANs. Don't calls drop when people roam, which the thesis warned about?",
         "No. Every staff device on Wi-Fi lands in VLAN 10 on every access point, so a softphone keeps its IP address while moving. Segmentation is between groups of people, not between access points.",
         "<p>This was the thesis's own requirement on page 7, and the design keeps it deliberately.</p>",
         ["design", "voice"]),
        ("How do you prioritise a softphone when there is no voice VLAN?",
         "Mark it at the source and trust the mark: a Windows Group Policy QoS rule sets DSCP 46 (Expedited Forwarding) on the softphone's traffic, switches and the firewall trust and prioritise it, and WMM gives it the voice queue on Wi-Fi.",
         "<p>A voice VLAN only helps with desk phones that sit on their own port. Here the phone is software on the PC, so the marking has to come from the PC.</p>",
         ["voice", "qos"]),
        ("Why put guests on 172.16 instead of 10.20?",
         "So one firewall rule that blocks 10.0.0.0/8 blocks guests from every internal network at once, and so a guest address is obvious in a log.",
         "", ["design", "addressing"]),
    ]),
    ("Analysis and results", [
        ("Explain your resilience analysis.",
         "Each network is a graph of devices and cables. The program removes one device at a time and counts the employees who can still reach the remote servers.",
         f"<p>Results: average share connected after one failure is {RESULTS['as_documented']['mean_percent_after_single_failure']} % for the original network, {RESULTS['proposed']['mean_percent_after_single_failure']} % for the redesign with one firewall, and {RESULTS['proposed_ha']['mean_percent_after_single_failure']} % with a firewall pair. Devices whose loss cuts off everyone: two, then one, then none.</p>",
         ["analysis", "core"]),
        ("What are the limitations of that analysis?",
         "It depends on my wiring and staff-split assumptions, it treats devices as simply up or down, and it ignores capacity, so it does not show that the 4G backup is slower.",
         "<p>The qualitative conclusions, that the gateway or firewall is the critical device and that dual uplinks remove the switch risk, hold under any reasonable wiring. The exact percentages do not.</p>",
         ["analysis", "honesty"]),
        ("Why not simply recommend a second firewall from the start?",
         "Because the company had already rejected an upgrade on cost, and a design it cannot afford protects nothing. A cold spare with a saved configuration covers most of the risk for far less.",
         "<p>The HA pair is in phase 2 as an option, justified only if an outage of an hour or two during opening hours is unacceptable.</p>",
         ["design", "cost"]),
        ("With zero budget, what would you do first?",
         "Phase 0: switch staff Wi-Fi to WPA2 with AES, move guests to their own VLAN with Internet-only rules, shut unused ports, move switch management to SSH and HTTPS, and back up every configuration.",
         "", ["plan"]),
        ("What did you actually test?",
         "The graph analysis was run and its numbers are real. The security controls are specified with a ten-step test plan for the Packet Tracer lab; I did not and would not test the company's real network.",
         "", ["method", "honesty"]),
    ]),
    ("Hard questions", [
        ("Isn't a 2013 network too old to matter?",
         "No. Flat networks, shared Wi-Fi passwords and open guest networks are still common in small offices, and every control in the redesign is current practice.",
         "<p>The age is also what makes the study ethical: it is a historical document, not a live target.</p>",
         ["hard"]),
        ("How did you choose the ATT&CK techniques?",
         "For each weakness I asked what an attacker would do with it, then found the matching technique, for example ARP cache poisoning T1557.002, DHCP spoofing T1557.003, hardware additions T1200.",
         "<p>One row, the gateway failing, is deliberately marked as not an attack. Availability is part of security, but I did not want to force it into an attacker catalogue.</p>",
         ["threats", "hard"]),
        ("What would you do with more time?",
         "Rebuild the lab with real ArubaOS-Switch images in GNS3 or EVE-NG, model Wi-Fi coverage from the floor plan, and add link capacities to the graph to simulate failover under load.",
         "", ["future"]),
    ]),
]


def qa_page():
    blocks = []
    n = 0
    for sec, items in QA:
        blocks.append(f'      <h2 data-qa-sec>{sec}</h2>\n')
        for q, short, body, tags in items:
            n += 1
            tag_html = "".join(f'<span class="tag">{t}</span>' for t in tags)
            blocks.append(f"""      <article class="qa" id="q{n:02d}">
        <div class="qa-head"><span class="qa-id">Q{n:02d}</span>
          <h3 class="qa-q">{q}</h3>
          <input class="qa-done" type="checkbox" aria-label="Mark reviewed"></div>
        <div class="qa-body">
          <p class="qa-short">{short}</p>
          {body}
        </div>
        <div class="qa-tags">{tag_html}</div>
      </article>
""")
    inner = f"""
      <p class="eyebrow">11 · The viva</p>
      <h1>Q&amp;A: defend the project</h1>
      <p class="lede">Every answer opens with a <strong>bold one-sentence version</strong>. That is what you
      say. The paragraphs beneath are for when they push. Turn on <strong>Quiz mode</strong> and answer out
      loud before revealing.</p>
{plain("In plain words: what is being tested", '''
        <p>When an examiner asks about your project they are not checking that you remember it. They are
        checking whether you <strong>understand why each choice was made</strong> and what would go wrong
        otherwise.</p>
        <h3>Three habits worth more than any single answer</h3>
        <ul>
          <li><strong>Say the short version, then stop.</strong> Let them ask the next thing.</li>
          <li><strong>Give numbers.</strong> "72.5 % to 85 %" beats "more resilient".</li>
          <li><strong>Volunteer the limits.</strong> Saying "the wiring is assumed, here is what depends on it"
          makes everything else you say more credible.</li>
        </ul>''')}
      <div class="qa-toolbar">
        <input class="search" data-search type="search" placeholder="Filter questions…" aria-label="Filter questions">
        <button class="btn" type="button" data-quiz>Quiz mode</button>
        <button class="btn" type="button" data-reveal-all>Reveal all</button>
        <span class="counter" data-counter></span>
      </div>
{''.join(blocks)}"""
    write("qa.html", "Q&A: defend the project", "Practice questions and answers for presenting the network security project.", inner)


def cheatsheet_page():
    r = RESULTS
    inner = f"""
      <p class="eyebrow">12 · The viva</p>
      <h1>Cheat sheet</h1>
      <p class="lede">Everything worth remembering, on one page. Print it.</p>

      <h2>The source</h2>
      <dl class="kv">
        <dt>Thesis</dt><dd>M. Magnusson, <em>LAN and WLAN planning, deployment, and evaluation</em>, KTH, Feb 2013, TRITA-ICT-EX-2013:27</dd>
        <dt>Company</dt><dd>Switch Nordic Green AB (Nordic Green Energy), electricity retailer, Stockholm, ~40 staff</dd>
        <dt>Critical function</dt><dd>Customer support on Uno softphone, 09:00–16:00 weekdays</dd>
        <dt>Network</dt><dd>1 ISP + 4G backup · 1 gateway · HP ProCurve 48 + 24 · 4 × Meru AP301, 802.11b/g · WPA/TKIP staff, open guest · VPN · FollowMe printing</dd>
      </dl>

      <h2>Six weaknesses</h2>
      <div class="tw"><table><thead><tr><th>#</th><th>Weakness</th><th>Fix</th></tr></thead><tbody>
        <tr><td>W1</td><td>One gateway, no failover device</td><td>Firewall with dual WAN; spare or HA pair</td></tr>
        <tr><td>W2</td><td>One flat network</td><td>Six VLANs, firewall between zones</td></tr>
        <tr><td>W3</td><td>WPA/TKIP, shared password</td><td>WPA2/WPA3-Enterprise, 802.1X</td></tr>
        <tr><td>W4</td><td>Open guest Wi-Fi, not isolated</td><td>Guest VLAN 40, vouchers, Internet only, rate limit</td></tr>
        <tr><td>W5</td><td>No voice priority</td><td>DSCP 46 (EF), trusted, WMM voice queue</td></tr>
        <tr><td>W6</td><td>Shared passwords every 6 months; unknown management</td><td>Per-user login; SSH/HTTPS; MGMT VLAN 99</td></tr>
      </tbody></table></div>

      <h2>VLANs</h2>
      <div class="tw"><table><thead><tr><th>VLAN</th><th>Name</th><th>Subnet</th></tr></thead><tbody>
        <tr><td>10</td><td>STAFF</td><td>10.20.10.0/24</td></tr>
        <tr><td>20</td><td>FINANCE</td><td>10.20.20.0/26</td></tr>
        <tr><td>30</td><td>PRINT</td><td>10.20.30.0/28</td></tr>
        <tr><td>40</td><td>GUEST</td><td>172.16.40.0/24</td></tr>
        <tr><td>50</td><td>AV-IOT</td><td>10.20.50.0/27</td></tr>
        <tr><td>99</td><td>MGMT</td><td>10.20.99.0/27</td></tr>
        <tr><td>999</td><td>BLACKHOLE</td><td>unused ports, native VLAN</td></tr>
      </tbody></table></div>

      <h2>ATT&amp;CK techniques you should be able to name</h2>
      <p>T1046 service discovery · T1040 sniffing · T1557.002 ARP poisoning · T1557.003 DHCP spoofing ·
      T1078 valid accounts · T1200 hardware additions · T1110 brute force · T1133 external remote services ·
      T1021 remote services · T1498 network DoS · T1566 phishing</p>

      <h2>The numbers</h2>
      <div class="grid grid-3">
        <div class="card stat"><span class="k">As documented</span><span class="v">{r['as_documented']['mean_percent_after_single_failure']} % average · 2 devices cut everyone</span></div>
        <div class="card stat"><span class="k">Redesign, 1 firewall</span><span class="v">{r['proposed']['mean_percent_after_single_failure']} % average · 1 device cuts everyone</span></div>
        <div class="card stat"><span class="k">Redesign, HA pair</span><span class="v">{r['proposed_ha']['mean_percent_after_single_failure']} % average · worst case {r['proposed_ha']['worst_case']['percent']:g} %</span></div>
      </div>

      <h2>Four lessons</h2>
      <ol>
        <li>Security is mostly logical topology.</li>
        <li>Availability is part of security.</li>
        <li>Read sources critically: the thesis gets WPA2 wrong.</li>
        <li>Design within the budget; phasing is a security control.</li>
      </ol>
"""
    write("cheatsheet.html", "Cheat sheet", "One-page summary of the network security project.", inner)


def main():
    md = SRC.read_text(encoding="utf-8")
    chapters = split_chapters(md)
    by_title = dict(chapters)
    index_page(by_title["Introduction"])
    report_page(chapters)
    for title, (slug, eyebrow, page_title, blurb) in CHAPTERS.items():
        body = by_title[title]
        if title == "Conclusion":
            body += "\n# References\n" + by_title["References"]
            body = body.replace("\n# References\n", "\n## References\n")
        chapter_page(slug, eyebrow, page_title, blurb, body)
    lab_md = "\n## " + "Appendix A: Lab configuration (Cisco IOS, Packet Tracer)\n" + \
        by_title["Appendix A: Lab configuration (Cisco IOS, Packet Tracer)"].replace("\n## ", "\n### ") + \
        "\n## Appendix B: The same controls on the production HP ProCurve switches\n" + \
        by_title["Appendix B: The same controls on the production HP ProCurve switches"]
    chapter_page(*LAB, lab_md)
    qa_page()
    cheatsheet_page()
    print("site built")


if __name__ == "__main__":
    main()
