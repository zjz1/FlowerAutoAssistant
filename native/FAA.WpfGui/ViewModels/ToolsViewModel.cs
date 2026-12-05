using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using FAA.WpfGui.Models;
using FAA.WpfGui.Services;

namespace FAA.WpfGui.ViewModels;

/// <summary>小工具页（2026-11-22）：一级页面，当前仅「购买种子」一个工具。
/// 与每日挂机完全解耦：工具参数为运行时状态，不写 config；运行走 /api/run_buy_seed，
/// 后端复用 buy_seed 步骤与 run_service（运行互斥/日志/后台线程）。</summary>
public partial class ToolsViewModel : ObservableObject
{
    private readonly MainViewModel _main;
    private bool _loading;
    private bool _waitingRun;

    public ToolsViewModel(MainViewModel main)
    {
        _main = main;
    }

    public ObservableCollection<BuySeedOptionVm> Seeds { get; } = new();

    /// <summary>每周活动占位(2026-12-02)：每周轮换、名称会变，按玩法归类；后续实装再接后端。</summary>
    public ObservableCollection<WeeklyActivityVm> WeeklyActivities { get; } = new()
    {
        new WeeklyActivityVm("weekly_gift", "每周礼包", "按时长/次数分档领取，玩法各周相同"),
        new WeeklyActivityVm("weekly_shop", "每周商店", "用活动币兑换固定档位奖励"),
        new WeeklyActivityVm("weekly_quiz", "每周问答", "答题得分换奖励"),
    };

    [ObservableProperty]
    private WeeklyActivityVm? _selectedWeeklyActivity = null;

    /// <summary>每周活动按钮恒禁用(占位, 未接后端)。</summary>
    public bool CanRunWeekly => false;

    [ObservableProperty]
    private BuySeedOptionVm? _selectedSeed;

    [ObservableProperty]
    private string _countText = "1";

    [ObservableProperty]
    private string _timesText = "1";

    [ObservableProperty]
    private string _runStatusText = "";

    [ObservableProperty]
    private bool _runStatusIsError;

    [ObservableProperty]
    private bool _isRunning;

    public bool Loaded { get; private set; }

    public bool CanRun => SelectedSeed is not null && !IsRunning;

    partial void OnSelectedSeedChanged(BuySeedOptionVm? value) => RunCommand.NotifyCanExecuteChanged();
    partial void OnIsRunningChanged(bool value) => RunCommand.NotifyCanExecuteChanged();

    /// <summary>首次进入小工具页懒加载种子库；服务未就绪时由状态轮询重试。</summary>
    public async Task LoadIfNeededAsync()
    {
        if (Loaded || _loading)
        {
            return;
        }
        var proxy = _main.Session.Proxy;
        if (proxy is null)
        {
            return;
        }
        _loading = true;
        try
        {
            var r = await proxy.GetPlantPresetsAsync();
            if (!r.Success || r.Value is null)
            {
                RunStatusText = $"种子库加载失败: {Trunc(r.Error)}";
                RunStatusIsError = true;
                return;
            }
            Seeds.Clear();
            foreach (var flower in r.Value.Flowers)
            {
                foreach (var color in flower.Colors)
                {
                    if (color.Rare)
                    {
                        continue;   // 稀有种子不可购买，直接不列
                    }
                    var buyName = string.IsNullOrWhiteSpace(color.BuyName)
                        ? color.Seed + "种子"
                        : color.BuyName!;
                    Seeds.Add(new BuySeedOptionVm(
                        buyName, $"{buyName}（{flower.Name}·{color.Name}）"));
                }
            }
            SelectedSeed = Seeds.FirstOrDefault(s => s.BuyName == "白色铃兰种子")
                           ?? Seeds.FirstOrDefault();
            Loaded = true;
            RunStatusIsError = false;
            if (Seeds.Count == 0)
            {
                RunStatusText = "种子库中没有可购买的种子";
                RunStatusIsError = true;
            }
        }
        finally
        {
            _loading = false;
        }
    }

    /// <summary>每轮 /api/status 后调用：同步运行态（每日任务/其它工具运行中禁用本页按钮）。</summary>
    public void OnStatusUpdated(StatusSnapshot s)
    {
        IsRunning = s.Running;
        if (_waitingRun && !s.Running)
        {
            _waitingRun = false;
            if (!RunStatusIsError)
            {
                RunStatusText = "已结束（详情见「运行日志」页）";
            }
        }
        if (!Loaded)
        {
            _ = LoadIfNeededAsync();
        }
    }

    [RelayCommand(CanExecute = nameof(CanRun))]
    private async Task RunAsync()
    {
        var proxy = _main.Session.Proxy;
        var seed = SelectedSeed;
        if (proxy is null || seed is null)
        {
            RunStatusText = "服务未就绪";
            RunStatusIsError = true;
            return;
        }
        if (!int.TryParse(CountText.Trim(), out var count) || count < 1 || count > 99)
        {
            RunStatusText = "数量须为 1~99 的整数";
            RunStatusIsError = true;
            return;
        }
        if (!int.TryParse(TimesText.Trim(), out var times) || times < 1 || times > 99)
        {
            RunStatusText = "次数须为 1~99 的整数";
            RunStatusIsError = true;
            return;
        }
        RunStatusText = "正在提交…";
        RunStatusIsError = false;
        var r = await proxy.RunBuySeedAsync(seed.BuyName, count, times);
        if (r.Success && r.Value?.Ok == true)
        {
            IsRunning = true;
            _waitingRun = true;
            RunStatusText = $"已提交: {r.Value.Started}，运行中…";
            RunStatusIsError = false;
        }
        else
        {
            IsRunning = false;
            RunStatusText = $"无法运行: {Trunc(r.Error)}";
            RunStatusIsError = true;
        }
    }

    private static string Trunc(string s) => s.Length > 160 ? s[..160] : s;
}

/// <summary>购买种子下拉项：BuyName=后端 buy_seed 使用的购买名（如 白色铃兰种子）。</summary>
public sealed record BuySeedOptionVm(string BuyName, string Display);

/// <summary>每周活动下拉项(占位)：Id=稳定标识（每周活动名可能变，玩法不变），Display=展示文案。</summary>
public sealed record WeeklyActivityVm(string Id, string Name, string Description)
{
    public string Display => $"{Name}（{Description}）";
}
