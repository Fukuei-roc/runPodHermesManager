"""本檔案用途：查詢 RunPod 帳戶資訊與 GPU 清單。"""

from runpod.apiClient import executeGraphql


def getAccountInfo():
    """查詢並顯示帳戶資訊。"""
    query = """
    query GetAccountInfo {
      myself {
        id
        email
        currentSpendPerHr
        spendLimit
        clientBalance
        minBalance
      }
    }
    """
    data = executeGraphql(query)
    account = data.get("myself") or {}

    print("\n帳戶資訊")
    print(f"帳戶 ID：{account.get('id', '無資料')}")
    print(f"電子郵件：{account.get('email', '無資料')}")
    print(f"目前每小時花費：{account.get('currentSpendPerHr', '無資料')}")
    print(f"花費上限：{account.get('spendLimit', '無資料')}")
    print(f"帳戶餘額：{account.get('clientBalance', '無資料')}")
    print(f"最低餘額：{account.get('minBalance', '無資料')}")
    return account


def getGpuTypes():
    """查詢並顯示 GPU 清單。"""
    query = """
    query GetGpuTypes {
      gpuTypes {
        id
        displayName
        memoryInGb
        securePrice
        communityPrice
        secureSpotPrice
        communitySpotPrice
      }
    }
    """
    data = executeGraphql(query)
    gpuTypes = data.get("gpuTypes") or []

    print("\nGPU 清單")
    if not gpuTypes:
        print("查無 GPU 資料。")
        return gpuTypes

    for gpuType in gpuTypes:
        print(
            f"- {gpuType.get('displayName', '未命名')} "
            f"(ID：{gpuType.get('id', '無資料')}，"
            f"記憶體：{gpuType.get('memoryInGb', '無資料')} GB，"
            f"Secure：{gpuType.get('securePrice', '無資料')}，"
            f"Community：{gpuType.get('communityPrice', '無資料')})"
        )
    return gpuTypes
