#!/usr/bin/env python3
"""Test Claude API with simple message"""

import anthropic
import os
from dotenv import load_dotenv

load_dotenv()

def test_claude_simple():
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        print("❌ No Claude API key found")
        return False

    try:
        client = anthropic.Anthropic(api_key=api_key)

        message = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=300,
            messages=[{
                "role": "user",
                "content": "Hello, can you help me find restaurants?"
            }]
        )

        print(f"✅ Claude response: {message.content[0].text}")
        return True

    except Exception as e:
        print(f"❌ Claude API Error: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Simple Claude API Call")
    print("=" * 40)
    success = test_claude_simple()
    print("=" * 40)
    if success:
        print("🎉 Claude API working!")
    else:
        print("💥 Claude API failed")