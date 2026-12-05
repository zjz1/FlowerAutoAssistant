namespace FAA.WpfGui.Services;

/// <summary>服务层连接状态(WPF ↔ 后端 HTTP 服务)。</summary>
public enum ServiceConnState
{
    Unknown,      // 尚未探测
    Starting,     // 启动三态探测/等待就绪
    Online,       // /api/status 成功(轮询或 SSE 任一来源)
    Degraded,     // /api/status 超时, 但 /api/health 正常(后端仍在运行)
    Offline,      // /api/status 与 /api/health 均失败
    Restarting,   // 本窗口托管服务的重启流程中
}

/// <summary>设备层连接状态(后端 ↔ 模拟器/引擎)。</summary>
public enum DeviceConnState
{
    Unknown,        // 尚未拿到 /api/status
    Disconnected,   // status.connected = false
    Connecting,     // 正在 POST /api/connect
    Connected,      // status.connected = true
    Failed,         // 本次连接请求失败(下一轮 status 会按真值回写)
}

/// <summary>
/// 连接状态机(纯逻辑, 无 WPF 依赖, 可单测)。
///
/// 分层:
///   服务层 —— status 成功=Online; status 超时但 health 正常=Degraded; 两者均失败=Offline;
///   设备层 —— 由 status.connected 回写; 连接动作进行中(Connecting)不被轮询快照覆盖,
///   以 POST 结果/超时后复核为准。
///
/// 按钮规则:
///   - 只有服务层 Online 才允许连接设备(Degraded/Offline 先恢复服务);
///   - 连接中禁用(防连点);
///   - 已连接且流程运行中禁用(避免打断本轮运行);
///   - 已连接且空闲时动作文案为「重新连接」。
/// </summary>
public sealed class ConnectionStateMachine
{
    public ServiceConnState Service { get; private set; } = ServiceConnState.Unknown;
    public DeviceConnState Device { get; private set; } = DeviceConnState.Unknown;

    public bool IsServiceOnline => Service == ServiceConnState.Online;
    public bool IsServiceDegraded => Service == ServiceConnState.Degraded;
    public bool IsDeviceConnecting => Device == DeviceConnState.Connecting;
    public bool IsDeviceConnected => Device == DeviceConnState.Connected;

    public void MarkServiceStarting() => Service = ServiceConnState.Starting;
    public void MarkServiceOnline() => Service = ServiceConnState.Online;
    public void MarkServiceDegraded() => Service = ServiceConnState.Degraded;
    public void MarkServiceOffline() => Service = ServiceConnState.Offline;
    public void MarkServiceRestarting() => Service = ServiceConnState.Restarting;

    /// <summary>按 /api/status 回写设备态; 连接动作进行中不覆盖(以连接结果/复核为准)。</summary>
    public void SetDeviceFromStatus(bool connected)
    {
        if (Device == DeviceConnState.Connecting)
        {
            return;
        }
        Device = connected ? DeviceConnState.Connected : DeviceConnState.Disconnected;
    }

    public void BeginConnect() => Device = DeviceConnState.Connecting;

    public void EndConnect(bool ok) => Device = ok ? DeviceConnState.Connected : DeviceConnState.Failed;

    /// <summary>设备状态文案(设置页「设备状态」行)。</summary>
    public string DeviceText => Device switch
    {
        DeviceConnState.Connecting => "连接中…",
        DeviceConnState.Connected => "已连接",
        DeviceConnState.Failed => "连接失败",
        DeviceConnState.Disconnected => "未连接",
        _ => "状态未知",
    };

    /// <summary>连接按钮文案: 连接设备 / 连接中… / 重新连接。</summary>
    public string ActionText => Device switch
    {
        DeviceConnState.Connecting => "连接中…",
        DeviceConnState.Connected => "重新连接",
        _ => "连接设备",
    };

    /// <summary>按钮可用性: 服务在线 + 非连接中 + 未在运行中重复连接。</summary>
    public bool CanConnect(bool running)
        => Service == ServiceConnState.Online
           && Device != DeviceConnState.Connecting
           && !(Device == DeviceConnState.Connected && running);

    /// <summary>按钮 ToolTip: 说明当前为什么不可点/点击会发生什么。</summary>
    public string ActionTip(bool running)
    {
        if (Service == ServiceConnState.Degraded)
        {
            return "状态接口读取超时，请先在「服务状态」点「重试」恢复";
        }
        if (Service != ServiceConnState.Online)
        {
            return "服务不可达或正在启动/重启，请先恢复服务";
        }
        if (Device == DeviceConnState.Connecting)
        {
            return "正在连接设备，请稍候";
        }
        if (Device == DeviceConnState.Connected && running)
        {
            return "流程运行中，不能重新连接";
        }
        if (Device == DeviceConnState.Connected)
        {
            return "重新连接会重置设备会话（需确认）";
        }
        if (Device == DeviceConnState.Failed)
        {
            return "上次连接失败，可再次尝试（ADB 127.0.0.1:16384）";
        }
        return "连接模拟器（ADB 127.0.0.1:16384）";
    }
}
