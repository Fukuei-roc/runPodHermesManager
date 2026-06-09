"""本檔案用途：封裝 RunPod REST API 的 requests 呼叫與錯誤輸出。"""

import requests

from settings import requestTimeoutSeconds, requireRunpodApiKey


class RunpodRestApiError(Exception):
    """RunPod REST API 呼叫失敗時使用的例外。"""


def buildRestHeaders():
    """建立 RunPod REST API 請求標頭。"""
    apiKey = requireRunpodApiKey()
    return {
        "Authorization": f"Bearer {apiKey}",
        "Content-Type": "application/json",
    }


def executeRestRequest(method, url, payload=None):
    """送出 RunPod REST API 請求，失敗時完整印出狀態碼與回應內容。"""
    try:
        response = requests.request(
            method,
            url,
            headers=buildRestHeaders(),
            json=payload,
            timeout=requestTimeoutSeconds,
        )
    except requests.RequestException as error:
        raise RunpodRestApiError(f"RunPod REST API 網路請求失敗：{error}") from error

    if response.status_code < 200 or response.status_code >= 300:
        print("\nRunPod REST API 呼叫失敗")
        print(f"HTTP 狀態碼：{response.status_code}")
        print(f"API 回應內容：{response.text}")
        raise RunpodRestApiError("RunPod REST API 呼叫失敗，請查看上方狀態碼與回應內容。")

    if not response.text.strip():
        return {}

    try:
        return response.json()
    except ValueError as error:
        print("\nRunPod REST API 回傳解析失敗")
        print(f"HTTP 狀態碼：{response.status_code}")
        print(f"API 回應內容：{response.text}")
        raise RunpodRestApiError("RunPod REST API 回傳內容不是有效 JSON。") from error
