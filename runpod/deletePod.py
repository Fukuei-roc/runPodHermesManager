"""本檔案用途：刪除指定 RunPod Pod。"""

from runpod.apiClient import executeGraphql


def deletePod(podId):
    """刪除指定 Pod 並顯示結果。"""
    confirmText = input(f"確定要刪除 Pod {podId} 嗎？輸入 yes 才會刪除：").strip()
    if confirmText != "yes":
        print("已取消刪除 Pod。")
        return None

    query = """
    mutation DeletePod($input: PodTerminateInput!) {
      podTerminate(input: $input)
    }
    """
    variables = {"input": {"podId": podId}}
    data = executeGraphql(query, variables)

    print("\n刪除 Pod 結果")
    print(f"Pod ID：{podId}")
    print("Pod 已送出刪除請求。")
    return data.get("podTerminate")
