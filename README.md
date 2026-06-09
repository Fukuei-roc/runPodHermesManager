本檔案用途：說明 RunPod Hermes Manager 的安裝、設定與執行方式。

# RunPod Hermes Manager

本專案用途：使用 Python requests 直接呼叫 RunPod 官方 GraphQL API 與 REST API，管理基本 Pod 操作。

## Windows 建立虛擬環境

```powershell
python -m venv .venv
```

## 啟動虛擬環境

```powershell
.\.venv\Scripts\Activate.ps1
```

## 安裝套件

```powershell
pip install -r requirements.txt
```

## 建立 .env

```powershell
Copy-Item .env.example .env
```

請編輯 `.env`，填入你的 RunPod API Key：

```env
RUNPOD_API_KEY=請填入你的RunPodApiKey
DEBUG_API_RESPONSE=false
```

## 執行 main.py

```powershell
python main.py
```

## 功能

1. 查詢帳戶資訊
2. 查詢 GPU 清單
3. 建立最便宜 CPU Pod
4. 列出 Pod
5. 停止 Pod
6. 刪除 Pod
7. 查詢 Pod 詳細資訊
8. 離開

## SSH Key 建立

在 Windows PowerShell 建立 ed25519 SSH key：

```powershell
ssh-keygen -t ed25519 -f $env:USERPROFILE\.ssh\id_ed25519 -C "your_email@example.com"
```

Public Key 位置：

```powershell
$env:USERPROFILE\.ssh\id_ed25519.pub
```

## 到 RunPod Console 加入 SSH Public Key

1. 開啟 RunPod Console。
2. 進入帳戶設定或 SSH Keys 頁面。
3. 新增 SSH Public Key。
4. 將 `$env:USERPROFILE\.ssh\id_ed25519.pub` 的內容貼上並儲存。

不要把 private key 或 `RUNPOD_API_KEY` 貼到任何公開位置。

## PowerShell SSH 連線

建立 CPU Pod 後，程式會等待 8 秒並自動查詢 Pod 詳細資訊。如果 API 已回傳完整 SSH 指令，程式會直接顯示，不會自行改寫使用者名稱。

RunPod 網頁 SSH Gateway 格式通常如下：

```powershell
ssh <podId>-<podHostId>@ssh.runpod.io -i ~/.ssh/id_ed25519
```

Windows PowerShell 可改用 Windows key 路徑：

```powershell
ssh <podId>-<podHostId>@ssh.runpod.io -i $env:USERPROFILE\.ssh\id_ed25519
```

`<podHostId>` 不是 `portMappings`，不能用 22/tcp 對外 port 推出。本專案會優先透過 RunPod GraphQL 查詢 `machine.podHostId`，組出與 RunPod 網頁相同格式的 SSH Gateway 指令。

RunPod API 回傳的 `podHostId` 可能是兩種形式：

- 完整形式：`<podId>-<hostId>`
- 短形式：`<hostId>`

程式會自動判斷。如果 `podHostId` 已經以 `<podId>-` 開頭，會直接使用；如果只有短形式，才會組成 `<podId>-<podHostId>`，避免重複加上 `podId`。

若 GraphQL 無法取得，且本機已安裝 `runpodctl`，程式會嘗試執行：

```powershell
runpodctl ssh info <podId>
```

若仍無法取得完整 SSH Gateway 指令，請到 RunPod Console 的 Pod 頁面複製。

不要使用下列格式連 RunPod SSH Gateway：

```powershell
ssh root@ssh.runpod.io -p <port>
```

這不是 RunPod SSH Gateway 的正確格式，`ssh.runpod.io` 使用的是 `<podId>-<識別碼>@ssh.runpod.io` 這種 Gateway 使用者名稱。

RunPod SSH Gateway 和 Direct IP SSH 是不同連線方式。SSH Gateway 透過 `ssh.runpod.io` 與 `<podId>-<podHostId>` 連線；Direct IP SSH 則直接連到 Pod 的 Public IP 與對外 port。

如果 API 回傳 Public IP 與 22/tcp port mapping，程式會額外顯示 Direct IP SSH 指令，但會標示為「Direct IP SSH，可能需要容器內 sshd 正常啟動，不保證可用」：

```powershell
ssh root@<publicIp> -p <publicPort> -i $env:USERPROFILE\.ssh\id_ed25519
```

如果 Direct IP SSH 出現 `connection refused`，通常代表容器內 `sshd` 沒有啟動；這不等於 RunPod SSH Gateway 不能用，請優先嘗試 SSH Gateway 指令。

如果暫時沒有看到 runtime、portMappings 或 SSH 資訊，代表 Pod 仍在初始化，請稍後使用選單 `7. 查詢 Pod 詳細資訊` 再查一次。

## Pod 詳細資訊除錯

如果需要檢查 RunPod REST API 與 GraphQL 實際回傳欄位，可在 `.env` 啟用：

```env
DEBUG_API_RESPONSE=true
```

查詢 Pod 詳細資訊時，程式會將完整 JSON 儲存到：

```text
logs/podDetail_<podId>.json
logs/podGraphqlDetail_<podId>.json
```

終端機不會直接印出完整 API JSON，避免輸出過長。

## Container is not running

如果 SSH Gateway 可以連上，但出現：

```text
Error response from daemon: Container ... is not running
```

通常代表 container 啟動後沒有常駐程序而自動結束。本專案建立 CPU Pod 時已在 REST API payload 中設定：

```json
"dockerStartCmd": ["sleep", "infinity"]
```

這個設定會覆寫 Docker image 的啟動 CMD，讓 `ubuntu:22.04` container 維持執行。若之後改用其他 image 或 payload，請確認仍有等效的常駐程序設定。
