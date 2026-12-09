# 部署与回退

## 无线更新已有 Kindle

1. 在这个 checkout 中准备本机配对文件 `kindle-standalone/wireless-device.json`。可从旧工作副本复制，不要提交。
2. 运行 README 中的检查与测试。
3. Kindle 点手机图标并停在二维码页，Mac 与 Kindle 在同一局域网。
4. 用设备页面显示的 IP 执行：

```sh
python3 kindle-standalone/wireless_update.py 192.168.1.100
```

更新器校验程序、运行自检、重启看板；启动失败会恢复旧程序。日程、待办不在程序包里。字体、启动脚本与 `updater.py` 不通过此接口更新。

GitHub 不包含配对文件。如果没有旧工作副本，可退出看板后接 USB，从设备 `data/agenda.json` 读取 `token`，在本机建立只有 `token` 字段的配对 JSON，权限设为 600。

## USB 更新

先退出看板回到书库再接 USB，备份设备 `kindle-standalone/data/`。`install.py /Volumes/Kindle` 只用于首次安装，已有安装会拒绝覆盖，不要删除数据绕过检查。

启动脚本更新时，`start.sh` 放到设备 `kindle-standalone/`，入口脚本同时放到设备 `documents/IndependentDashboard.sh`。上游 `sync_standalone.py` 的自动查盘仅支持 Windows，Mac 不要直接照搬。

安全弹出后拔线再启动。不要同时运行设备上的 Desk Buddy 与 Kindle Desk 两个全屏应用；Mac 端 Desk Buddy 日历组件可在后台运行。

## 更新 Mac 同步代码

无线更新只更新 Kindle；修改 Mac 同步脚本后另外执行：

```sh
cp macos/calendar-sync/sync.py "$HOME/Library/Application Support/KindleDeskSync/sync.py"
launchctl kickstart "gui/$(id -u)/local.kindle-desk.calendar-sync"
cat "$HOME/Library/Application Support/KindleDeskSync/status.json"
```

这会保留现有私有配置。最近状态为 `ok: true` 才表示同步成功。设备离线或接 USB 时等待下一轮，已有日程仍保留。

## 回退

先提交或备份本地修改，checkout `deployed-pw3-2026-12-09`，再走相同无线更新流程。它回退程序，不会把日历数据回退到标签日期。

保留上游打包工具，但发布工作流改为仅手动触发，不随 push 发布。公开发布前需另行设置版本号并核对打包内容；日常定制只需提交和部署代码。
