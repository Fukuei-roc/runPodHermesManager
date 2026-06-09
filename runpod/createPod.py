"""本檔案用途：建立 RunPod 最便宜 CPU Pod 並顯示 Pod ID 與狀態。"""

import time

from settings import runpodRestPodsUrl
from runpod.podDetails import getPodDetails, normalizePodResponse, printSshInfo
from runpod.restClient import executeRestRequest


def buildCheapestCpuPodPayload():
    """建立最便宜 CPU Pod 的 REST API payload。"""
    return {
        "name": "test-cheapest-cpu-pod",
        "cloudType": "COMMUNITY",
        "computeType": "CPU",
        "cpuFlavorIds": ["cpu3c"],
        "cpuFlavorPriority": "availability",
        "imageName": "ubuntu:22.04",
        "dockerStartCmd": ["sleep", "infinity"],
        "containerDiskInGb": 10,
        "volumeInGb": 10,
        "volumeMountPath": "/workspace",
        "ports": ["22/tcp"],
    }


def createCheapestCpuPod():
    """使用 RunPod REST API 建立最便宜 CPU Pod。"""
    responseData = executeRestRequest("POST", runpodRestPodsUrl, buildCheapestCpuPodPayload())
    pod = normalizePodResponse(responseData)

    print("\nCPU Pod 建立結果")
    print(f"Pod ID：{pod.get('id', '無資料')}")
    print(f"Pod 名稱：{pod.get('name', '無資料')}")
    print(f"Pod 狀態：{pod.get('desiredStatus') or pod.get('status') or '無資料'}")
    printSshInfo(pod)

    podId = pod.get("id")
    if podId:
        print("\n等待 8 秒後自動查詢 Pod 詳細資訊...")
        time.sleep(8)
        pod = getPodDetails(podId)

    return pod
