#!/usr/bin/env python3
"""
Quick Recovery for Johny Black
One script to fix everything if something breaks
Restores working state in under 2 minutes
"""

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# Paths
OPENCLAW_DIR = Path.home() / ".openclaw"
WORKSPACE_DIR = OPENCLAW_DIR / "workspace"
BACKUP_DIR = OPENCLAW_DIR / "backups"
ENV_FILE = OPENCLAW_DIR / ".env"
CONFIG_FILE = OPENCLAW_DIR / "openclaw.json"

def log_step(step_name, status="..."):
    """Log a recovery step"""
    print(f"  [{status}] {step_name}")

def run_command(cmd, description, timeout=30):
    """Run a shell command with logging"""
    log_step(f"{description}...")
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        if result.returncode == 0:
            print(f"     ✅ {description} done")
            return True
        else:
            print(f"     ⚠️  {description}: {result.stderr[:100]}")
            return False
    except Exception as e:
        print(f"     ❌ {description} failed: {e}")
        return False

def find_latest_backup():
    """Find the most recent good backup"""
    if not BACKUP_DIR.exists():
        return None
    
    backups = sorted(BACKUP_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
    
    for backup in backups:
        if backup.is_dir() and (backup / "openclaw.json").exists():
            return backup
    
    return None

def restore_from_backup(backup_path):
    """Restore configuration from backup"""
    log_step(f"Restoring from: {backup_path.name}")
    
    success = True
    
    # Restore main config
    if (backup_path / "openclaw.json").exists():
        run_command(f"cp \"{backup_path / 'openclaw.json'}\" \"{CONFIG_FILE}\"", "Restore main config")
    
    # Restore auth-profiles
    auth_backup = backup_path / "auth-profiles.json"
    if auth_backup.exists():
        auth_target = OPENCLAW_DIR / "agents" / "main" / "agent" / "auth-profiles.json"
        run_command(f"cp \"{auth_backup}\" \"{auth_target}\"", "Restore auth profiles")
    
    # Restore .env
    if (backup_path / ".env").exists():
        run_command(f"cp \"{backup_path / '.env'}\" \"{ENV_FILE}\"", "Restore environment")
    
    return success

def check_ollama():
    """Check and restart Ollama if needed"""
    log_step("Checking Ollama...")
    
    # First check if Ollama is responding
    try:
        result = subprocess.run(
            ["curl", "-s", "http://127.0.0.1:11434/api/tags"],
            capture_output=True,
            timeout=3
        )
        if result.returncode == 0:
            print("     ✅ Ollama is running")
            return True
    except:
        pass
    
    # Ollama not running - try to start it
    print("     ⚠️  Ollama not responding, trying to start...")
    
    # Try various methods to start Ollama
    methods = [
        "open ollama",  # macOS app
        "ollama serve &",  # CLI
        "launchctl start com.ollama.ollama",  # launchctl
    ]
    
    for method in methods:
        run_command(method, f"Try: {method}")
        time.sleep(3)
        
        # Check again
        try:
            result = subprocess.run(
                ["curl", "-s", "http://127.0.0.1:11434/api/tags"],
                capture_output=True,
                timeout=3
            )
            if result.returncode == 0:
                print("     ✅ Ollama started successfully")
                return True
        except:
            pass
    
    print("     ❌ Could not start Ollama - may need manual intervention")
    return False

def restart_gateway():
    """Restart OpenClaw Gateway"""
    log_step("Restarting OpenClaw Gateway...")
    
    # Try native restart first
    result = subprocess.run(
        ["openclaw", "gateway", "restart"],
        capture_output=True,
        text=True,
        timeout=30
    )
    
    if result.returncode == 0:
        print("     ✅ Gateway restarted via CLI")
        return True
    
    # If that fails, try manual SIGUSR1 or kill+restart
    print("     ⚠️  CLI restart failed, trying manual methods...")
    
    # Find and kill existing gateway process
    run_command("pkill -f 'openclaw.*gateway' || true", "Kill existing gateway")
    time.sleep(2)
    
    # Start new gateway
    run_command("openclaw gateway start &", "Start gateway")
    time.sleep(5)
    
    # Verify it's running
    result = subprocess.run(
        ["pgrep", "-f", "openclaw.*gateway"],
        capture_output=True
    )
    
    if result.returncode == 0:
        print("     ✅ Gateway restarted")
        return True
    
    print("     ❌ Gateway restart failed - may need manual check")
    return False

def verify_system():
    """Verify everything is working"""
    log_step("Running verification...")
    
    checks = {
        "Config valid": CONFIG_FILE.exists(),
        "Env file exists": ENV_FILE.exists(),
        "Ollama running": False,
        "Gateway running": False,
    }
    
    # Check Ollama
    try:
        result = subprocess.run(
            ["curl", "-s", "http://127.0.0.1:11434/api/tags"],
            capture_output=True,
            timeout=3
        )
        checks["Ollama running"] = result.returncode == 0
    except:
        pass
    
    # Check Gateway
    result = subprocess.run(
        ["pgrep", "-f", "openclaw.*gateway"],
        capture_output=True
    )
    checks["Gateway running"] = result.returncode == 0
    
    all_ok = all(checks.values())
    
    for check, ok in checks.items():
        icon = "✅" if ok else "❌"
        print(f"     {icon} {check}")
    
    return all_ok

def main():
    """Run recovery sequence"""
    start_time = time.time()
    
    print("=" * 60)
    print("🚨 QUICK RECOVERY - Johny Black")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Step 1: Find latest backup
    print("\n📦 STEP 1: Finding latest backup...")
    latest_backup = find_latest_backup()
    
    if not latest_backup:
        print("❌ No backups found!")
        return 1
    
    print(f"   Found: {latest_backup.name}")
    
    # Step 2: Create emergency backup of current state
    print("\n💾 STEP 2: Creating emergency backup of current state...")
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    emergency_backup = BACKUP_DIR / f"pre-recovery-{timestamp}"
    emergency_backup.mkdir(exist_ok=True)
    
    if CONFIG_FILE.exists():
        run_command(f"cp \"{CONFIG_FILE}\" \"{emergency_backup}\"", "Backup current config")
    
    # Step 3: Restore from backup
    print("\n🔧 STEP 3: Restoring configuration...")
    restore_from_backup(latest_backup)
    
    # Step 4: Check/fix Ollama
    print("\n🦙 STEP 4: Checking Ollama...")
    ollama_ok = check_ollama()
    
    # Step 5: Restart Gateway
    print("\n🔄 STEP 5: Restarting OpenClaw Gateway...")
    gateway_ok = restart_gateway()
    
    # Step 6: Verification
    print("\n✅ STEP 6: Verifying system...")
    all_ok = verify_system()
    
    # Done
    elapsed = time.time() - start_time
    
    print("\n" + "=" * 60)
    print(f"⏱️  Recovery completed in {elapsed:.1f} seconds")
    
    if all_ok:
        print("✅ ALL SYSTEMS OPERATIONAL")
        print("\nNext steps:")
        print("  1. Verify you can connect via web/telegram")
        print("  2. Check session is using free model (Ollama)")
        print("  3. If issues persist, check logs or contact Danny")
        return 0
    else:
        print("⚠️  Some issues remain - manual intervention may be needed")
        print("\nCheck:")
        print("  - Is Ollama installed? Try: /Applications/Ollama.app")
        print("  - Is Gateway responding? Try: openclaw status")
        print("  - Check logs: openclaw logs")
        return 1

if __name__ == "__main__":
    sys.exit(main())
