using System.Windows.Controls;

namespace FAA.WpfGui.Views;

/// <summary>小工具页代码后置：数据/命令在 ToolsViewModel；首次进入由 MainViewModel 触发懒加载。</summary>
public partial class ToolsPage : UserControl
{
    public ToolsPage()
    {
        InitializeComponent();
    }
}
