"""本檔案用途：封裝 RunPod 官方 GraphQL API 的 requests 呼叫。"""

import requests

from settings import requestTimeoutSeconds, requireRunpodApiKey, runpodGraphqlUrl


class RunpodApiError(Exception):
    """RunPod API 呼叫失敗時使用的例外。"""


def executeGraphql(query, variables=None):
    """送出 GraphQL 查詢或 mutation，並回傳 data 欄位。"""
    result = executeGraphqlRaw(query, variables)
    return result.get("data", {})


def executeGraphqlRaw(query, variables=None, raiseOnErrors=True):
    """送出 GraphQL 查詢或 mutation，並回傳完整 JSON 結果。"""
    apiKey = requireRunpodApiKey()
    headers = {
        "Authorization": f"Bearer {apiKey}",
        "Content-Type": "application/json",
    }
    payload = {
        "query": query,
        "variables": variables or {},
    }

    try:
        response = requests.post(
            runpodGraphqlUrl,
            headers=headers,
            json=payload,
            timeout=requestTimeoutSeconds,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        raise RunpodApiError(f"RunPod API 網路請求失敗：{error}") from error

    try:
        result = response.json()
    except ValueError as error:
        raise RunpodApiError("RunPod API 回傳內容不是有效 JSON。") from error

    if raiseOnErrors and result.get("errors"):
        errorMessages = []
        for item in result["errors"]:
            errorMessages.append(item.get("message", str(item)))
        raise RunpodApiError("RunPod API 回傳錯誤：" + "；".join(errorMessages))

    return result
