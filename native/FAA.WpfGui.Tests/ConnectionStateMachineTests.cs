using FAA.WpfGui.Services;
using Xunit;

namespace FAA.WpfGui.Tests;

/// <summary>
/// 连接状态机用例(2026-11-29): 服务层/设备层分离 + 连接按钮可用性。
/// 覆盖「状态接口超时但服务在跑」「连接中不被轮询快照覆盖」「运行中禁止重连」三条关键规则。
/// </summary>
public sealed class ConnectionStateMachineTests
{
    [Fact]
    public void Online_Disconnected_AllowsConnect()
    {
        var m = new ConnectionStateMachine();
        m.MarkServiceOnline();
        m.SetDeviceFromStatus(false);

        Assert.True(m.IsServiceOnline);
        Assert.False(m.IsDeviceConnected);
        Assert.Equal("连接设备", m.ActionText);
        Assert.Equal("未连接", m.DeviceText);
        Assert.True(m.CanConnect(running: false));
    }

    [Fact]
    public void Degraded_DisallowsConnect_AndTipMentionsRetry()
    {
        var m = new ConnectionStateMachine();
        m.MarkServiceDegraded();
        m.SetDeviceFromStatus(false);

        Assert.False(m.CanConnect(running: false));
        Assert.Contains("重试", m.ActionTip(running: false));
    }

    [Fact]
    public void Offline_DisallowsConnect()
    {
        var m = new ConnectionStateMachine();
        m.MarkServiceOffline();

        Assert.False(m.CanConnect(running: false));
        Assert.Contains("恢复服务", m.ActionTip(running: false));
    }

    [Fact]
    public void Connecting_IsNotOverriddenByStatusPoll()
    {
        var m = new ConnectionStateMachine();
        m.MarkServiceOnline();
        m.SetDeviceFromStatus(false);
        m.BeginConnect();

        m.SetDeviceFromStatus(false);   // 连接中的轮询快照(connected=false)不得把状态打回未连接

        Assert.True(m.IsDeviceConnecting);
        Assert.Equal("连接中…", m.DeviceText);
        Assert.Equal("连接中…", m.ActionText);
        Assert.False(m.CanConnect(running: false));
    }

    [Fact]
    public void Connected_Idle_AllowsReconnect_ButRunningDisallows()
    {
        var m = new ConnectionStateMachine();
        m.MarkServiceOnline();
        m.EndConnect(true);

        Assert.True(m.IsDeviceConnected);
        Assert.Equal("重新连接", m.ActionText);
        Assert.True(m.CanConnect(running: false));
        Assert.False(m.CanConnect(running: true));
        Assert.Contains("运行中", m.ActionTip(running: true));
    }

    [Fact]
    public void Failed_ThenStatusDisconnected_RecoversToDisconnected()
    {
        var m = new ConnectionStateMachine();
        m.MarkServiceOnline();
        m.BeginConnect();
        m.EndConnect(false);

        Assert.Equal("连接失败", m.DeviceText);
        Assert.Contains("再次尝试", m.ActionTip(running: false));

        m.SetDeviceFromStatus(false);
        Assert.Equal("未连接", m.DeviceText);
    }

    [Fact]
    public void Restarting_DisallowsConnect()
    {
        var m = new ConnectionStateMachine();
        m.MarkServiceRestarting();

        Assert.False(m.CanConnect(running: false));
        Assert.Contains("启动/重启", m.ActionTip(running: false));
    }

    [Fact]
    public void StatusConnected_MarksDeviceConnected()
    {
        var m = new ConnectionStateMachine();
        m.MarkServiceOnline();
        m.SetDeviceFromStatus(true);

        Assert.True(m.IsDeviceConnected);
        Assert.Equal("已连接", m.DeviceText);
    }
}
