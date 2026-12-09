# 配置与定制

## 现有设置

在 Kindle 点手机图标，手机扫码，或在同一 Wi-Fi 的 Mac 浏览器打开相同地址。配置保存在设备 `kindle-standalone/data/agenda.json`。二维码含凭据，不要贴到公开 issue。

| 设置 | 字段 | 允许值 |
| --- | --- | --- |
| 首页布局 | `settings.dashboard_layout` | `today` 今日会议 / 天气 / 待办；`classic` 经典资讯桌面 |
| 天气城市 | 顶层 `city` | 城市名称；空值按网络出口估算 |
| 时间制 | `settings.time_format` | `12`、`24` |
| 空闲待机分钟 | `settings.idle_minutes` | 0、5、15、30、60 |
| 待机 Wi-Fi | `settings.standby_wifi` | true / false；关闭后同步要等网络恢复 |
| 天气刷新分钟 | `settings.weather_interval` | 15、30、60 |
| 每几次画面变化全刷 | `settings.full_refresh` | 5、10、20、50 |
| 自选模块 | `settings.panel_module` | `finance`、`news`、`weibo`、`usage`、`photo` |
| 模块刷新分钟 | `settings.module_interval` | 15、30、60 |
| 待机页面 | `settings.sleep_display` | `calendar`、`photo` |
| 资讯源 | `settings.news_wallstreetcn` / `news_eastmoney` | true / false |

图片通过网页上传和选择，不要手填图片标识。修改 `store.py` 中的 `DEFAULT_SETTINGS` 只影响缺失设置的默认值，已保存设置不会被覆盖。不要把电脑预览产生的空数据复制到设备。

## 布局与内容

逻辑坐标是 600 × 800，输出才缩放到 PW3 的 1072 × 1448。绘制和点击必须保持同一坐标体系。

- `renderer.py: render_today()`：今日首页；`render_classic()`：经典首页；`dashboard_header()`：共用日期和时钟。
- 今日首页 `TODAY_EVENT_LIMIT=4`，待办三条；`TODAY_EVENT_TOP/HEIGHT` 和 `TODAY_TODO_TOP/HEIGHT` 由绘制和点击共用。经典首页仍为三条待办、五条日程。
- `today_events()`：只选当天事件，定时会议优先于全天事项；会议很多时选接下来的会议，并用最近已开始的会议补足空位。已过开始时间的会议显示灰色，不表示已结束。
- 为兼容旧配置，缺少 `dashboard_layout` 时仍使用经典首页；在手机设置中选 `today` 后持久保存。
- `app.py: tap_action()`：点击区域；移动模块时也要调整它。
- `native_input.py`：Kindle 输入键盘。
- `phone.py`、`pages.py`：手机与 Mac 管理页面。
- `modules.py`：模块配置和取数。

网页中改已有设置不需要部署；改程序后运行预览、测试，再无线更新。

## 屏幕与时区

`start.sh` 导出 `KINDLE_DESK_WIDTH=1072`、`KINDLE_DESK_HEIGHT=1448`，缩放发生在 `app.py: Device.display()`。启动脚本不在无线更新包中，修改后要通过 USB 更新。

北京时间目前不是完整可切换的设置项。改时区要同时处理 `renderer.py` 的时区、`app.py` 天气查询、`start.sh` 的 `TZ`、`store.py` 时间戳，以及 Mac 同步程序的 `TZ`，并测试全天、跨天和夏令时。只改时钟会导致日程日期错位。

## 日历桥接

`macos/calendar-sync/sync.py: convert()` 控制标题、备注、跨天拆分和前 40 天 / 后 100 天的窗口。目前读取 Mac 所有可见日历；若只要指定日历，可以在转换前按来源的 `cal` 字段过滤，并增加配置选项。

[配置模板](../macos/calendar-sync/config.example.json) 不含凭据，也不会自动启用。实际配置在 Mac 的 `~/Library/Application Support/KindleDeskSync/config.json`。

苹果日历是导入事件的编辑入口。当前网页仍有通用编辑按钮，但不提供双向同步。不要在网页修改导入项：本地修改不回写苹果日历，下次同步可能恢复原值或产生本地副本。

## 追踪改动

```sh
git diff deployed-pw3-2026-12-09 -- kindle-standalone macos/calendar-sync
git log --oneline --all --decorate
```

准备部署时更新 `app.py` 的 `BUILD` 并提交；部署成功再打标签。设备 `data/`、配对凭据和 Mac `config.json` 始终留在仓库之外。
