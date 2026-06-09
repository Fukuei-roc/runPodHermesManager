"""本檔案用途：停止指定 RunPod Pod。"""

from runpod.apiClient import executeGraphql


def stopPod(podId):
    """停止指定 Pod 並顯示結果。"""
    confirmText = input(f"確定要停止 Pod {podId} 嗎？輸入 yes 才會停止：").strip()
    if confirmText != "yes":
        print("已取消停止 Pod。")
        return None

    query = """
    mutation StopPod($input: PodStopInput!) {
      podStop(input: $input) {
        id
        name
        desiredStatus
      }
    }
    """
    variables = {"input": {"podId": podId}}
    data = executeGraphql(query, variables)
    pod = data.get("podStop") or {}

    print("\n停止 Pod 結果")
    print(f"Pod ID：{pod.get('id', podId)}")
    print(f"Pod 狀態：{pod.get('desiredStatus', '無資料')}")
    return pod
