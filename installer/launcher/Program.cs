using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace KoordinatBolaLangitLauncher
{
    internal static class Program
    {
        private static readonly Dictionary<string, string> MimeTypes =
            new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
            {
                { ".html", "text/html; charset=utf-8" },
                { ".htm",  "text/html; charset=utf-8" },
                { ".js",   "application/javascript; charset=utf-8" },
                { ".mjs",  "application/javascript; charset=utf-8" },
                { ".css",  "text/css; charset=utf-8" },
                { ".json", "application/json; charset=utf-8" },
                { ".svg",  "image/svg+xml" },
                { ".png",  "image/png" },
                { ".jpg",  "image/jpeg" },
                { ".jpeg", "image/jpeg" },
                { ".ico",  "image/x-icon" },
                { ".woff", "font/woff" },
                { ".woff2","font/woff2" },
                { ".ttf",  "font/ttf" },
                { ".wasm", "application/wasm" },
                { ".glb",  "model/gltf-binary" },
                { ".pdf",  "application/pdf" },
                { ".txt",  "text/plain; charset=utf-8" },
                { ".md",   "text/markdown; charset=utf-8" }
            };

        [STAThread]
        private static int Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            string baseDir = AppDomain.CurrentDomain.BaseDirectory;
            string webRoot = Path.Combine(baseDir, "app");
            if (!File.Exists(Path.Combine(webRoot, "index.html")))
            {
                // Fallback for running inside project root during development
                string devDist = Path.GetFullPath(Path.Combine(baseDir, "..", "..", "dist"));
                if (File.Exists(Path.Combine(devDist, "index.html")))
                {
                    webRoot = devDist;
                }
                else
                {
                    MessageBox.Show(
                        "Berkas aplikasi (app\\index.html) tidak ditemukan.\nSilakan pasang ulang Koordinat Bola Langit.",
                        "Koordinat Bola Langit",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error
                    );
                    return 1;
                }
            }

            int port = FindFreeTcpPort();
            string prefix = string.Format("http://127.0.0.1:{0}/", port);
            string appUrl = prefix;

            using (var listener = new HttpListener())
            {
                listener.Prefixes.Add(prefix);
                try
                {
                    listener.Start();
                }
                catch (Exception ex)
                {
                    MessageBox.Show(
                        "Gagal memulai server lokal offline:\n" + ex.Message,
                        "Koordinat Bola Langit",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error
                    );
                    return 1;
                }

                bool running = true;
                var serverThread = new Thread(() => ServeLoop(listener, webRoot, () => running))
                {
                    IsBackground = true,
                    Name = "LocalStaticServer"
                };
                serverThread.Start();

                try
                {
                    Process appProc = LaunchDesktopAppWindow(appUrl);
                    if (appProc != null)
                    {
                        appProc.WaitForExit();
                    }
                    else
                    {
                        // Opened via default shell browser: keep server alive until user closes tray/msg or 12h
                        MessageBox.Show(
                            "Koordinat Bola Langit sedang berjalan pada browser default (" + appUrl + ").\nKlik OK jika Anda sudah selesai menggunakan aplikasi untuk menutup server lokal.",
                            "Koordinat Bola Langit",
                            MessageBoxButtons.OK,
                            MessageBoxIcon.Information
                        );
                    }
                }
                finally
                {
                    running = false;
                    try { listener.Stop(); } catch { }
                    try { listener.Close(); } catch { }
                }
            }

            return 0;
        }

        private static int FindFreeTcpPort()
        {
            var tcp = new TcpListener(IPAddress.Loopback, 0);
            tcp.Start();
            int port = ((IPEndPoint)tcp.LocalEndpoint).Port;
            tcp.Stop();
            return port;
        }

        private static void ServeLoop(HttpListener listener, string webRoot, Func<bool> isRunning)
        {
            string fullRoot = Path.GetFullPath(webRoot);
            while (isRunning() && listener.IsListening)
            {
                HttpListenerContext ctx;
                try
                {
                    ctx = listener.GetContext();
                }
                catch
                {
                    break;
                }

                ThreadPool.QueueUserWorkItem(_ => HandleRequest(ctx, fullRoot));
            }
        }

        private static void HandleRequest(HttpListenerContext ctx, string fullRoot)
        {
            try
            {
                string rawPath = ctx.Request.Url != null ? ctx.Request.Url.AbsolutePath : "/";
                string decoded = Uri.UnescapeDataString(rawPath).TrimStart('/');
                if (string.IsNullOrEmpty(decoded))
                {
                    decoded = "index.html";
                }

                string candidate = Path.GetFullPath(Path.Combine(fullRoot, decoded.Replace('/', Path.DirectorySeparatorChar)));
                // Path traversal protection
                if (!candidate.StartsWith(fullRoot, StringComparison.OrdinalIgnoreCase) || !File.Exists(candidate))
                {
                    candidate = Path.Combine(fullRoot, "index.html");
                }

                string ext = Path.GetExtension(candidate);
                string mime;
                if (!MimeTypes.TryGetValue(ext, out mime))
                {
                    mime = "application/octet-stream";
                }

                byte[] bytes = File.ReadAllBytes(candidate);
                ctx.Response.StatusCode = 200;
                ctx.Response.ContentType = mime;
                ctx.Response.ContentLength64 = bytes.Length;
                ctx.Response.Headers.Add("Cache-Control", "no-cache");
                ctx.Response.OutputStream.Write(bytes, 0, bytes.Length);
                ctx.Response.OutputStream.Close();
            }
            catch
            {
                try
                {
                    ctx.Response.StatusCode = 500;
                    byte[] err = Encoding.UTF8.GetBytes("Internal Error");
                    ctx.Response.OutputStream.Write(err, 0, err.Length);
                    ctx.Response.OutputStream.Close();
                }
                catch { }
            }
        }

        private static Process LaunchDesktopAppWindow(string url)
        {
            string profileDir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "KoordinatBolaLangit",
                "DesktopProfile"
            );
            Directory.CreateDirectory(profileDir);

            string[] browserCandidates =
            {
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), @"Google\Chrome\Application\chrome.exe")
            };

            foreach (string exe in browserCandidates)
            {
                if (File.Exists(exe))
                {
                    string args = string.Format(
                        "--app=\"{0}\" --user-data-dir=\"{1}\" --window-size=1366,768 --no-first-run --no-default-browser-check --disable-features=msEdgeSidebarV2",
                        url,
                        profileDir
                    );
                    var psi = new ProcessStartInfo
                    {
                        FileName = exe,
                        Arguments = args,
                        UseShellExecute = false
                    };
                    return Process.Start(psi);
                }
            }

            // Fallback: default system browser
            Process.Start(new ProcessStartInfo { FileName = url, UseShellExecute = true });
            return null;
        }
    }
}
