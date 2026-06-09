"""本檔案用途：查詢並顯示 RunPod Pod 詳細資訊與 SSH 連線提示。"""

import json
import re
import shutil
import subprocess

from settings import debugApiResponse, logsDir, runpodRestPodsUrl
from runpod.apiClient import RunpodApiError, executeGraphqlRaw
from runpod.restClient import executeRestRequest


sshKeyPathForPowerShell = "$env:USERPROFILE\\.ssh\\id_ed25519"
sshKeyPathForLinux = "~/.ssh/id_ed25519"
directIpSshUser = "root"


def normalizePodResponse(responseData):
    """整理不同 API 回傳外層格式，取得 Pod 物件。"""
    if isinstance(responseData, dict):
        for key in ["pod", "data"]:
            value = responseData.get(key)
            if isinstance(value, dict):
                return value
    return responseData


def formatJson(value):
    """將資料格式化為不洩漏 API Key 的 JSON 字串。"""
    return json.dumps(value, ensure_ascii=False, indent=2)


def findNestedValues(value, matchedKeys):
    """遞迴尋找指定欄位名稱的值。"""
    foundValues = []
    if isinstance(value, dict):
        for key, childValue in value.items():
            if key in matchedKeys and childValue:
                foundValues.append(childValue)
            foundValues.extend(findNestedValues(childValue, matchedKeys))
    elif isinstance(value, list):
        for childValue in value:
            foundValues.extend(findNestedValues(childValue, matchedKeys))
    return foundValues


def saveDebugApiResponse(podId, responseData):
    """除錯模式啟用時，將 Pod 詳細資訊完整 JSON 儲存到 logs 目錄。"""
    if not debugApiResponse:
        return

    logsDir.mkdir(parents=True, exist_ok=True)
    debugFilePath = logsDir / f"podDetail_{podId}.json"
    debugFilePath.write_text(formatJson(responseData), encoding="utf-8")
    print(f"已將完整 API 回傳 JSON 儲存到：{debugFilePath}")


def saveDebugGraphqlResponse(podId, responseData):
    """除錯模式啟用時，將 Pod GraphQL 詳細資訊完整 JSON 儲存到 logs 目錄。"""
    if not debugApiResponse:
        return

    logsDir.mkdir(parents=True, exist_ok=True)
    debugFilePath = logsDir / f"podGraphqlDetail_{podId}.json"
    debugFilePath.write_text(formatJson(responseData), encoding="utf-8")
    print(f"已將完整 GraphQL 回傳 JSON 儲存到：{debugFilePath}")


def mergePodDetails(restPod, graphqlPod):
    """合併 REST 與 GraphQL Pod 詳細資訊，GraphQL 欄位優先補足缺漏資料。"""
    mergedPod = dict(restPod or {})
    for key, value in (graphqlPod or {}).items():
        if value is not None:
            mergedPod[key] = value

    restMachine = (restPod or {}).get("machine") if isinstance(restPod, dict) else None
    graphqlMachine = (graphqlPod or {}).get("machine") if isinstance(graphqlPod, dict) else None
    if isinstance(restMachine, dict) or isinstance(graphqlMachine, dict):
        mergedMachine = {}
        if isinstance(restMachine, dict):
            mergedMachine.update(restMachine)
        if isinstance(graphqlMachine, dict):
            mergedMachine.update(graphqlMachine)
        mergedPod["machine"] = mergedMachine
    return mergedPod


def queryPodGraphqlDetail(podId):
    """透過 RunPod GraphQL 查詢 Pod 詳細資訊，目標取得 machine.podHostId。"""
    query = """
    query GetPodGraphqlDetail($input: PodFilter) {
      pod(input: $input) {
        id
        name
        desiredStatus
        imageName
        costPerHr
        adjustedCostPerHr
        machineId
        machine {
          id
          podHostId
          secureCloud
          runpodIp
        }
        runtime {
          ports {
            ip
            isIpPublic
            privatePort
            publicPort
            type
          }
        }
      }
    }
    """
    responseData = executeGraphqlRaw(query, {"input": {"podId": podId}}, raiseOnErrors=False)
    saveDebugGraphqlResponse(podId, responseData)
    if responseData.get("errors"):
        errorMessages = []
        for item in responseData["errors"]:
            errorMessages.append(item.get("message", str(item)))
        raise RunpodApiError("RunPod API 回傳錯誤：" + "；".join(errorMessages))
    return (responseData.get("data") or {}).get("pod") or {}


def getPodHostId(podId):
    """查詢指定 Pod 的 podHostId。"""
    graphqlPod = queryPodGraphqlDetail(podId)
    machine = graphqlPod.get("machine") or {}
    return machine.get("podHostId")


def resolveSshUser(podId, podHostId):
    """依 podHostId 完整或短形式判斷 RunPod SSH Gateway 使用者名稱。"""
    if not podId or not podHostId:
        return None

    cleanedPodHostId = str(podHostId).strip()
    if cleanedPodHostId.startswith(f"{podId}-"):
        return cleanedPodHostId
    return f"{podId}-{cleanedPodHostId}"


