# CyberGuard AI — Simple Tab-by-Tab Guide

**Website:** https://cyberguard-ai-dsu.vercel.app
**In one line:** CyberGuard AI watches network traffic, finds bad or strange activity, explains why it is risky, and helps you investigate it.

Think of it like a security guard for a computer network. The guard watches everyone who comes to the door, checks their behaviour, writes down anything strange, and gives you a clear report.

---

## First, the top bar (seen on every page)

- **Search box:** Type an IP address, page name, or warning name to find matching live events quickly.
- **15M / 1H / 24H / 7D:** Choose how much past time to show — last 15 minutes, 1 hour, 24 hours, or 7 days.
- **All protocols dropdown:** Choose the type of traffic. Only HTTP/S (website traffic) is real here, so SSH/DNS honestly show empty.
- **Live button:** When ON, new events appear by themselves in real time. When paused, the screen stops updating.
- **Bell icon:** Notifications. The number shows how many you have not read yet.
- **Sun / Moon icon:** Switch between light mode and dark mode. Your choice is remembered.
- **Protected badge (bottom of sidebar):** Shows the server is healthy and how fast it replies, in milliseconds. This is measured live, not a made-up number.

## The sidebar — only 5 tabs

The left menu is kept clean with just five tabs: **Dashboard, Live Traffic, Analyse, AI Assistant, More**. Everything else is inside More, so the screen never feels confusing.

---

## 1. Dashboard — the home screen

This is the main control room. It shows the full picture at a glance. Every number here is real traffic to this server. Nothing is fake.

### The 4 cards at the top
- **Traffic:** How many requests are coming per minute, and how much data moved. The small line graph shows the recent trend.
- **Threats flagged:** How many dangerous or suspicious events were found. Red means critical, orange means high.
- **Inspected per sec:** How many requests the system checks every second, plus the average reply time (latency) and error percentage.
- **Flagged IPs:** How many visitor addresses look suspicious. Click **Review** to see them.

### Traffic graph (big chart, left)
Shows three lines over time:
- **Blue/cyan:** All incoming requests.
- **Green:** Clean, safe requests.
- **Orange/red:** High-risk requests.
You can click the labels to hide or show a line, and hover to see exact numbers.

### Threats donut (right side)
A round chart showing the types of problems found, like probe attempts or scanner tools. Below it:
- **Top IPs:** The visitor addresses that came most often.
- **Top Endpoints:** The pages or APIs visited most often.
If there are no threats, this stays clean and empty — that is good news, not an error.

### Live incidents table (bottom)
A list of recent events. Each row shows:
- **Time:** When it happened.
- **Severity badge:** Low, Medium, High, or Critical — how serious it is.
- **Source IP:** Who sent the request (partly hidden for privacy).
- **Endpoint:** Which page they tried to open.
- **Signature:** What rule caught it, for example a probe path like `/.env`.
- **Action:** Flagged, Monitored, or Allowed. It never says "Blocked" because there is no firewall — the system detects and warns, honestly.
- **Details button:** Opens a side panel with the full event information.

**Simple examiner line:** "The dashboard gives a live summary of real traffic, threats, speed, and suspicious visitors in one screen."

## 2. Live Traffic — watch requests as they happen

This page shows every real request hitting the CyberGuard server, the moment it happens.

- Each new request appears in the table automatically through a live connection called WebSocket — no refresh needed.
- The system checks each request: Is this visitor sending too many requests too fast? Are they trying secret pages like `/.env` or `/wp-admin`? Is their browser actually a hacking scanner tool? Are they getting many errors?
- Based on these checks, each request gets a **risk score** and a **risk level** (low to critical), with the exact reasons listed.
- The counters at the top show requests per minute, errors, average speed, and flagged visitors.

**Important honest point:** This is real traffic to this website's server. It is not packet capture of your home or college Wi-Fi — that would need special software on that network. The page says this clearly.

**Simple examiner line:** "Live Traffic analyses real HTTP requests in real time and flags probing, scanning, and flooding behaviour with reasons."

## 3. Analyse — check a traffic file deeply

This is where you upload a network traffic file (CSV) and the system studies every row.

- **Upload:** Choose a CSV file in CIC-IDS2017 format (a famous network dataset format). There is **no file size limit and no row limit** — even very large files work because the system reads them in small batches.
- **Live progress:** While analysing, you see rows processed, bad flows found, and anomalies found, updating live.
- **Single record check:** You can also type one flow's values manually and check it instantly.

