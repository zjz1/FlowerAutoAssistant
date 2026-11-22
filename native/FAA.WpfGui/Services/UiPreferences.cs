using System.IO;
using System.Text.Json;

namespace FAA.WpfGui.Services;

/// <summary>
/// 原生窗口本地偏好（2026-11-21）：主题选择只影响 WPF，不写后端 config、不影响已冻结的 WebUI。
/// 位置 %LOCALAPPDATA%\FAA\ui_prefs.json；读写失败一律静默回落默认值。
/// </summary>
internal static class UiPreferences
{
    private static string FilePath => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "FAA", "ui_prefs.json");

    public static bool LoadLightTheme()
    {
        try
        {
            if (!File.Exists(FilePath))
            {
                return false;
            }
            using var doc = JsonDocument.Parse(File.ReadAllText(FilePath));
            return doc.RootElement.TryGetProperty("theme", out var t)
                   && string.Equals(t.GetString(), "light", StringComparison.OrdinalIgnoreCase);
        }
        catch
        {
            return false;
        }
    }

    public static void SaveLightTheme(bool light)
    {
        try
        {
            var dir = Path.GetDirectoryName(FilePath);
            if (!string.IsNullOrEmpty(dir))
            {
                Directory.CreateDirectory(dir);
            }
            File.WriteAllText(FilePath, JsonSerializer.Serialize(new { theme = light ? "light" : "dark" }));
        }
        catch
        {
            // 偏好写不进去不影响本次主题切换
        }
    }
}
