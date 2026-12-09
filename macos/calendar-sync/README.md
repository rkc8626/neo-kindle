# Mac 苹果日历同步

`sync.py` 使用 Python 3.9+ 标准库，读取已授权的 Desk Buddy EventKit 本地缓存，不直接申请苹果日历权限或读取账户密码。Desk Buddy 需使用本地后端，且日历同步已开启。

当前 Mac 已安装到 `~/Library/Application Support/KindleDeskSync/`，登录服务 `local.kindle-desk.calendar-sync` 每 15 分钟运行一次。程序按需打开 Mac 端 Desk Buddy。

## 配置

`config.example.json` 只是模板，实际的私有 `config.json` 在 Application Support 目录。

| 字段 | 意义 |
| --- | --- |
| `address` | Kindle IPv4 地址，不含端口；固定使用 8766 |
| `mac` | Kindle Wi-Fi MAC，用于在本机 ARP 缓存中寻找变化后的 IP |
| `token` | 设备 `data/agenda.json` 的 token |
| `database` | Desk Buddy SQLite 数据库绝对路径 |
| `start_calendar_bridge` | 是否自动打开未运行的 Desk Buddy |

ARP 发现只使用已有记录，换网后若持续连接失败，需要更新 `address`。

## 在新 Mac 上重建

1. 安装 Python 3.9+，配置 Desk Buddy 本地后端并允许访问日历，确认它已同步事件。
2. 把 `sync.py` 复制到 `~/Library/Application Support/KindleDeskSync/`。
3. 把配置模板复制为同目录 `config.json`，填写本机路径及设备凭据，设置权限为 600。
4. 先手动运行并检查 `status.json`：

```sh
python3 "$HOME/Library/Application Support/KindleDeskSync/sync.py"
```

5. 在 `~/Library/LaunchAgents/local.kindle-desk.calendar-sync.plist` 建立登录任务。`ProgramArguments` 为 Python 和脚本的真实绝对路径；设置 `RunAtLoad=true`、`StartInterval=900`、`ProcessType=Background`。

当前电脑无需重复安装，更新现有代码见 [部署说明](../../docs/DEPLOY.md)。

## 检查、暂停、恢复

```sh
cat "$HOME/Library/Application Support/KindleDeskSync/status.json"
launchctl print "gui/$(id -u)/local.kindle-desk.calendar-sync"
```

暂停：

```sh
launchctl bootout "gui/$(id -u)/local.kindle-desk.calendar-sync"
```

恢复：

```sh
launchctl bootstrap "gui/$(id -u)" "$HOME/Library/LaunchAgents/local.kindle-desk.calendar-sync.plist"
```

日志仅含计数和错误类别，不输出事件内容、token 或私有 URL。Mac 关闭或设备离线时保留 Kindle 已有内容。

## 接口与测试

Kindle 接口使用 token 路径、CSRF 和 revision 检查。`GET /<token>/calendar-sync.json` 返回同步元数据；`POST /<token>/calendar-sync` 原子替换来源为 `apple-mac` 的日程，拒绝旧快照，保留本地日程和待办。

```sh
python3 -m unittest discover -s macos/calendar-sync -q
```

转换测试覆盖北京时间、全天结束日不包含在内、跨天及标识稳定性；设备存储和 HTTP 认证测试在 `tests/test_calendar_sync.py`。测试不使用真实日历数据。

## 苹果提醒事项

独立的每 15 分钟同步服务已接入 Kindle Priorities，安装与排查见 [Apple Reminders sync](REMINDERS.md)。提醒事项只读同步，完成和编辑在苹果提醒事项中进行。
