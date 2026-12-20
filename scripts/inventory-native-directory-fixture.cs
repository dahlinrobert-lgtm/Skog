// Windows CI fixture only. No user-supplied path, no candidate-file handles,
// no production use. Native query opens only an owned synthetic directory.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using Microsoft.Win32.SafeHandles;

public static class InventoryNativeDirectoryFixture
{
    private const int Capacity = 65536;
    private const int Header = 68; // FILE_FULL_DIR_INFO.FileName byte offset
    private const uint DirectoryBit = 0x10;
    private const uint UnsafeDirectoryBits = 0x441400; // recall/open/data, reparse, offline
    private static readonly string[] Names = { "fixture-a.bin", "fixture-b.bin", "fixture-c.bin" };
    private static readonly int[] Lengths = { 0, 3, 7 };
    private static readonly DateTime FixtureWriteTime = new DateTime(2025, 1, 2, 3, 4, 5, DateTimeKind.Utc);
    private static readonly Encoding StrictUnicode = new UnicodeEncoding(false, false, true);

    [DllImport("kernel32.dll", EntryPoint = "CreateFileW", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
    private static extern SafeFileHandle CreateDirectoryHandle(string name, uint access, uint share,
        IntPtr security, uint disposition, uint flags, IntPtr template);
    [DllImport("kernel32.dll", ExactSpelling = true, SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetFileInformationByHandleEx(SafeFileHandle handle, int infoClass,
        IntPtr buffer, uint size);
    [DllImport("kernel32.dll", EntryPoint = "GetDriveTypeW", CharSet = CharSet.Unicode, ExactSpelling = true)]
    private static extern uint GetDriveType(string root);
    [DllImport("kernel32.dll", EntryPoint = "GetVolumePathNameW", CharSet = CharSet.Unicode, ExactSpelling = true, SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetVolumePathName(string path, StringBuilder volume, uint capacity);

    private sealed class Row
    {
        public string Name;
        public uint Attributes;
        public long Length;
        public long LastWrite;
    }

    // Only fixed ordinal and metadata leave the native test.
    public sealed class Observation
    {
        public int Ordinal { get; set; }
        public uint Attributes { get; set; }
        public long Length { get; set; }
        public string LastWriteUtc { get; set; }
    }

    private static void Require(bool condition, string reason)
    {
        if (!condition) throw new InvalidOperationException(reason);
    }

    private static bool SafeDirectory(uint attrs)
    {
        return (attrs & DirectoryBit) != 0 && (attrs & UnsafeDirectoryBits) == 0;
    }

    private static List<Row> Parse(byte[] buffer)
    {
        Require(buffer != null && buffer.Length >= Header && buffer.Length <= Capacity, "bad_buffer");
        var rows = new List<Row>();
        int offset = 0;
        while (true)
        {
            Require(rows.Count < 16 && offset >= 0 && offset <= buffer.Length - Header, "row_limit_or_offset");
            uint next = BitConverter.ToUInt32(buffer, offset);
            uint nameBytes = BitConverter.ToUInt32(buffer, offset + 60);
            Require(nameBytes > 0 && nameBytes <= 510 && (nameBytes & 1) == 0 &&
                nameBytes <= buffer.Length - offset - Header, "invalid_name_length");
            int entryBytes = Header + (int)nameBytes;
            if (next != 0)
                Require((next & 7) == 0 && next >= entryBytes &&
                    next <= buffer.Length - offset - Header, "invalid_next_offset");
            string name = StrictUnicode.GetString(buffer, offset + Header, (int)nameBytes);
            Require(name.IndexOfAny(new char[] { '\0', '\\', '/' }) < 0, "invalid_name");
            long length = BitConverter.ToInt64(buffer, offset + 40);
            long lastWrite = BitConverter.ToInt64(buffer, offset + 24);
            uint attrs = BitConverter.ToUInt32(buffer, offset + 56);
            Require(length >= 0 && attrs != 0, "invalid_metadata");
            rows.Add(new Row { Name = name, Attributes = attrs, Length = length, LastWrite = lastWrite });
            if (next == 0) return rows;
            offset += (int)next;
        }
    }

    private static void Put32(byte[] dest, int offset, uint value)
    {
        Buffer.BlockCopy(BitConverter.GetBytes(value), 0, dest, offset, 4);
    }

    private static byte[] ParserFixture()
    {
        // Two 80-byte aligned records, with a final zero offset.
        var bytes = new byte[160];
        Put32(bytes, 0, 80);
        Put32(bytes, 56, 32);
        Put32(bytes, 60, 2);
        bytes[68] = (byte)'a';
        Put32(bytes, 80 + 56, 128);
        Put32(bytes, 80 + 60, 2);
        bytes[80 + 68] = (byte)'b';
        return bytes;
    }

    private static void ExpectRejected(Action<byte[]> mutate)
    {
        var bytes = ParserFixture();
        mutate(bytes);
        bool rejected = false;
        try { Parse(bytes); }
        catch (InvalidOperationException) { rejected = true; }
        catch (DecoderFallbackException) { rejected = true; }
        Require(rejected, "parser_negative_not_rejected");
    }

    public static int RunParserTests()
    {
        var rows = Parse(ParserFixture());
        Require(rows.Count == 2 && rows[0].Name == "a" && rows[0].Attributes == 32 &&
            rows[1].Name == "b" && rows[1].Attributes == 128, "parser_positive_failed");
        ExpectRejected(b => Put32(b, 0, 2));
        ExpectRejected(b => Put32(b, 0, 72 + 1));
        ExpectRejected(b => Put32(b, 0, 0xfffffff8));
        ExpectRejected(b => Put32(b, 60, 3));
        ExpectRejected(b => Put32(b, 60, 512));
        ExpectRejected(b => Put32(b, 80 + 60, 0));
        ExpectRejected(b => Put32(b, 80 + 56, 0));
        ExpectRejected(b => b[68] = (byte)'/');
        ExpectRejected(b => { b[68] = 0; b[69] = 0xd8; });
        ExpectRejected(b => { for (int i = 40; i < 48; i++) b[i] = 255; });
        return 11;
    }

    private static List<Row> QueryOwnedDirectory(string directory)
    {
        // FILE_LIST_DIRECTORY only, share all, OPEN_EXISTING,
        // BACKUP_SEMANTICS | OPEN_REPARSE_POINT: never opens a child.
        using (var handle = CreateDirectoryHandle(directory, 1, 7, IntPtr.Zero, 3, 0x02200000, IntPtr.Zero))
        {
            Require(handle != null && !handle.IsInvalid, "directory_handle_failed");
            IntPtr buffer = Marshal.AllocHGlobal(Capacity);
            try
            {
                Require((buffer.ToInt64() & 7) == 0, "unaligned_buffer");
                // FileAttributeTagInfo (9) on the directory handle, not a file.
                Require(GetFileInformationByHandleEx(handle, 9, buffer, 8), "directory_attributes_failed");
                Require(SafeDirectory(unchecked((uint)Marshal.ReadInt32(buffer))), "directory_not_safe");
                var rows = new List<Row>();
                var bytes = new byte[Capacity];
                for (int call = 0; call < 4; call++)
                {
                    Array.Clear(bytes, 0, bytes.Length);
                    Marshal.Copy(bytes, 0, buffer, bytes.Length);
                    // FileFullDirectoryRestartInfo (15), then FileFullDirectoryInfo (14).
                    if (!GetFileInformationByHandleEx(handle, call == 0 ? 15 : 14, buffer, Capacity))
                    {
                        Require(Marshal.GetLastWin32Error() == 18 && call > 0, "enumeration_failed");
                        return rows;
                    }
                    Marshal.Copy(buffer, bytes, 0, bytes.Length);
                    rows.AddRange(Parse(bytes));
                    Require(rows.Count <= 16, "total_row_limit");
                }
                throw new InvalidOperationException("enumeration_call_limit");
            }
            finally { Marshal.FreeHGlobal(buffer); }
        }
    }

    public static Observation[] RunOwnedFixture()
    {
        // This is a trusted disposable Windows CI fixture, not an authority check.
        Require(Environment.GetEnvironmentVariable("GITHUB_ACTIONS") == "true", "ci_fixture_only");
        string temp = Environment.GetEnvironmentVariable("RUNNER_TEMP");
        Require(!String.IsNullOrEmpty(temp) && temp.Length < 240 &&
            temp.Length >= 3 && Char.IsLetter(temp[0]) && temp[1] == ':' && temp[2] == '\\',
            "runner_temp_not_local_path");
        temp = Path.GetFullPath(temp);
        string root = Path.GetPathRoot(temp);
        Require(GetDriveType(root) == 3, "not_fixed_drive");
        // Lexical ancestry only; check directory attributes before creating a fixture.
        for (var dir = new DirectoryInfo(temp); dir != null; dir = dir.Parent)
            Require(SafeDirectory((uint)File.GetAttributes(dir.FullName)), "unsafe_temp_ancestor");
        var volume = new StringBuilder(1024);
        Require(GetVolumePathName(temp, volume, (uint)volume.Capacity) && GetDriveType(volume.ToString()) == 3,
            "temp_volume_not_fixed");

        string owned = Path.Combine(temp, "skog-inventory-native-" + Guid.NewGuid().ToString("N"));
        Require(!Directory.Exists(owned) && !File.Exists(owned), "fixture_collision");
        Directory.CreateDirectory(owned);
        try
        {
            Require(SafeDirectory((uint)File.GetAttributes(owned)), "unsafe_fixture_directory");
            for (int i = 0; i < Names.Length; i++)
            {
                // Only synthetic fixture creation writes bytes. Native observation
                // below does not open or read any of these files.
                using (var file = new FileStream(Path.Combine(owned, Names[i]), FileMode.CreateNew,
                    FileAccess.Write, FileShare.None))
                {
                    var bytes = new byte[Lengths[i]];
                    file.Write(bytes, 0, bytes.Length);
                }
                File.SetLastWriteTimeUtc(Path.Combine(owned, Names[i]), FixtureWriteTime);
            }

            var results = new Observation[Names.Length];
            foreach (var row in QueryOwnedDirectory(owned))
            {
                if (row.Name == "." || row.Name == "..")
                {
                    Require((row.Attributes & DirectoryBit) != 0, "invalid_dot_entry");
                    continue;
                }
                int i = Array.IndexOf(Names, row.Name);
                Require(i >= 0 && results[i] == null && (row.Attributes & DirectoryBit) == 0 &&
                    row.Length == Lengths[i] && row.LastWrite == FixtureWriteTime.ToFileTimeUtc(), "unexpected_fixture_record");
                // No special storage bits may be promoted as native evidence here.
                // This fixture verifies ordinary local attributes, not the
                // meaning of RECALL_ON_OPEN/EA on actual cloud providers.
                Require((row.Attributes & ~(0x20u | 0x80u)) == 0, "unexpected_fixture_attributes");
                results[i] = new Observation {
                    Ordinal = i, Attributes = row.Attributes, Length = row.Length,
                    LastWriteUtc = DateTime.FromFileTimeUtc(row.LastWrite).ToString("o", CultureInfo.InvariantCulture)
                };
            }
            foreach (var item in results) Require(item != null, "missing_fixture_record");
            return results;
        }
        finally
        {
            // Fixed fixture names only; never recursively delete a directory.
            foreach (var name in Names) File.Delete(Path.Combine(owned, name));
            Directory.Delete(owned, false);
        }
    }
}
