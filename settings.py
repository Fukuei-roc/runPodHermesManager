"""本檔案用途：讀取環境設定並提供 RunPod API 基本設定。"""

from pathlib import Path

from dotenv import load_dotenv
import os


baseDir = Path(__file__).resolve().parent
envPath = baseDir / ".env"

load_dotenv(envPath)

runpodApiKey = os.getenv("RUNPOD_API_KEY", "").strip()
runpodGraphqlUrl = "https://api.runpod.io/graphql"
runpodRestPodsUrl = "https://rest.runpod.io/v1/pods"
requestTimeoutSeconds = 30
debugApiResponse = os.getenv("DEBUG_API_RESPONSE", "false").strip().lower() == "true"
logsDir = baseDir / "logs"


def requireRunpodApiKey():
    """確認已設定 RunPod API Key。"""
    if not runpodApiKey:
        raise RuntimeError("找不到 RUNPOD_API_KEY，請先在 .env 中設定。")
    return runpodApiKey
