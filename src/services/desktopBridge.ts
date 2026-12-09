/**
 * Desktop Integration Bridge for Tauri v2 + Browser Fallback.
 *
 * When running inside the Windows Tauri desktop app (`window.__TAURI_INTERNALS__`),
 * uses native Windows Save/Open file dialogs and Rust IPC commands (`write_text_export`,
 * `write_binary_export`, `read_project_file`).
 * When running in a standard browser / Vite preview / Playwright test, automatically
 * falls back to clean client-side Blob download & FileReader upload.
 */

export function isTauriRuntime(): boolean {
  return typeof window !== 'undefined' && '__TAURI_INTERNALS__' in window;
}

export interface SaveFileFilter {
  name: string;
  extensions: string[];
}

export async function saveTextFile(
  defaultFileName: string,
  content: string,
  mimeType: string,
  filter: SaveFileFilter,
): Promise<{ saved: boolean; pathOrName: string }> {
  if (isTauriRuntime()) {
    const { save } = await import('@tauri-apps/plugin-dialog');
    const { invoke } = await import('@tauri-apps/api/core');
    const chosen = await save({
      defaultPath: defaultFileName,
      filters: [filter],
    });
    if (!chosen) return { saved: false, pathOrName: '' };
    await invoke<number>('write_text_export', { path: chosen, content });
    return { saved: true, pathOrName: chosen };
  }

  const blob = new Blob([content], { type: mimeType });
  triggerBrowserDownload(blob, defaultFileName);
  return { saved: true, pathOrName: defaultFileName };
}

export async function saveBinaryFile(
  defaultFileName: string,
  bytes: Uint8Array,
  mimeType: string,
  filter: SaveFileFilter,
): Promise<{ saved: boolean; pathOrName: string }> {
  if (isTauriRuntime()) {
    const { save } = await import('@tauri-apps/plugin-dialog');
    const { invoke } = await import('@tauri-apps/api/core');
    const chosen = await save({
      defaultPath: defaultFileName,
      filters: [filter],
    });
    if (!chosen) return { saved: false, pathOrName: '' };
    await invoke<number>('write_binary_export', {
      path: chosen,
      data: Array.from(bytes),
    });
    return { saved: true, pathOrName: chosen };
  }

  const copy = new Uint8Array(bytes.byteLength);
  copy.set(bytes);
  const blob = new Blob([copy.buffer], { type: mimeType });
  triggerBrowserDownload(blob, defaultFileName);
  return { saved: true, pathOrName: defaultFileName };
}

export async function openTextFile(
  filter: SaveFileFilter,
): Promise<{ loaded: boolean; content: string; name: string }> {
  if (isTauriRuntime()) {
    const { open } = await import('@tauri-apps/plugin-dialog');
    const { invoke } = await import('@tauri-apps/api/core');
    const selected = await open({
      multiple: false,
      directory: false,
      filters: [filter],
    });
    if (!selected || typeof selected !== 'string') {
      return { loaded: false, content: '', name: '' };
    }
    const content = await invoke<string>('read_project_file', { path: selected });
    return { loaded: true, content, name: selected };
  }

  return new Promise((resolve) => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = filter.extensions.map((e) => `.${e}`).join(',');
    input.onchange = () => {
      const file = input.files?.[0];
      if (!file) {
        resolve({ loaded: false, content: '', name: '' });
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        resolve({
          loaded: true,
          content: String(reader.result ?? ''),
          name: file.name,
        });
      };
      reader.readAsText(file);
    };
    input.click();
  });
}

function triggerBrowserDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
