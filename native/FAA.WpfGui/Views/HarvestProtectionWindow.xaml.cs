using System.Windows;

namespace FAA.WpfGui.Views;

/// <summary>收获保护二级窗口（2026-11-21）：DataContext = PlantSettingsViewModel，勾选写回并由 VM 保存。</summary>
public partial class HarvestProtectionWindow : Window
{
    public HarvestProtectionWindow()
    {
        InitializeComponent();
    }
}
