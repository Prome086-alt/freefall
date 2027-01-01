// This standalone probe reads only controls created in this process.
// No screenshots, clipboard access, activation, or input injection.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using UI = System.Windows.Automation;

sealed class WindowFixture : Form
{
    readonly int owner = Process.GetCurrentProcess().Id;
    readonly TextBox description = Field("Description", "", 12);
    readonly TextBox email = Field("Email address", "first@example.invalid", 88);
    readonly TextBox bar = Field("Address and search bar", "example.org/start", 126);
    readonly Button apply = new Button {
        Text = "Apply", Location = new Point(24, 48), Size = new Size(90, 26), Enabled = false
    };
    int activations;

    static TextBox Field(string name, string value, int top)
    {
        return new TextBox {
            AccessibleName = name, Text = value, Location = new Point(24, top), Size = new Size(332, 24)
        };
    }

    WindowFixture()
    {
        // Keep geometry inside the work area, so UIA can report on-screen
        // controls. The fixture itself is transparent and ignores clicks.
        Text = "Local Windows completion fixture";
        FormBorderStyle = FormBorderStyle.FixedToolWindow;
        StartPosition = FormStartPosition.Manual;
        var area = Screen.PrimaryScreen.WorkingArea;
        Location = new Point(area.Left + 24, area.Top + 28);
        ShowInTaskbar = false;
        Opacity = 0;
        ClientSize = new Size(410, 190);
        Controls.AddRange(new Control[] { description, apply, email, bar });
        Activated += (s, e) => activations++;
    }

    protected override bool ShowWithoutActivation { get { return true; } }

    protected override CreateParams CreateParams
    {
        get
        {
            var p = base.CreateParams;
            // WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT
            p.ExStyle |= 0x080000a0;
            return p;
        }
    }

    Dictionary<string, object> Read(IntPtr handle, Point origin, int n)
    {
        var el = UI.AutomationElement.FromHandle(handle);
        var info = el.Current;
        if (info.ProcessId != owner || info.NativeWindowHandle != handle.ToInt32() || info.IsPassword)
            throw new InvalidOperationException("Unexpected fixture control");
        var r = info.BoundingRectangle;
        if (info.IsOffscreen || r.IsEmpty || r.Width < 1 || r.Height < 1)
            throw new InvalidOperationException("Fixture controls need an interactive desktop");
        string role;
        if (info.ControlType == UI.ControlType.Button)
            role = "button";
        else if (info.ControlType == UI.ControlType.Edit)
            role = "field";
        else
            throw new InvalidOperationException("Unexpected control type");

        // Map the two roles and the enabled flag as the Windows client does.
        var row = new Dictionary<string, object> {
            { "n", n }, { "role", role }, { "title", info.Name },
            { "x", (int)r.Left - origin.X }, { "y", (int)r.Top - origin.Y },
            { "w", (int)r.Width }, { "h", (int)r.Height }
        };
        if (!info.IsEnabled)
            row.Add("enabled", false);
        if (role == "field")
            row.Add("value", ((UI.ValuePattern)el.GetCurrentPattern(UI.ValuePattern.Pattern)).Current.Value);
        return row;
    }

    object Sample(int seq)
    {
        var origin = PointToScreen(Point.Empty);
        var handles = new Control[] { description, apply, email, bar }
            .Where(c => c.Visible).OrderByDescending(c => c.Enabled).Select(c => c.Handle).ToArray();
        // UIA calls run off the UI thread. Keep the form pumping messages.
        var job = Task.Run(() => handles.Select((h, i) => Read(h, origin, i + 1)).ToArray());
        var timer = Stopwatch.StartNew();
        while (!job.IsCompleted && timer.ElapsedMilliseconds < 5000)
        {
            Application.DoEvents();
            Thread.Sleep(3);
        }
        if (!job.IsCompleted)
            throw new TimeoutException("UIA read timed out");
        if (activations != 0 || ActiveForm == this)
            throw new InvalidOperationException("Unexpected fixture activation");
        return new {
            table = "t" + seq, frame_seq = seq,
            frame = new int[] { ClientSize.Width, ClientSize.Height }, elements = job.Result
        };
    }

    void Run()
    {
        apply.Visible = email.Visible = bar.Visible = false;
        Show();
        Application.DoEvents();
        var samples = new List<object> { Sample(1) };
        apply.Visible = true;
        samples.Add(Sample(2));
        description.Text = "Sample";
        apply.Enabled = true;
        samples.Add(Sample(3));
        apply.Visible = description.Visible = false;
        email.Visible = true;
        samples.Add(Sample(4));
        bar.Visible = true;
        samples.Add(Sample(5));
        email.Text = "next@example.invalid";
        samples.Add(Sample(6));
        bar.Text = "www.google.com/search?q=blue+flowers";
        samples.Add(Sample(7));
        Console.WriteLine(new JavaScriptSerializer().Serialize(samples));
    }

    [STAThread]
    static int Main()
    {
        try
        {
            Console.OutputEncoding = new UTF8Encoding(false);
            Application.EnableVisualStyles();
            using (var f = new WindowFixture())
                f.Run();
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex.GetBaseException().Message);
            return 2;
        }
    }
}
