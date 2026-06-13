import os
import re
import json
from google import genai
from dotenv import load_dotenv

load_dotenv()


def analyze_metrics(metrics: dict) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return get_mock_analysis(metrics)

    try:
        client = genai.Client(api_key=api_key)

        cpu = metrics.get("cpu", {})
        memory = metrics.get("memory", {})
        disk = metrics.get("disk", {})
        alerts = metrics.get("alerts", [])
        system = metrics.get("system", {})

        prompt = f"""You are a DevOps expert analyzing server health metrics.
System: {system.get('os', 'Unknown')}
Uptime: {system.get('uptime', 'Unknown')}
CPU Usage: {cpu.get('percent', 0)}% ({cpu.get('count', 0)} cores)
Memory Usage: {memory.get('percent', 0)}% ({memory.get('used', 0)}GB / {memory.get('total', 0)}GB)
Disk Usage: {disk.get('disks', [{}])[0].get('percent', 0) if disk.get('disks') else 0}%
Active Alerts: {len(alerts)}
{chr(10).join([f"- {a['level'].upper()}: {a['message']}" for a in alerts]) if alerts else "None"}

Respond ONLY with a JSON object, no markdown, no backticks, no extra text:
{{"health_score": <number 0-100>, "overall_health": "<one sentence>", "top_concern": "<one sentence>", "recommendation": "<one to two sentences>", "prediction": "<one sentence>"}}"""

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )

        response_text = response.text.strip()

        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            analysis = json.loads(json_match.group())
        else:
            analysis = {
                "health_score": 85,
                "overall_health": response_text[:100],
                "top_concern": "See full analysis",
                "recommendation": response_text,
                "prediction": "Monitor closely"
            }

        return {
            "success": True,
            "analysis": analysis,
            "powered_by": "Google Gemini AI"
        }

    except Exception as e:
        print(f"Gemini error: {e}")
        return get_mock_analysis(metrics)


def get_mock_analysis(metrics: dict) -> dict:
    cpu = metrics.get("cpu", {}).get("percent", 0)
    mem = metrics.get("memory", {}).get("percent", 0)
    alerts = metrics.get("alerts", [])

    if cpu > 80 or mem > 80:
        health_score = 60
        overall = "System is under high load and needs attention"
        concern = f"High resource usage detected (CPU: {cpu}%, Memory: {mem}%)"
        recommendation = "Consider closing unnecessary processes or scaling up resources"
        prediction = "Performance degradation likely if load continues"
    elif alerts:
        health_score = 75
        overall = "System is functional but has some warnings"
        concern = alerts[0]["message"] if alerts else "Minor issues detected"
        recommendation = "Address warnings before they become critical"
        prediction = "System should remain stable with minor optimizations"
    else:
        health_score = 95
        overall = "System is healthy and running optimally"
        concern = "No significant concerns at this time"
        recommendation = "Continue monitoring - all metrics within normal range"
        prediction = "System expected to remain stable"

    return {
        "success": True,
        "analysis": {
            "health_score": health_score,
            "overall_health": overall,
            "top_concern": concern,
            "recommendation": recommendation,
            "prediction": prediction
        },
        "powered_by": "Built-in Analyzer"
    }