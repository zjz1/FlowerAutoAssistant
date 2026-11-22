using System.Windows;
using System.Windows.Media;

namespace FAA.WpfGui.Services;

/// <summary>
/// 深色/浅色主题切换（2026-11-21）：XAML 侧画刷引用一律使用 DynamicResource；
/// 这里替换 Application.Resources 中的画刷实例，已打开窗口与控件即时刷新，无需重建界面。
/// 颜色表须与 App.xaml 的 x:Key 一一对应。
/// </summary>
public static class ThemeManager
{
    public static bool IsLight { get; private set; }

    private static readonly (string Key, string Dark, string Light)[] Palette =
    {
        ("BgBrush",                "#1E1F22", "#F4F5F7"),
        ("PanelBrush",             "#26282D", "#FFFFFF"),
        ("Panel2Brush",            "#2D3036", "#F0F2F5"),
        ("LineBrush",              "#3A3D44", "#D8DDE5"),
        ("TextBrush",              "#E8EAED", "#1F2329"),
        ("SubBrush",               "#9AA0A6", "#5F6673"),
        ("WarnBrush",              "#F2B04C", "#B26A00"),
        ("OkBrush",                "#5BC46D", "#1E7B45"),
        ("ErrBrush",               "#E5534B", "#C0342B"),
        ("OnAccentBrush",          "#FFFFFF", "#FFFFFF"),
        ("HoverBrush",             "#383C44", "#EEF1F5"),
        ("PressBrush",             "#454A54", "#E2E7EE"),
        ("NavHoverBrush",          "#2A2D33", "#F0F2F5"),
        ("NavActiveBrush",         "#33373F", "#E6EAF0"),
        ("BorderHoverBrush",       "#5A606B", "#98A2B3"),
        ("AccentBrush",            "#4C8DFF", "#2563EB"),
        ("ScrollThumbBrush",       "#4A4F58", "#C4CAD4"),
        ("ScrollThumbHoverBrush",  "#5A606B", "#A7AFBC"),
        ("TopBarBrush",            "#22242A", "#FFFFFF"),
        ("ModalMaskBrush",         "#73000000", "#40000000"),
        ("WarnTintBrush",          "#33F2B04C", "#33B26A00"),
        ("DangerTintBrush",        "#24F88173", "#24C0342B"),
        ("DangerBgBrush",          "#C0392B", "#C0392B"),
        ("DangerHoverBrush",       "#D2483A", "#D2483A"),
        ("DangerPressBrush",       "#A93226", "#A93226"),
        ("DangerTagBgBrush",       "#4A2C2C", "#FBE9E7"),
        ("SuccessBgBrush",         "#2E7D46", "#2E7D46"),
        ("SuccessHoverBrush",      "#379455", "#379455"),
        ("SuccessPressBrush",      "#276B3D", "#276B3D"),
        ("ScreenBgBrush",          "#141519", "#E9ECF0"),
    };

    /// <summary>启动时调用（UI 线程）：读取本机偏好并应用，避免先深后浅闪烁。</summary>
    public static void Initialize()
    {
        IsLight = UiPreferences.LoadLightTheme();
        ApplyColors();
    }

    /// <summary>用户切换主题：立即替换画刷并持久化本机偏好。</summary>
    public static void SetLight(bool light)
    {
        if (IsLight == light)
        {
            return;
        }
        IsLight = light;
        ApplyColors();
        UiPreferences.SaveLightTheme(light);
    }

    private static void ApplyColors()
    {
        var res = Application.Current?.Resources;
        if (res is null)
        {
            return;
        }
        // 画刷可能已被样式/模板引用而冻结，直接改 Color 不生效；
        // XAML 侧全部使用 DynamicResource，替换资源实例即可触发全局刷新。
        foreach (var (key, dark, light) in Palette)
        {
            res[key] = new SolidColorBrush(Parse(IsLight ? light : dark));
        }
    }

    private static Color Parse(string hex) => (Color)ColorConverter.ConvertFromString(hex);
}
