#!/usr/bin/env python3
"""
System Health Check for Johny Black
Runs daily to verify all systems are operational
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

def check_ollama():
    """Check if Ollama server is running and responsive"""
    try:
        result = subprocess.run(
            ["curl", "-s", "http://127.0.0.1:11434/api/tags"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            models = [m["name"] for m in data.get("models", [])]
            return {
                "status": "ok",
                "models": models,
                "message": f"Ollama running with {len(models)} models"
            }
        return {"status": "error", "message": "Ollama not responding"}
    except Exception as e:
        return {"status": "error", "message": f"Ollama check failed: {e}"}

def check_api_keys():
    """Check if required API keys are available"""
    env_file = Path.home() / ".openclaw" / ".env"
    issues = []
    
    if not env_file.exists():
        return {"status": "error", "message": ".env file not found"}
    
    content = env_file.read_text()
    
    # Check for key patterns
    required_keys = [
        ("GEMINI_API_KEY", "Gemini"),
        ("GROQ_API_KEY", "Groq (optional)"),
    ]
    
    for key_name, service in required_keys:
        if key_name not in content:
            issues.append(f"{service} key missing")
    
    if issues:
        return {"status": "warning", "message": ", ".join(issues)}
    
    return {"status": "ok", "message": "API keys configured"}

def check_backups():
    """Check if recent backups exist"""
    backup_dir = Path.home() / ".openclaw" / "backups"
    
    if not backup_dir.exists():
        return {"status": "error", "message": "No backup directory"}
    
    backups = sorted(backup_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
    
    if not backups:
        return {"status": "warning", "message": "No backups found"}
    
    latest = backups[0]
    latest_time = datetime.fromtimestamp(latest.stat().st_mtime)
    days_old = (datetime.now() - latest_time).days
    
    if days_old > 7:
        return {"status": "warning", "message": f"Latest backup is {days_old} days old"}
    
    return {"status": "ok", "message": f"Latest backup: {latest.name} ({days_old} days old)"}

def check_current_model():
    """Check if using expensive model (should be on Ollama for cost savings)"""
    # Read from runtime (session metadata from gateway)
    config_path = Path.home() / ".openclaw" / "openclaw.json"
    
    try:
        # Get the configured primary model
        with open(config_path) as f:
            config = json.load(f)
            primary = config.get("agents", {}).get("defaults", {}).get("model", {}).get("primary", "unknown")
            
        is_free = "ollama" in primary.lower()
        
        if not is_free:
            return {
                "status": "warning",
                "model": primary,
                "message": f"Primary model is {primary} (PAID) - should be Ollama!"
            }
        
        return {
            "status": "ok",
            "model": primary,
            "message": f"Primary model is {primary} (FREE)"
        }
    except Exception as e:
        return {"status": "unknown", "message": f"Cannot check model: {e}"}

def check_cost_today():
    """Check today's costs using cost_tracker"""
    try:
        # Import and use cost_tracker
        script_dir = Path(__file__).parent
        sys.path.insert(0, str(script_dir))
        
        # Import the module
        import importlib.util
        spec = importlib.util.spec_from_file_location("cost_tracker", script_dir / "cost_tracker.py")
        cost_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cost_module)
        
        result = cost_module.check_if_on_expensive_model()
        
        if result["alert"]:
            return {
                "status": "warning",
                "message": result["message"]
            }
        
        return {
            "status": "ok",
            "message": result["message"]
        }
    except Exception as e:
        return {"status": "unknown", "message": f"Cost check failed: {e}"}

def main():
    """Run all health checks"""
    print("🔍 System Health Check - Johny Black")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    
    checks = {
        "Ollama": check_ollama(),
        "API Keys": check_api_keys(),
        "Backups": check_backups(),
        "Current Model": check_current_model(),
        "Cost Today": check_cost_today(),
    }
    
    alerts = []
    
    for name, result in checks.items():
        icon = "✅" if result["status"] == "ok" else "⚠️" if result["status"] == "warning" else "❌"
        print(f"{icon} {name}: {result['message']}")
        
        if result["status"] in ["error", "warning"]:
            alerts.append(f"{name}: {result['message']}")
    
    print("=" * 50)
    
    # Save results
    results_file = Path.home() / ".openclaw" / "workspace" / "memory" / "health-check.json"
    results_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(results_file, "w") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "checks": checks,
            "alerts": alerts
        }, f, indent=2)
    
    # Return alert summary for heartbeat integration
    if alerts:
        print(f"\n🚨 {len(alerts)} issue(s) found:")
        for alert in alerts:
            print(f"   - {alert}")
        return 1
    else:
        print("\n✅ All systems healthy!")
        return 0

if __name__ == "__main__":
    sys.exit(main())
