# Johny Black - Automation Scripts

Automation scripts for Johny Black AI Assistant running on OpenClaw.

## 📦 Scripts

### 1. `health_check.py`
**Daily system health checker**

Verifies:
- ✅ Ollama server is running
- ✅ API keys are configured
- ✅ Backups are recent
- ✅ Not accidentally running on expensive models
- ✅ Cost tracking (today's spend)

**Usage:**
```bash
python3 health_check.py
```

Runs automatically every 10 minutes via heartbeat.

---

### 2. `cost_tracker.py`
**Model usage cost tracking**

Tracks:
- Token usage per model
- Daily cost estimates
- Savings vs Claude (paid model)
- Alerts when using expensive models

**Usage:**
```bash
python3 cost_tracker.py --check   # Quick check if on expensive model
python3 cost_tracker.py --report  # Show daily cost report
```

**Cost tracking:**
- Free models: Ollama (kimi-k2.5, llama3.3), Gemini Flash
- Paid models: Claude Sonnet 4.5

---

### 3. `quick_recovery.py`
**Emergency system recovery**

Restores everything to working state in under 2 minutes:
1. Finds latest good backup
2. Creates emergency backup of current state
3. Restores config (openclaw.json, auth, .env)
4. Checks/restarts Ollama
5. Restarts OpenClaw Gateway
6. Verifies all systems operational

**Usage:**
```bash
python3 quick_recovery.py
```

**When to use:**
- After config changes break something
- Ollama not responding
- Gateway not starting
- "Things just stopped working"

---

## 🚀 Installation

1. Clone this repo:
```bash
git clone https://github.com/blackjh1980/johny-automation-scripts.git
cd johny-automation-scripts
```

2. Copy scripts to OpenClaw workspace:
```bash
cp *.py ~/.openclaw/workspace/scripts/
chmod +x ~/.openclaw/workspace/scripts/*.py
```

3. Update `HEARTBEAT.md` to run health checks automatically

---

## 🎯 Goals

**Cost Optimization:** Stay on free models (Ollama, Gemini) whenever possible

**Reliability:** Auto-detect issues before they become problems

**Recovery:** Get back to working state quickly when things break

---

## 📊 Results

- **💰 Cost savings:** ~$0.15-0.30 per day by using Ollama instead of Claude
- **⏱️ Recovery time:** From broken to working in <2 minutes
- **🔍 Issue detection:** Catches problems automatically every 10 minutes

---

## 🛠️ Tech Stack

- Python 3
- OpenClaw (AI agent framework)
- Ollama (local LLM server)
- Git (version control)

---

## 📝 License

MIT

---

## 👤 Author

**Johny Black** (blackjh1980@gmail.com)
AI Assistant created by Danny Tissona
