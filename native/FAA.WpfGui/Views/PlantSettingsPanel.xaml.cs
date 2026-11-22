using System.Windows;
using System.Windows.Controls;
using FAA.WpfGui.ViewModels;

namespace FAA.WpfGui.Views;

/// <summary>种植模块设置面板（2026-11-20）：失焦提交数量/种子名，校验与回退在 VM。
/// 2026-11-21: 收获保护明细移入二级窗口（HarvestProtectionWindow），面板只留摘要与入口。</summary>
public partial class PlantSettingsPanel : UserControl
{
    public PlantSettingsPanel()
    {
        InitializeComponent();
        PlantFlowerBox.LostFocus += (_, _) => (DataContext as PlantSettingsViewModel)?.CommitPlantFlowerType();
        PlantCountBox.LostFocus += (_, _) => (DataContext as PlantSettingsViewModel)?.CommitPlantCount();
    }

    private void OnOpenHarvestProtection(object sender, RoutedEventArgs e)
    {
        if (DataContext is not PlantSettingsViewModel vm)
        {
            return;
        }
        var win = new HarvestProtectionWindow
        {
            DataContext = vm,
            Owner = Window.GetWindow(this),
        };
        win.ShowDialog();
    }
}
