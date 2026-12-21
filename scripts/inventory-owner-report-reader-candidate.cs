// Inert Windows exact-report reader candidate. Only owned synthetic CI fixtures
// may call this until a separate reviewed supervisor, custody and owner approval.
// No discovery, network, retry, data-file access, or persistent output.
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.Win32.SafeHandles;

public static class InventoryOwnerReportReaderCandidate
{
    public const int MaxBytes = 16 * 1024 * 1024;
    private const uint Directory = 0x10;
    private const uint Ordinary = 0x20a7; // readonly, hidden, system, archive, normal, not-indexed
    private const uint OpenNoRecall = 0x00100000;
    private const uint OpenReparsePoint = 0x00200000;
    private const uint BackupSemantics = 0x02000000;

    [StructLayout(LayoutKind.Sequential)]
    private struct Info
    {
        public uint Attributes, CreatedLow, CreatedHigh, AccessLow, AccessHigh,
            WriteLow, WriteHigh, Volume, SizeHigh, SizeLow, Links, IndexHigh, IndexLow;
    }

    [DllImport("kernel32.dll", EntryPoint="CreateFileW", CharSet=CharSet.Unicode, ExactSpelling=true, SetLastError=true)]
    private static extern SafeFileHandle Open(string path, uint access, uint share,
        IntPtr security, uint disposition, uint flags, IntPtr template);
    [DllImport("kernel32.dll", ExactSpelling=true, SetLastError=true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetFileInformationByHandle(SafeFileHandle h, out Info info);
    [DllImport("kernel32.dll", ExactSpelling=true)]
    private static extern uint GetFileType(SafeFileHandle h);
    [DllImport("kernel32.dll", EntryPoint="GetDriveTypeW", CharSet=CharSet.Unicode, ExactSpelling=true)]
    private static extern uint GetDriveType(string root);
    [DllImport("kernel32.dll", EntryPoint="GetFinalPathNameByHandleW", CharSet=CharSet.Unicode, ExactSpelling=true, SetLastError=true)]
    private static extern uint FinalPath(SafeFileHandle h, StringBuilder path, uint capacity, uint flags);
    [DllImport("kernel32.dll", ExactSpelling=true, SetLastError=true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool ReadFile(SafeFileHandle h, [Out] byte[] bytes, uint length, out uint read, IntPtr overlapped);

    private static void Require(bool condition)
    {
        if (!condition) throw new InvalidOperationException("report_reader_hold");
    }

    // Reject UNC/device/relative/ADS, aliases such as DOS devices, trailing dot/space,
    // alternate separators, wildcards, noncanonical drive spelling and extended paths.
    public static bool IsExactReportPath(string path)
    {
        if (path == null || path.Length < 9 || path.Length > 240 ||
            !Regex.IsMatch(path, @"\A[A-Z]:\\[^\\]+(?:\\[^\\]+)*\.json\z", RegexOptions.CultureInvariant))
            return false;
        foreach (string part in path.Substring(3).Split('\\'))
        {
            if (part.Length == 0 || part.EndsWith(".") || part.EndsWith(" ") ||
                part.IndexOfAny(new char[] {'/', ':', '*', '?', '"', '<', '>', '|', '~'}) >= 0 ||
                Regex.IsMatch(part, @"[\x00-\x1f]") ||
                Regex.IsMatch(part, @"\A(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³]|CONIN\$|CONOUT\$)(?:\.|\z)",
                    RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)) return false;
        }
        try { return String.Equals(Path.GetFullPath(path), path, StringComparison.Ordinal); }
        catch { return false; }
    }

    public static bool IsOrdinary(uint attributes, bool directory)
    {
        if (((attributes & Directory) != 0) != directory || attributes == 0 ||
            (attributes & ~(Ordinary | Directory)) != 0) return false;
        return (attributes & 0x80) == 0 || attributes == 0x80;
    }

    private static bool Same(Info a, Info b)
    {
        return a.Attributes == b.Attributes && a.Volume == b.Volume &&
            a.IndexHigh == b.IndexHigh && a.IndexLow == b.IndexLow &&
            a.SizeHigh == b.SizeHigh && a.SizeLow == b.SizeLow && a.Links == b.Links &&
            a.CreatedHigh == b.CreatedHigh && a.CreatedLow == b.CreatedLow &&
            a.WriteHigh == b.WriteHigh && a.WriteLow == b.WriteLow;
    }

    private static Info Inspect(SafeFileHandle handle, string expected, bool directory)
    {
        Require(handle != null && !handle.IsInvalid && GetFileType(handle) == 1);
        Info info;
        Require(GetFileInformationByHandle(handle, out info) && IsOrdinary(info.Attributes, directory));
        var name = new StringBuilder(512);
        uint n = FinalPath(handle, name, (uint)name.Capacity, 0);
        // Reject substitutions, mounts, short names, and unexpected final identity.
        Require(n > 0 && n < name.Capacity &&
            String.Equals(name.ToString(), @"\\?\" + expected, StringComparison.OrdinalIgnoreCase));
        return info;
    }

    public static byte[] ReadExactCandidate(string path)
    {
        // This method is synchronous. It is not a hard deadline or guaranteed
        // cloud-provider isolation. A separately reviewed direct-child watchdog
        // and owner-approved custody are required before actual report use.
        Require(IsExactReportPath(path));
        var handles = new List<SafeFileHandle>();
        try
        {
            string root = path.Substring(0, 3);
            Require(GetDriveType(root) == 3);
            string[] parts = path.Substring(3).Split('\\');
            string current = root;
            uint volume = 0;
            for (int i = 0; i < parts.Length; i++)
            {
                // Pin root and every ancestor before opening its child. No delete
                // or write sharing, no following reparse points, no directory listing.
                if (i > 0) current = Path.Combine(current, parts[i - 1]);
                SafeFileHandle dir = Open(current, 0x80, 1, IntPtr.Zero, 3,
                    OpenNoRecall | OpenReparsePoint | BackupSemantics, IntPtr.Zero);
                handles.Add(dir);
                Info info = Inspect(dir, current, true);
                if (i == 0) volume = info.Volume;
                else Require(info.Volume == volume);
            }
            // Attribute-only first; no content-access request before this check.
            SafeFileHandle metadata = Open(path, 0x80, 1, IntPtr.Zero, 3,
                OpenNoRecall | OpenReparsePoint, IntPtr.Zero);
            handles.Add(metadata);
            Info selected = Inspect(metadata, path, false);
            Require(selected.Volume == volume && selected.Links == 1 &&
                selected.SizeHigh == 0 && selected.SizeLow > 0 && selected.SizeLow <= MaxBytes);
            SafeFileHandle file = Open(path, 0x80000000, 1, IntPtr.Zero, 3,
                OpenNoRecall | OpenReparsePoint, IntPtr.Zero);
            handles.Add(file);
            Info before = Inspect(file, path, false);
            Require(Same(selected, before));
            var bytes = new byte[(int)before.SizeLow];
            uint count;
            // Exactly one bounded native read; short read fails, never retried.
            Require(ReadFile(file, bytes, before.SizeLow, out count, IntPtr.Zero) && count == before.SizeLow);
            Info after = Inspect(file, path, false);
            Require(Same(before, after) && Same(selected, Inspect(metadata, path, false)));
            // Recheck ancestor handles before returning any bytes.
            current = root;
            for (int i = 0; i < parts.Length; i++)
            {
                if (i > 0) current = Path.Combine(current, parts[i - 1]);
                Require(Inspect(handles[i], current, true).Volume == volume);
            }
            return bytes;
        }
        catch { throw new InvalidOperationException("report_reader_hold"); }
        finally
        {
            for (int i = handles.Count - 1; i >= 0; i--) handles[i].Dispose();
        }
    }
}

 
// Strict lexical guard for the scanner's JSON subset. No report fields are
// returned, no filesystem/clock access. The existing projector still owns
// schema/coverage semantics; this guard does not attest report provenance.
public sealed class InventoryStrictReportJsonCandidate
{
    private const int MaxDepth = 16;
    private const int MaxMembers = 128;
    private const int MaxArray = 100000;
    private const int MaxString = 32768;
    private const int MaxNodes = 2000000;
    private readonly string text;
    private int pos, nodes;

    private InventoryStrictReportJsonCandidate(string input) { text = input; }

    public static bool IsValid(string input)
    {
        if (input == null || input.Length == 0 || input.Length > InventoryOwnerReportReaderCandidate.MaxBytes)
            return false;
        try
        {
            var p = new InventoryStrictReportJsonCandidate(input);
            p.White();
            p.Require(p.Peek() == '{');
            p.Value(0);
            p.White();
            return p.pos == input.Length;
        }
        catch (FormatException) { return false; }
    }

    private void Require(bool good) { if (!good) throw new FormatException("strict_report_json_hold"); }
    private char Peek() { return pos < text.Length ? text[pos] : '\0'; }
    private char Next() { Require(pos < text.Length); return text[pos++]; }
    private bool Take(char c)
    {
        if (pos < text.Length && text[pos] == c) { pos++; return true; }
        return false;
    }
    private void White()
    {
        while (pos < text.Length && (Peek() == ' ' || Peek() == '\t' || Peek() == '\r' || Peek() == '\n'))
            pos++;
    }

    private void Value(int depth)
    {
        Require(depth <= MaxDepth && ++nodes <= MaxNodes);
        White();
        switch (Peek())
        {
            case '{': ObjectValue(depth); return;
            case '[': ArrayValue(depth); return;
            case '"': ReadString(); return;
            case 't': Literal("true"); return;
            case 'f': Literal("false"); return;
            case 'n': Literal("null"); return;
            default: IntegerValue(); return;
        }
    }

    private void ObjectValue(int depth)
    {
        Require(Take('{')); White();
        if (Take('}')) return;
        // The scanner emits ASCII identifier keys. Reject decoded aliases,
        // case collisions, empty/unsupported keys before ConvertFrom-Json.
        var keys = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        while (true)
        {
            White();
            string name = ReadString();
            Require(name.Length > 0 && name.Length <= 128);
            foreach (char c in name)
                Require((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
                        (c >= '0' && c <= '9') || c == '_');
            Require(keys.Count < MaxMembers && keys.Add(name));
            White(); Require(Take(':'));
            Value(depth + 1);
            White();
            if (Take('}')) return;
            Require(Take(','));
        }
    }

    private void ArrayValue(int depth)
    {
        Require(Take('[')); White();
        if (Take(']')) return;
        int count = 0;
        while (true)
        {
            Require(++count <= MaxArray);
            Value(depth + 1);
            White();
            if (Take(']')) return;
            Require(Take(','));
        }
    }

    private void Literal(string word)
    {
        foreach (char c in word) Require(Next() == c);
    }

    private static bool Digit(char c) { return c >= '0' && c <= '9'; }
    private void IntegerValue()
    {
        int start = pos;
        Take('-');
        if (Take('0')) Require(!Digit(Peek()));
        else
        {
            Require(Peek() >= '1' && Peek() <= '9');
            while (Digit(Peek())) { pos++; Require(pos - start <= 20); }
        }
        // Scanner schema 2.1 produces integral counts/sizes only. Reject
        // float/exponent coercion, NaN and numbers outside signed Int64.
        Require(Peek() != '.' && Peek() != 'e' && Peek() != 'E');
        long number;
        Require(long.TryParse(text.Substring(start, pos - start),
            System.Globalization.NumberStyles.AllowLeadingSign,
            System.Globalization.CultureInfo.InvariantCulture, out number));
    }

    private char HexChar()
    {
        int value = 0;
        for (int i = 0; i < 4; i++)
        {
            char c = Next();
            int d = c >= '0' && c <= '9' ? c - '0' :
                c >= 'A' && c <= 'F' ? c - 'A' + 10 :
                c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
            Require(d >= 0);
            value = (value << 4) + d;
        }
        return (char)value;
    }

    private string ReadString()
    {
        Require(Take('"'));
        var value = new StringBuilder();
        while (true)
        {
            char c = Next();
            if (c == '"') break;
            Require(c >= '\x20');
            if (c == '\\')
            {
                switch (Next())
                {
                    case '"': c = '"'; break;
                    case '\\': c = '\\'; break;
                    case '/': c = '/'; break;
                    case 'b': c = '\b'; break;
                    case 'f': c = '\f'; break;
                    case 'n': c = '\n'; break;
                    case 'r': c = '\r'; break;
                    case 't': c = '\t'; break;
                    case 'u': c = HexChar(); break;
                    default: throw new FormatException("strict_report_json_hold");
                }
            }
            Require(value.Length < MaxString);
            value.Append(c);
        }
        string decoded = value.ToString();
        for (int i = 0; i < decoded.Length; i++)
        {
            if (char.IsHighSurrogate(decoded[i]))
                Require(++i < decoded.Length && char.IsLowSurrogate(decoded[i]));
            else Require(!char.IsLowSurrogate(decoded[i]));
        }
        return decoded;
    }
}
