"""本檔案用途：列出目前帳戶底下所有 RunPod Pod。"""

from runpod.apiClient import executeGraphql


def listPods():
    """查詢並顯示所有 Pod。"""
    query = """
    query ListPods {
      myself {
        pods {
          id
          name
          desiredStatus
          imageName
          costPerHr
          gpuCount
          vcpuCount
          memoryInGb
          uptimeSeconds
        }
        backgroundPods {
          id
          name
          desiredStatus
          imageName
          costPerHr
          gpuCount
          vcpuCount
          memoryInGb
          uptimeSeconds
        }
      }
    }
    """
    data = executeGraphql(query)
    account = data.get("myself") or {}
    pods = []
    seenPodIds = set()
    for pod in (account.get("pods") or []) + (account.get("backgroundPods") or []):
        podId = pod.get("id")
        if podId not in seenPodIds:
            pods.append(pod)
            seenPodIds.add(podId)

    print("\nPod 清單")
    if not pods:
        print("目前沒有 Pod。")
        return pods

    for pod in pods:
        print(
            f"- ID：{pod.get('id', '無資料')}，"
            f"名稱：{pod.get('name', '無資料')}，"
            f"狀態：{pod.get('desiredStatus', '無資料')}，"
            f"映像檔：{pod.get('imageName', '無資料')}，"
            f"每小時費用：{pod.get('costPerHr', '無資料')}"
        )
    return pods