def buildRunpodSshCommand(podId, podHostId):
    """建立 RunPod SSH Gateway 指令。"""
    sshUser = resolveSshUser(podId, podHostId)
    if not sshUser:
        return None
    sshUserHost = f"{sshUser}@ssh.runpod.io"
    return {
        "sshUser": sshUser,
        "powerShell": f"ssh {sshUserHost} -i {sshKeyPathForPowerShell}",
        "linux": f"ssh {sshUserHost} -i {sshKeyPathForLinux}",
    }


def getSshCommandFromRunpodctl(podId):
    """從本機 runpodctl ssh info 輸出解析 SSH 指令。"""
    if not podId:
        return None

    if not shutil.which("runpodctl"):
        return None

    try:
        result = subprocess.run(
            ["runpodctl", "ssh", "info", podId],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        print(f"runpodctl 查詢失敗：{error}")
        return None

    outputText = (result.stdout or "") + "\n" + (result.stderr or "")
    if result.returncode != 0:
        print("runpodctl ssh info 執行失敗。")
        print(f"runpodctl 回傳內容：{outputText.strip()}")
        return None

    for line in outputText.splitlines():
        cleanedLine = line.strip()
        if cleanedLine.startswith("ssh ") and "ssh.runpod.io" in cleanedLine:
            return normalizeSshCommandForPowerShell(cleanedLine)
    return None


def getPortMappingForSsh(pod):
    """取得容器 22/tcp 對外映射 port。"""
    portMappings = pod.get("portMappings") or {}
    if isinstance(portMappings, dict):
        for privatePort in ["22", 22]:
            publicPort = portMappings.get(privatePort)
            if publicPort:
                return publicPort, 22
    return None, 22


def getRuntimeSshPort(runtime):
    """從 runtime 資訊取得 SSH 對外 port。"""
    if isinstance(runtime, dict):
        runtimePorts = runtime.get("ports") or []
        if isinstance(runtimePorts, list):
            for portInfo in runtimePorts:
                if not isinstance(portInfo, dict):
                    continue
                privatePort = portInfo.get("privatePort")
                portType = str(portInfo.get("type") or "").lower()
                if str(privatePort) == "22" and (not portType or portType == "tcp"):
                    return portInfo.get("publicPort"), privatePort
    return None, None


def normalizeSshCommandForPowerShell(sshCommand):
    """將 API 回傳 SSH 指令中的 Linux key 路徑轉為 PowerShell 友善格式。"""
    return re.sub(
        r"(?<!\S)~/.ssh/id_ed25519(?!\S)",
        lambda match: sshKeyPathForPowerShell,
        sshCommand,
    )


def convertApiSshValueToCommand(sshValue):
    """將 API 回傳的 SSH Gateway 值轉為 PowerShell 可用指令。"""
    if not isinstance(sshValue, str):
        return None

    cleanedValue = sshValue.strip()
    if "ssh.runpod.io" not in cleanedValue:
        return None

    if cleanedValue.startswith("ssh "):
        return normalizeSshCommandForPowerShell(cleanedValue)

    urlMatch = re.search(r"ssh://([^/\s]+@ssh\.runpod\.io)", cleanedValue)
    if urlMatch:
        return f"ssh {urlMatch.group(1)} -i {sshKeyPathForPowerShell}"

    userHostMatch = re.fullmatch(r"([^@\s]+@ssh\.runpod\.io)", cleanedValue)
    if userHostMatch:
        return f"ssh {userHostMatch.group(1)} -i {sshKeyPathForPowerShell}"

    return None


def findOfficialSshCommands(pod):
    """尋找 API 直接回傳的完整 SSH Gateway 指令。"""
    commandKeys = {"sshCommand", "sshCmd", "sshConnectCommand", "sshUrl"}
    commands = []
    sshValuesFromApi = findNestedValues(pod, commandKeys)
    for sshValue in sshValuesFromApi:
        sshCommand = convertApiSshValueToCommand(sshValue)
        if sshCommand and sshCommand not in commands:
            commands.append(sshCommand)
    return commands


def buildDirectIpSshCommand(pod):
    """建立可能可用的 Direct IP SSH 指令，不用於 SSH Gateway。"""
    publicPort, privatePort = getPortMappingForSsh(pod)
    publicIp = pod.get("publicIp")
    runtime = pod.get("runtime") or {}

    runtimePublicPort, runtimePrivatePort = getRuntimeSshPort(runtime)
    if not publicPort and runtimePublicPort:
        publicPort = runtimePublicPort
    if runtimePrivatePort:
        privatePort = runtimePrivatePort

    if publicIp and publicPort:
        return (
            f"ssh {directIpSshUser}@{publicIp} -p {publicPort} -i {sshKeyPathForPowerShell}",
            publicPort,
            privatePort,
        )
    return None, publicPort, privatePort


def getSshRelatedHintFields(pod):
    """整理使用者指定要觀察的 SSH 相關欄位。"""
    hintKeys = [
        "sshCommand",
        "sshUrl",
        "machineId",
        "userId",
        "ownerId",
        "secureCloud",
        "runtime",
        "desiredStatus",
        "machine",
        "env",
        "podHostId",
    ]
    return {key: pod.get(key) for key in hintKeys if pod.get(key) is not None}


def getSshRelatedHintFieldNames(pod):
    """列出 API 回傳中可供判斷 SSH 的欄位名稱。"""
    return list(getSshRelatedHintFields(pod).keys())


def printSshInfo(pod):
    """顯示 SSH 相關資訊與 PowerShell 指令。"""
    officialSshCommands = findOfficialSshCommands(pod)
    podId = pod.get("id")
    machine = pod.get("machine") or {}
    podHostId = pod.get("podHostId") or machine.get("podHostId")
    generatedSshCommands = buildRunpodSshCommand(podId, podHostId)
    directIpCommand, publicPort, privatePort = buildDirectIpSshCommand(pod)

    print("\nSSH 連線提示")
    if privatePort:
        print(f"容器內部 SSH Port：{privatePort}")
    if publicPort:
        print(f"對外 SSH Port：{publicPort}")
    if pod.get("publicIp"):
        print(f"Public IP：{pod.get('publicIp')}")

    if generatedSshCommands:
        print(f"sshUser：{generatedSshCommands['sshUser']}")
        print("SSH Gateway 指令：")
        print(generatedSshCommands["powerShell"])
        print("Linux / Git Bash 格式：")
        print(generatedSshCommands["linux"])
    elif officialSshCommands:
        print("RunPod 官方 SSH Gateway 指令：")
        for command in officialSshCommands:
            print(command)
    else:
        runpodctlCommand = getSshCommandFromRunpodctl(pod.get("id"))
        if runpodctlCommand:
            print("runpodctl 取得的 SSH Gateway 指令：")
            print(runpodctlCommand)
        else:
            print(
                "目前 API 與 runpodctl 都無法取得 RunPod SSH Gateway 使用者名稱，"
                "請到 RunPod 網頁 Pod 頁面複製 SSH 指令。"
            )

    if directIpCommand:
        print("Direct IP SSH，可能需要容器內 sshd 正常啟動，不保證可用：")
        print(directIpCommand)


def printPodDetails(pod):
    """顯示 Pod 詳細資訊。"""
    print("\nPod 詳細資訊")
    print(f"Pod ID：{pod.get('id', '無資料')}")
    print(f"名稱：{pod.get('name', '無資料')}")
    print(f"狀態：{pod.get('desiredStatus') or pod.get('status') or '無資料'}")
    print(f"imageName：{pod.get('imageName') or pod.get('image') or '無資料'}")
    print(f"每小時費用：{pod.get('costPerHr') or pod.get('adjustedCostPerHr') or '無資料'}")
    print(f"machineId：{pod.get('machineId', '無資料')}")
    machine = pod.get("machine") or {}
    podHostId = pod.get("podHostId") or machine.get("podHostId")
    sshUser = resolveSshUser(pod.get("id"), podHostId)
    print(f"podId：{pod.get('id', '無資料')}")
    print(f"podHostId：{podHostId or '無資料'}")
    print(f"sshUser：{sshUser or '無資料'}")
    print(f"ports：{formatJson(pod.get('ports') or [])}")
    print(f"portMappings：{formatJson(pod.get('portMappings') or {})}")
    print(f"runtime 資訊：{formatJson(pod.get('runtime') or {})}")
    print(f"SSH 判斷欄位名稱：{', '.join(getSshRelatedHintFieldNames(pod)) or '無資料'}")
    printSshInfo(pod)


def getSshRawInfo(pod):
    """整理可能與 SSH 有關的原始欄位。"""
    sshKeys = [
        "publicIp",
        "portMappings",
        "ports",
        "runtime",
        "sshOverExpose",
        "tcpPorts",
        "httpPorts",
        "sshCommand",
        "sshUrl",
        "machineId",
        "userId",
        "ownerId",
        "secureCloud",
        "desiredStatus",
        "machine",
        "env",
        "podHostId",
    ]
    return {key: pod.get(key) for key in sshKeys if pod.get(key)}


def getPodDetails(podId, shouldPrint=True):
    """透過 RunPod REST API 與 GraphQL 查詢指定 Pod 詳細資訊。"""
    responseData = executeRestRequest("GET", f"{runpodRestPodsUrl}/{podId}")
    saveDebugApiResponse(podId, responseData)
    restPod = normalizePodResponse(responseData)

    graphqlPod = {}
    try:
        graphqlPod = queryPodGraphqlDetail(podId)
        machine = graphqlPod.get("machine") or {}
        podHostId = machine.get("podHostId")
        if podHostId:
            graphqlPod["podHostId"] = podHostId
    except RunpodApiError as error:
        print(f"GraphQL Pod 詳細資訊查詢失敗：{error}")

    pod = mergePodDetails(restPod, graphqlPod)
    if shouldPrint:
        printPodDetails(pod)
    return pod
