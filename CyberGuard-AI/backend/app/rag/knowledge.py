"""Curated cybersecurity knowledge base for the assistant (9 topics).

Original summaries written for CyberGuard AI, with references to public
NIST / CISA / MITRE guidance for further reading.
"""
from __future__ import annotations

ARTICLES: list[dict] = [
    {
        "slug": "botnet-traffic",
        "title": "Botnet Traffic and Command-and-Control Behaviour",
        "category": "Threats",
        "summary": "How bot-infected hosts beacon to controllers, and which flow features betray them.",
        "body": (
            "A botnet is a set of compromised hosts remotely controlled by an operator, typically through "
            "command-and-control (C2) channels. Infected machines periodically 'beacon' to the controller to "
            "receive instructions, download payloads, or report stolen data. Because beaconing is automated, "
            "the resulting network flows tend to be short, regular in timing, and small in packet size compared "
            "with human-driven browsing or file transfer.\n\n"
            "Flow-level indicators include a high ratio of forward to backward packets, low average packet size, "
            "regular inter-arrival times (low variance in Flow IAT), unusual SYN/RST flag counts, and destinations "
            "contacted at fixed intervals. No single indicator proves infection: software updates, telemetry and "
            "IoT keep-alives can look similar, which is why CyberGuard AI combines a classifier, an anomaly "
            "detector, deterministic rules and a transparent risk score instead of relying on one signal.\n\n"
            "Response priorities are to isolate suspected hosts from sensitive segments, preserve logs and flow "
            "records for investigation, identify other hosts contacting the same destinations, and rebuild "
            "confirmed-compromised systems from known-good media rather than only removing the malware."
        ),
        "references": [
            {"name": "MITRE ATT&CK: Command and Control", "url": "https://attack.mitre.org/tactics/TA0011/"},
            {"name": "CISA: Botnets guidance", "url": "https://www.cisa.gov/stopransomware"},
            {"name": "NIST SP 800-83 Rev.1 Malware Incident Prevention", "url": "https://csrc.nist.gov/pubs/sp/800/83/r1/final"},
        ],
    },
    {
        "slug": "anomaly-detection",
        "title": "Anomaly Detection in Network Traffic",
        "category": "Detection",
        "summary": "Unsupervised detection of flows that differ from learned normal behaviour.",
        "body": (
            "Anomaly detection models what normal traffic looks like and flags observations that deviate from it, "
            "without needing labelled examples of every attack. This complements signature and supervised "
            "classification approaches, which are strong on known patterns but can miss novel behaviour.\n\n"
            "In CyberGuard AI the anomaly engine is an Isolation Forest. It builds random trees that recursively "
            "partition the feature space; anomalous flows are isolated in fewer splits than typical flows, giving "
            "them a higher anomaly score. The contamination parameter controls the expected proportion of "
            "anomalies and therefore the alert volume: too high floods analysts, too low misses subtle deviations.\n\n"
            "An anomaly is not proof of malice. Backups, new applications and traffic shifts after maintenance "
            "all produce anomalies. Analysts should corroborate anomaly flags with classifier output, rule hits, "
            "asset context and change records before escalating."
        ),
        "references": [
            {"name": "NIST SP 800-94 Intrusion Detection and Prevention", "url": "https://csrc.nist.gov/pubs/sp/800/94/final"},
            {"name": "MITRE ATT&CK: Defense Evasion", "url": "https://attack.mitre.org/tactics/TA0005/"},
        ],
    },
    {
        "slug": "random-forest-classification",
        "title": "Random Forest Classification for Intrusion Detection",
        "category": "Machine Learning",
        "summary": "Ensemble decision trees, feature importance, and honest metric reporting.",
        "body": (
            "A Random Forest is an ensemble of decision trees, each trained on a bootstrap sample of the data and "
            "a random subset of features at each split. The forest's prediction is the majority vote, and the vote "
            "share is reported by CyberGuard AI as model confidence. Ensembles usually generalise better than a "
            "single tree and handle mixed-scale numeric flow features without normalisation.\n\n"
            "Feature importance scores indicate which flow statistics most influenced splits during training. "
            "They help analysts sanity-check the model (for example, packet size and flag counts ranking highly "
            "for bot traffic) but they are not causal explanations for an individual flow.\n\n"
            "Honest evaluation requires a held-out test split never used in training, and reporting precision, "
            "recall, F1 and the confusion matrix alongside accuracy, because accuracy alone hides the cost of "
            "missed attacks in imbalanced data. Metrics measured on simulated data describe the simulation, not "
            "real-world performance."
        ),
        "references": [
            {"name": "NIST AI Risk Management Framework", "url": "https://www.nist.gov/itl/ai-risk-management-framework"},
            {"name": "scikit-learn RandomForest documentation", "url": "https://scikit-learn.org/stable/modules/ensemble.html"},
        ],
    },
    {
        "slug": "isolation-forest",
        "title": "Isolation Forest Explained",
        "category": "Machine Learning",
        "summary": "Isolating outliers with random partitions; contamination and score interpretation.",
        "body": (
            "Isolation Forest detects outliers by exploiting the idea that anomalies are few and different, so they "
            "are easier to isolate. Each tree repeatedly picks a random feature and a random split value; the "
            "average path length needed to isolate a point across the forest becomes its anomaly score. Short "
            "average paths mean the point sits in a sparse region of feature space.\n\n"
            "The method needs no distance metric and scales well to flow datasets with dozens of numeric "
            "features. Its main tuning knob is contamination, the assumed fraction of anomalies in training "
            "data, which sets the decision threshold. CyberGuard AI exposes contamination to administrators and "
            "retrains the detector when it changes.\n\n"
            "Because the detector is unsupervised, it can flag both attacks and benign novelty. Pairing it with a "
            "supervised classifier and deterministic rules, as CyberGuard AI does, gives analysts independent "
            "signals to triangulate."
        ),
        "references": [
            {"name": "scikit-learn IsolationForest documentation", "url": "https://scikit-learn.org/stable/modules/outlier_detection.html"},
            {"name": "NIST SP 800-94 Intrusion Detection and Prevention", "url": "https://csrc.nist.gov/pubs/sp/800/94/final"},
        ],
    },
    {
        "slug": "cic-ids2017-dataset",
        "title": "The CIC-IDS2017 Dataset and Flow Features",
        "category": "Datasets",
        "summary": "Benchmark intrusion data, CICFlowMeter features, and known caveats.",
        "body": (
            "CIC-IDS2017 is a widely used benchmark intrusion-detection dataset produced by the Canadian Institute "
            "for Cybersecurity. It contains labelled network flows captured over five days, including benign "
            "traffic and attacks such as brute force, denial of service, web attacks, infiltration and botnet "
            "activity. Flows are summarised by CICFlowMeter into statistical features: durations, packet and byte "
            "counts in each direction, inter-arrival time statistics, packet-length statistics, TCP flag counts "
            "and window sizes.\n\n"
            "CyberGuard AI uses a 21-feature CIC-IDS2017-style subset. For local development it ships a "
            "deterministically simulated sample with the same feature names and BENIGN/BOT labels; this simulated "
            "sample is clearly labelled and must not be confused with the real dataset. Uploading a real "
            "CIC-IDS2017 CSV works because the importer maps common header variants to the canonical feature set.\n\n"
            "Known caveats of benchmark datasets include lab-generated traffic that may not match production "
            "networks, labelling imperfections, and class imbalance. Models should be revalidated on traffic "
            "resembling the deployment environment before operational use."
        ),
        "references": [
            {"name": "Canadian Institute for Cybersecurity datasets", "url": "https://www.unb.ca/cic/datasets/ids-2017.html"},
            {"name": "NIST SP 800-94 Intrusion Detection and Prevention", "url": "https://csrc.nist.gov/pubs/sp/800/94/final"},
        ],
    },
    {
        "slug": "incident-response",
        "title": "Incident Response Fundamentals",
        "category": "Operations",
        "summary": "Preparation, detection, analysis, containment, eradication, recovery, lessons learned.",
        "body": (
            "Incident response is the organised handling of security events so damage is limited and evidence is "
            "preserved. The classic NIST lifecycle is preparation; detection and analysis; containment, "
            "eradication and recovery; and post-incident activity. Each phase feeds the next: good preparation "
            "(asset inventory, logging, contact lists, rehearsed playbooks) makes detection and containment far "
            "faster.\n\n"
            "During analysis, responders scope the incident: which hosts, accounts and data are involved, and "
            "whether the activity is still ongoing. Containment choices (isolating a host, disabling an account, "
            "blocking a destination) balance stopping harm against tipping off an attacker or disrupting "
            "business operations. Eradication removes the root cause, and recovery restores services from "
            "known-good backups while monitoring for recurrence.\n\n"
            "CyberGuard AI supports this workflow with security events, investigations with notes and severity, "
            "linked analysis sessions, and exportable reports, so the evidence and decisions for an incident stay "
            "together."
        ),
        "references": [
            {"name": "NIST SP 800-61 Rev.2 Computer Security Incident Handling", "url": "https://csrc.nist.gov/pubs/sp/800/61/r2/final"},
            {"name": "CISA Incident Response guidance", "url": "https://www.cisa.gov/resources-tools/resources/federal-government-cybersecurity-incident-and-vulnerability-response-playbooks"},
        ],
    },
    {
        "slug": "network-segmentation",
        "title": "Network Segmentation and Least Privilege",
        "category": "Defence",
        "summary": "Limiting lateral movement by dividing networks into controlled zones.",
        "body": (
            "Network segmentation divides a flat network into zones separated by firewalls or access controls, so "
            "compromising one host does not grant reachability to everything. User workstations, servers, IoT "
            "devices, management interfaces and backups each belong in their own segment with only the required "
            "flows permitted between them.\n\n"
            "Segmentation directly limits botnet impact: an infected workstation cannot scan database servers or "
            "domain controllers if those paths are denied, and unusual cross-segment flows become high-signal "
            "detection opportunities. Combined with least-privilege accounts, application allow-listing and "
            "egress filtering (blocking direct outbound connections except through inspected proxies), it reduces "
            "both C2 success and data exfiltration paths.\n\n"
            "Start from an asset and flow inventory, segment the highest-value systems first, log denied traffic, "
            "and review rules regularly so temporary exceptions do not become permanent holes."
        ),
        "references": [
            {"name": "NIST SP 800-41 Rev.1 Firewall Policy", "url": "https://csrc.nist.gov/pubs/sp/800/41/r1/final"},
            {"name": "CISA Zero Trust Maturity Model", "url": "https://www.cisa.gov/zero-trust-maturity-model"},
            {"name": "MITRE ATT&CK: Lateral Movement", "url": "https://attack.mitre.org/tactics/TA0008/"},
        ],
    },
    {
        "slug": "vulnerability-management",
        "title": "Patching and Vulnerability Management",
        "category": "Defence",
        "summary": "Prioritising remediation by exploitability and exposure, not just CVSS.",
        "body": (
            "Most botnet infections begin with an unpatched vulnerability, a phished credential, or an exposed "
            "service. Vulnerability management is the continuous cycle of discovering assets, scanning for known "
            "weaknesses, prioritising remediation, patching, and verifying the fix. The CISA Known Exploited "
            "Vulnerabilities catalogue helps prioritise flaws that attackers are already using.\n\n"
            "Prioritisation should combine exploitability, internet exposure, asset criticality and compensating "
            "controls. Internet-facing systems and identity infrastructure come first; end-of-life software that "
            "cannot be patched must be isolated or replaced. Automated patching with staged rollouts and tested "
            "backups keeps the cycle fast without breaking operations.\n\n"
            "Detection tools like CyberGuard AI are a safety net, not a substitute: every prevented infection is "
            "cheaper than an investigation."
        ),
        "references": [
            {"name": "CISA Known Exploited Vulnerabilities Catalog", "url": "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"},
            {"name": "NIST SP 800-40 Rev.4 Patch Management", "url": "https://csrc.nist.gov/pubs/sp/800/40/r4/final"},
        ],
    },
    {
        "slug": "logging-and-siem",
        "title": "Logging, Monitoring and SIEM Practice",
        "category": "Operations",
        "summary": "Collecting the right telemetry, retaining it, and alerting on what matters.",
        "body": (
            "Detection is only as good as the telemetry behind it. Centralised logging of authentication events, "
            "DNS queries, proxy and firewall decisions, endpoint detections and network flow records gives "
            "analysts the context to confirm or dismiss an alert. Flow records in particular summarise who "
            "talked to whom, when, and how much data moved, which is exactly the input CyberGuard AI analyses.\n\n"
            "A SIEM (security information and event management) platform aggregates these logs, correlates "
            "related events, and raises alerts. Effective programmes tune alerts to reduce noise, measure mean "
            "time to detect and respond, protect log integrity, and retain data long enough to investigate "
            "slow-moving intrusions, which are often discovered weeks after initial access.\n\n"
            "CyberGuard AI's event stream and audit logs follow the same principle at application scale: every "
            "significant action is recorded with actor, time and detail, and alerts are labelled as application "
            "events rather than live packet capture."
        ),
        "references": [
            {"name": "NIST SP 800-92 Log Management", "url": "https://csrc.nist.gov/pubs/sp/800/92/final"},
            {"name": "CISA Logging Made Easy", "url": "https://www.cisa.gov/logging-made-easy"},
            {"name": "MITRE ATT&CK: Collection", "url": "https://attack.mitre.org/tactics/TA0009/"},
        ],
    },
    {
        "slug": "malware-concepts",
        "title": "Malware Concepts and Defensive Handling",
        "category": "Threats",
        "summary": "Viruses, worms, trojans, ransomware and how defenders contain them safely.",
        "body": (
            "Malware is software designed to harm or exploit a system. Viruses attach to files and spread when "
            "those files run; worms self-propagate across networks; trojans disguise themselves as legitimate "
            "software; ransomware encrypts data for extortion; and botnet malware enrols hosts under remote "
            "command-and-control. The flow features CyberGuard AI analyses, such as beaconing periodicity, flag "
            "counts and packet sizes, often betray malware communication even when payloads are encrypted.\n\n"
            "Defence is layered: patch promptly, run endpoint protection, restrict macros and script hosts, "
            "apply least-privilege accounts, segment networks, and keep tested offline backups against "
            "ransomware. Suspected malware should be isolated, not executed for curiosity; samples belong in "
            "authorised sandboxes handled by trained analysts.\n\n"
            "MITRE ATT&CK catalogues malware behaviours by tactic and technique, which helps defenders map "
            "observed activity to known patterns and prioritise detections."
        ),
        "references": [
            {"name": "CISA: Malware guidance", "url": "https://www.cisa.gov/stopransomware"},
            {"name": "NIST SP 800-83 Malware Incident Prevention", "url": "https://csrc.nist.gov/pubs/sp/800/83/r1/final"},
            {"name": "MITRE ATT&CK: Execution", "url": "https://attack.mitre.org/tactics/TA0002/"},
        ],
    },
    {
        "slug": "phishing",
        "title": "Phishing and Credential Theft Defence",
        "category": "Threats",
        "summary": "How phishing lures work and the controls that blunt them.",
        "body": (
            "Phishing uses deceptive messages, usually email, that impersonate trusted senders to trick people "
            "into revealing credentials, approving payments, or running malicious attachments. Spear phishing "
            "targets specific individuals with researched detail, and credential-harvesting pages mimic real "
            "login portals. Stolen credentials then enable account takeover that looks like legitimate traffic.\n\n"
            "Effective controls combine technical and human measures: email authentication (SPF, DKIM, DMARC), "
            "link and attachment detonation, phishing-resistant multi-factor authentication such as FIDO2 "
            "passkeys, user reporting buttons with fast triage, and payment-verification procedures that do "
            "not rely on a single email.\n\n"
            "If credentials may have been entered, reset them from a clean device, revoke sessions, review "
            "mailbox rules and recent logins, and hunt for follow-on activity such as new forwarding rules."
        ),
        "references": [
            {"name": "CISA: Recognize and Report Phishing", "url": "https://www.cisa.gov/secure-our-world/recognize-and-report-phishing"},
            {"name": "NIST SP 800-63 Digital Identity Guidelines", "url": "https://pages.nist.gov/800-63-3/"},
            {"name": "MITRE ATT&CK: Phishing", "url": "https://attack.mitre.org/techniques/T1566/"},
        ],
    },
    {
        "slug": "ddos-concepts",
        "title": "Denial-of-Service and DDoS Concepts",
        "category": "Threats",
        "summary": "Volumetric, protocol and application-layer flooding, and mitigation basics.",
        "body": (
            "A denial-of-service attack exhausts a target's resources so legitimate users cannot be served. In a "
            "distributed attack (DDoS) traffic comes from many hosts, often a botnet. Volumetric attacks saturate "
            "bandwidth, protocol attacks abuse state tables with floods of SYN or similar packets, and "
            "application-layer attacks issue expensive requests that look superficially legitimate. Flow records "
            "show these as extreme packet rates, flag-count anomalies and asymmetric byte volumes.\n\n"
            "Mitigation is mostly architectural: anycast and CDN absorption, upstream scrubbing services, rate "
            "limiting, SYN cookies, connection limits, caching, and pre-agreed escalation contacts with the "
            "network provider. Capacity planning and rehearsed runbooks matter more than any single appliance.\n\n"
            "CyberGuard AI can flag flow patterns consistent with flooding for analyst review; it does not "
            "mitigate traffic itself and never generates attack traffic."
        ),
        "references": [
            {"name": "CISA: DDoS guidance", "url": "https://www.cisa.gov/news-events/news/understanding-and-responding-ddos-attacks"},
            {"name": "NIST SP 800-94 Intrusion Detection and Prevention", "url": "https://csrc.nist.gov/pubs/sp/800/94/final"},
            {"name": "MITRE ATT&CK: Network Denial of Service", "url": "https://attack.mitre.org/techniques/T1498/"},
        ],
    },
    {
        "slug": "network-security-best-practices",
        "title": "Network Security Best Practices",
        "category": "Defence",
        "summary": "Segmentation, least privilege, patching and monitoring fundamentals.",
        "body": (
            "Sound network security starts with knowing what is connected: maintain an asset inventory, segment "
            "the network so a compromise cannot move freely, default-deny firewall rules between segments, and "
            "grant least-privilege access with multi-factor authentication for remote and administrative paths.\n\n"
            "Keep systems patched, disable unused services, encrypt traffic in transit, protect DNS, and log "
            "authentication, DNS, proxy and flow telemetry centrally. Backups should be isolated and restore-"
            "tested. These basics, aligned with the NIST Cybersecurity Framework functions Govern, Identify, "
            "Protect, Detect, Respond and Recover, prevent or contain most common intrusions.\n\n"
            "Defensive monitoring then watches for what prevention missed: unusual flow volumes, beaconing, "
            "impossible travel, and new external destinations. CyberGuard AI supports that detect step by "
            "classifying flows, flagging anomalies and explaining risk with inspectable evidence."
        ),
        "references": [
            {"name": "NIST Cybersecurity Framework 2.0", "url": "https://www.nist.gov/cyberframework"},
            {"name": "CISA: Secure Our World", "url": "https://www.cisa.gov/secure-our-world"},
            {"name": "MITRE ATT&CK: Defence Evasion", "url": "https://attack.mitre.org/tactics/TA0005/"},
        ],
    },
]


def get_article(slug: str) -> dict | None:
    return next((a for a in ARTICLES if a["slug"] == slug), None)
