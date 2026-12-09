# Neo Kindle

Kindle Paperwhite 3 桌面看板：天气、日程、待办、自选模块，以及从 Mac 苹果日历自动同步。

基于 [fangheihei-137/kindle-desk](https://github.com/fangheihei-137/kindle-desk) 修改，保留上游 Git 历史、MIT 许可与第三方资源声明。[上游说明](README.upstream.md) · [第三方许可](THIRD_PARTY_NOTICES.md)

## 当前运行版本

- Kindle Paperwhite 3（第七代），固件 5.16.2.1.1，1072 × 1448。
- Kindle Python 3.9.8 + Pillow 9，已越狱并有 shell 启动器。
- 保留上游 600 × 800 逻辑布局，输出缩放到面板大小；触摸坐标归一化。
- 已实机确认启动、天气、触摸、无线更新、苹果日历导入后的屏幕刷新。
- 构建标识：`2.0.0-pw3-today-1`。
- 已部署代码标签：[`deployed-today-2026-12-09`](https://github.com/rkc8626/neo-kindle/tree/deployed-today-2026-12-09)。`main` 继续添加文档及后续改动。

原始苹果日历部署基线仍保留为 `deployed-pw3-2026-12-09`。

## 今日首页

手机管理页 → 设置 → 首页布局 → **今日会议、天气和待办**。

天气横排显示；会议与待办使用更大的文字；首页只显示今天的日程，优先安排定时会议。超过四条会议时优先显示接下来的会议，点击标题查看今天全部安排。资讯区在这个布局中隐藏，经典布局仍可切回。

![今日首页，使用虚构示例数据](docs/images/today-dashboard-demo.png)

## 从哪里调整

先看 **[配置与定制指南](docs/CUSTOMIZE.md)**。

| 要改什么 | 入口 |
| --- | --- |
| 天气城市、时间制、全刷、待机、自选模块 | Kindle 手机图标 → 扫码 → 网页设置 |
| 日程和待办 | 同一网页；苹果日历导入的事件请在苹果日历修改 |
| 布局、字号、区域条数 | `kindle-standalone/renderer.py` |
| 点击区域和页面切换 | `kindle-standalone/app.py` 的 `tap_action()` |
| 设置项与存储 | `kindle-standalone/store.py` |
| 手机 / Mac 网页 | `kindle-standalone/phone.py`、`pages.py` |
| 天气、资讯和模块 | `app.py`、`modules.py` |
| 苹果日历映射与同步 | `macos/calendar-sync/sync.py` |

## 苹果日历同步

```text
iPhone / Mac 苹果日历
    → Mac 上已授权的 Desk Buddy EventKit 组件
    → Mac 本地缓存
    → 本仓库同步程序（每 60 秒）
    → Kindle Desk
```

单向同步，读取 Mac 苹果日历中可见的账户。Mac 需要唤醒、登录，并与 Kindle 在同一局域网。手机改动先由日历账户同步到 Mac，再发往 Kindle。Mac 关闭时 Kindle 保留已有日程，天气仍可自行更新。

当前时区为 `Asia/Shanghai`。重复事件由 EventKit 展开；全天和跨天事件按日显示；同步只替换 `source=apple-mac` 的事件，保留本地日程和待办。导入的会议请在苹果日历修改或取消，Kindle 管理页不回写苹果日历。

详见 **[Mac 日历同步](macos/calendar-sync/README.md)**。仓库没有打包 Desk Buddy、Python 二进制、越狱工具或设备凭据。

## 开发与部署

```sh
python3 -m pip install -r requirements.txt
python3 install.py --check
python3 -m unittest discover -s tests -q
python3 -m unittest discover -s macos/calendar-sync -q
```

电脑预览：`python3 kindle-standalone/app.py --preview`。生成的本地 `data/` 不会写到设备。

已有设备更新见 **[部署说明](docs/DEPLOY.md)**。首次安装仍参考 [安装指南](docs/INSTALL.md)，其中 KT2 分辨率说明属于上游；本分支默认适配 PW3。

真实日程、待办、二维码凭据、个人设备地址及日志不在仓库里；忽略规则已覆盖私有配置和数据。提交前仍需检查 `git diff --cached`。
