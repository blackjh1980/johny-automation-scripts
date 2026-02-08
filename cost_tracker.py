#!/usr/bin/env python3
"""
Cost Tracker for Johny Black
Monitors model usage and estimates costs vs savings from Ollama
"""

import json
from datetime import datetime, timedelta
from pathlib import Path

# Cost per 1K tokens (approximate)
COSTS = {
    "anthropic/claude-sonnet-4-5": {"input": 0.003, "output": 0.015},
    "anthropic/claude-sonnet-4": {"input": 0.003, "output": 0.015},
    "google/gemini-2.0-flash": {"input": 0.0001, "output": 0.0004},  # FREE tier
    "ollama/kimi-k2.5:cloud": {"input": 0, "output": 0},  # FREE
    "ollama/llama3.3": {"input": 0, "output": 0},  # FREE (local)
}

def get_daily_log_path():
    """Get path for today's cost log"""
    today = datetime.now().strftime("%Y-%m-%d")
    return Path.home() / ".openclaw" / "workspace" / "memory" / f"costs-{today}.json"

def get_or_create_log():
    """Get today's cost log or create new one"""
    log_path = get_daily_log_path()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    if log_path.exists():
        with open(log_path) as f:
            return json.load(f)
    
    return {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sessions": [],
        "total_input_tokens": 0,
        "total_output_tokens": 0,
        "estimated_cost_usd": 0,
        "savings_vs_claude": 0
    }

def save_log(log):
    """Save cost log"""
    log_path = get_daily_log_path()
    with open(log_path, "w") as f:
        json.dump(log, f, indent=2)

def record_session(model, input_tokens, output_tokens, task_summary=""):
    """Record a session's usage"""
    log = get_or_create_log()
    
    # Calculate cost
    cost_info = COSTS.get(model, {"input": 0.02, "output": 0.06})  # Conservative default
    input_cost = (input_tokens / 1000) * cost_info["input"]
    output_cost = (output_tokens / 1000) * cost_info["output"]
    total_cost = input_cost + output_cost
    
    # Calculate savings vs Claude
    claude_cost_info = COSTS["anthropic/claude-sonnet-4-5"]
    claude_cost = ((input_tokens / 1000) * claude_cost_info["input"] + 
                   (output_tokens / 1000) * claude_cost_info["output"])
    savings = claude_cost - total_cost
    
    session_record = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": round(total_cost, 4),
        "savings_vs_claude": round(savings, 4),
        "task": task_summary
    }
    
    log["sessions"].append(session_record)
    log["total_input_tokens"] += input_tokens
    log["total_output_tokens"] += output_tokens
    log["estimated_cost_usd"] = round(log["estimated_cost_usd"] + total_cost, 4)
    log["savings_vs_claude"] = round(log["savings_vs_claude"] + savings, 4)
    
    save_log(log)
    return session_record

def get_daily_report():
    """Generate daily cost report"""
    log = get_or_create_log()
    
    report = []
    report.append(f"📊 Daily Cost Report - {log['date']}")
    report.append("=" * 50)
    
    # Summarize by model
    model_usage = {}
    for session in log["sessions"]:
        model = session["model"]
        if model not in model_usage:
            model_usage[model] = {"sessions": 0, "tokens": 0, "cost": 0}
        model_usage[model]["sessions"] += 1
        model_usage[model]["tokens"] += session["input_tokens"] + session["output_tokens"]
        model_usage[model]["cost"] += session["cost_usd"]
    
    for model, stats in model_usage.items():
        icon = "💰" if stats["cost"] > 0 else "✅"
        report.append(f"{icon} {model}:")
        report.append(f"   Sessions: {stats['sessions']} | Tokens: {stats['tokens']:,} | Cost: ${stats['cost']:.4f}")
    
    report.append("=" * 50)
    report.append(f"💵 Total Cost Today: ${log['estimated_cost_usd']:.4f}")
    report.append(f"💚 Savings vs Claude: ${log['savings_vs_claude']:.4f}")
    
    # Warning if using expensive models
    expensive_models = [s for s in log["sessions"] if s["cost_usd"] > 0.01]
    if expensive_models:
        report.append(f"\n⚠️  {len(expensive_models)} session(s) on paid models")
    else:
        report.append("\n✅ All sessions on FREE models today!")
    
    return "\n".join(report)

def check_if_on_expensive_model():
    """Quick check - are we currently burning money?"""
    log = get_or_create_log()
    
    # Check last session
    if log["sessions"]:
        last = log["sessions"][-1]
        model = last["model"]
        cost = last["cost_usd"]
        
        if cost > 0 or "anthropic" in model.lower():
            return {
                "alert": True,
                "message": f"🚨 Currently on {model} (PAID) - ${cost:.4f} spent today",
                "savings": log["savings_vs_claude"]
            }
    
    return {
        "alert": False,
        "message": f"✅ On free model - ${log['savings_vs_claude']:.4f} saved today",
        "savings": log["savings_vs_claude"]
    }

def main():
    """CLI interface"""
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        result = check_if_on_expensive_model()
        print(result["message"])
        sys.exit(1 if result["alert"] else 0)
    
    elif len(sys.argv) > 1 and sys.argv[1] == "--report":
        print(get_daily_report())
    
    else:
        print("Usage: cost-tracker.py [--check|--report]")
        print("  --check   : Quick check if using expensive model")
        print("  --report  : Show daily cost report")

if __name__ == "__main__":
    main()
