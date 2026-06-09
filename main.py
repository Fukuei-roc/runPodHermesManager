"""本檔案用途：提供命令列選單，執行 RunPod 帳戶與 Pod 管理功能。"""

from runpod.createPod import createCheapestCpuPod
from runpod.deletePod import deletePod
from runpod.getAccountInfo import getAccountInfo, getGpuTypes
from runpod.listPods import listPods
from runpod.podDetails import getPodDetails
from runpod.stopPod import stopPod


def showMenu():
    """顯示主選單。"""
    print("\nRunPod Hermes Manager")
    print("1. 查詢帳戶資訊")
    print("2. 查詢 GPU 清單")
    print("3. 建立最便宜 CPU Pod")
    print("4. 列出 Pod")
    print("5. 停止 Pod")
    print("6. 刪除 Pod")
    print("7. 查詢 Pod 詳細資訊")
    print("8. 離開")


def promptPodId(actionName):
    """要求使用者輸入 Pod ID。"""
    podId = input(f"請輸入要{actionName}的 Pod ID：").strip()
    if not podId:
        print("Pod ID 不可空白。")
        return None
    return podId


def runMenu():
    """執行互動式選單。"""
    while True:
        showMenu()
        choice = input("請選擇功能：").strip()

        try:
            if choice == "1":
                getAccountInfo()
            elif choice == "2":
                getGpuTypes()
            elif choice == "3":
                createCheapestCpuPod()
            elif choice == "4":
                listPods()
            elif choice == "5":
                podId = promptPodId("停止")
                if podId:
                    stopPod(podId)
            elif choice == "6":
                podId = promptPodId("刪除")
                if podId:
                    deletePod(podId)
            elif choice == "7":
                podId = promptPodId("查詢")
                if podId:
                    getPodDetails(podId)
            elif choice == "8":
                print("已離開程式。")
                break
            else:
                print("無效選項，請重新輸入。")
        except Exception as error:
            print(f"執行失敗：{error}")


if __name__ == "__main__":
    runMenu()
