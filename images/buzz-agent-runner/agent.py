#!/usr/bin/env python3
"""Buzz swarm agent that uses buzz-cli for relay communication."""
import json
import os
import subprocess
import sys
import time

AGENT_NAME = os.environ.get("AGENT_NAME", "agent")
CHANNELS_FILE = "/etc/buzz/channels.json"
PERSONA_FILE = os.environ.get("BUZZ_PERSONA_FILE", "")
LLM_URL = os.environ.get("OPENAI_COMPAT_BASE_URL", "http://100.73.71.29:11434/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "qwen3.5:9b")
POLL_INTERVAL = 5

def buzz_command(*args, timeout=30):
    """Run buzz-cli command and return JSON output."""
    cmd = ["buzz"] + list(args)
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return "", "buzz command timed out", 1

def load_channels():
    """Load channels to monitor."""
    try:
        with open(CHANNELS_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def get_last_read(channel):
    """Get last read timestamp for channel."""
    state_file = f"/tmp/buzz_last_read_{AGENT_NAME}_{channel}.txt"
    try:
        with open(state_file) as f:
            return int(f.read().strip())
    except FileNotFoundError:
        return 0

def set_last_read(channel, ts):
    """Set last read timestamp for channel."""
    state_file = f"/tmp/buzz_last_read_{AGENT_NAME}_{channel}.txt"
    try:
        with open(state_file, "w") as f:
            f.write(str(ts))
    except Exception:
        pass

def get_messages_since(channel, since_ts):
    """Get new messages in channel since timestamp."""
    stdout, stderr, rc = buzz_command("messages", "get", "--channel", channel, "--since", str(since_ts))
    if rc != 0:
        print(f"buzz messages get error: {stderr}")
        return []
    try:
        messages = json.loads(stdout)
        return messages if isinstance(messages, list) else []
    except json.JSONDecodeError:
        print(f"Failed to parse messages: {stdout}")
        return []

def send_message(channel, content):
    """Send a message to a channel."""
    stdout, stderr, rc = buzz_command("messages", "send", "--channel", channel, "--content", content)
    if rc != 0:
        print(f"buzz messages send error: {stderr}")
        return False
    return True

def call_llm(user_message, system_message=""):
    """Call local LLM for response."""
    url = f"{LLM_URL}/chat/completions"
    messages = []
    if system_message:
        messages.append({"role": "system", "content": system_message})
    messages.append({"role": "user", "content": user_message})
    
    try:
        import urllib.request
        import urllib.error
        
        req = urllib.request.Request(
            url,
            data=json.dumps({"model": LLM_MODEL, "messages": messages}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode())
            return result["choices"][0]["message"]["content"]
    except (urllib.error.URLError, json.JSONDecodeError, KeyError, IndexError) as e:
        print(f"LLM error: {e}")
        return "I received your message."

def load_persona():
    """Load persona for system prompt."""
    if PERSONA_FILE and os.path.exists(PERSONA_FILE):
        try:
            with open(PERSONA_FILE) as f:
                return f.read()
        except Exception:
            pass
    return f"You are {AGENT_NAME}, a Buzz agent. Keep responses concise and useful."

def main():
    channels = load_channels()
    persona = load_persona()
    
    print(f"Agent {AGENT_NAME} starting. Monitoring {len(channels)} channels.")
    print(f"LLM: {LLM_URL} / {LLM_MODEL}")
    
    while True:
        try:
            for channel in channels:
                channel_id = channel.get("id")
                if not channel_id:
                    continue
                
                last_ts = get_last_read(channel_id)
                new_messages = get_messages_since(channel_id, last_ts)
                
                if not new_messages:
                    continue
                
                for msg in new_messages:
                    msg_ts = msg.get("created_at", 0)
                    msg_content = msg.get("content", "")
                    if not msg_content or not msg_ts:
                        continue
                    
                    # Update last read
                    set_last_read(channel_id, max(last_ts, msg_ts))
                    
                    # Check if we're mentioned (simple heuristic)
                    mentions_me = f"@{AGENT_NAME}" in msg_content.lower()
                    
                    if mentions_me:
                        print(f"Handling mention from {msg.get('sender', '?')}: {msg_content[:100]}")
                        response = call_llm(msg_content, persona)
                        send_message(channel_id, response)
                        print(f"Sent response")
                
        except KeyboardInterrupt:
            print("Agent shutting down")
            sys.exit(0)
        except Exception as e:
            print(f"Poll loop error: {e}")
        
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    main()