### The four engines (the heart of the project)
Every flow is checked by four separate methods, and each result is shown separately:
1. **Random Forest:** A machine-learning model that says **BENIGN** (safe) or **BOT** (bad), with confidence. Accuracy on held-out test data is about 91%.
2. **Isolation Forest:** Finds **anomalies** — flows that behave strangely compared to normal. Strange does not always mean bad, but it deserves a look.
3. **Rule engine:** Eight fixed security rules, like too many SYN flags (possible flood attack). Rules are simple and fully explainable.
4. **Risk score:** Points added for each problem found, with every reason listed. It is a clear points total, **not** a probability.

### Results table
After analysis you can search, filter (only BOT, only anomalies), sort, and download results as CSV. Click any row to see all four engine verdicts for that flow.

**Simple examiner line:** "Analyse runs four independent engines on uploaded traffic and explains every verdict, with no file size limit."

## 4. AI Assistant — ask anything

A chat assistant powered by **Google Gemini**.

- Ask about this website: "What can this website do?" or "How do I upload a CSV?"
- Ask about cybersecurity: "What is a botnet?" or "How does Isolation Forest work?"
- Ask about your data: it can summarise your analysis sessions and investigations using only real stored numbers — it never invents data.
- Ask general questions too: studies, coding, science, anything. It answers independently.
- It remembers the conversation, so follow-up questions work.
- When it uses the built-in knowledge centre, it shows sources. The badge shows which engine answered: **gemini** or the offline fallback.

**Simple examiner line:** "The assistant is Gemini-powered, grounded with website context and a knowledge base, and answers any question with cited sources where relevant."

## 5. More — everything else, kept tidy

Clicking More opens a clean page of cards. Each card is one tool:

### Threat Intelligence
A library of 13 short articles about attacks and defence — botnets, phishing, anomaly detection, incident response, and more — with references to NIST, CISA, and MITRE. Good for learning and for viva answers.

### Investigations
Case files for incidents. Create a case, attach an analysis session, write notes, set severity and status, and export a report. Like a detective's file for each incident.

### Incident Logs
Every security event the system recorded — BOT flows, anomalies, rule hits — in one searchable list. This is the system's memory of everything suspicious.

### Anomaly Detection
Focuses only on strange behaviour found by Isolation Forest. Shows which flows are unusual and lets you tune how sensitive the detection is.

### History
All your past CSV analyses. Open any old session to see its results again without re-uploading.

### Reports
Download professional PDF or Word reports of an analysis or investigation, with charts. Useful for submission and documentation.

### Model Lab
Details of the machine-learning models: accuracy, precision, recall, F1-score, and the confusion matrix. It honestly says the training data is simulated and labelled, so metrics show the pipeline works — they are not claimed as real-world rates.

### System Health
Live status of the server and its parts: API health, reply speed, database, and model readiness. All measured, nothing invented.

### Profile
Your account details. Change your name or password here.

### Administration (admin only)
Manage users and their roles, and see the audit log — a record of who did what in the system. Only the administrator sees this card.

---

## Roles — who can do what

- **Administrator:** Full control, including user management.
- **Analyst:** Can analyse traffic, investigate, and create reports.
- **Viewer:** Can look and ask the assistant, but cannot change things.

Login uses secure tokens (JWT). The admin login is private and never shown on the website.

## Dark mode and light mode

Dark mode is the default security-console look: deep navy background, cyan and green chart lines. Light mode is clean white with blue and teal. Red, orange, yellow, and green severity colours stay the same in both, so danger always looks like danger.

## Where it runs

- **Website (frontend):** Vercel — https://cyberguard-ai-dsu.vercel.app
- **Server (backend):** Render — it sleeps when unused, so the first open can take up to about 50 seconds. Open it once before your demo.
- **Code:** Private GitHub repository.
- It can also run on a Windows laptop with one double-click launcher, or with Docker.

## Honest limitations (say these proudly)

- Training data is simulated and clearly labelled; real CIC-IDS2017 files can be uploaded and used.
- Classification is BENIGN vs BOT only — not every attack type separately.
- Live Traffic sees website (HTTP/S) requests to this server, not raw packets from a local network.
- The system detects and flags; it does not block, because there is no firewall connected.
- Free hosting sleeps when idle and keeps the newest 5,000 live events.

## Future scope

- Train on the real CIC-IDS2017/2018 datasets with more attack classes.
- Add a network sensor (like Zeek or Suricata) for true packet-level capture.
- Connect a firewall so flagged traffic can actually be blocked.
- Custom domain, always-on hosting, email/Slack alerts.

## One closing line for the examiner

"CyberGuard AI is a complete, honest security platform — live monitoring, four-engine analysis, explainable risk, investigations, reports, and a Gemini assistant — deployed on the internet, with every number coming from real data."
